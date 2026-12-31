"""The video editor: a separate pass that decides shots, cuts, sound hits and transitions after the storyboard."""
import json
from . import director
from .schema import find_phrase

SHOTS = ["wide", "medium", "host", "extreme", "prop"]
SFX = ["whoosh", "boom", "ding", "pop", "thud", "buzz", "riser", "boing"]
BRIEF = """You are a sharp short-video editor. Cut this storyboard like a comedy edit: a new shot every 1 to 3 seconds,
wide to set up, close on the object the moment it matters, "host" for reactions, "extreme" only for punchlines. Hold longer when something needs to be read.
Use a sound hit only on real moments (at most 2 per scene). Anchor every cut to a word or phrase copied from that scene's narration.
Return ONLY JSON {"scenes":[{"transition":"wipe"|"iris"|"drop"|"cut","cuts":[{"at":str,"shot":one of %s,"target":prop id if shot is prop,"sfx":one of %s or ""}]}]}
with one entry per scene, in order.
STORYBOARD:
"""

def edit(cfg, board):
    try:
        slim = [{"narration": s["narration"], "props": [p["id"] for p in s["props"]], "beats": s["beats"]} for s in board["scenes"]]
        plan = director.call(cfg, [{"role": "user", "parts": [{"text": BRIEF % (SHOTS, SFX) + json.dumps(slim)}]}])
        for sc, e in zip(board["scenes"], plan["scenes"]):
            ids = {p["id"] for p in sc["props"]}
            if e.get("transition") in ("wipe", "iris", "drop", "cut"):
                sc["transition"] = e["transition"]
            for c in e.get("cuts", []):
                if c.get("shot") in SHOTS and find_phrase(sc["narration"], c.get("at", "")) is not None:
                    sc.setdefault("camera", []).append({"at": c["at"], "shot": c["shot"],
                        "target": c.get("target") if c.get("target") in ids else None, "sfx": c.get("sfx") if c.get("sfx") in SFX else ""})
        print("EDITOR: cuts planned")
    except Exception as e:
        print(f"::warning::Editor stage skipped, using automatic cuts: {e}")
    return board
