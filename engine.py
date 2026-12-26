import argparse, datetime as dt, hashlib, html, json, math, os, random, re, subprocess, textwrap, time
from pathlib import Path
import feedparser
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "output"
STATE = ROOT / "state.json"
CFG = json.loads((ROOT / "config.json").read_text())

def clean(s):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    s = re.sub(r"https?://\S+", "", s)
    return re.sub(r"\s+", " ", s).strip()

def stories():
    items=[]
    for url in CFG["feeds"]:
        try:
            feed=feedparser.parse(url)
            for e in feed.entries[:15]:
                title=clean(e.get("title",""))
                summary=clean(e.get("summary", e.get("description","")))
                link=e.get("link","")
                if title and len(title)>12:
                    items.append({"title":title,"summary":summary[:700],"link":link,"published":e.get("published","")})
        except Exception as ex:
            print("Feed failed:", url, ex)
    return items

def make_script(story):
    title=story["title"].rstrip(".!?")
    summary=story["summary"]
    # Keep the narration honest: distinguish what a headline says from unverified implications.
    short=summary[:260].rsplit(" ",1)[0] if len(summary)>260 else summary
    if not short: short="The report is still developing, so check the original source for the full details."
    hooks=[
      "STOP SCROLLING. The tech world has done it again.",
      "HEY. YES, YOU. Another tech update just dropped.",
      "I NEED YOU TO PAY ATTENTION. This one matters."
    ]
    body=[
      f"Here is the headline: {title}.",
      f"Here is what the report says: {short}",
      "Now, do not confuse a flashy announcement with a finished product. Check what is actually available, what it costs, and what data it uses.",
      "The useful question is simple: does this save time, solve a real problem, or is it just another shiny demo?",
      "Follow for more AI tools and technology updates. And please, read past the headline."
    ]
    return random.choice(hooks)+" "+ " ".join(body)

def get_font(size, bold=False):
    candidates = [
      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
      "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
    ]
    for p in candidates:
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def wrap(draw, text, font, max_width):
    words=text.split(); lines=[]; line=""
    for word in words:
        test=(line+" "+word).strip()
        if draw.textbbox((0,0),test,font=font)[2] <= max_width: line=test
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    return lines

def draw_stickman(frame, t, W, H):
    d=ImageDraw.Draw(frame)
    # Character stays centered in lower half; angry pose cycles between gestures.
    cx, cy = W//2, int(H*0.60)
    bob=int(9*math.sin(t*7))
    head_y=cy-230+bob
    # arms alternate pointing / flailing
    phase=int(t*2.5)%4
    d.ellipse((cx-78,head_y-78,cx+78,head_y+78), outline="black", width=13)
    # angry brows and eyes
    d.line((cx-48,head_y-28,cx-12,head_y-12), fill="black", width=10)
    d.line((cx+12,head_y-12,cx+48,head_y-28), fill="black", width=10)
    d.ellipse((cx-39,head_y-2,cx-23,head_y+14), fill="black")
    d.ellipse((cx+23,head_y-2,cx+39,head_y+14), fill="black")
    d.arc((cx-38,head_y+22,cx+38,head_y+67), start=200, end=340, fill="black", width=9)
    # torso
    shoulder=(cx,head_y+78); hip=(cx,head_y+300)
    d.line((shoulder,hip), fill="black", width=15)
    if phase in (0,2):
        d.line((cx,head_y+125,cx-145,head_y+205), fill="black", width=13)
        d.line((cx-145,head_y+205,cx-210,head_y+130), fill="black", width=13)
        d.line((cx,head_y+125,cx+145,head_y+190), fill="black", width=13)
        d.line((cx+145,head_y+190,cx+245,head_y+80), fill="black", width=13)
    else:
        d.line((cx,head_y+125,cx-180,head_y+80), fill="black", width=13)
        d.line((cx-180,head_y+80,cx-245,head_y+5), fill="black", width=13)
        d.line((cx,head_y+125,cx+180,head_y+80), fill="black", width=13)
        d.line((cx+180,head_y+80,cx+245,head_y+5), fill="black", width=13)
    d.line((hip,(cx-120,head_y+500)), fill="black", width=15)
    d.line((hip,(cx+125,head_y+500)), fill="black", width=15)
    d.line((cx-120,head_y+500,cx-175,head_y+525), fill="black", width=13)
    d.line((cx+125,head_y+500,cx+185,head_y+525), fill="black", width=13)

def render(story, script, slug):
    W,H=CFG["width"],CFG["height"]; fps=CFG["fps"]; seconds=CFG["video_seconds"]
    OUT.mkdir(exist_ok=True)
    wav=OUT/f"{slug}.wav"; mp4=OUT/f"{slug}.mp4"
    subprocess.run(["espeak-ng","-s",str(CFG["voice_speed"]),"-v","en-us","-w",str(wav),script],check=True)
    # Render silent frames; FFmpeg combines narration and loops the animation.
    frames=OUT/f"{slug}_frames"; frames.mkdir(exist_ok=True)
    title_font=get_font(54,True); small_font=get_font(32,True)
    for i in range(seconds*fps):
        t=i/fps
        im=Image.new("RGB",(W,H),(250,248,241)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((55,55,W-55,235),radius=35,fill=(255,225,70),outline="black",width=8)
        d.text((90,95),CFG["channel_name"],font=small_font,fill="black")
        d.text((90,145),"TECH NEWS • NO NONSENSE",font=small_font,fill="black")
        draw_stickman(im,t,W,H)
        # headline strip and kinetic emphasis
        d.rounded_rectangle((55, H-400, W-55, H-100),radius=30,fill="white",outline="black",width=7)
        lines=wrap(d,story["title"].upper(),title_font,W-150)[:3]
        y=H-365
        for line in lines:
            d.text((85,y),line,font=title_font,fill="black",stroke_width=0); y+=68
        d.text((80,H-155),"LISTEN UP.",font=small_font,fill=(190,30,25))
        im.save(frames/f"{i:05d}.png")
    pattern=str(frames/"%05d.png")
    subprocess.run(["ffmpeg","-y","-framerate",str(fps),"-i",pattern,"-i",str(wav),"-vf","scale=1080:1920,format=yuv420p","-c:v","libx264","-preset","ultrafast","-crf","25","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(mp4)],check=True)
    return mp4

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--force",action="store_true"); args=ap.parse_args()
    used=[]
    if STATE.exists():
        try: used=json.loads(STATE.read_text()).get("used",[])
        except: pass
    pool=stories()
    if not pool: raise SystemExit("No RSS stories could be fetched.")
    fresh=[s for s in pool if hashlib.sha1(s["title"].encode()).hexdigest() not in used]
    story=(fresh or pool)[0]
    key=hashlib.sha1(story["title"].encode()).hexdigest()
    script=make_script(story)
    slug=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M") + "-" + re.sub(r"[^a-z0-9]+","-",story["title"].lower())[:35].strip("-")
    mp4=render(story,script,slug)
    (OUT/f"{slug}.txt").write_text("SOURCE: "+story["link"]+"\n\nTITLE: "+story["title"]+"\n\nSCRIPT:\n"+script+"\n",encoding="utf-8")
    used=(used+[key])[-300:]
    STATE.write_text(json.dumps({"used":used},indent=2))
    print("VIDEO_CREATED="+str(mp4))
    print("SOURCE="+story["link"])

if __name__=="__main__": main()
