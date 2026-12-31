"""1,000 vector props: Streamline Ultimate Color (free), by Streamline, CC BY 4.0. Credit them when you publish."""
import io, json, re, tarfile, urllib.request
from pathlib import Path
from . import director

URL = "https://registry.npmjs.org/@iconify-json/streamline-ultimate-color/-/streamline-ultimate-color-1.2.2.tgz"
CACHE = Path(__file__).resolve().parent.parent / "models/streamline.json"
# everyday words the set files under a different name
ALIASES = {"phone": "mobile phone", "money": "cash", "job": "business briefcase", "ai": "artificial intelligence robot",
           "privacy": "lock", "scam": "hacker", "password": "password lock", "car": "car", "internet": "network browser"}

def load():
    if not CACHE.exists():
        data = urllib.request.urlopen(URL, timeout=60).read()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_bytes(tar.extractfile("package/icons.json").read())
    return json.loads(CACHE.read_text())["icons"]

def shortlist(icons, query, n=12):
    words = [w for part in re.findall(r"[a-z]+", query.lower()) for w in ALIASES.get(part, part).split()]
    def score(name):
        parts = name.split("-")
        return sum(3 if w in parts or w + "s" in parts else 1 if len(w) > 3 and w[:4] in name else 0 for w in words)
    ranked = sorted((x for x in icons if score(x) >= 3), key=lambda x: (-score(x), len(x.split("-")), x))
    return ranked[:n]

def choose(cfg, asks):
    """Gemini picks the drawing that really depicts each object, or none."""
    text = ('For each wanted object pick the file name that clearly depicts that same object. If none does, use "". '
            'Return ONLY JSON {"picks": [one string per item, in order]}.\n' + json.dumps(asks))
    return director.call(cfg, [{"role": "user", "parts": [{"text": text}]}])["picks"]

def attach(cfg, board):
    """Gives each 'asset' prop its drawing. No true match becomes a labelled card."""
    wanted = [p for sc in board["scenes"] for p in sc["props"] if p["type"] == "asset"]
    if not wanted:
        return
    try:
        icons = load()
    except Exception as e:
        print(f"::warning::Asset library unavailable: {e}"); icons = {}
    asks = [{"object": q, "files": shortlist(icons, q)} for q in (str(p.get("name") or p.get("label", "")) for p in wanted)]
    try:
        picks = choose(cfg, asks)
    except Exception as e:
        print(f"::warning::Asset picker skipped: {e}")
        picks = [a["files"][0] if a["files"] else "" for a in asks]
    for p, a, pick in zip(wanted, asks, list(picks) + [""] * len(wanted)):
        if pick in a["files"]:
            p["svg"] = icons[pick]["body"]
        else:
            p["type"] = "card"; p["label"] = p.get("label") or a["object"]
