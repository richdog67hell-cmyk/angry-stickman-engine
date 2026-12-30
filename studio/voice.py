"""Expressive Gemini TTS with a reliable Kokoro fallback."""
import base64
import io
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

from .schema import find_phrase

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SR = 24000
GEMINI_TTS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
GEMINI_STYLE = (
    "A furious, high-pitched young adult male cartoon host screaming directly at the viewer. "
    "Extremely fast-paced, explosive, impatient, confrontational and sarcastic. "
    "Shout almost every line with sharp emphasis and volatile pitch, like an unhinged comedy rant. "
    "Keep every word intelligible; do not sound like a calm narrator or a textbook reader."
)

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

def _find_audio_data(value):
    if isinstance(value, dict):
        if value.get("type") == "audio" and isinstance(value.get("data"), str):
            return value["data"]
        for key, child in value.items():
            if key in ("data", "audio") and isinstance(child, str) and len(child) > 1000:
                return child
            found = _find_audio_data(child)
            if found:
                return found
    elif isinstance(value, list):
        for child in value:
            found = _find_audio_data(child)
            if found:
                return found
    return None

def _gemini_scene(text, api_key, voice):
    body = {
        "model": GEMINI_TTS_MODEL,
        "input": [{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{"type": "speech_metadata", "style": GEMINI_STYLE}],
            }],
        }],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    req = urllib.request.Request(
        GEMINI_TTS_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=240) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:700]
        raise RuntimeError(f"Gemini TTS HTTP {exc.code}: {detail}") from exc
    encoded = _find_audio_data(result)
    if not encoded:
        raise RuntimeError("Gemini TTS response contained no audio data: " + json.dumps(result)[:700])
    raw = base64.b64decode(encoded)
    audio, rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
    if audio.ndim == 2:
        audio = audio.mean(axis=1)
    if rate != SR:
        import scipy.signal
        from math import gcd
        g = gcd(int(rate), SR)
        audio = scipy.signal.resample_poly(audio, SR // g, int(rate) // g).astype(np.float32)
    return trim(np.asarray(audio, dtype=np.float32))

def _kokoro_scene(k, text, cfg):
    chunks = []
    for phrase in re.split(r"(?<=[.!?;:,])\\s+", text.strip()):
        if not phrase:
            continue
        a, sr = k.create(phrase, voice=cfg["voice"], speed=cfg["voice_speed"], lang="en-us")
        if sr != SR:
            raise RuntimeError(f"Kokoro returned unexpected sample rate: {sr}")
        chunks.append(trim(a.astype(np.float32)))
        chunks.append(np.zeros(int(.12 * SR), np.float32))
    return np.concatenate(chunks) if chunks else np.zeros(1, np.float32)

def narrate(board, cfg, model_dir, fps):
    """Adds absolute t0/t1 to scenes, beats and camera moves; returns audio, word timing and mouth envelope."""
    api_key = __import__("os").environ.get("GEMINI_API_KEY")
    provider = cfg.get("tts_provider", "gemini")
    voice_name = cfg.get("gemini_tts_voice", "Fenrir")
    use_gemini = provider == "gemini" and bool(api_key)
    k = None
    if not use_gemini:
        k = load(model_dir)

    # Generate scene clips as units. If Gemini fails partway through, discard them and
    # regenerate the entire narration with Kokoro so a video never switches voices midway.
    clips = []
    try:
        for scene in board["scenes"]:
            if use_gemini:
                clips.append(_gemini_scene(scene["narration"], api_key, voice_name))
            else:
                if k is None:
                    k = load(model_dir)
                clips.append(_kokoro_scene(k, scene["narration"], cfg))
    except Exception as exc:
        if not use_gemini or cfg.get("tts_fallback", True) is False:
            raise
        print(f"Gemini TTS unavailable; falling back to Kokoro for the whole video: {exc}")
        k = load(model_dir)
        clips = [_kokoro_scene(k, scene["narration"], cfg) for scene in board["scenes"]]
        use_gemini = False

    audio, words, clock = [], [], 0.0
    audio.append(np.zeros(int(.15 * SR), np.float32)); clock += .15
    for i, (scene, clip) in enumerate(zip(board["scenes"], clips)):
        scene["t0"] = 0.0 if i == 0 else clock
        audio.append(np.zeros(int(.25 * SR), np.float32)); clock += .25
        first = len(words)
        tokens = scene["narration"].split()
        weights = []
        if use_gemini:
            # Timing is estimated proportionally within the generated scene clip.
            weights = [max(1, len(re.sub(r"[^\\w'$%.]", "", token))) for token in tokens]
        else:
            weights = [max(1, len(k.tokenizer.phonemize(re.sub(r"[^\\w'$%.]", "", token) or "a", "en-us"))) for token in tokens]
        span = len(clip) / SR
        cursor = clock
        total = sum(weights) or 1
        for token, weight in zip(tokens, weights):
            duration = span * weight / total
            words.append({"w": token, "t0": cursor, "t1": cursor + duration})
            cursor += duration
        audio.append(clip); clock += span
        audio.append(np.zeros(int(.45 * SR), np.float32)); clock += .45
        scene["t1"] = clock
        for item in scene["beats"] + scene["camera"]:
            item["t"] = words[first + find_phrase(scene["narration"], item["at"])]["t0"]
    audio.append(np.zeros(int(.6 * SR), np.float32))
    clock += .6
    board["scenes"][-1]["t1"] = clock
    waveform = np.concatenate(audio)
    hop = SR / fps
    env = np.array([np.sqrt(np.mean(waveform[int(i * hop):int((i + 1) * hop)] ** 2 + 1e-12)) for i in range(int(len(waveform) / hop))])
    env = np.clip(env / (np.percentile(env, 92) + 1e-9), 0, 1)
    print("TTS provider:", "Gemini 3.8 Flash TTS" if use_gemini else "Kokoro fallback")
    return waveform, words, [round(float(x), 3) for x in env]
