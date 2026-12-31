"""Headless Chromium draws each frame; ffmpeg encodes. Frames can be split across processes."""
import base64, json, re, subprocess, urllib.parse, urllib.request
from multiprocessing import Process
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

def html():
    faces = ""
    for name, file in (("Display", "Anton-Regular.ttf"), ("Body", "DMSans.ttf")):
        data = base64.b64encode((ROOT / "assets/fonts" / file).read_bytes()).decode()
        faces += f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{data});font-weight:100 1000}}"
    faces += "@font-face{font-family:Mono;src:local('DejaVu Sans Mono')}"
    js = "\n".join((ROOT / "web" / f).read_text() for f in ("rig.js", "props.js", "sets.js", "stage.js", "fx.js"))
    return f"<!doctype html><meta charset=utf-8><style>{faces}html,body{{margin:0;width:1080px;height:1920px;overflow:hidden}}svg{{display:block}}</style><body></body><script>{js}</script>"

def icons():
    """Fetch the 3D artwork once and cache it. A missing picture is skipped, never fatal."""
    src = (ROOT / "web/fx.js").read_text()
    names = re.findall(r"'([A-Z][a-z ]+)':'", src) + ["Angry face", "Collision", "Exploding head", "Fire"]
    cache, out = ROOT / "models/icons", {}
    cache.mkdir(parents=True, exist_ok=True)
    for name in dict.fromkeys(names):
        slug = name.lower().replace(" ", "_")
        f = cache / f"{slug}.png"
        if not f.exists():
            url = ("https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets/"
                   f"{urllib.parse.quote(name)}/3D/{slug}_3d.png")
            try:
                data = urllib.request.urlopen(url, timeout=30).read()
                tmp = cache / f"{slug}.{id(data)}.part"
                tmp.write_bytes(data); tmp.replace(f)
            except Exception as e:
                print(f"artwork skipped: {name} ({e})"); continue
        out[name] = "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode()
    return out

class Stage:
    def __init__(self, story):
        self.story = story
    def __enter__(self):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.page = self.browser.new_page(viewport={"width": 1080, "height": 1920})
        errors = []
        self.page.on("pageerror", lambda e: errors.append(str(e)))
        self.page.set_content(html())
        self.page.evaluate("async()=>{await Promise.all([document.fonts.load('40px Display'),document.fonts.load('800 40px Body')])}")
        if errors: raise RuntimeError(errors[0])
        self.page.evaluate("async m=>{window.ICONS=m;await Promise.all(Object.values(m).map(u=>{const i=new Image();i.src=u;return i.decode();}))}", icons())
        self.events = self.page.evaluate("s=>window.compile(s)", self.story)
        return self
    def shot(self, t, **kw):
        self.page.evaluate("t=>window.draw(t)", t)
        return self.page.screenshot(type="jpeg", quality=92, **kw)
    def __exit__(self, *a):
        self.browser.close(); self.pw.stop()

def segment(story, start, end, out):
    fps = story["fps"]
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    with Stage(story) as stage:
        for n in range(start, end):
            ff.stdin.write(stage.shot(n / fps))
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg failed")

def render(story, wav, out, work, workers=2):
    total = int(story["duration"] * story["fps"])
    cuts = [total * i // workers for i in range(workers + 1)]
    parts = [work / f"part{i}.mp4" for i in range(workers)]
    procs = [Process(target=segment, args=(story, cuts[i], cuts[i + 1], parts[i])) for i in range(workers)]
    for p in procs: p.start()
    for p in procs: p.join()
    if any(p.exitcode for p in procs): raise RuntimeError("A render worker failed")
    listing = work / "parts.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(wav),
                    "-c:v", "copy", "-af", "loudnorm=I=-11:TP=-1:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)]))
    kinds = {s["codec_type"]: s for s in probe["streams"]}
    assert kinds["video"]["width"] == 1080 and kinds["video"]["height"] == 1920 and "audio" in kinds
