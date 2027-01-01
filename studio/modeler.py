"""Designs 3D objects for each story while the video is being made.
The model writes a parts list (data, never code); we render it, show Gemini the picture and let it fix its own work."""
import base64, json, math
from . import director, render
from .schema import find_phrase

SHAPES = """A model is {"parts":[part]}. part = {"shape":"box"|"sphere"|"cylinder"|"cone"|"torus"|"capsule"|"lathe"|"extrude"|"group",
"pos":[x,y,z], "rot":[x,y,z] degrees, "size": box [w,h,d] | sphere [radius] | cylinder [top radius, bottom radius, height] | cone [radius,height]
| torus [radius, tube] | capsule [radius, length] | lathe/extrude unused,
"points":[[x,y],...] (lathe: profile from bottom to top, x>=0; extrude: closed outline), "depth": extrude thickness, "round": box corner radius,
"color":"#rrggbb", "metal":0..1, "rough":0..1, "glow":bool, "opacity":0.2..1,
"repeat":{"count":n,"step":[x,y,z]} or {"count":n,"around":"x"|"y"|"z"}  (around spins copies about the part's own pos),
"anim":{"type":"spin"|"swing"|"bob"|"pulse"|"blink"|"slide"|"open","axis":"x"|"y"|"z","speed":n,"amount":n},
"children":[part]  (group only; positions are relative; animate a group to move an assembly about its pos, so put the group AT the hinge or axle)}.
Units: the whole object is about 4 wide or tall, y is up, the front faces +z. spin speed is turns per second; swing/open amount is degrees."""
CRAFT = """Build it like a premium product render: 35 to 120 parts, correct proportions, layered details (seams, buttons, lenses, vents, screws, trims, lights),
parts touching or overlapping (nothing floating), real colours and materials, and at least 3 moving components that make sense for this object.
No text, logos or trademarks. Return ONLY JSON."""

def ask(cfg, text, image=None):
    parts = [{"text": text}]
    if image:
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(image).decode()}})
    return director.call(cfg, [{"role": "user", "parts": parts}])

def nums(v, n, limit, default=0.0):
    v = v if isinstance(v, list) else []
    out = []
    for i in range(n):
        x = v[i] if i < len(v) and isinstance(v[i], (int, float)) and math.isfinite(v[i]) else default
        out.append(max(-limit, min(limit, x)))
    return out

def clean(parts, budget, depth=0):
    """Clamp everything so a bad reply can't break or stall the renderer."""
    out = []
    for p in parts if isinstance(parts, list) else []:
        if budget[0] <= 0 or not isinstance(p, dict) or depth > 4:
            break
        shape = p.get("shape")
        if shape not in ("box", "sphere", "cylinder", "cone", "torus", "capsule", "lathe", "extrude", "group"):
            continue
        rep = p.get("repeat") if isinstance(p.get("repeat"), dict) else {}
        count = int(max(1, min(40, nums([rep.get("count", 1)], 1, 40, 1)[0])))
        budget[0] -= count
        q = {"shape": shape, "pos": nums(p.get("pos"), 3, 8), "rot": nums(p.get("rot"), 3, 360),
             "size": [abs(x) for x in nums(p.get("size"), 3, 6, .2)], "round": abs(nums([p.get("round", .05)], 1, 2)[0]),
             "points": [nums(a, 2, 5) for a in (p.get("points") or [])[:40]], "depth": abs(nums([p.get("depth", .2)], 1, 3, .2)[0]),
             "color": str(p.get("color", "#c3c9d6"))[:7], "metal": nums([p.get("metal", .3)], 1, 1)[0], "rough": nums([p.get("rough", .4)], 1, 1)[0],
             "glow": bool(p.get("glow")), "opacity": max(.2, min(1, nums([p.get("opacity", 1)], 1, 1, 1)[0])),
             "count": count, "step": nums(rep.get("step"), 3, 3), "around": rep.get("around") if rep.get("around") in ("x", "y", "z") else None}
        if shape in ("lathe", "extrude") and len(q["points"]) < 3:
            continue
        a = p.get("anim")
        if isinstance(a, dict):
            q["anim"] = {"type": str(a.get("type")), "axis": a.get("axis") if a.get("axis") in ("x", "y", "z") else "y",
                         "speed": nums([a.get("speed", 1)], 1, 8, 1)[0], "amount": nums([a.get("amount", 20)], 1, 180, 20)[0]}
        if shape == "group":
            q["children"] = clean(p.get("children"), budget, depth + 1)
        out.append(q)
    return out

def preview(spec):
    with render.Stage({"scenes": [], "words": [], "env": [], "fps": 30, "duration": 1, "shot": None}, compile=False) as st:
        return st.preview(spec)

def build(cfg, what, context):
    spec = {"parts": clean(ask(cfg, f"Design a 3D model of: {what}\nIt illustrates: {context}\n{SHAPES}\n{CRAFT}").get("parts"), [320])}
    if len(spec["parts"]) < 4:
        raise ValueError("model has too few parts")
    try:
        review = ask(cfg, f"This image is your 3D model of: {what}. Would a viewer instantly recognise it, with good detail and nothing floating, "
                          f"intersecting wrongly or missing? If it is excellent return {{\"ok\":true}}. Otherwise return the complete improved model.\n"
                          f"{SHAPES}\n{CRAFT}\nCURRENT MODEL:\n{json.dumps(spec)}", preview(spec))
        better = clean(review.get("parts"), [320])
        if len(better) >= 4:
            spec = {"parts": better}
    except Exception as e:
        print(f"::warning::Self-check skipped for {what}: {e}")
    return spec

def make(cfg, board, words):
    """Returns [{t, name, spec}] for up to 3 objects, timed to the word that names them."""
    narration = " ".join(s["narration"] for s in board["scenes"])
    try:
        plan = ask(cfg, 'Pick the 3 physical objects that would best SHOW this narration (the actual subject first). Any object is allowed. '
                        'Return ONLY JSON {"objects":[{"name": detailed description, "at": exact word or phrase from the narration where it should appear}]}.\n' + narration)
    except Exception as e:
        print(f"::warning::No 3D objects this time: {e}")
        return []
    said, out = " ".join(w["w"] for w in words), []
    for o in plan.get("objects", [])[:3]:
        i = find_phrase(said, o.get("at", ""))
        if i is None:
            continue
        try:
            out.append({"t": words[i]["t0"], "name": str(o["name"])[:120], "spec": build(cfg, o["name"], narration[:600])})
            print("3D OBJECT:", o["name"], "-", len(out[-1]["spec"]["parts"]), "parts")
        except Exception as e:
            print(f"::warning::Could not model {o.get('name')}: {e}")
    return out
