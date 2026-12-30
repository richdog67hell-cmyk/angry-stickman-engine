"""Kokoro neural narration. Synthesised phrase by phrase so word timing can't drift far."""
import re, urllib.request
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro
from .schema import find_phrase

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SR = 24000

def load(model_dir):
    d = Path(model_dir); d.mkdir(parents=True, exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (d / name).exists():
            urllib.request.urlretrieve(BASE + name, d / (name + ".part"))
            (d / (name + ".part")).rename(d / name)
    return Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))

def trim(a):
    loud = np.flatnonzero(np.abs(a) > .012)
    return a[max(0, loud[0] - 240):loud[-1] + 960] if len(loud) else a

def narrate(board, cfg, model_dir, fps):
    """Adds absolute t0/t1 to scenes, beats and camera moves. Returns (audio, words, mouth envelope)."""
    k = load(model_dir)
    audio, words, clock = [], [], 0.0
    def silence(sec):
        nonlocal clock
        audio.append(np.zeros(int(sec * SR), np.float32)); clock += sec
    silence(.15)
    for i, sc in enumerate(board["scenes"]):
        sc["t0"] = 0.0 if i == 0 else clock
        silence(.25)
        first = len(words)
        for phrase in re.split(r"(?<=[.!?;:,])\s+", sc["narration"].strip()):
            a, sr = k.create(phrase, voice=cfg["voice"], speed=cfg["voice_speed"], lang="en-us")
            assert sr == SR
            a = trim(a.astype(np.float32))
            toks = phrase.split()
            weight = [max(1, len(k.tokenizer.phonemize(re.sub(r"[^\w'$%.]", "", w) or "a", "en-us"))) for w in toks]
            span, c = len(a) / SR, clock
            for w, n in zip(toks, weight):
                d = span * n / sum(weight)
                words.append({"w": w, "t0": c, "t1": c + d}); c += d
            audio.append(a); clock += span
            silence(.22 if phrase[-1] in ".!?" else .08)
        silence(.45)
        sc["t1"] = clock
        for item in sc["beats"] + sc["camera"]:
            item["t"] = words[first + find_phrase(sc["narration"], item["at"])]["t0"]
    silence(.6)
    board["scenes"][-1]["t1"] = clock
    audio = np.concatenate(audio)
    hop = SR / fps
    env = np.array([np.sqrt(np.mean(audio[int(i * hop):int((i + 1) * hop)] ** 2 + 1e-12)) for i in range(int(len(audio) / hop))])
    env = np.clip(env / (np.percentile(env, 92) + 1e-9), 0, 1)
    return audio, words, [round(float(x), 3) for x in env]
