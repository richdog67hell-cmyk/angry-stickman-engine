"""Screaming narration. Gemini TTS acts the rage; Kokoro is the backup if Gemini is unavailable.
Each word gets a rage level (1 yelling, 2 meltdown) that also drives the face."""
import base64, io, os, re, subprocess, time, urllib.request
from pathlib import Path
import numpy as np
import requests
import soundfile as sf
from kokoro_onnx import Kokoro
from .schema import find_phrase, norm

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SR = 24000
TTS_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
TTS_VOICE, PITCH = "Fenrir", 1.15      # raise PITCH for squeakier
STYLE = {1: "comedic cartoon rage: a squeaky high-pitched man SCREAMING at the viewer, very loud, fast, clear words",
         2: "total meltdown: shrieking at the top of his lungs, voice cracking with fury, even louder, still clear words"}

def load(model_dir):
    d = Path(model_dir)
    d.mkdir(parents=True, exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (d / name).exists():
            urllib.request.urlretrieve(BASE + name, d / (name + ".part"))
            (d / (name + ".part")).rename(d / name)
    return Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))

def trim(a):
    loud = np.flatnonzero(np.abs(a) > .012)
    return a[max(0, loud[0] - 240):loud[-1] + 960] if len(loud) else a

def filt(a, chain):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                          "-af", chain, "-f", "f32le", "-"], input=a.tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32)[:len(a)]
    return np.pad(y, (0, len(a) - len(y))).astype(np.float32)

def sentences(board):
    """[(scene number, [words], rage level)]"""
    out = []
    for i, sc in enumerate(board["scenes"]):
        toks = sc["narration"].split()
        furious = set()
        for b in sc["beats"]:
            if b.get("do") in ("rage", "scream", "headgrow", "steam") or b.get("emotion") == "angry":
                n = find_phrase(sc["narration"], b.get("at", ""))
                if n is not None: furious.add(n)
        first = 0
        for j, w in enumerate(toks):
            if re.search(r"[.!?][\"')]*$", w) or j == len(toks) - 1:
                part = toks[first:j + 1]
                hot = (part[-1].endswith("!") or any(n in furious for n in range(first, j + 1))
                       or any(len(norm(x)) > 2 and x.isupper() for x in part))
                out.append((i, part, 2 if hot else 1))
                first = j + 1
    return out

def gemini(lines):
    """One request for the whole script (the free tier allows very few per day)."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("no GEMINI_API_KEY")
    parts = [{"text": " ".join(w), "speechMetadata": {"style": STYLE[level]}} for _, w, level in lines]
    errors = []
    for model in TTS_MODELS:
        for voice_cfg in ({"prebuiltVoiceConfig": {"voiceName": TTS_VOICE}}, {"voice": TTS_VOICE}):
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": key}, timeout=300,
                              json={"contents": [{"role": "user", "parts": parts}],
                                    "generationConfig": {"responseModalities": ["AUDIO"],
                                                         "speechConfig": {"voiceConfig": voice_cfg}}})
            if not r.ok:
                errors.append(f"{model}: HTTP {r.status_code} {r.text[:200]}")
                if r.status_code == 400: continue
                break
            chunks, rate = [], SR
            for p in r.json()["candidates"][0]["content"]["parts"]:
                d = p.get("inlineData")
                if not d: continue
                blob = base64.b64decode(d["data"])
                if blob[:4] == b"RIFF":
                    a, rate = sf.read(io.BytesIO(blob), dtype="float32")
                else:
                    m = re.search(r"rate=(\d+)", d.get("mimeType", ""))
                    rate = int(m.group(1)) if m else SR
                    a = np.frombuffer(blob, "<i2").astype(np.float32) / 32768
                chunks.append(a)
            if chunks:
                a = np.concatenate(chunks)
                if rate != SR:
                    a = np.interp(np.arange(0, len(a), rate / SR), np.arange(len(a)), a).astype(np.float32)
                return trim(a)
            errors.append(f"{model}: no audio returned")
            break
    raise RuntimeError("; ".join(errors))

def align(audio, lines):
    """Word times: spread by word length, with sentence ends snapped to real pauses."""
    hop = SR // 100
    loud = np.array([np.abs(audio[i:i + hop]).max() for i in range(0, len(audio) - hop, hop)])
    quiet = loud < .06 * np.percentile(loud, 95)
    pauses, i = [], 0
    while i < len(quiet):
        j = i
        while j < len(quiet) and quiet[j]: j += 1
        if j - i >= 12: pauses.append((i / 100, j / 100))
        i = j + 1
    size = [sum(len(norm(w)) + 2 for w in words) for _, words, _ in lines]
    total, dur = sum(size), len(audio) / SR
    spans, start, done = [], 0.0, 0
    for n, (s, (_, words, _)) in enumerate(zip(size, lines)):
        done += s
        end = nxt = dur
        if n < len(lines) - 1:
            guess = start + (dur - start) * s / (total - done + s)
            near = [p for p in pauses if p[0] > start + .3 and abs(p[0] - guess) < 1.5]
            end, nxt = min(near, key=lambda p: abs(p[0] - guess) - (p[1] - p[0])) if near else (guess, guess)
        spans.append((start, end)); start = nxt
    return spans

def kokoro_lines(lines, cfg, model_dir):
    k = load(model_dir)
    chunks, spans, clock = [], [], 0.0
    for _, words, level in lines:
        a, sr = k.create(" ".join(words).rstrip(".?!") + "!", voice="am_puck", speed=1.08, lang="en-us")
        a = filt(trim(a.astype(np.float32)), f"rubberband=pitch={1.25 if level == 1 else 1.35}:formant=shifted")
        spans.append((clock, clock + len(a) / SR))
        gap = np.zeros(int(.2 * SR), np.float32)
        chunks += [a, gap]; clock += (len(a) + len(gap)) / SR
    return np.concatenate(chunks), spans

def narrate(board, cfg, model_dir, fps):
    """Adds absolute t0/t1 to scenes, beats and camera moves. Returns (audio, words, mouth envelope)."""
    lines = sentences(board)
    try:
        speech = filt(gemini(lines), f"rubberband=pitch={PITCH}:formant=shifted:pitchq=quality,highpass=f=110")
        spans = align(speech, lines)
        print("VOICE: Gemini screaming")
    except Exception as e:
        print(f"::warning::GEMINI VOICE FAILED, using the weaker backup voice: {e}")
        speech, spans = kokoro_lines(lines, cfg, model_dir)
    lead = .4
    audio = np.concatenate([np.zeros(int(lead * SR), np.float32), speech, np.zeros(int(.8 * SR), np.float32)])
    audio = audio / (np.abs(audio).max() + 1e-9)
    words = []
    for (scene, toks, level), (a, b) in zip(lines, spans):
        i, j = int((a + lead) * SR), int((b + lead) * SR)
        audio[i:j] = np.tanh(audio[i:j] * (2.2 if level == 2 else 1.6)) * (1.0 if level == 2 else .8)
        weight = [len(norm(w)) + 2 for w in toks]
        c = a + lead
        for w, n in zip(toks, weight):
            d = (b - a) * n / sum(weight)
            words.append({"w": w, "t0": c, "t1": c + d, "scene": scene, "rage": level}); c += d
    for i, sc in enumerate(board["scenes"]):
        mine = [w for w in words if w["scene"] == i]
        sc["t0"] = 0.0 if i == 0 else mine[0]["t0"] - .12
        for item in sc["beats"] + sc["camera"]:
            item["t"] = mine[find_phrase(sc["narration"], item["at"])]["t0"]
    for a, b in zip(board["scenes"], board["scenes"][1:]):
        a["t1"] = b["t0"]
    board["scenes"][-1]["t1"] = len(audio) / SR
    hop = SR / fps
    env = np.array([np.sqrt(np.mean(audio[int(i * hop):int((i + 1) * hop)] ** 2 + 1e-12)) for i in range(int(len(audio) / hop))])
    env = np.clip(env / (np.percentile(env, 92) + 1e-9), 0, 1)
    return audio.astype(np.float32), words, [round(float(x), 3) for x in env]
