"""Headless Chromium draws each frame; ffmpeg encodes. Frames can be split across processes."""
import base64, io, json, subprocess, tarfile, urllib.request
from multiprocessing import Process
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

def three():
    """Three.js (MIT), fetched once from the npm registry and inlined into the page."""
    f = ROOT / "models/three.min.js"
    if not f.exists():
        data = urllib.request.urlopen("https://registry.npmjs.org/three/-/three-0.149.0.tgz", timeout=90).read()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_suffix(f".{id(data)}.part")
            tmp.write_bytes(tar.extractfile("package/build/three.min.js").read()); tmp.replace(f)
    return f.read_text()

def html():
    faces = ""
    for name, file in (("Display", "Anton-Regular.ttf"), ("Body", "DMSans.ttf")):
        data = base64.b64encode((ROOT / "assets/fonts" / file).read_bytes()).decode()
        faces += f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{data});font-weight:100 1000}}"
    faces += "@font-face{font-family:Mono;src:local('DejaVu Sans Mono')}"
    js = "\n".join((ROOT / "web" / f).read_text() for f in ("rig.js", "props.js", "art.js", "sets.js", "stage.js", "fx.js", "hero.js", "redraw.js"))
    return f"<!doctype html><meta charset=utf-8><style>{faces}html,body{{margin:0;width:1080px;height:1920px;overflow:hidden}}svg{{display:block}}</style><body></body><script>{three()}</script><script>{js}</script>"

class Stage:
    def __init__(self, story, compile=True):
        self.story, self.compile = story, compile
    def __enter__(self):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        self.page = self.browser.new_page(viewport={"width": 1080, "height": 1920})
        errors = []
        self.page.on("pageerror", lambda e: errors.append(str(e)))
        self.page.set_content(html())
        self.page.evaluate("async()=>{await Promise.all([document.fonts.load('40px Display'),document.fonts.load('800 40px Body')])}")
        if errors: raise RuntimeError(errors[0])
        if not self.compile:
            return self
        self.events = self.page.evaluate("s=>window.compile(s)", self.story)
        self.page.evaluate("async()=>{if(S.shotImage)await S.shotImage.decode()}")
        return self
    def preview(self, spec):
        self.page.evaluate("s=>window.preview(s)", spec)
        self.page.wait_for_function("document.querySelector('img').complete")
        return self.page.screenshot(type="jpeg", quality=85, clip={"x": 0, "y": 0, "width": 1080, "height": 1105})

    def drawing(self, layers):
        self.page.evaluate("l=>window.sketch(l)", layers)
        return self.page.screenshot(type="jpeg", quality=85, clip={"x": 0, "y": 0, "width": 1080, "height": 1080})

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
