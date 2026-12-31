"""Storyboard rules. The director must pass these before anything is rendered."""
import re
import xml.etree.ElementTree as ET

SETS = ["studio", "office", "server_room", "city", "lab", "space"]
PROPS = ["phone", "browser", "button", "server", "database", "cloud", "neural_net", "chip", "robot", "barrier",
         "document", "chart", "building", "box", "terminal", "bubble", "magnifier", "money", "lock", "counter", "card", "custom", "laptop", "asset"]
ACTOR_VERBS = ["walk", "run", "react", "jump", "face", "rage", "scream", "headgrow", "steam", "eye_pop", "shake", "dance", "moonwalk", "slip", "fall", "roll", "spin", "dab", "flex", "squat", "stomp", "kick", "punch_air", "windup", "recoil", "stagger", "tremble", "sob", "ugly_cry", "gasp", "gasp_choke", "sneeze", "cough", "vomit", "faint", "wake", "peek", "sneak", "sprint", "celebrate", "mic_drop"]
TARGET_VERBS = ["point", "present", "tap", "swipe", "grab", "carry", "push", "show", "hide", "highlight",
                "activate", "count", "type", "break", "explode", "transform", "stamp"]
PAIR_VERBS = ["send", "reject", "connect", "merge"]
EMOTIONS = ["neutral", "happy", "angry", "shocked", "confused", "smug", "sad", "think", "cheer", "facepalm", "shrug", "laugh"]
TAGS = {"g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}
ATTRS = {"d", "x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "x1", "y1", "x2", "y2", "points", "fill",
         "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "transform", "opacity"}

def clean_svg(src):
    """Allow only plain shapes, so model-drawn art can't run code or load anything."""
    root = ET.fromstring(f"<g>{src}</g>")
    for el in root.iter():
        if el.tag.split("}")[-1] not in TAGS:
            raise ValueError(f"svg tag <{el.tag}> not allowed")
        for k, v in list(el.attrib.items()):
            if k not in ATTRS or "url(" in v.lower():
                del el.attrib[k]
    return ET.tostring(root, encoding="unicode")

def norm(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())

def find_phrase(narration, phrase):
    w, p = [norm(x) for x in narration.split()], [norm(x) for x in str(phrase).split()]
    for i in range(len(w) - len(p) + 1):
        if p and w[i:i + len(p)] == p:
            return i
    return None

SIZE = dict(zip(PROPS, [(230,420),(520,360),(300,110),(220,380),(220,300),(340,220),(560,420),(260,260),(240,300),(90,440),
    (240,320),(420,320),(280,380),(190,170),(500,320),(420,170),(240,260),(260,180),(200,250),(440,220),(440,200),(400,400),(520,360),(340,340)]))

def overlaps(props, beats):
    """Pairs of props that would sit on top of each other (ones meant to collide are exempt)."""
    busy = {frozenset((b.get("target"), b.get("to"))) for b in beats if b.get("to")}
    gone = {b.get("target") for b in beats if b.get("do") in ("explode", "hide", "carry", "push")}
    def box(p):
        w, h = (v * p["scale"] for v in SIZE[p["type"]])
        return p["x"] - w / 2, p["y"] - h / 2, p["x"] + w / 2, p["y"] + h / 2
    for i, a in enumerate(props):
        for b in props[i + 1:]:
            if a["id"] in gone or b["id"] in gone or frozenset((a["id"], b["id"])) in busy:
                continue
            A, B = box(a), box(b)
            area = max(0, min(A[2], B[2]) - max(A[0], B[0])) * max(0, min(A[3], B[3]) - max(A[1], B[1]))
            if area > .12 * min((A[2]-A[0])*(A[3]-A[1]), (B[2]-B[0])*(B[3]-B[1])):
                yield a["id"], b["id"]

def validate(board, source=None, strict=True, require_profanity=False):
    """Return (errors, board). Normalises positions and sanitises custom art in place."""
    err, scenes = [], board.get("scenes") or []
    if not scenes:
        return ["no scenes"], board
    total_beats, kinds, verbs = 0, set(), set()
    for n, sc in enumerate(scenes, 1):
        def bad(msg):
            err.append(f"scene {n}: {msg}")
        text = sc.get("narration", "").strip()
        if not text:
            bad("empty narration"); continue
        if require_profanity:
            sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]
            strong = re.compile(r"\b(fuck(?:ing|ed|er|ers)?|shit|bullshit|motherfuck(?:er|ing|ed)?)\b", re.I)
            for sentence in sentences:
                if not strong.search(sentence):
                    bad("every narration sentence needs strong fuck-level profanity: " + sentence[:90])
        if sc.get("set") not in SETS:
            bad(f"set must be one of {SETS}")
        sc.setdefault("camera", []); sc.setdefault("props", []); sc.setdefault("beats", [])
        if not sc.get("actors"):
            sc["actors"] = [{"id": "host", "x": 220}]
        ids = [a.get("id") for a in sc["actors"]] + [p.get("id") for p in sc["props"]]
        if len(ids) != len(set(ids)) or None in ids:
            bad("actor and prop ids must be present and unique")
        for a in sc["actors"]:
            a["x"] = min(990, max(90, float(a.get("x", 220))))
        for p in sc["props"]:
            if p.get("type") not in PROPS:
                bad(f"unknown prop type {p.get('type')}"); continue
            kinds.add(p["type"])
            p["x"] = min(900, max(180, float(p.get("x", 700))))
            p["y"] = min(1150, max(520, float(p.get("y", 900))))
            p["scale"] = min(1.25, max(.5, float(p.get("scale", 1))))
            if p["type"] == "custom":
                try:
                    p["svg"] = clean_svg(p.get("svg", ""))
                except Exception as e:
                    bad(f"bad custom svg: {e}")
            else:
                p.pop("svg", None)
        actors = {a.get("id") for a in sc["actors"]}
        props = {p.get("id") for p in sc["props"]}
        for b in sc["beats"]:
            if b.get("do") in ("facepalm", "shrug"):
                b["emotion"] = b["do"]
                b["do"] = "react"
            v = b.get("do"); verbs.add(v); total_beats += 1
            if v not in ACTOR_VERBS + TARGET_VERBS + PAIR_VERBS:
                bad(f"unknown verb {v}")
            if find_phrase(text, b.get("at", "")) is None:
                bad(f"beat anchor {b.get('at')!r} is not in the narration")
            if v in TARGET_VERBS + PAIR_VERBS and b.get("target") not in props:
                bad(f"{v} needs a target prop, got {b.get('target')!r}")
            if v in PAIR_VERBS and b.get("to") not in props:
                bad(f"{v} needs a 'to' prop")
            if b.get("who") and b["who"] not in actors:
                bad(f"unknown actor {b['who']}")
        for c in sc["camera"]:
            if find_phrase(text, c.get("at", "")) is None:
                bad(f"camera anchor {c.get('at')!r} is not in the narration")
        if all(p.get("type") in SIZE and "scale" in p for p in sc["props"]):
            for a, b in overlaps(sc["props"], sc["beats"]):
                bad(f"props {a} and {b} overlap; move or shrink one")
        if strict and len(sc["beats"]) < 3:
            bad("needs at least 3 beats")
    if strict:
        if len(scenes) < 6: err.append("need at least 6 scenes")
        if total_beats < 28: err.append(f"need at least 28 beats, got {total_beats}")
        if len(kinds) < 6: err.append("use at least 6 different prop types")
        if len(verbs) < 9: err.append("use at least 9 different verbs")
        for a, b in zip(scenes, scenes[1:]):
            if a.get("set") == b.get("set"):
                err.append("consecutive scenes must use different sets"); break
    if source:
        digits = lambda s: {d.replace(",", "") for d in re.findall(r"\d[\d,]*(?:\.\d+)?", s)}
        onscreen = " ".join(" ".join([sc.get("narration", ""), sc.get("headline", "")] +
                    [f"{p.get('label','')} {p.get('values','')} {p.get('items','')}" for p in sc.get("props", [])] +
                    [b.get("text", "") for b in sc.get("beats", [])]) for sc in scenes)
        invented = {d.rstrip(".0") if "." in d else d for d in digits(onscreen)} - {d.rstrip(".0") if "." in d else d for d in digits(source)}
        if invented:
            err.append(f"numbers not found in the source article: {sorted(invented)}")
    return err, board
