"""Pick a fresh story that several outlets care about, then read the full article."""
import calendar, json, re, time
from pathlib import Path
import feedparser, trafilatura

STOP = set("the a an and or of to in on for with is are its it as at by from new how why what will can has have your you this that ai says after over more".split())

def words(title):
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if len(w) > 2 and w not in STOP}

def load_history(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else []

def candidates(feeds, history, max_age_h=48):
    items = []
    for url in feeds:
        for e in feedparser.parse(url).entries[:25]:
            stamp = e.get("published_parsed") or e.get("updated_parsed")
            age = (time.time() - calendar.timegm(stamp)) / 3600 if stamp else 999
            if age <= max_age_h and e.get("link") and e.get("title"):
                items.append({"title": e.title, "link": e.link, "age": age, "feed": url, "words": words(e.title)})
    seen = [words(h["title"]) for h in history]
    links = {h["link"] for h in history}
    fresh = [i for i in items if i["link"] not in links and not any(len(i["words"] & s) >= 3 for s in seen)]
    for i in fresh:
        others = {o["feed"] for o in items if o["feed"] != i["feed"] and len(i["words"] & o["words"]) >= 3}
        i["score"] = 30 * len(others) - i["age"]
    return sorted(fresh, key=lambda i: -i["score"])

def pick(cfg, history):
    for c in candidates(cfg["feeds"], history)[:10]:
        raw = trafilatura.fetch_url(c["link"])
        text = trafilatura.extract(raw) if raw else None
        if text and len(text) > 1200:
            return {"title": c["title"], "link": c["link"], "text": text[:9000]}
    raise RuntimeError("No fresh story with readable article text. Nothing rendered.")
