import datetime as dt
import hashlib, html, json, math, os, random, re, subprocess, textwrap
from pathlib import Path
import feedparser
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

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
                                  "published":clean(e.get("published","")), "media":[x.get("url") for x in (e.get("media_content") or []) if x.get("url")]+[x.get("href") for x in (e.get("links") or []) if x.get("rel")=="enclosure" and x.get("href")]})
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
    sentences=re.split(r"(?<=[.!?])\s+",raw)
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
    # Clean white editorial canvas; visual interest comes from the story image, not a fake HUD.
    d.rectangle((0,0,W,H),fill=(250,250,248))
    d.rectangle((0,0,W,18),fill=INK)
    d.rectangle((0,18,int(W*(scene+1)/30),26),fill=YELLOW)
    d.text((54,58),"ANGRY TECH",font=font(34,True),fill=INK)
    d.text((W-300,68),f"FIELD NOTE  {scene+1:02d}/30",font=font(22,True),fill=(90,95,100))
    d.line((54,120,W-54,120),fill=(220,222,220),width=2)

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


def fit_story_image(path,scene,t):
    if path and Path(path).exists():
        src=Image.open(path).convert("RGB")
    else:
        src=Image.new("RGB",(900,900),(232,235,233))
        q=ImageDraw.Draw(src); q.text((80,400),"STORY VISUAL",font=font(60,True),fill=INK)
    # 30 distinct editorial crops/zooms from the actual article image.
    iw,ih=src.size
    zoom=1.0+(scene%5)*0.055
    cw=max(1,int(iw/zoom)); ch=max(1,int(ih/zoom))
    fx=((scene*37)%101)/100; fy=((scene*61)%101)/100
    left=int((iw-cw)*fx); top=int((ih-ch)*fy)
    crop=src.crop((left,top,left+cw,top+ch))
    crop=crop.resize((900,980),Image.Resampling.LANCZOS)
    return crop

def draw_character(d,cx,cy,t,pose=0,scale=1.0,travel=0.0):
    """Expressive 2D character with a continuous walk/run cycle and grounded foot contacts."""
    s=scale
    # Continuous travel path, with acceleration/deceleration at each scene beat.
    phase=(t*0.82+travel)%1.0
    ease=phase*phase*(3-2*phase)
    x=cx+math.sin(t*1.15+travel*5)*115*s
    y=cy+math.sin(t*2.3+travel*3)*5*s
    stride=math.sin(t*7.2+travel*8)
    stride2=math.sin(t*7.2+travel*8+math.pi)
    airborne=max(0,math.sin(t*7.2+travel*8))**2*15*s
    lean=math.sin(t*1.6+pose)*13*s + (18*s if pose%4==1 else 0)
    x+=lean
    # Ground contact shadow changes with body lift; feet remain anchored to the floor.
    d.ellipse((x-115*s,y+570*s-airborne,x+115*s,y+600*s-airborne),fill=(210,211,207))
    hip=(x,y+330*s-airborne)
    shoulder=(x+lean*.25,y+145*s-airborne)
    head=(x+lean*.5,y+25*s-airborne)
    # Walking gait: alternating hip, knee and ankle positions with opposite arm swing.
    leg_amp=68*s
    lfoot=(x-38*s+leg_amp*stride,y+575*s-airborne)
    rfoot=(x+38*s+leg_amp*stride2,y+575*s-airborne)
    lknee=(x-48*s+leg_amp*.52*stride,y+455*s-airborne+abs(stride)*22*s)
    rknee=(x+48*s+leg_amp*.52*stride2,y+455*s-airborne+abs(stride2)*22*s)
    # Back leg first, then front leg; thick limbs with rounded joints.
    for knee,foot in ((rknee,rfoot),(lknee,lfoot)):
        d.line((hip,knee,foot),fill=(24,25,27),width=max(5,int(18*s)),joint="curve")
        d.ellipse((knee[0]-10*s,knee[1]-10*s,knee[0]+10*s,knee[1]+10*s),fill=(244,205,174),outline=(24,25,27),width=max(2,int(3*s)))
        d.line((foot[0]-18*s,foot[1],foot[0]+40*s,foot[1]),fill=(24,25,27),width=max(5,int(13*s)))
    # Torso rotates subtly with the gait and gesture.
    torso_lean=math.sin(t*7.2+travel*8)*7*s
    d.line((shoulder,(x+torso_lean,y+245*s-airborne),hip),fill=(244,145,45),width=max(16,int(52*s)))
    d.ellipse((shoulder[0]-28*s,shoulder[1]-25*s,shoulder[0]+28*s,shoulder[1]+25*s),fill=(244,145,45),outline=(24,25,27),width=max(3,int(5*s)))
    # Arms counter-swing naturally; gestures become more pronounced on emphasis beats.
    arm_swing=math.sin(t*7.2+travel*8+math.pi)*62*s
    gesture=(pose%4)
    left_sh=(shoulder[0]-22*s,shoulder[1]+12*s); right_sh=(shoulder[0]+22*s,shoulder[1]+12*s)
    left_el=(x-92*s+arm_swing*.45,y+245*s-airborne)
    right_el=(x+92*s-arm_swing*.45,y+245*s-airborne)
    left_hand=(x-112*s+arm_swing,y+335*s-airborne)
    right_hand=(x+112*s-arm_swing,y+335*s-airborne)
    if gesture==1:
        right_el=(x+95*s,y+95*s-airborne); right_hand=(x+170*s,y-30*s-airborne)
    elif gesture==2:
        left_el=(x-105*s,y+110*s-airborne); left_hand=(x-20*s,y+5*s-airborne)
    elif gesture==3:
        left_hand=(x-155*s,y+75*s-airborne); right_hand=(x+155*s,y+75*s-airborne)
    for sh,el,hand in ((left_sh,left_el,left_hand),(right_sh,right_el,right_hand)):
        d.line((sh,el,hand),fill=(24,25,27),width=max(5,int(17*s)),joint="curve")
        d.ellipse((el[0]-11*s,el[1]-11*s,el[0]+11*s,el[1]+11*s),fill=(244,205,174),outline=(24,25,27),width=max(2,int(3*s)))
        d.ellipse((hand[0]-13*s,hand[1]-13*s,hand[0]+13*s,hand[1]+13*s),fill=(244,205,174),outline=(24,25,27),width=max(2,int(3*s)))
    # Head and face: head bob, gaze direction, brow angles and mouth shape.
    hx,hy=head
    d.line((shoulder,(hx,hy+65*s)),fill=(24,25,27),width=max(4,int(10*s)))
    d.ellipse((hx-62*s,hy-62*s,hx+62*s,hy+62*s),fill=(244,205,174),outline=(24,25,27),width=max(4,int(8*s)))
    gaze=math.sin(t*1.4)*5*s
    for ex in (hx-24*s,hx+24*s):
        d.ellipse((ex-6*s+gaze,hy-5*s,ex+6*s+gaze,hy+11*s),fill=(24,25,27))
    d.line((hx-43*s,hy-28*s,hx-13*s,hy-19*s),fill=(24,25,27),width=max(3,int(7*s)))
    d.line((hx+13*s,hy-19*s,hx+43*s,hy-28*s),fill=(24,25,27),width=max(3,int(7*s)))
    mouth=9*s+13*s*(.5+.5*math.sin(t*11))
    d.ellipse((hx-12*s,hy+24*s-mouth/2,hx+12*s,hy+24*s+mouth/2),fill=(24,25,27))

def draw_prop(d,kind,cx,cy,t,scale=1.0):
    """Distinct, topic-neutral editorial props; deliberately varied per cut."""
    s=scale; k=kind%10; ink=(30,31,32); blue=(58,147,190); orange=(244,145,45); yellow=(255,211,45)
    def txt(x,y,word,size=24):
        d.text((x,y),word,font=font(int(size*s),True),fill=ink)
    if k==0: # phone
        d.rounded_rectangle((cx-115*s,cy-205*s,cx+115*s,cy+205*s),radius=int(28*s),fill=(38,42,46),outline=ink,width=max(3,int(8*s)))
        d.rounded_rectangle((cx-94*s,cy-165*s,cx+94*s,cy+155*s),radius=int(12*s),fill=(239,244,242))
        d.ellipse((cx-12*s,cy+170*s,cx+12*s,cy+194*s),fill=(210,210,210))
        for i in range(3): d.rounded_rectangle((cx-65*s,cy-115*s+i*75*s,cx+65*s,cy-75*s+i*75*s),radius=8,fill=[blue,orange,yellow][i])
    elif k==1: # chip
        d.rounded_rectangle((cx-145*s,cy-145*s,cx+145*s,cy+145*s),radius=int(28*s),fill=(45,54,64),outline=ink,width=max(3,int(8*s)))
        d.rounded_rectangle((cx-92*s,cy-92*s,cx+92*s,cy+92*s),radius=int(15*s),fill=yellow,outline=ink,width=max(3,int(6*s)))
        txt(cx-65*s,cy-20*s,"AI",52)
        for i in range(6):
            q=-110*s+i*44*s
            d.line((cx+q,cy-190*s,cx+q,cy-145*s),fill=ink,width=max(3,int(7*s)))
            d.line((cx+q,cy+145*s,cx+q,cy+190*s),fill=ink,width=max(3,int(7*s)))
    elif k==2: # cloud
        d.ellipse((cx-160*s,cy-55*s,cx+5*s,cy+105*s),fill=(220,237,244),outline=ink,width=max(3,int(7*s)))
        d.ellipse((cx-65*s,cy-145*s,cx+100*s,cy+85*s),fill=(220,237,244),outline=ink,width=max(3,int(7*s)))
        d.ellipse((cx+20*s,cy-65*s,cx+170*s,cy+100*s),fill=(220,237,244),outline=ink,width=max(3,int(7*s)))
        d.rectangle((cx-80*s,cy+20*s,cx+90*s,cy+85*s),fill=(220,237,244))
        txt(cx-60*s,cy-5*s,"CLOUD",25)
    elif k==3: # server rack
        d.rounded_rectangle((cx-115*s,cy-220*s,cx+115*s,cy+220*s),radius=18,fill=(50,57,65),outline=ink,width=max(3,int(8*s)))
        for i in range(4):
            yy=cy-175*s+i*100*s
            d.rounded_rectangle((cx-82*s,yy,cx+82*s,yy+72*s),radius=9,fill=(225,232,230),outline=ink,width=3)
            for j in range(3): d.ellipse((cx-55*s+j*48*s,yy+25*s,cx-40*s+j*48*s,yy+40*s),fill=blue if j==0 else orange)
    elif k==4: # document
        d.polygon([(cx-125*s,cy-190*s),(cx+65*s,cy-190*s),(cx+130*s,cy-125*s),(cx+130*s,cy+190*s),(cx-125*s,cy+190*s)],fill=(255,255,250),outline=ink)
        d.line((cx+65*s,cy-190*s,cx+65*s,cy-125*s,cx+130*s,cy-125*s),fill=ink,width=5)
        for i in range(5): d.line((cx-75*s,cy-75*s+i*48*s,cx+75*s,cy-75*s+i*48*s),fill=blue,width=max(3,int(7*s)))
    elif k==5: # warning
        d.polygon([(cx,cy-185*s),(cx+190*s,cy+155*s),(cx-190*s,cy+155*s)],fill=yellow,outline=ink)
        d.line((cx,cy-80*s,cx,cy+45*s),fill=ink,width=max(6,int(17*s)))
        d.ellipse((cx-10*s,cy+75*s,cx+10*s,cy+95*s),fill=ink)
    elif k==6: # magnifier
        d.ellipse((cx-145*s,cy-175*s,cx+105*s,cy+75*s),outline=blue,width=max(10,int(24*s)))
        d.line((cx+65*s,cy+45*s,cx+190*s,cy+185*s),fill=ink,width=max(12,int(32*s)))
        txt(cx-75*s,cy-65*s,"?",95)
    elif k==7: # bar chart
        d.line((cx-180*s,cy+170*s,cx+180*s,cy+170*s),fill=ink,width=7)
        for i,h in enumerate((145,240,95,310)):
            xx=cx-145*s+i*90*s
            d.rounded_rectangle((xx,cy+160*s-h*s,xx+58*s,cy+160*s),radius=8,fill=(blue,orange,yellow,blue)[i],outline=ink,width=3)
    elif k==8: # robot head
        d.rounded_rectangle((cx-155*s,cy-135*s,cx+155*s,cy+135*s),radius=38,fill=(226,235,235),outline=ink,width=max(3,int(8*s)))
        for ex in (cx-65*s,cx+65*s): d.ellipse((ex-20*s,cy-35*s,ex+20*s,cy+5*s),fill=blue,outline=ink,width=3)
        d.arc((cx-65*s,cy+5*s,cx+65*s,cy+95*s),0,180,fill=ink,width=7)
        d.line((cx,cy-135*s,cx,cy-195*s),fill=ink,width=7)
        d.ellipse((cx-18*s,cy-215*s,cx+18*s,cy-180*s),fill=orange,outline=ink,width=3)
    else: # money / value
        for i in range(4):
            xx=cx-160*s+i*75*s; yy=cy-45*s+(i%2)*35*s
            d.rounded_rectangle((xx,yy,xx+125*s,yy+75*s),radius=8,fill=(117,190,125),outline=ink,width=3)
            txt(xx+42*s,yy+10*s,"$",40)

def draw_frame(t,duration,story,beats,timings,n,frames,image_paths,word_times,character_frames):
    # 30 genuinely different editorial compositions, not 30 crops of one image.
    scene=min(29,int(t/max(duration,.1)*30))
    im=Image.new("RGB",(W,H),(255,255,252)); d=ImageDraw.Draw(im)
    # Hand-drawn editorial page with clean white negative space.
    d.text((54,48),"ANGRY TECH",font=font(27,True),fill=(28,29,30))
    d.text((W-245,54),f"FIELD NOTE  {scene+1:02d}/30",font=font(18,True),fill=(125,125,120))
    d.line((54,100,W-54,100),fill=(225,225,220),width=2)
    # Phrase-based rolling captions: each phrase replaces the previous one.
    # Build short natural chunks (3-5 words), ending early at sentence punctuation.
    caption_groups=[]; group=[]
    for idx,item in enumerate(word_times):
        group.append((idx,item))
        token=item[2]
        sentence_end=bool(re.search(r"""[.!?]["')\]]*$""",token))
        if len(group)>=5 or (len(group)>=3 and sentence_end):
            caption_groups.append(group); group=[]
    if group: caption_groups.append(group)
    active_group=None
    active_idx=0
    for g in caption_groups:
        if g[0][1][0] <= t < g[-1][1][1]:
            active_group=g
            for idx,item in g:
                if item[0] <= t < item[1]:
                    active_idx=idx
                    break
            break
    if active_group is None:
        active_group=caption_groups[-1] if t>=caption_groups[-1][-1][1][1] else caption_groups[0]
        active_idx=active_group[-1][0] if t>=active_group[-1][1][1] else active_group[0][0]
    words=[item[2] for _,item in active_group]
    fs=54
    while fs>34:
        f=font(fs,True)
        if sum(d.textlength(w+" ",font=f) for w in words)<=W-140: break
        fs-=1
    f=font(fs,True)
    widths=[d.textlength(w+" ",font=f) for w in words]
    total=sum(widths); x=(W-total)/2
    y=1510
    for (idx,item),word,ww in zip(active_group,words,widths):
        if idx==active_idx:
            d.rounded_rectangle((x-9,y-7,x+ww-8,y+fs+13),radius=8,fill=(255,211,45))
        d.text((x,y),word,font=f,fill=(24,25,26))
        x+=ww
    # Animated vector motion-graphics stage. No article photos or static image plates.
    # Each shot has continuous object motion, camera drift, moving connectors and kinetic labels.
    local=(t*30/max(duration,.1))-scene
    phase=max(0.0,min(1.0,local))
    smooth=phase*phase*(3-2*phase)
    beat_color=[(38,135,180),(245,157,48),(130,92,190),(42,155,119),(220,91,72)][scene%5]
    ink=(25,29,34); muted=(222,226,225)
    # Parallax technical grid drifts continuously to make the frame feel alive.
    drift=int((t*34)%72)
    for gx in range(-72+drift,W+72,72):
        d.line((gx,260,gx-80,1435),fill=(239,240,237),width=2)
    for gy in range(300,1450,72):
        yy=int(gy+math.sin(t*1.7+gy*.012)*5)
        d.line((35,yy,W-35,yy),fill=(243,243,240),width=1)
    # A topic-aware visual vocabulary, drawn as original vector artwork.
    title=(story.get("title","").lower()+" "+story.get("summary","").lower())
    if any(k in title for k in ("chip","gpu","processor","silicon","computer")): motif="chip"
    elif any(k in title for k in ("robot","agent","model","ai","artificial intelligence")): motif="brain"
    elif any(k in title for k in ("phone","app","device","screen")): motif="device"
    elif any(k in title for k in ("cloud","data","server","internet")): motif="cloud"
    else: motif=["chip","brain","device","cloud","network"][scene%5]
    cx=W//2; cy=830
    bob=math.sin(t*3.6+scene*.7)*18
    scale=1.0+0.045*math.sin(t*2.2+scene)
    rr=int(190*scale)
    # Rotating orbital rings, moving nodes and a pulsing centre make every shot animated.
    d.ellipse((cx-rr-38,cy-rr-38+bob,cx+rr+38,cy+rr+38+bob),outline=beat_color,width=8)
    angle=t*1.55+scene*.43
    nx=cx+int(math.cos(angle)*(rr+38)); ny=cy+int(math.sin(angle)*(rr+38))+int(bob)
    d.ellipse((nx-17,ny-17,nx+17,ny+17),fill=(255,205,53),outline=ink,width=4)
    d.ellipse((cx-rr,cy-rr+bob,cx+rr,cy+rr+bob),outline=(195,201,201),width=3)
    # Distinct animated centrepiece for the story's subject.
    if motif=="chip":
        side=int(230*scale); x0=cx-side//2; y0=int(cy-side//2+bob)
        d.rounded_rectangle((x0,y0,x0+side,y0+side),radius=28,fill=beat_color,outline=ink,width=8)
        d.rounded_rectangle((x0+45,y0+45,x0+side-45,y0+side-45),radius=18,fill=(250,249,245),outline=ink,width=5)
        d.text((cx-47,y0+side//2-25),"AI",font=font(62,True),fill=ink)
        for q in range(7):
            p=int((t*90+q*37)%230)
            d.line((x0-38,y0+25+q*30,x0,y0+25+q*30),fill=ink,width=7)
            d.line((x0+side,y0+25+q*30,x0+side+38,y0+25+q*30),fill=ink,width=7)
    elif motif=="brain":
        pulse=int(12+8*(.5+.5*math.sin(t*5)))
        d.ellipse((cx-145-pulse,cy-130-pulse+bob,cx+145+pulse,cy+130+pulse+bob),fill=beat_color,outline=ink,width=8)
        for q in range(5):
            yy=cy-80+q*40+int(math.sin(t*4+q)*12)+int(bob)
            d.arc((cx-95,yy-35,cx+95,yy+35),0,180,fill=(255,255,255),width=7)
        d.ellipse((cx-28,cy-28+bob,cx+28,cy+28+bob),fill=(255,211,45),outline=ink,width=4)
    elif motif=="device":
        dx=int(math.sin(t*1.8)*28); dy=int(bob)
        d.rounded_rectangle((cx-142+dx,cy-230+dy,cx+142+dx,cy+230+dy),radius=38,fill=ink)
        d.rounded_rectangle((cx-124+dx,cy-210+dy,cx+124+dx,cy+210+dy),radius=25,fill=(250,249,245))
        for q in range(4):
            yy=cy-140+q*75+int(math.sin(t*3+q)*8)+dy
            d.rounded_rectangle((cx-85+dx,yy,cx+85+dx,yy+38),radius=12,fill=beat_color)
    elif motif=="cloud":
        dx=int(math.sin(t*1.4)*35); dy=int(bob)
        for ox,oy,rad in [(-100,10,88),(-20,-65,112),(85,-8,94)]:
            d.ellipse((cx+ox-rad+dx,cy+oy-rad+dy,cx+ox+rad+dx,cy+oy+rad+dy),fill=beat_color,outline=ink,width=7)
        d.rounded_rectangle((cx-160+dx,cy+8+dy,cx+160+dx,cy+112+dy),radius=42,fill=beat_color,outline=ink,width=7)
        for q in range(3):
            yy=cy+150+q*44+int(math.sin(t*4+q)*13)
            d.line((cx-110,yy,cx+110,yy),fill=beat_color,width=8)
    else:
        for q in range(6):
            a=t*1.2+q*math.tau/6
            px=cx+int(math.cos(a)*160); py=cy+int(math.sin(a)*145)+int(bob)
            d.ellipse((px-30,py-30,px+30,py+30),fill=beat_color,outline=ink,width=5)
            d.line((cx,cy,px,py),fill=ink,width=5)
    # Kinetic callout bars slide in and out on every cut.
    bar_w=int(330*smooth)
    d.rounded_rectangle((cx-bar_w//2,1115,cx+bar_w//2,1178),radius=18,fill=beat_color)
    d.text((cx-110+int((1-smooth)*80),1128),["NEW TECH","HOW IT WORKS","THE SYSTEM","THE NUMBERS","THE CATCH"][scene%5],
           font=font(24,True),fill=(255,255,255))
    # Scene transition wipe: a narrow accent strip travels across the stage at cut boundaries.
    wipe=int((1-phase)*W)
    if phase<.12:
        d.rectangle((wipe,265,min(W,wipe+22),1450),fill=beat_color)
    # Play a rendered skeletal performance clip. Character frames are authored and
    # rendered by Rigby2D; no procedural limb posing is used in the video compositor.
    beat_index=0
    for bi,(start,end,line_text) in enumerate(timings):
        if start <= t < end:
            beat_index=bi
            break
    beat_name=beats[beat_index][0].upper()
    clip_name={
        "HOOK":"rant","THE DROP":"point","THE FACTS":"talk",
        "THE BREAKDOWN":"talk","NO BS":"point","VERDICT":"talk","OUTRO":"react"
    }.get(beat_name,"idle")
    if scene % 6 == 0:
        clip_name="walk"
    clip=character_frames.get(clip_name) or character_frames.get("idle")
    if not clip:
        raise RuntimeError("Rigby2D character frames missing for "+clip_name)
    clip_local=max(0.0,t-timings[beat_index][0])
    frame_index=int(clip_local*FPS)
    if clip_name in ("walk","idle","talk","rant"):
        frame_index%=len(clip)
    else:
        frame_index=min(frame_index,len(clip)-1)
    actor=Image.open(clip[frame_index]).convert("RGBA")
    alpha=actor.getchannel("A")
    bbox=alpha.getbbox()
    if bbox:
        actor=actor.crop(bbox)
        target_h=560
        target_w=max(1,int(actor.width*target_h/actor.height))
        actor=actor.resize((target_w,target_h),Image.Resampling.LANCZOS)
        # Feet land on the same stage baseline; no airborne presenter placement.
        if clip_name=="walk":
            beat_start,beat_end,_=timings[beat_index]
            progress=max(0.0,min(1.0,(t-beat_start)/max(.01,beat_end-beat_start)))
            actor_x=int(-target_w*.15+progress*(W-target_w*.7))
        else:
            actor_x=70 if scene%2==0 else W-target_w-70
        actor_y=1405-target_h
        d=ImageDraw.Draw(im)
        d.ellipse((actor_x+target_w*.18,1400,actor_x+target_w*.84,1420),fill=(215,216,210))
        im.paste(actor,(actor_x,actor_y),actor)
    # Rotating hand-lettered scene tag gives each cut a readable editorial beat.
    tags=["THE CLAIM","THE MACHINE","THE RECEIPT","THE CATCH","THE TEST","THE MONEY","THE DETAIL","THE RISK","THE RESULT","THE REALITY"]
    tag=tags[scene%len(tags)]
    d.rounded_rectangle((54,1320,420,1380),radius=12,fill=(255,211,45))
    d.text((76,1334),tag,font=font(25,True),fill=(25,26,27))
    # Bottom subtitle context is intentionally absent; one caption system only.
    d.line((54,1770,W-54,1770),fill=(220,220,215),width=8)
    d.line((54,1770,54+int((W-108)*t/max(duration,.1)),1770),fill=(255,196,36),width=8)
    im.save(frames/("%06d.png"%n))

def download_story_assets(story,slug):
    """Build a genuinely multi-image visual library from RSS, article markup and Commons."""
    assets=[]; credits=[]; fingerprints=set()
    def save(url,credit):
        if len(assets)>=12 or not url: return
        try:
            r=requests.get(url,timeout=16,headers={"User-Agent":"Mozilla/5.0 AngryStickman/2.0"})
            if not r.ok or not r.headers.get("content-type","").startswith("image/") or len(r.content)<14000: return
            digest=hashlib.sha1(r.content).hexdigest()
            if digest in fingerprints: return
            p=OUT/(slug+"_visual_"+str(len(assets)+1)+".jpg")
            p.write_bytes(r.content)
            im=Image.open(p).convert("RGB")
            if im.width<420 or im.height<260 or im.width/im.height>4.5 or im.height/im.width>4.5:
                p.unlink(missing_ok=True); return
            # Reject near-identical duplicates using a coarse perceptual signature.
            tiny=im.resize((8,8)).convert("L")
            sig=tuple(1 if v>sum(tiny.getdata())/64 else 0 for v in tiny.getdata())
            if sig in fingerprints: p.unlink(missing_ok=True); return
            fingerprints.add(digest); fingerprints.add(sig)
            assets.append(p); credits.append(credit)
        except Exception as ex: print("ASSET_WARNING",str(ex)[:120])
    # RSS media and enclosure URLs are frequently more reliable than article scraping.
    for url in story.get("media",[]): save(url,"RSS media: "+url)
    try:
        page=requests.get(story["link"],timeout=18,headers={"User-Agent":"Mozilla/5.0"})
        if page.ok:
            text=page.text
            patterns=[
              r"""<meta[^>]+(?:property|name)=["']og:image["'][^>]+content=["']([^"']+)""",
              r"""<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["']og:image""",
              r"""<img[^>]+(?:src|data-src)=["']([^"']+)"""
            ]
            for pattern in patterns:
                for match in re.finditer(pattern,text,re.I):
                    url=html.unescape(match.group(1))
                    if url.startswith("//"): url="https:"+url
                    if url.startswith("http"): save(url,"Article image: "+story["link"])
                    if len(assets)>=5: break
                if len(assets)>=5: break
    except Exception as ex: print("IMAGE_PAGE_WARNING",str(ex)[:150])
    # Search multiple short, discriminative topic queries rather than one long title.
    tokens=[x for x in re.findall(r"[A-Za-z0-9]{3,}",story["title"]+" "+story.get("summary","")) if x.lower() not in {"this","that","with","from","into","what","when","could","would","about","after","before","their","there","they","have","your","will","than","says","said"}]
    queries=[]
    for i in range(min(5,max(1,len(tokens)-1))):
        q=" ".join(tokens[i:i+3])
        if len(q)>5 and q not in queries: queries.append(q)
    for query in queries:
        try:
            api=requests.get("https://commons.wikimedia.org/w/api.php",params={
                "action":"query","generator":"search","gsrsearch":query,"gsrnamespace":6,
                "gsrlimit":18,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1400,"format":"json"
            },timeout=18,headers={"User-Agent":"AngryStickman/2.0 (topic asset retrieval)"})
            pages=list(api.json().get("query",{}).get("pages",{}).values())
            for item in pages:
                info=(item.get("imageinfo") or [{}])[0]
                url=info.get("thumburl") or info.get("url")
                meta=info.get("extmetadata") or {}
                artist=clean(meta.get("Artist",{}).get("value","Wikimedia contributor"))
                license_name=clean(meta.get("LicenseShortName",{}).get("value","License not stated"))
                source=info.get("descriptionurl","")
                save(url,f"Wikimedia Commons: {item.get('title','')}; {artist}; {license_name}; {source}")
                if len(assets)>=12: break
        except Exception as ex: print("COMMONS_WARNING",str(ex)[:140])
        if len(assets)>=12: break
    if len(assets)<4:
        raise RuntimeError(f"Only {len(assets)} distinct topic images found. Refusing to fake scene variety with repeated crops.")
    (OUT/(slug+"_visual_credits.txt")).write_text("\n".join(credits),encoding="utf-8")
    print("VISUAL_ASSETS="+str(len(assets)))
    return assets


def estimate_word_times(script,duration):
    words=re.findall(r"\S+",script)
    # Approximate spoken duration by syllabic character weight; keeps highlighting moving with narration.
    weights=[max(1,len(re.sub(r"[^a-zA-Z0-9]","",w))**0.72) for w in words]
    total=sum(weights); cursor=0.0; out=[]
    for word,weight in zip(words,weights):
        end=cursor+duration*weight/total
        out.append((cursor,end,word)); cursor=end
    return out

def load_character_frames(folder):
    """Load the transparent PNG sequences rendered from Rigby2D's authored rig."""
    folder=Path(folder)
    clips={}
    for name in ("idle","walk","talk","point","react","rant"):
        files=sorted(folder.glob("*_"+name+"_*.png"))
        if files: clips[name]=files
    required={"idle","walk","talk","point","react","rant"}
    missing=required-set(clips)
    if missing:
        raise RuntimeError("Missing Rigby2D animation renders: "+", ".join(sorted(missing)))
    print("RIGGED_CHARACTER_FRAMES="+", ".join(f"{k}:{len(v)}" for k,v in clips.items()))
    return clips

def main():
    story=fetch_story(); beats=make_script(story); script=" ".join(x[1] for x in beats)
    slug=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")+"-"+re.sub(r"[^a-z0-9]+","-",story["title"].lower())[:32].strip("-")
    wav=OUT/(slug+".wav"); mp4=OUT/(slug+".mp4"); frames=OUT/(slug+"_frames"); frames.mkdir()
    piper_voice(script,wav)
    duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(wav)],text=True).strip())+.3
    image_paths=[]
    character_frames=load_character_frames(OUT/"character")
    word_times=estimate_word_times(script,duration)
    weights=[max(1,len(x[1].split())) for x in beats]; total=sum(weights); timings=[]; cur=0
    for (_,line),weight in zip(beats,weights):
        end=cur+duration*weight/total; timings.append((cur,end,line)); cur=end
    for n in range(math.ceil(duration*FPS)):
        draw_frame(n/FPS,duration,story,beats,timings,n,frames,[],word_times,character_frames)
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
    for asset in image_paths: asset.unlink(missing_ok=True)
    print("VIDEO_CREATED="+str(mp4)); print("SOURCE="+story["link"]); print("DURATION_SECONDS="+str(round(duration,1)))
if __name__=="__main__": main()
