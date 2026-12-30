import datetime as dt
import hashlib, html, json, math, os, random, re, subprocess, textwrap
from pathlib import Path
import feedparser
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).parent
OUT=ROOT/"output"; OUT.mkdir(exist_ok=True)
STATE=ROOT/"state.json"
CFG=json.loads((ROOT/"config.json").read_text(encoding="utf-8"))
W,H=int(CFG.get("width",1080)),int(CFG.get("height",1920))
FPS=int(CFG.get("fps",24))
INK=(13,16,22); PAPER=(246,244,237); YELLOW=(255,211,45); BLUE=(58,166,239)
WHITE=(255,255,255); MUTED=(160,169,181); RED=(246,72,74); GREEN=(86,204,151)

def run(args, **kw):
    subprocess.run(args,check=True,**kw)

def font(size,bold=False):
    paths=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
           "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    for p in paths:
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def clean(s):
    s=html.unescape(re.sub(r"<[^>]+>"," ",s or ""))
    return re.sub(r"\s+"," ",s).strip()

def wrap(draw,s,f,maxw):
    lines=[]; line=""
    for word in s.split():
        test=(line+" "+word).strip()
        if draw.textbbox((0,0),test,font=f)[2] <= maxw: line=test
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    return lines

def load_state():
    try: return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception: return {"used":[]}

def fetch_story():
    state=load_state(); used=set(state.get("used",[])); items=[]
    for url in CFG["feeds"]:
        try:
            feed=feedparser.parse(url)
            for e in feed.entries[:30]:
                title=clean(e.get("title","")); summary=clean(e.get("summary",e.get("description","")))
                link=e.get("link","")
                if len(title)>18 and link and not re.search(r"ask hn|who is hiring|show hn",title,re.I):
                    key=hashlib.sha1(title.lower().encode()).hexdigest()
                    items.append({"title":title,"summary":summary[:1600],"link":link,"key":key,
                                  "published":clean(e.get("published",""))})
        except Exception as ex: print("FEED_WARNING",url,str(ex)[:180])
    fresh=[x for x in items if x["key"] not in used]
    if not fresh: raise RuntimeError("No fresh qualifying stories found; refusing to recycle a headline.")
    # Prefer substantial, recent reporting over bare headlines.
    story=max(fresh,key=lambda x:min(len(x["summary"]),1400)+(180 if x["published"] else 0))
    state["used"]=(state.get("used",[])+[story["key"]])[-500:]
    STATE.write_text(json.dumps(state,indent=2),encoding="utf-8")
    return story

def make_script(story):
    title=story["title"].rstrip(".!?")
    raw=story["summary"] or "The source has not provided enough detail to verify the announcement."
    raw=re.sub(r"https?://\S+","",raw)
    raw=re.sub(r"\s+"," ",raw).strip()
    # Keep source-derived claims clearly attributed; never invent specifications.
    excerpt=raw[:620].rsplit(" ",1)[0]
    if len(raw)>620: excerpt+="..."
    return [
      ("HOOK","HOLD UP. What the actual hell did they just ship?"),
      ("THE DROP",title+"."),
      ("THE FACTS","Here's what the reporting actually says. "+excerpt),
      ("THE BREAKDOWN","Now, here's the part that matters: what can it actually do, who can use it, and what does it cost?"),
      ("NO BS","A slick demo is not proof. Availability, limitations, privacy and real-world results matter more than a launch trailer."),
      ("VERDICT","So don't worship the announcement. Test the thing, check the trade-offs, and decide whether it earns a place in your workflow."),
      ("OUTRO","That's the tech without the corporate bedtime story.")
    ]

def piper_voice(script,wav):
    model=Path("/tmp/voice.onnx")
    if not model.exists():
        raise RuntimeError("Piper voice model missing. Workflow setup did not complete.")
    proc=subprocess.run(["piper","--model",str(model),"--output_file",str(wav)],input=script,text=True,capture_output=True)
    if proc.returncode: raise RuntimeError("Piper TTS failed: "+proc.stderr[-1200:])

def draw_bg(d,scene,t):
    # Deliberately distinct visual worlds, not a repeated card template.
    palettes=[((16,20,30),(28,39,56)),((27,17,35),(55,26,61)),((12,31,39),(17,61,70)),
              ((35,24,17),(77,43,26)),((18,23,31),(37,47,61)),((30,18,20),(68,29,34)),((16,28,25),(26,61,48))]
    a,b=palettes[scene%len(palettes)]
    d.rectangle((0,0,W,H),fill=a)
    for y in range(0,H,8):
        k=y/H; col=tuple(int(a[i]*(1-k)+b[i]*k) for i in range(3))
        d.line((0,y,W,y),fill=col,width=8)
    # Moving technical grid and parallax rings.
    off=int(t*70)%120
    for x in range(-120+off,W+120,120): d.line((x,0,x,H),fill=(255,255,255,12),width=2)
    for y in range(-120+off,H+120,120): d.line((0,y,W,y),fill=(255,255,255,12),width=2)
    for i in range(5):
        x=int((i*271+t*(35+i*9))%(W+300))-150
        d.ellipse((x-100,380+i*190,x+100,580+i*190),outline=(255,255,255,20),width=4)

def stickman(d,x,y,t,action,scale=1.0):
    # expressive, articulated character with pose-specific joint motion
    s=scale; ink=(8,10,14); white=(250,250,245)
    bob=math.sin(t*7)*5*s
    head=(x,y+bob); r=65*s
    d.ellipse((head[0]-r,head[1]-r,head[0]+r,head[1]+r),fill=white,outline=ink,width=max(5,int(12*s)))
    # angry brows and eye direction
    d.line((x-43*s,head[1]-26*s,x-10*s,head[1]-12*s),fill=ink,width=max(4,int(10*s)))
    d.line((x+10*s,head[1]-12*s,x+43*s,head[1]-26*s),fill=ink,width=max(4,int(10*s)))
    d.ellipse((x-32*s,head[1]+1*s,x-19*s,head[1]+14*s),fill=ink)
    d.ellipse((x+19*s,head[1]+1*s,x+32*s,head[1]+14*s),fill=ink)
    # Mouth is animated on every rendered frame. The opening pulses at speech cadence
    # instead of being a single frozen drawing for the entire scene.
    syllable=(0.5+0.5*math.sin(t*18.0 + 0.7*math.sin(t*3.1)))
    intensity=1.0 if action in ("shout","rant") else 0.72
    mouth_h=(5 + 30*syllable*intensity)*s
    mouth_w=(17 + 12*syllable)*s
    mouth_y=head[1]+34*s
    if action=="smirk" and syllable<0.28:
        d.arc((x-25*s,head[1]+22*s,x+25*s,head[1]+52*s),195,345,fill=ink,width=max(4,int(7*s)))
    else:
        d.ellipse((x-mouth_w,mouth_y-mouth_h/2,x+mouth_w,mouth_y+mouth_h/2),fill=ink)
        if mouth_h>15*s:
            d.line((x-mouth_w*0.55,mouth_y-mouth_h*0.28,x+mouth_w*0.55,mouth_y-mouth_h*0.28),fill=WHITE,width=max(2,int(3*s)))
    neck=(x,head[1]+r); hip=(x,head[1]+300*s)
    d.line((neck,hip),fill=white,width=max(8,int(17*s)))
    phase=math.sin(t*5)
    poses={
      "rant":((x-150*s,head[1]+180*s),(x-225*s,head[1]+95*s),(x+150*s,head[1]+180*s),(x+225*s,head[1]+95*s)),
      "point":((x-125*s,head[1]+190*s),(x-190*s,head[1]+260*s),(x+160*s,head[1]+80*s),(x+285*s,head[1]-35*s)),
      "shout":((x-145*s,head[1]+115*s),(x-220*s,head[1]-5*s),(x+145*s,head[1]+115*s),(x+220*s,head[1]-5*s)),
      "facepalm":((x-140*s,head[1]+190*s),(x-35*s,head[1]-20*s),(x+145*s,head[1]+180*s),(x+230*s,head[1]+90*s)),
      "think":((x-145*s,head[1]+180*s),(x-210*s,head[1]+110*s),(x+140*s,head[1]+140*s),(x+35*s,head[1]+35*s)),
      "victory":((x-145*s,head[1]+125*s),(x-210*s,head[1]-15*s),(x+145*s,head[1]+125*s),(x+210*s,head[1]-15*s))
    }
    a,b,c,e=poses.get(action,poses["rant"])
    d.line((neck,a,b),fill=white,width=max(8,int(15*s)),joint="curve")
    d.line((neck,c,e),fill=white,width=max(8,int(15*s)),joint="curve")
    # hands
    for hx,hy in (b,e):
        d.ellipse((hx-12*s,hy-12*s,hx+12*s,hy+12*s),fill=YELLOW,outline=ink,width=max(2,int(4*s)))
    d.line((hip,(x-75*s,hip[1]+170*s),(x-135*s,hip[1]+185*s)),fill=white,width=max(9,int(17*s)))
    d.line((hip,(x+75*s,hip[1]+170*s),(x+135*s,hip[1]+185*s)),fill=white,width=max(9,int(17*s)))

def tech_visual(d,scene,t):
    # Purpose-built props per beat: neural net, interface, data vault, comparison, launch.
    box=(570,530,1010,1215)
    d.rounded_rectangle(box,radius=38,fill=(245,246,241),outline=YELLOW,width=7)
    labels=["THE BIG CLAIM","HOW IT WORKS","YOUR DATA","REALITY CHECK","THE VERDICT"]
    d.rounded_rectangle((570,530,1010,640),radius=32,fill=YELLOW)
    d.text((610,565),labels[scene%5],font=font(31,True),fill=INK)
    if scene%5==0:
        pts=[(680,770),(850,730),(930,900),(760,1000),(880,1100),(650,1070)]
        for i,j in [(0,1),(1,2),(0,3),(3,4),(4,2),(5,0),(5,3),(1,4)]: d.line((pts[i],pts[j]),fill=BLUE,width=9)
        for px,py in pts: d.ellipse((px-24,py-24,px+24,py+24),fill=YELLOW,outline=INK,width=5)
    elif scene%5==1:
        d.rounded_rectangle((635,710,950,1120),radius=28,fill=(222,230,237),outline=INK,width=5)
        d.rectangle((660,745,925,820),fill=(31,43,58))
        for i in range(4):
            yy=860+i*58; d.rounded_rectangle((675,yy,910,yy+22),radius=10,fill=BLUE if i%2==0 else (160,177,193))
        d.ellipse((785,1030,850,1095),fill=GREEN,outline=INK,width=4)
    elif scene%5==2:
        d.polygon([(790,710),(930,770),(900,1030),(790,1130),(680,1030),(650,770)],fill=(207,224,239),outline=INK)
        d.arc((710,790,870,970),180,360,fill=BLUE,width=13)
        d.rounded_rectangle((730,900,850,1035),radius=18,fill=YELLOW,outline=INK,width=5)
        d.ellipse((782,935,800,953),fill=INK)
    elif scene%5==3:
        d.text((635,710),"HYPE",font=font(27,True),fill=RED)
        d.text((830,710),"REALITY",font=font(27,True),fill=GREEN)
        for i,h in enumerate([290,220,145,90]):
            xx=655+i*78
            d.rounded_rectangle((xx,1080-h,xx+48,1080),radius=9,fill=RED if i<2 else GREEN)
        d.line((625,1095,960,1095),fill=INK,width=5)
    else:
        d.ellipse((680,730,900,950),outline=BLUE,width=18)
        d.line((840,910,950,1030),fill=BLUE,width=24)
        d.text((650,1080),"TEST IT.",font=font(40,True),fill=INK)

def draw_frame(t,duration,story,beats,timings,n,frames):
    scene=min(6,int(t/duration*7)); action=["shout","point","rant","facepalm","think","point","victory"][scene]
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im); draw_bg(d,scene,t)
    # Top identity bar and moving chapter marker
    d.rounded_rectangle((42,42,W-42,190),radius=30,fill=YELLOW)
    d.text((78,70),"ANGRY TECH EXPLAINER  /  NO CORPORATE BULLSHIT",font=font(25,True),fill=INK)
    title=beats[scene][0].upper()
    d.text((78,112),title[:35],font=font(43,True),fill=INK)
    # Character and technical prop alternate in scale and placement.
    if scene in (0,2,5):
        stickman(d,270,820,t,action,.92); tech_visual(d,scene,t)
    else:
        tech_visual(d,scene,t); stickman(d,300,850,t,action,.90)
    # speech bubble, dynamically timed line
    line=next((txt for a,b,txt in timings if a<=t<b),beats[-1][1])
    d.rounded_rectangle((42,1280,W-42,1715),radius=35,fill=(11,14,20),outline=YELLOW,width=5)
    d.text((78,1320),"LISTEN UP",font=font(24,True),fill=YELLOW)
    yy=1380
    for row in wrap(d,line,font(39,True),W-155)[:5]:
        d.text((78,yy),row,font=font(39,True),fill=WHITE); yy+=65
    # progress indicator
    d.rounded_rectangle((55,1800,W-55,1830),radius=14,fill=(78,85,95))
    d.rounded_rectangle((55,1800,55+int((W-110)*min(1,t/max(duration,.1))),1830),radius=14,fill=YELLOW)
    im.save(frames/("%06d.png"%n))

def main():
    story=fetch_story(); beats=make_script(story); script=" ".join(x[1] for x in beats)
    slug=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")+"-"+re.sub(r"[^a-z0-9]+","-",story["title"].lower())[:32].strip("-")
    wav=OUT/(slug+".wav"); mp4=OUT/(slug+".mp4"); frames=OUT/(slug+"_frames"); frames.mkdir()
    piper_voice(script,wav)
    duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(wav)],text=True).strip())+.3
    weights=[max(1,len(x[1].split())) for x in beats]; total=sum(weights); timings=[]; cur=0
    for (_,line),weight in zip(beats,weights):
        end=cur+duration*weight/total; timings.append((cur,end,line)); cur=end
    for n in range(math.ceil(duration*FPS)):
        draw_frame(n/FPS,duration,story,beats,timings,n,frames)
    # Generate a restrained original electronic bed and impact accents; mix under speech.
    music=OUT/(slug+"_bed.wav")
    run(["ffmpeg","-y","-f","lavfi","-i","sine=frequency=82:sample_rate=44100:duration="+str(duration),
         "-f","lavfi","-i","sine=frequency=123:sample_rate=44100:duration="+str(duration),
         "-filter_complex","[0:a]volume=0.045,lowpass=f=180[a0];[1:a]volume=0.018,lowpass=f=260[a1];[a0][a1]amix=inputs=2,afade=t=in:st=0:d=1,afade=t=out:st="+str(max(0,duration-1.5))+":d=1.5",
         "-ar","44100",str(music)])
    run(["ffmpeg","-y","-framerate",str(FPS),"-i",str(frames/"%06d.png"),"-i",str(wav),"-i",str(music),
         "-filter_complex","[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[2:a]volume=0.32[bed];[voice][bed]amix=inputs=2:duration=first:dropout_transition=2[a]",
         "-map","0:v:0","-map","[a]","-vf","scale=1080:1920:flags=lanczos,format=yuv420p","-c:v","libx264","-preset","medium","-crf","19",
         "-c:a","aac","-b:a","192k","-t",str(duration),"-movflags","+faststart",str(mp4)])
    # Fail the job if the output is not a valid vertical video with an audio stream.
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(mp4)],text=True))
    streams=probe.get("streams",[])
    if not any(x.get("codec_type")=="video" and x.get("width")==1080 and x.get("height")==1920 for x in streams): raise RuntimeError("Rendered video failed dimension validation")
    if not any(x.get("codec_type")=="audio" for x in streams): raise RuntimeError("Rendered video has no audio")
    (OUT/(slug+".txt")).write_text("SOURCE: "+story["link"]+"\nTITLE: "+story["title"]+"\nPUBLISHED: "+story["published"]+"\n\nSCRIPT:\n"+script,encoding="utf-8")
    for p in frames.glob("*.png"): p.unlink()
    frames.rmdir(); wav.unlink(missing_ok=True); music.unlink(missing_ok=True)
    print("VIDEO_CREATED="+str(mp4)); print("SOURCE="+story["link"]); print("DURATION_SECONDS="+str(round(duration,1)))
if __name__=="__main__": main()
