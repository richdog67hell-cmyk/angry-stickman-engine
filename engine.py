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
    # Keep complete reported sentences; never leave narration ending mid-thought.
    sentences=re.split(r"(?<=[.!?])\\s+",raw)
    chosen=[]; used_chars=0
    for sentence in sentences:
        sentence=sentence.strip()
        if not sentence: continue
        if chosen and used_chars+len(sentence)>760: break
        chosen.append(sentence); used_chars+=len(sentence)+1
    excerpt=" ".join(chosen) or "The source does not provide enough detail to verify the announcement."
    return [
      ("HOOK","STOP SCROLLING. What the fuck did they just ship? Let's separate the actual story from the corporate smoke machine."),
      ("THE DROP",title+"."),
      ("THE FACTS","Here's what the actual reporting says. "+excerpt),
      ("THE BREAKDOWN","Here's the useful distinction: what the report confirms, what it only alleges, and what the company has actually disclosed. Those are three different bloody things."),
      ("NO BS","Don't turn one report into a bigger claim than the evidence supports. Check the scope, the dates, the affected users and the company's response. Hype merchants skip that bit."),
      ("VERDICT","Don't marry the launch hype. Try it on a real task, check the trade-offs, and keep it only if it saves time or does something genuinely useful."),
      ("OUTRO","That's the tech. Less worship, more evidence. Now get back to work.")
    ]

def piper_voice(script,wav):
    model=Path("/tmp/voice.onnx")
    if not model.exists():
        raise RuntimeError("Piper voice model missing. Workflow setup did not complete.")
    proc=subprocess.run(["piper","--model",str(model),"--output_file",str(wav)],input=script,text=True,capture_output=True)
    if proc.returncode: raise RuntimeError("Piper TTS failed: "+proc.stderr[-1200:])

def draw_bg(d,scene,t):
    # Cinematic vertical gradient, subtle grain-like geometry, moving light sweeps.
    palettes=[((8,12,22),(24,38,63)),((18,9,28),(58,22,61)),((5,24,31),(13,62,70)),
              ((28,13,12),(76,35,25)),((9,17,28),(28,45,68)),((26,10,18),(78,26,39)),((8,25,22),(24,68,49))]
    a,b=palettes[scene%len(palettes)]
    for y in range(0,H,4):
        k=y/H; col=tuple(int(a[i]*(1-k)+b[i]*k) for i in range(3))
        d.rectangle((0,y,W,y+4),fill=col)
    # Large soft-focus graphic rings and diagonal light bands.
    ox=int((t*52)%(W+500))-250
    for i in range(4):
        r=210+i*145
        d.ellipse((ox-r,330-r,ox+r,330+r),outline=(44,77,105),width=3)
    for i in range(8):
        xx=(i*190+int(t*90))%(W+220)-110
        d.line((xx,220,xx-260,H),fill=(22,42,61),width=3)
    # Fine HUD grid restricted to the outer edges.
    for x in range(35,W,90): d.line((x,240,x,H-250),fill=(31,48,64),width=1)
    for y in range(260,H-250,90): d.line((30,y,W-30,y),fill=(31,48,64),width=1)
    # Animated particles.
    for i in range(34):
        px=int((i*173+t*(28+i%4*12))%(W+40))-20
        py=int((i*251+t*(12+i%3*7))%(H+40))-20
        rr=2+(i%3)
        d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=(80,145,180))


def stickman(d,x,y,t,action,scale=1.0):
    # Full articulated rig: shoulders, elbows, wrists, hips, knees and feet.
    s=scale; bone=(247,247,241); outline=(5,8,14); accent=YELLOW
    bob=math.sin(t*6.2)*8*s
    lean=math.sin(t*1.8)*12*s
    hx=x+lean; hy=y+bob; r=67*s
    # Ground shadow and impact aura.
    d.ellipse((hx-185*s,hy+565*s,hx+185*s,hy+620*s),fill=(5,9,16))
    d.ellipse((hx-105*s,hy-115*s,hx+105*s,hy+95*s),outline=(255,211,45),width=max(2,int(3*s)))
    # Head with slight acting rotation simulated by offset features.
    d.ellipse((hx-r,hy-r,hx+r,hy+r),fill=bone,outline=outline,width=max(5,int(12*s)))
    # Angry brows, eyes with blink and gaze shifts.
    blink=(math.sin(t*2.7)>0.985)
    eye_y=hy+1*s
    if blink:
        d.line((hx-39*s,eye_y+5*s,hx-15*s,eye_y+5*s),fill=outline,width=max(3,int(7*s)))
        d.line((hx+15*s,eye_y+5*s,hx+39*s,eye_y+5*s),fill=outline,width=max(3,int(7*s)))
    else:
        gaze=math.sin(t*2.3)*5*s
        d.ellipse((hx-39*s+gaze,eye_y-8*s,hx-17*s+gaze,eye_y+15*s),fill=outline)
        d.ellipse((hx+17*s+gaze,eye_y-8*s,hx+39*s+gaze,eye_y+15*s),fill=outline)
    d.line((hx-48*s,hy-31*s,hx-10*s,hy-17*s),fill=outline,width=max(4,int(10*s)))
    d.line((hx+10*s,hy-17*s,hx+48*s,hy-31*s),fill=outline,width=max(4,int(10*s)))
    # Speech-synchronous mouth pulse; scene expression changes its range.
    pulse=(0.5+0.5*math.sin(t*17+0.5*math.sin(t*2.1)))
    mh=(7+34*pulse*(1.0 if action in ("shout","rant") else .72))*s
    mw=(18+12*pulse)*s
    my=hy+38*s
    d.ellipse((hx-mw,my-mh/2,hx+mw,my+mh/2),fill=outline)
    if mh>17*s: d.line((hx-11*s,my-7*s,hx+11*s,my-7*s),fill=bone,width=max(2,int(3*s)))
    neck=(hx,hy+r); shoulder=(hx,hy+160*s); hip=(hx+lean*.35,hy+345*s)
    d.line((neck,hip),fill=bone,width=max(10,int(19*s)))
    d.ellipse((shoulder[0]-13*s,shoulder[1]-13*s,shoulder[0]+13*s,shoulder[1]+13*s),fill=accent)
    # Gesture rig varies continuously, not just a static pose switch.
    sw=math.sin(t*4.4); cw=math.cos(t*3.3)
    if action=="point":
        left_el=(hx-145*s,hy+205*s); left_hand=(hx-210*s,hy+300*s)
        right_el=(hx+150*s,hy+75*s); right_hand=(hx+280*s+20*sw*s,hy-35*s+12*cw*s)
    elif action=="facepalm":
        left_el=(hx-150*s,hy+180*s); left_hand=(hx-25*s,hy-12*s)
        right_el=(hx+155*s,hy+190*s); right_hand=(hx+230*s,hy+285*s)
    elif action=="think":
        left_el=(hx-155*s,hy+190*s); left_hand=(hx-230*s,hy+285*s)
        right_el=(hx+145*s,hy+125*s); right_hand=(hx+42*s,hy+42*s)
    elif action=="victory":
        left_el=(hx-150*s,hy+85*s); left_hand=(hx-220*s,hy-60*s+12*sw*s)
        right_el=(hx+150*s,hy+85*s); right_hand=(hx+220*s,hy-60*s-12*sw*s)
    else:
        amp=1.0 if action=="shout" else .75
        left_el=(hx-150*s,hy+125*s+20*sw*s); left_hand=(hx-235*s,hy+40*s+30*cw*s)
        right_el=(hx+150*s,hy+125*s-20*sw*s); right_hand=(hx+235*s,hy+40*s-30*cw*s)
    for elbow,hand in ((left_el,left_hand),(right_el,right_hand)):
        d.line((shoulder,elbow,hand),fill=bone,width=max(10,int(17*s)),joint="curve")
        d.ellipse((elbow[0]-12*s,elbow[1]-12*s,elbow[0]+12*s,elbow[1]+12*s),fill=accent,outline=outline,width=max(2,int(3*s)))
        d.ellipse((hand[0]-17*s,hand[1]-17*s,hand[0]+17*s,hand[1]+17*s),fill=accent,outline=outline,width=max(3,int(4*s)))
        if action=="point" and hand[0]>hx:
            d.line((hand[0],hand[1],hand[0]+48*s,hand[1]-10*s),fill=bone,width=max(5,int(9*s)))
    # Legs animate a weight shift and occasional step.
    step=math.sin(t*3.2)*25*s
    lk=(hx-76*s+step,hy+470*s); rk=(hx+76*s-step,hy+470*s)
    lf=(hx-130*s+step,hy+600*s); rf=(hx+130*s-step,hy+600*s)
    d.line((hip,lk,lf),fill=bone,width=max(10,int(19*s)),joint="curve")
    d.line((hip,rk,rf),fill=bone,width=max(10,int(19*s)),joint="curve")
    for foot in (lf,rf):
        d.line((foot[0]-8*s,foot[1],foot[0]+48*s,foot[1]),fill=accent,width=max(6,int(12*s)))


def tech_visual(d,scene,t):
    # Editorial infographic panels with real visual hierarchy and animated data.
    x0,y0,x1,y1=585,510,1018,1210
    d.rounded_rectangle((x0+12,y0+18,x1+12,y1+18),radius=34,fill=(4,8,15))
    d.rounded_rectangle((x0,y0,x1,y1),radius=34,fill=(238,242,241),outline=(255,211,45),width=5)
    labels=["THE CLAIM","UNDER THE HOOD","DATA PIPELINE","HYPE VS FACT","THE VERDICT","THE TEST","WHAT CHANGES"]
    d.rounded_rectangle((x0,y0,x1,y0+112),radius=32,fill=YELLOW)
    d.text((x0+30,y0+35),labels[scene%7],font=font(32,True),fill=INK)
    # Accent index and moving scan line.
    d.text((x1-92,y0+37),f"0{scene+1}",font=font(29,True),fill=(68,75,83))
    scan=y0+130+int((math.sin(t*1.7)+1)*.5*920)
    d.line((x0+20,scan,x1-20,scan),fill=(74,167,205),width=2)
    if scene%7==0:
        pts=[(650,760),(790,700),(930,780),(700,930),(860,1000),(950,1100),(650,1090)]
        edges=[(0,1),(1,2),(0,3),(3,4),(4,2),(5,4),(6,3),(1,4),(0,6)]
        for i,j in edges: d.line((pts[i],pts[j]),fill=(60,130,180),width=7)
        for i,(px,py) in enumerate(pts):
            rr=22+int(4*math.sin(t*4+i))
            d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=YELLOW if i%2==0 else (72,164,201),outline=INK,width=4)
    elif scene%7==1:
        # Layered processor / circuit board.
        d.rounded_rectangle((665,700,940,1060),radius=28,fill=(24,39,56),outline=(60,130,180),width=7)
        for i in range(5):
            yy=745+i*58
            d.line((610,yy,665,yy,665,yy+20),fill=(55,151,191),width=7)
            d.line((940,yy,985,yy),fill=(55,151,191),width=7)
            d.rounded_rectangle((710,yy-8,895,yy+22),radius=10,fill=(75,166,198) if i%2 else YELLOW)
        d.text((710,1000),"MODEL CORE",font=font(27,True),fill=(242,245,241))
    elif scene%7==2:
        # Data pipeline, animated packet.
        for i,label in enumerate(["INPUT","MODEL","OUTPUT"]):
            yy=720+i*140
            d.rounded_rectangle((650,yy,950,yy+90),radius=18,fill=(27,44,61),outline=(68,151,186),width=4)
            d.text((710,yy+25),label,font=font(31,True),fill=WHITE)
            if i<2: d.line((800,yy+95,800,yy+130),fill=YELLOW,width=8)
        px=680+int((t*115)%230)
        d.ellipse((px,1100,px+24,1124),fill=RED)
    elif scene%7==3:
        d.text((630,700),"MARKETING",font=font(25,True),fill=(190,55,58))
        d.text((835,700),"REALITY",font=font(25,True),fill=(31,140,95))
        vals=[.95,.78,.44,.29]
        for i,v in enumerate(vals):
            xx=650+i*82; h=int(v*300)
            d.rounded_rectangle((xx,1080-h,xx+48,1080),radius=9,fill=(214,85,78) if i<2 else (58,163,123))
        d.line((625,1095,970,1095),fill=INK,width=5)
    elif scene%7==4:
        d.ellipse((680,720,900,940),outline=(53,145,185),width=18)
        d.line((850,900,960,1025),fill=(53,145,185),width=24)
        d.rounded_rectangle((650,1050,955,1135),radius=18,fill=(30,47,64))
        d.text((690,1072),"VERIFY FIRST",font=font(31,True),fill=WHITE)
    elif scene%7==5:
        for i in range(4):
            xx=650+i*82; yy=770+(i%2)*95
            d.rounded_rectangle((xx,yy,xx+60,yy+60),radius=12,fill=(65,153,190),outline=INK,width=3)
            d.line((xx+12,yy+30,xx+28,yy+45,xx+50,yy+12),fill=WHITE,width=6)
        d.text((650,1030),"TEST / BREAK / REPEAT",font=font(24,True),fill=INK)
    else:
        d.ellipse((700,730,900,930),outline=(55,150,190),width=12)
        d.arc((720,750,880,910),0,270,fill=YELLOW,width=15)
        d.text((655,1030),"IMPACT > HYPE",font=font(34,True),fill=INK)


def draw_frame(t,duration,story,beats,timings,n,frames):
    scene=min(6,int(t/max(duration,.1)*7))
    actions=["shout","point","rant","facepalm","think","point","victory"]
    action=actions[scene]
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im); draw_bg(d,scene,t)
    # Premium broadcast masthead.
    d.rounded_rectangle((42,42,W-42,205),radius=28,fill=(239,242,239),outline=(255,211,45),width=4)
    d.text((78,68),"ANGRY TECH",font=font(53,True),fill=INK)
    d.text((80,137),"FIELD REPORT  /  NO CORPORATE BULLSHIT",font=font(23,True),fill=(73,82,91))
    d.rounded_rectangle((W-250,82,W-80,164),radius=18,fill=YELLOW)
    d.text((W-215,102),f"EP. {scene+1:02d}",font=font(28,True),fill=INK)
    # Scene title ribbon.
    title=beats[scene][0].upper()
    d.text((62,270),title,font=font(31,True),fill=YELLOW)
    d.line((62,322,W-62,322),fill=(76,112,139),width=3)
    # Dynamic camera framing: push-in during emphasis, lateral drift between beats.
    push=1.0+0.035*(0.5+0.5*math.sin(t*1.2))
    cx=int(W/2+math.sin(t*.55)*24); cy=int(H/2+math.cos(t*.43)*20)
    # Main character changes screen position and scale with the shot.
    char_x=280 if scene in (0,2,5) else 310
    char_y=650+int(18*math.sin(t*1.4))
    if scene in (0,2,5):
        stickman(d,char_x,char_y,t,action,.78*push); tech_visual(d,scene,t)
    else:
        tech_visual(d,scene,t); stickman(d,char_x,char_y,t,action,.76*push)
    # Kinetic lower-third caption panel.
    line=next((txt for a,b,txt in timings if a<=t<b),beats[-1][1])
    d.rounded_rectangle((42,1280,W-42,1710),radius=32,fill=(7,12,20),outline=(255,211,45),width=4)
    d.rounded_rectangle((68,1310,330,1362),radius=14,fill=YELLOW)
    d.text((88,1320),"LIVE BREAKDOWN",font=font(20,True),fill=INK)
    yy=1400
    for row in wrap(d,line,font(38,True),W-150)[:5]:
        d.text((78,yy),row,font=font(38,True),fill=(247,248,245)); yy+=62
    # Broadcast timeline with active chapter markers.
    d.rounded_rectangle((55,1785,W-55,1815),radius=14,fill=(49,62,76))
    d.rounded_rectangle((55,1785,55+int((W-110)*min(1,t/max(duration,.1))),1815),radius=14,fill=YELLOW)
    for i in range(7):
        xx=55+int((W-110)*i/6)
        d.ellipse((xx-7,1793,xx+7,1807),fill=(255,255,255) if i<=scene else (95,110,126))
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
    # Rhythmic original electronic bed: sub pulse, kick-like thump and filtered noise hats.
    # It is deliberately ducked under narration; no flat continuous test-tone drone.
    music=OUT/(slug+"_bed.wav")
    bed_filter=(" [0:a]volume='if(lt(mod(t,0.5),0.10),0.13,0.035)',lowpass=f=115[bass];"
                "[1:a]highpass=f=6500,volume='if(lt(mod(t,0.25),0.025),0.075,0.004)'[hats];"
                "[2:a]volume='if(lt(mod(t,1.0),0.07),0.22,0.015)',lowpass=f=95[kick];"
                "[bass][hats][kick]amix=inputs=3:normalize=0,afade=t=in:st=0:d=0.8,afade=t=out:st="+str(max(0,duration-1.5))+":d=1.5[m]")
    run(["ffmpeg","-y","-f","lavfi","-i","sine=frequency=55:sample_rate=44100:duration="+str(duration),
         "-f","lavfi","-i","anoisesrc=color=pink:sample_rate=44100:duration="+str(duration),
         "-f","lavfi","-i","sine=frequency=48:sample_rate=44100:duration="+str(duration),
         "-filter_complex",bed_filter,"-map","[m]","-ar","44100",str(music)])
    run(["ffmpeg","-y","-framerate",str(FPS),"-i",str(frames/"%06d.png"),"-i",str(wav),"-i",str(music),
         "-filter_complex","[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[2:a]volume=0.22[bed];[voice][bed]amix=inputs=2:duration=first:dropout_transition=2[a]",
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
