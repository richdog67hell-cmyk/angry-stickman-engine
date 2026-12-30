import datetime as dt, hashlib, html, json, math, re, subprocess
from pathlib import Path
import feedparser
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).parent
OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
STATE=ROOT/'state.json'
CFG=json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
W,H=int(CFG.get('width',1080)),int(CFG.get('height',1920)); FPS=int(CFG.get('fps',24))

def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip()
def font(n,b=False):
    p='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if b else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    return ImageFont.truetype(p,n) if Path(p).exists() else ImageFont.load_default()
def wrap(d,s,f,m):
    out=[]; line=''
    for word in s.split():
        test=(line+' '+word).strip()
        if d.textbbox((0,0),test,font=f)[2]<=m: line=test
        else:
            if line: out.append(line)
            line=word
    if line: out.append(line)
    return out

def get_story():
    used=[]
    if STATE.exists():
        try: used=json.loads(STATE.read_text()).get('used',[])
        except Exception: pass
    items=[]
    for url in CFG['feeds']:
        try:
            for e in feedparser.parse(url).entries[:20]:
                title=clean(e.get('title','')); summary=clean(e.get('summary',e.get('description','')))
                if len(title)>18:
                    items.append({'title':title,'summary':summary[:650],'link':e.get('link','')})
        except Exception as ex: print('Feed failed',url,ex)
    if not items: raise RuntimeError('No RSS stories available')
    fresh=[x for x in items if hashlib.sha1(x['title'].lower().encode()).hexdigest() not in used]
    story=max(fresh or items,key=lambda x:min(len(x['summary']),600))
    used.append(hashlib.sha1(story['title'].lower().encode()).hexdigest())
    STATE.write_text(json.dumps({'used':used[-250:]},indent=2))
    return story

def make_script(s):
    summary=s['summary'] or 'The full details are still emerging. Check the original report before drawing conclusions.'
    if len(summary)>390: summary=summary[:387].rsplit(' ',1)[0]+'...'
    return [
      'STOP SCROLLING. The tech world has done it again.',
      'Here is today\'s headline: '+s['title'].rstrip('.!?')+'.',
      'Here is what the report actually says. '+summary,
      'Now separate the announcement from reality. A demo is not the same as a finished product people can use.',
      'Before you get excited, check three things: what it does, what it costs, and what data it needs.',
      'If it saves time or solves a real problem, pay attention. If not, it is just another shiny tech headline.',
      'Follow for more AI tools and technology without the marketing fog.'
    ]

def stickman(d,cx,top,t,pose):
    ink=(18,20,24); bob=math.sin(t*7)*6; hy=top+bob; r=65
    d.ellipse((cx-r,hy-r,cx+r,hy+r),outline=ink,width=12)
    d.line((cx-43,hy-24,cx-10,hy-10),fill=ink,width=9); d.line((cx+10,hy-10,cx+43,hy-24),fill=ink,width=9)
    d.ellipse((cx-34,hy+1,cx-22,hy+14),fill=ink); d.ellipse((cx+22,hy+1,cx+34,hy+14),fill=ink)
    if math.sin(t*12)>-0.1: d.ellipse((cx-17,hy+24,cx+17,hy+49),fill=ink)
    else: d.arc((cx-21,hy+23,cx+21,hy+50),200,340,fill=ink,width=6)
    sy=hy+68; hip=hy+270
    d.line((cx,sy,cx,hip),fill=ink,width=13)
    swing=math.sin(t*5)*28
    if pose=='point':
        d.line((cx,sy+25,cx-100,sy+95,cx-170,sy+15),fill=ink,width=11)
        d.line((cx,sy+25,cx+105,sy+5,cx+185,sy-75),fill=ink,width=11)
    elif pose=='facepalm':
        d.line((cx,sy+25,cx-100,sy+70,cx-120,hy-5),fill=ink,width=11)
        d.line((cx,sy+25,cx+100,sy+90,cx+165,sy+20),fill=ink,width=11)
    else:
        d.line((cx,sy+25,cx-110,sy+80+swing,cx-185,sy+5-swing),fill=ink,width=11)
        d.line((cx,sy+25,cx+110,sy+80-swing,cx+185,sy+5+swing),fill=ink,width=11)
    d.line((cx,hip,cx-80,hip+185,cx-145,hip+200),fill=ink,width=13)
    d.line((cx,hip,cx+80,hip+185,cx+145,hip+200),fill=ink,width=13)

def tech_card(d,scene,t):
    ink=(20,23,28); yellow=(255,220,55); blue=(75,180,245)
    d.rounded_rectangle((570,590,1015,1160),radius=32,fill='white',outline=ink,width=6)
    d.rounded_rectangle((570,590,1015,680),radius=30,fill=yellow)
    d.text((600,615),'TECH BREAKDOWN',font=font(28,True),fill=ink)
    if scene%4==0:
        pts=[(680,810),(840,770),(930,920),(760,1010),(880,1080),(640,960)]
        for a,b in [(0,1),(1,2),(0,3),(3,4),(4,2),(5,0),(5,3),(1,4)]: d.line((pts[a],pts[b]),fill=blue,width=8)
        for x,y in pts: d.ellipse((x-22,y-22,x+22,y+22),fill=yellow,outline=ink,width=5)
    elif scene%4==1:
        d.rounded_rectangle((650,735,935,1080),radius=25,fill=(238,243,249),outline=ink,width=5)
        d.ellipse((755,770,835,850),fill=yellow,outline=ink,width=5)
        for y,w in [(890,220),(950,175),(1010,205)]: d.rounded_rectangle((680,y,680+w,y+18),radius=8,fill=blue)
    elif scene%4==2:
        for i,label in enumerate(['WHAT IT DOES','WHAT IT COSTS','YOUR DATA']):
            y=755+i*115; d.rounded_rectangle((620,y,960,y+78),radius=16,fill=(240,245,250),outline=ink,width=4)
            d.ellipse((642,y+18,680,y+56),fill=yellow,outline=ink,width=3); d.text((700,y+24),label,font=font(22,True),fill=ink)
    else:
        d.text((635,755),'HYPE vs USEFULNESS',font=font(24,True),fill=ink)
        for i,h in enumerate([100,170,245,315]): d.rectangle((665+i*75,1080-h,710+i*75,1080),fill=[yellow,blue,(110,205,150),(255,145,100)][i],outline=ink,width=3)

def main():
    story=get_story(); sentences=make_script(story); script=' '.join(sentences)
    slug=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')+'-'+re.sub(r'[^a-z0-9]+','-',story['title'].lower())[:28].strip('-')
    wav=OUT/(slug+'.wav'); mp4=OUT/(slug+'.mp4'); frames=OUT/(slug+'_frames'); frames.mkdir()
    subprocess.run(['espeak-ng','-s',str(CFG.get('voice_speed',168)),'-v','en-us','-a','175','-w',str(wav),script],check=True)
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(wav)],text=True).strip())+0.25
    weights=[max(1,len(x.split())) for x in sentences]; total=sum(weights); timing=[]; cur=0
    for line,weight in zip(sentences,weights):
        end=cur+duration*weight/total; timing.append((cur,end,line)); cur=end
    scenes=['THE HEADLINE','WHAT THE REPORT SAYS','CUT THROUGH THE HYPE','THE REALITY CHECK','BOTTOM LINE']; poses=['rant','point','explain','facepalm','point']
    for n in range(math.ceil(duration*FPS)):
        t=n/FPS; scene=min(4,int(t/duration*5)); im=Image.new('RGB',(W,H),(248,247,240)); d=ImageDraw.Draw(im)
        shift=int(t*90)%(W+240)-240
        for j in range(3): d.rounded_rectangle((shift+j*430,280,shift+j*430+260,300),radius=10,fill=(255,220,55))
        d.rounded_rectangle((45,45,W-45,245),radius=36,fill=(255,220,55),outline=(20,23,28),width=6)
        d.text((82,82),CFG.get('channel_name','ANGRY TECH EXPLAINER'),font=font(30,True),fill=(20,23,28))
        d.text((82,140),scenes[scene],font=font(58,True),fill=(20,23,28))
        stickman(d,300,1120,t,poses[scene]); tech_card(d,scene,t)
        d.rounded_rectangle((55,1320,W-55,1465),radius=24,fill='white',outline=(20,23,28),width=5)
        yy=1350
        for line in wrap(d,story['title'].upper(),font(25,True),W-140)[:2]: d.text((85,yy),line,font=font(25,True),fill=(25,28,32)); yy+=35
        caption=next((line for a,b,line in timing if a<=t<b),sentences[-1])
        d.rounded_rectangle((45,1510,W-45,1835),radius=30,fill=(22,25,31))
        yy=1560
        for line in wrap(d,caption,font(37,True),W-140)[:4]: d.text((78,yy),line,font=font(37,True),fill='white'); yy+=65
        d.rounded_rectangle((65,1870,W-65,1892),radius=10,fill=(205,205,200))
        d.rounded_rectangle((65,1870,65+int((W-130)*min(1,t/duration)),1892),radius=10,fill=(255,205,35))
        im.save(frames/('%06d.png'%n))
    subprocess.run(['ffmpeg','-y','-framerate',str(FPS),'-i',str(frames/'%06d.png'),'-i',str(wav),'-vf','scale=1080:1920:flags=lanczos,format=yuv420p','-c:v','libx264','-preset','ultrafast','-crf','22','-c:a','aac','-b:a','160k','-t',str(duration),'-movflags','+faststart',str(mp4)],check=True)
    (OUT/(slug+'.txt')).write_text('SOURCE: '+story['link']+'\nTITLE: '+story['title']+'\n\nSCRIPT:\n'+script,encoding='utf-8')
    for p in frames.glob('*.png'): p.unlink()
    frames.rmdir(); wav.unlink(missing_ok=True)
    print('VIDEO_CREATED='+str(mp4)); print('SOURCE='+story['link']); print('DURATION_SECONDS='+str(round(duration,1)))

if __name__=='__main__': main()
