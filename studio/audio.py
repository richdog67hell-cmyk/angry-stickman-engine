"""Original synthesised music and effects (no licences to worry about), placed on the choreography's events."""
import numpy as np
import soundfile as sf

SR = 24000
rng = np.random.default_rng(7)

def t(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.uniform(-1, 1, int(d * SR))
def sweep(f0, f1, d): return np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, int(d * SR))) / SR)
def soft(x, n): return np.convolve(x, np.ones(n) / n, "same")

def effect(name):
    if name == "click":  return noise(.03) * np.exp(-t(.03) * 160) * .6 + sweep(2200, 1400, .03) * .3
    if name == "pop":    return sweep(300, 900, .09) * np.exp(-t(.09) * 30) * .5
    if name == "whoosh": return soft(noise(.4), 8) * np.sin(np.pi * t(.4) / .4) ** 2 * .9
    if name == "swipe":  return soft(noise(.22), 3) * np.sin(np.pi * t(.22) / .22) ** 2 * .35
    if name == "thud":   return sweep(140, 45, .25) * np.exp(-t(.25) * 14) * .9
    if name == "boom":   return sweep(110, 30, .6) * np.exp(-t(.6) * 6) * .8 + soft(noise(.6), 12) * np.exp(-t(.6) * 8)
    if name == "buzz":   return np.sign(sweep(130, 120, .3)) * .18 * np.minimum(1, (.3 - t(.3)) * 20)
    if name == "ding":   return (np.sin(2 * np.pi * 1320 * t(.5)) + .5 * np.sin(2 * np.pi * 1980 * t(.5))) * np.exp(-t(.5) * 9) * .25
    if name == "boing":  return np.sin(2 * np.pi * np.cumsum(220 + 160 * np.sin(2 * np.pi * 11 * t(.35)) * np.exp(-t(.35) * 6)) / SR) * np.exp(-t(.35) * 8) * .45
    if name == "riser":  return sweep(200, 1100, .7) * (t(.7) / .7) ** 2 * .22
    if name == "step":   return soft(noise(.05), 14) * np.exp(-t(.05) * 80) * 1.2
    if name == "type":
        x = np.zeros(int(.8 * SR))
        for s in np.arange(0, .75, .075):
            a = effect("click") * .4; i = int(s * SR); x[i:i + len(a)] += a[:len(x) - i]
        return x
    raise ValueError(name)

def music(n, bpm=94):
    out, beat = np.zeros(n + SR * 4), 60 / bpm
    chords = [(220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7), (164.8, 196, 246.9)]
    def put(x, at):
        i = int(at * SR)
        if i + len(x) <= len(out): out[i:i + len(x)] += x
    for b in range(int(n / SR / beat) + 1):
        chord, at = chords[(b // 4) % 4], b * beat
        if b % 4 == 0:
            d = beat * 4
            env = np.minimum(1, t(d) * 3) * np.minimum(1, (d - t(d)) * 3)
            put(sum(np.sin(2 * np.pi * f * t(d)) for f in chord) * env * .055, at)
        put(sweep(110, 45, .16) * np.exp(-t(.16) * 22) * (.35 if b % 2 == 0 else 0), at)
        if b % 2: put(soft(noise(.12), 3) * np.exp(-t(.12) * 35) * .22, at)
        put(noise(.04) * np.exp(-t(.04) * 110) * .07, at + beat / 2)
        put(np.sin(2 * np.pi * chord[0] / 2 * t(beat * .8)) * np.exp(-t(beat * .8) * 3) * .16, at)
        put(np.sin(2 * np.pi * chord[b % 3] * 2 * t(.3)) * np.exp(-t(.3) * 12) * .06, at + beat * .5)
    return out[:n]

def mix(voice, events, path):
    n = len(voice)
    level = soft(np.abs(voice), int(SR * .15))
    duck = 1 - .65 * np.clip(level / .04, 0, 1)
    out = voice * 1.0 + music(n) * duck * .55
    for e in events:
        i, a = int(max(0, e["t"]) * SR), effect(e["sfx"]) * .42
        a = a[:max(0, n - i)]
        out[i:i + len(a)] += a
    out[-SR // 2:] *= np.linspace(1, 0, SR // 2)
    sf.write(path, out / max(1.0, np.max(np.abs(out)) / .97), SR)
