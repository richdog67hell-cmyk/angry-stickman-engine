// compile(story) resolves choreography once; frame(t) is a pure function of time, so renders are reproducible.
let S=null;
const INTERACT=new Set(['tap','swipe','grab','carry','push']);
const AUTO_RUN=new Set(['chart','counter','terminal']);
const size=p=>{const b=BOX[p.type]||[300,300];return [b[0]*p.scale,b[1]*p.scale];};

function compile(story){
  S=story; S.events=[];
  S.scenes.forEach((sc,si)=>{
    sc.P={}; sc.A={}; sc.fx=[]; sc.cam=[];
    sc.props.forEach((p,i)=>{p.uid=si+'_'+i;p.scale=p.scale||1;sc.P[p.id]={...p,showAt:null,hideAt:null,runs:[],presses:[],scrolls:[],moves:[],broken:null,into:null,base:[p.x,p.y]};});
    sc.actors.forEach((a,i)=>sc.A[a.id]={...a,home:a.x,color:a.color||[BLUE,RED,MINT][i%3],moves:[],gestures:[],emotions:[[sc.t0,a.face||'neutral']],jumps:[],rage:[],free:sc.t0,facing:[[sc.t0,a.x>600?-1:1]]});
    const beats=[...sc.beats].sort((a,b)=>a.t-b.t);
    for(const b of beats){ if(INTERACT.has(b.do)){const p=sc.P[b.target]; if(p){const h=size(p)[1]/2;p.base[1]=clamp(p.base[1],FLOOR-390,Math.min(FLOOR-230,FLOOR-h*.5));}} }
    const sfx=(t,n)=>S.events.push({t,sfx:n});
    const posP=(p,t)=>{let c=p.base;for(const m of p.moves){if(t<m.t0)break;c=m.fn(Math.min(t,m.t1));}return c;};
    const posA=(a,t)=>{let x=a.home;for(const m of a.moves){if(t<m.t0)break;x=lerp(m.x0,m.x1,clamp((t-m.t0)/(m.t1-m.t0)));}return x;};
    const walkTo=(a,x,by,run)=>{const from=posA(a,1e9),d=Math.abs(x-from);if(d<24)return by;const dur=Math.max(.25,d/(run?900:520));
      const t0=Math.max(a.free,by-dur),t1=t0+dur;a.moves.push({t0,t1,x0:from,x1:x,run});a.facing.push([t0,x>from?1:-1]);sfx(t0+.1,'step');sfx(t0+dur*.6,'step');a.free=t1;return t1;};
    for(const b of beats){
      const a=sc.A[b.who]||Object.values(sc.A)[0], p=sc.P[b.target], q=sc.P[b.to]; let t=b.t; const dur=b.dur||1.1;
      if((INTERACT.has(b.do))&&a&&p){
        const [px,py]=posP(p,t), side=posA(a,1e9)<px?1:-1, w=size(p)[0];
        const hx=px-side*Math.max(0,w/2-45), hy=clamp(py,FLOOR-430,FLOOR-200);
        const stand=clamp(hx-side*205,80,1000);
        const arrive=walkTo(a,stand,t-.28,false); t=Math.max(t,arrive+.28); a.facing.push([t-.28,side]);
        const g={t0:t-.28,tc:t,t1:t+.5,kind:'reach',to:[hx,hy],hand:side>0?1:0};
        if(b.do==='swipe'){g.kind='swipe';g.t1=t+.65;p.scrolls.push(t);sfx(t,'swipe');}
        else{p.presses.push(t);sfx(t,'click');}
        a.gestures.push(g); a.free=g.t1;
        if(b.do==='carry'||b.do==='push'){
          const dest=clamp(b.x??(q?posP(q,t)[0]:stand+side*330),100,980), end=clamp(dest-side*205,80,1000);
          const t1=t+Math.max(.5,Math.abs(end-stand)/420); const off=px-stand, y0=py, carry=b.do==='carry';
          a.moves.push({t0:t,t1,x0:stand,x1:end});a.free=t1+.2;g.t1=t1;g.follow=p.id;
          p.moves.push({t0:t,t1,fn:u=>{const k=(u-t)/(t1-t);return [posA(a,u)+off,carry?y0-Math.sin(Math.PI*clamp(k))*60:y0];}});
          sfx(t1,'thud');
        }
      } else if((b.do==='walk'||b.do==='run')&&a){ const x=clamp(b.x??(p?posP(p,t)[0]-250:540),80,1000); walkTo(a,x,t+Math.abs(x-posA(a,1e9))/(b.do==='run'?900:520),b.do==='run');
      } else if((b.do==='point'||b.do==='present')&&a&&p){ const side=posP(p,t)[0]>posA(a,t)?1:-1;a.facing.push([t-.2,side]);
        a.gestures.push({t0:t-.3,tc:t,t1:t+dur,kind:b.do,target:p.id,hand:side>0?1:0});sfx(t,'pop');
      } else if(b.do==='react'&&a){ const e=b.emotion||'shocked';
        const mood={shocked:'shocked',cheer:'happy',facepalm:'sad',shrug:'confused',angry:'angry',think:'think',laugh:'happy',smug:'smug'}[e]||'neutral';
        a.emotions.push([t,mood]);a.emotions.push([t+dur+.4,a.face||'neutral']);a.gestures.push({t0:t-.15,tc:t+.1,t1:t+dur,kind:e});
        if(e==='shocked'||e==='cheer')a.jumps.push([t,.45,e==='cheer'?90:55]);
        sfx(t,{shocked:'boing',cheer:'ding',facepalm:'thud',angry:'buzz',laugh:'pop'}[e]||'pop');
      } else if(b.do==='rage'&&a){a.rage.push([t,dur,b.level||1]);a.emotions.push([t,'angry']);sfx(t,'buzz');
      } else if(b.do==='scream'&&a){a.rage.push([t,dur,b.level||1.25]);a.emotions.push([t,'angry']);a.gestures.push({t0:t-.12,tc:t,t1:t+dur,kind:'angry'});a.jumps.push([t,.5,35]);sfx(t,'boing');
      } else if(b.do==='headgrow'&&a){a.rage.push([t,dur,b.level||1.4]);a.emotions.push([t,'angry']);sfx(t,'riser');
      } else if(b.do==='steam'&&a){a.rage.push([t,dur,b.level||1]);sfx(t,'buzz');
      } else if(b.do==='eye_pop'&&a){a.rage.push([t,dur,b.level||1.15]);a.emotions.push([t,'shocked']);sfx(t,'boing');
      } else if(b.do==='shake'&&a){a.rage.push([t,dur,b.level||.8]);a.gestures.push({t0:t-.1,tc:t,t1:t+dur,kind:'angry'});sfx(t,'buzz');
      } else if(b.do==='dance'||b.do==='moonwalk'||b.do==='slip'||b.do==='fall'||b.do==='roll'||b.do==='spin'||b.do==='dab'||b.do==='flex'||b.do==='squat'||b.do==='stomp'||b.do==='kick'||b.do==='punch_air'||b.do==='windup'||b.do==='recoil'||b.do==='stagger'||b.do==='tremble'||b.do==='sob'||b.do==='ugly_cry'||b.do==='gasp'||b.do==='gasp_choke'||b.do==='sneeze'||b.do==='cough'||b.do==='vomit'||b.do==='faint'||b.do==='wake'||b.do==='peek'||b.do==='sneak'||b.do==='sprint'||b.do==='celebrate'||b.do==='mic_drop' ){if(a){a.gestures.push({t0:t-.2,tc:t,t1:t+dur,kind:b.do});if(['slip','fall','roll','faint'].includes(b.do))a.jumps.push([t,.7,b.do==='faint'?20:65]);if(['celebrate','dance'].includes(b.do))a.jumps.push([t,.65,90]);if(['stomp','kick','punch_air','mic_drop'].includes(b.do))sfx(t,'thud');else sfx(t,'boing');}
      } else if(b.do==='jump'&&a){a.jumps.push([t,.55,130]);sfx(t,'boing');
      } else if(b.do==='face'&&a){a.emotions.push([t,b.emotion||'neutral']);
      } else if(b.do==='show'&&p){p.showAt=t;sfx(t,'pop');
      } else if(b.do==='hide'&&p){p.hideAt=t;sfx(t,'swipe');
      } else if((b.do==='activate'||b.do==='count'||b.do==='type')&&p){p.runs.push([t,b.dur||(b.do==='type'?2:1.6)]);sfx(t,b.do==='type'?'type':'riser');
      } else if(b.do==='highlight'&&p){sc.fx.push({kind:'ring',t,dur,target:p.id});sfx(t,'ding');
      } else if(b.do==='send'&&p&&q){sc.fx.push({kind:'send',t,dur:b.dur||1.3,from:p.id,to:q.id});q.runs.push([t+(b.dur||1.3)*.6,1.4]);sfx(t,'swipe');sfx(t+(b.dur||1.3),'ding');
      } else if(b.do==='reject'&&p&&q){sc.fx.push({kind:'reject',t,dur:b.dur||1.4,from:p.id,to:q.id});q.presses.push(t+(b.dur||1.4)*.5);sfx(t,'swipe');sfx(t+(b.dur||1.4)*.5,'buzz');
      } else if(b.do==='connect'&&p&&q){sc.fx.push({kind:'wire',t,from:p.id,to:q.id});sfx(t,'type');
      } else if(b.do==='merge'&&p&&q){const s0=posP(p,t),e0=posP(q,t),m=[(s0[0]+e0[0])/2,(s0[1]+e0[1])/2];
        [[p,s0],[q,e0]].forEach(([o,s])=>o.moves.push({t0:t,t1:t+.8,fn:u=>[lerp(s[0],m[0],ease((u-t)/.8)),lerp(s[1],m[1],ease((u-t)/.8))]}));
        q.hideAt=t+.75;p.into={t:t+.8,label:b.text||p.label,type:p.type};sc.fx.push({kind:'burst',t:t+.75,at:m});sfx(t,'riser');sfx(t+.8,'boom');
      } else if(b.do==='transform'&&p){p.into={t,type:b.into&&BOX[b.into]?b.into:p.type,label:b.text||p.label};sc.fx.push({kind:'burst',t,at:posP(p,t)});sfx(t,'boom');
      } else if(b.do==='explode'&&p){p.hideAt=t;sc.fx.push({kind:'burst',t,at:posP(p,t),big:true});sfx(t,'boom');
      } else if(b.do==='break'&&p){p.broken=t;sfx(t,'thud');sfx(t+.05,'buzz');
      } else if(b.do==='stamp'&&p){sc.fx.push({kind:'stamp',t,target:p.id,text:b.text||'NOPE'});sfx(t,'thud');}
      if(b.zoom&&(p||a))sc.cam.push({t,focus:b.target||b.who,zoom:b.zoom});
    }
    sc.camera.forEach(c=>sc.cam.push(c)); sc.cam.sort((a,b)=>a.t-b.t);
    sc.posA=posA; sc.posP=posP;
    if(si)S.events.push({t:sc.t0-.18,sfx:'whoosh'});
  });
  buildCaptions(); return S.events;
}

function buildCaptions(){
  const c=document.createElement('canvas').getContext('2d');c.font="800 66px Body";
  S.groups=[];let g=[];
  const flush=()=>{if(g.length){S.groups.push(g);g=[];}};
  for(const w of S.words){
    if(g.length&&(g.length>=4||c.measureText(g.map(x=>x.w).join(' ')+' '+w.w).width>880||w.t0-g.at(-1).t1>.35))flush();
    g.push({...w,px:c.measureText(w.w).width,sp:c.measureText(' ').width});
    if(/[.!?,;:]$/.test(w.w))flush();
  }
  flush();
}
function captions(t){
  let g=null;for(const x of S.groups){if(x[0].t0<=t)g=x;else break;}
  if(!g||t>g.at(-1).t1+.5)return '';
  const total=g.reduce((s,w)=>s+w.px,0)+g[0].sp*(g.length-1), k=Math.min(1,920/total);
  let x=-total/2,s=`<g transform="translate(540 1540) scale(${k*lerp(.9,1,back((t-g[0].t0)/.18))})"><rect x="${x-34}" y="-84" width="${total+68}" height="128" rx="30" fill="#fff" stroke="${INK}" stroke-width="6"/>`;
  g.forEach((w,i)=>{const on=t>=w.t0&&(i===g.length-1||t<g[i+1].t0);
    if(on)s+=`<rect x="${x-10}" y="-62" width="${w.px+20}" height="84" rx="16" fill="${YELLOW}"/>`;
    s+=`<text x="${x}" y="0" font-family="Body" font-weight="800" font-size="66" fill="${INK}">${esc(w.w)}</text>`;x+=w.px+w.sp;});
  return s+'</g>';
}

function actorPose(sc,a,t){
  const x=sc.posA(a,t), m=a.moves.find(m=>t>=m.t0&&t<m.t1);
  const last=(arr)=>arr.reduce((v,e)=>e[0]<=t?e[1]:v,arr[0][1]);
  const p={x,floor:FLOOR,face:m?Math.sign(m.x1-m.x0)||1:last(a.facing),lift:0,crouch:0,lean:0,walk:m?Math.abs(x-m.x0)/(m.run?62:44):null,run:m?.run,
    hands:[null,null],point:-1,emotion:last(a.emotions),look:[0,0],color:a.color,headTilt:0,
    breath:Math.sin(t*2.1+a.home)*2.5,blink:((t+a.home*.013)%3.4)<.11,mouth:{open:0,shape:'open'}};
  if(m){p.lean=p.face*(m.run?34:12);p.crouch=Math.abs(Math.sin(p.walk))*9;}
  for(const [t0,d,h] of a.jumps){const k=(t-t0)/d;if(k>0&&k<1)p.lift+=Math.sin(Math.PI*k)*h;if(k>-.35&&k<=0)p.crouch+=34*Math.sin(Math.PI*(1+k/.35));}
  let heat=0;for(const [rt,rd,level] of a.rage){const q=clamp((t-rt)/.22)*clamp((rt+rd-t)/.32);heat=Math.max(heat,q*level);}
  p.time=t;p.rage=heat;p.headScale=1+Math.min(.78,heat*.62);p.headRed=heat;p.shake=heat*Math.sin(t*38)*8;
  const sy=FLOOR-310-p.lift;
  for(const g of a.gestures){
    if(t<g.t0||t>g.t1+.25)continue;
    const w=t<g.tc?ease((t-g.t0)/(g.tc-g.t0)):t>g.t1?1-ease((t-g.t1)/.25):1;
    const rest=i=>[x+(i?1:-1)*84,sy+188];
    const set=(i,to)=>{const r=rest(i);p.hands[i]=[lerp(r[0],to[0],w),lerp(r[1],to[1],w)];};
    if(g.kind==='reach'){let to=g.to;if(g.follow){const c=sc.posP(sc.P[g.follow],t),sz=size(sc.P[g.follow]);to=[c[0]-(g.hand?1:-1)*(sz[0]/2-30),c[1]];}set(g.hand,to);p.point=g.follow?-1:g.hand;p.lean+=(g.hand?1:-1)*18*w;p.look=[g.hand?1:-1,.3];}
    else if(g.kind==='swipe'){const k=ease((t-g.tc)/.45);set(g.hand,[g.to[0],g.to[1]+80-160*k]);p.point=g.hand;p.look=[g.hand?1:-1,0];}
    else if(g.kind==='point'||g.kind==='present'){const c=sc.posP(sc.P[g.target],t),sx=x+(g.hand?46:-46),an=Math.atan2(c[1]-sy,c[0]-sx),push=Math.max(0,1-Math.abs(t-g.tc)*5)*14;
      set(g.hand,[sx+Math.cos(an)*(212+push),sy+Math.sin(an)*(212+push)]);if(g.kind==='point')p.point=g.hand;p.look=[Math.cos(an),Math.sin(an)];p.lean+=Math.cos(an)*14*w;}
    else if(g.kind==='shocked'){set(0,[x-190,sy-70]);set(1,[x+190,sy-70]);p.lean-=p.face*20*w;}
    else if(g.kind==='cheer'){set(0,[x-130,sy-190]);set(1,[x+130,sy-190]);}
    else if(g.kind==='facepalm'){set(p.face>0?1:0,[x+p.face*16,sy-92]);p.headTilt=10*p.face*w;p.crouch+=8*w;}
    else if(g.kind==='shrug'){set(0,[x-200,sy+40]);set(1,[x+200,sy+40]);p.headTilt=-9*w;}
    else if(g.kind==='angry'){const j=Math.sin(t*30)*9;set(0,[x-135,sy+30+j]);set(1,[x+135,sy+30-j]);p.lean+=p.face*22*w;}
    else if(g.kind==='think'){set(p.face>0?1:0,[x+p.face*34,sy-32]);p.headTilt=-8*p.face*w;p.look=[p.face*.4,-1];}
    else if(g.kind==='laugh'){set(0,[x-60,sy+110]);set(1,[x+60,sy+110]);p.crouch+=Math.abs(Math.sin(t*14))*14*w;}
    else if(g.kind==='dance'){set(0,[x-170,sy-120+Math.sin(t*12)*50]);set(1,[x+170,sy-120-Math.sin(t*12)*50]);p.lean=Math.sin(t*7)*35;p.headTilt=Math.sin(t*10)*18;}
    else if(g.kind==='moonwalk'){p.walk=t*9;p.face=-p.face;p.lean=-p.face*20;}
    else if(g.kind==='slip'){p.lean=-p.face*65;p.crouch+=50;set(0,[x-160,sy-130]);set(1,[x+150,sy+70]);}
    else if(g.kind==='fall'||g.kind==='roll'||g.kind==='faint'){p.lean= g.kind==='faint'?75*p.face:Math.sin((t-g.tc)*5)*70;p.crouch+=g.kind==='faint'?70:30;p.headTilt=70*p.face;}
    else if(g.kind==='spin'){p.headTilt=Math.sin((t-g.tc)*18)*40;p.lean=Math.sin((t-g.tc)*18)*45;}
    else if(g.kind==='dab'){set(0,[x-p.face*170,sy-190]);set(1,[x+p.face*190,sy-20]);p.headTilt=-25*p.face;}
    else if(g.kind==='flex'){set(0,[x-115,sy-120]);set(1,[x+115,sy-120]);p.crouch=12;}
    else if(g.kind==='squat'){p.crouch=65;set(0,[x-130,sy+150]);set(1,[x+130,sy+150]);}
    else if(g.kind==='stomp'){p.crouch=20+Math.abs(Math.sin(t*16))*25;set(p.face>0?1:0,[x+p.face*140,sy+130]);}
    else if(g.kind==='kick'){p.crouch=25;set(0,[x-150,sy-40]);set(1,[x+150,sy-40]);}
    else if(g.kind==='punch_air'||g.kind==='windup'){set(0,[x-100,sy+20]);set(1,[x+p.face*220,sy-60]);p.lean=p.face*35;}
    else if(g.kind==='recoil'||g.kind==='stagger'){p.lean=-p.face*55;p.headTilt=-22*p.face;set(0,[x-160,sy-80]);set(1,[x+160,sy-80]);}
    else if(g.kind==='tremble'){p.shake+=Math.sin(t*65)*18;p.headTilt=Math.sin(t*54)*12;set(0,[x-130,sy+30]);set(1,[x+130,sy+30]);}
    else if(g.kind==='sob'||g.kind==='ugly_cry'){p.headTilt=18*p.face;p.look=[0,1];set(0,[x-45,sy-60]);set(1,[x+45,sy-60]);}
    else if(g.kind==='gasp'||g.kind==='gasp_choke'){p.headScale=1.16;p.look=[0,-.5];set(0,[x-150,sy-110]);set(1,[x+150,sy-110]);}
    else if(g.kind==='sneeze'||g.kind==='cough'){p.headTilt=-24*p.face;p.lean=p.face*35;set(0,[x-80,sy+20]);set(1,[x+p.face*130,sy+20]);}
    else if(g.kind==='vomit'){p.lean=p.face*65;p.headTilt=45*p.face;set(0,[x-100,sy+120]);set(1,[x+100,sy+120]);}
    else if(g.kind==='wake'){p.headTilt=-20;p.look=[0,-1];set(0,[x-140,sy-100]);set(1,[x+140,sy-100]);}
    else if(g.kind==='peek'){p.lean=p.face*38;set(p.face>0?1:0,[x+p.face*90,sy-20]);}
    else if(g.kind==='sneak'){p.crouch=50;p.lean=p.face*30;set(0,[x-110,sy+80]);set(1,[x+110,sy+80]);}
    else if(g.kind==='sprint'){p.walk=t*18;p.run=true;p.lean=p.face*55;}
    else if(g.kind==='celebrate'){set(0,[x-150,sy-190]);set(1,[x+150,sy-190]);p.headTilt=Math.sin(t*12)*12;}
    else if(g.kind==='mic_drop'){set(0,[x-120,sy+100]);set(1,[x+p.face*160,sy+130]);p.headTilt=15*p.face;}
    else set(p.face>0?1:0,[x+p.face*170,sy+30]);
  }
  return p;
}
function fury(p,t){
  let r=0;for(const w of S.words){const k=clamp((t-w.t0+.15)/.25)*(1-clamp((t-w.t1-.25)/.3));if(k>0)r=Math.max(r,k*(w.rage===2?1:.25));}
  const h=Math.max(p.rage||0,r);
  p.rage=h;p.headRed=h;p.headScale=1+Math.min(.78,h*.62);p.shake=h*Math.sin(t*38)*8;
  if(r>.6){p.emotion='angry';p.lean+=p.face*16*r;}
}
function talking(p,t){
  const i=Math.floor(t*S.fps), o=S.env[i]||0; if(o<.06)return;
  const w=S.words.find(w=>t>=w.t0&&t<w.t1); let shape='open';
  if(w){const c=w.w[Math.floor((t-w.t0)/(w.t1-w.t0)*w.w.length)]?.toLowerCase()||'a';
    if('ouw'.includes(c))shape='round';else if('eiy'.includes(c))shape='wide';if('mbp'.includes(c))return;}
  p.mouth={open:Math.min(1,o*1.25),shape};
  p.headTilt+=Math.sin(t*5.3)*2.2*o;
}

function propState(p,t){
  const pulse=p.presses.reduce((v,x)=>Math.max(v,t>=x&&t<x+.35?Math.sin((t-x)/.35*Math.PI):0),0);
  let run=0;for(const [t0,d] of p.runs)if(t>=t0)run=clamp((t-t0)/d);
  if(!p.runs.length&&AUTO_RUN.has(p.type))run=clamp((t-(p.showAt??p.born))/1.5);
  return {press:pulse,scroll:p.scrolls.reduce((s,x)=>s+ease((t-x)/.55),0),run,broken:p.broken!==null&&t>=p.broken};
}
function bez(a,b,k){return [lerp(a[0],b[0],k),lerp(a[1],b[1],k)-Math.sin(Math.PI*k)*170];}
function effects(sc,t){
  let s='';
  for(const f of sc.fx){
    const k=(t-f.t)/(f.dur||1); if(k<0)continue;
    const at=id=>sc.posP(sc.P[id],t);
    if(f.kind==='ring'&&k<1){const [x,y]=at(f.target),[w,h]=size(sc.P[f.target]);s+=`<rect x="${x-w/2-24}" y="${y-h/2-24}" width="${w+48}" height="${h+48}" rx="40" fill="none" stroke="${YELLOW}" stroke-width="14" stroke-dasharray="${2*(w+h+96)}" stroke-dashoffset="${2*(w+h+96)*(1-ease(k*2))}"/>`;}
    else if(f.kind==='send'&&k<1.3){for(let i=0;i<5;i++){const u=k*1.4-i*.1;if(u>0&&u<1){const c=bez(at(f.from),at(f.to),ease(u));s+=`<rect x="${c[0]-20}" y="${c[1]-15}" width="40" height="30" rx="7" fill="${BLUE}" stroke="${INK}" stroke-width="5"/>`;}}}
    else if(f.kind==='reject'&&k<1.4){const a=at(f.from),b=at(f.to),side=a[0]<b[0]?-1:1,hit=[b[0]+side*(size(sc.P[f.to])[0]/2+24),b[1]];
      const c=k<.5?bez(a,hit,ease(k*2)):bez(hit,[hit[0]+side*260,hit[1]+320],clamp((k-.5)*1.6));
      s+=`<g transform="translate(${c}) rotate(${k>.5?(k-.5)*500:0})"><rect x="-38" y="-28" width="76" height="56" rx="10" fill="#fff" stroke="${INK}" stroke-width="7"/></g>`;
      if(k>.5)s+=`<g transform="translate(${hit}) scale(${back((k-.5)*4)})"><path d="M-40-40l80 80m0-80l-80 80" stroke="${RED}" stroke-width="20" stroke-linecap="round"/></g>`;}
    else if(f.kind==='wire'){const a=at(f.from),b=at(f.to),e=ease((t-f.t)/.6);s+=`<path d="M${a}L${[lerp(a[0],b[0],e),lerp(a[1],b[1],e)]}" stroke="${INK}" stroke-width="10" stroke-dasharray="22 18" stroke-dashoffset="${-t*60}"/>`;}
    else if(f.kind==='burst'){const u=t-f.t;if(u<.7){const n=f.big?18:10;for(let i=0;i<n;i++){const an=i/n*6.283+i,d=ease(u/.7)*(f.big?430:250)*(.6+(i%3)*.2);
      s+=`<rect x="${f.at[0]+Math.cos(an)*d-14}" y="${f.at[1]+Math.sin(an)*d+u*u*500-14}" width="28" height="28" rx="6" fill="${[YELLOW,RED,BLUE,INK][i%4]}" opacity="${1-u/.7}"/>`;}}}
    else if(f.kind==='stamp'){const [x,y]=at(f.target),u=clamp((t-f.t)/.2),w=Math.min(600,f.text.length*54+80);
      s+=`<g transform="translate(${clamp(x,w/2+30,1050-w/2)} ${y}) rotate(-13) scale(${lerp(2.4,1,ease(u))})" opacity="${u}"><rect x="${-w/2}" y="-68" width="${w}" height="136" rx="14" fill="#fff" fill-opacity=".92" stroke="${RED}" stroke-width="14"/>${T(0,32,f.text.toUpperCase(),Math.min(90,(w-60)/(f.text.length*.55)),RED,'Display')}</g>`;}
  }
  return s;
}
function camera(sc,t){
  const resolve=c=>{let f=[540,860];const z=clamp(c.zoom||1,1,1.3);
    if(sc.P[c.focus])f=sc.posP(sc.P[c.focus],t);else if(sc.A[c.focus])f=[sc.posA(sc.A[c.focus],t),FLOOR-320];
    const xs=Object.values(sc.A).map(a=>sc.posA(a,t)),half=540/(z*1.07);let x=clamp(f[0],540/z,1080-540/z);
    x=clamp(x,Math.min(540,Math.max(...xs)+120-half),Math.max(540,Math.min(...xs)-120+half));
    return [x,clamp(f[1],860-(1-1/z)*600,860+(1-1/z)*600),z];};
  let cur=[540,860,1];
  for(const c of sc.cam){if(c.t>t)break;const to=resolve(c),k=ease((t-c.t)/.8);cur=cur.map((v,i)=>lerp(v,to[i],k));}
  // slow push-in across the scene, like an operator settling on the subject
  cur[2]*=1+.025*ease((t-sc.t0)/Math.max(1,sc.t1-sc.t0));
  return cur;
}
function headline(sc,t){
  if(!sc.headline)return '';
  const l=wrapText(sc.headline.toUpperCase(),18,2),sizePx=Math.min(92,...l.map(x=>Math.floor(940/(x.length*.5))));
  return `<g transform="translate(540 ${190}) scale(${back((t-sc.t0-.05)/.35)})">`+l.map((x,i)=>T(0,i*sizePx*1.12,x,sizePx,INK,'Display')).join('')+`<rect x="-90" y="${(l.length-1)*sizePx*1.12+28}" width="${180*ease((t-sc.t0-.3)/.4)}" height="14" rx="7" fill="${YELLOW}"/></g>`;
}
function transition(t){
  let s='';
  S.scenes.forEach((sc,i)=>{if(!i)return;const k=(t-(sc.t0-.22))/.44;if(k<=0||k>=1)return;
    const kind=sc.transition||'wipe';
    if(kind==='iris'){const r=Math.abs(k-.5)*2*1300;s+=`<path fill="${INK}" fill-rule="evenodd" d="M0 0H1080V1920H0Z M${540-r} 900a${r} ${r} 0 1 0 ${2*r} 0a${r} ${r} 0 1 0 ${-2*r} 0Z"/>`;}
    else if(kind==='drop'){const y=k<.5?lerp(-1920,0,ease(k*2)):lerp(0,1920,ease(k*2-1));s+=`<rect y="${y}" width="1080" height="1920" fill="${BLUE}"/>`;}
    else if(kind!=='cut'){const x=k<.5?lerp(1400,-150,ease(k*2)):lerp(-150,-1600,ease(k*2-1));s+=`<path d="M${x+110} 0h1270l-110 1920h-1270z" fill="${YELLOW}"/><path d="M${x+210} 0h1070l-110 1920h-1070z" fill="${INK}"/>`;}
  });
  return s;
}
function frame(t){
  const sc=S.scenes.findLast(s=>s.t0<=t)||S.scenes[0];
  const [cx,cy,z]=camera(sc,t);
  let world=(SETS[sc.set]||SETS.studio)();
  for(const p of Object.values(sc.P)){
    p.born=sc.t0;
    if(p.showAt!==null&&t<p.showAt)continue;
    let k=back((t-(p.showAt??sc.t0+.05))/.35);
    if(p.hideAt!==null&&t>=p.hideAt)k=1-ease((t-p.hideAt)/.2);
    if(k<=.01)continue;
    const st=propState(p,t),changed=p.into&&t>=p.into.t,d=changed?{...p,type:p.into.type,label:p.into.label}:p;
    const [x,y]=sc.posP(p,t), shake=st.broken&&t<p.broken+.5?Math.sin(t*70)*16:0;
    world+=`<g transform="translate(${x+shake} ${y}) scale(${p.scale*k*(1-st.press*.04)})">${(PROPS[d.type]||PROPS.card)(d,st)}</g>`;
  }
  const actors=Object.values(sc.A);
  actors.forEach((a,i)=>{const p=actorPose(sc,a,t);if(i===0){fury(p,t);talking(p,t);}world+=drawActor(p);});
  world+=effects(sc,t);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><rect width="1080" height="1920" fill="#fff"/>
  <g transform="translate(540 910) scale(${z*1.07}) translate(${-cx} ${-cy})">${world}</g>
  <defs><linearGradient id="top" x1="0" y1="0" x2="0" y2="1"><stop offset=".6" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs><rect width="1080" height="${sc.headline?430:0}" fill="url(#top)"/>${headline(sc,t)}${captions(t)}
  <rect x="0" y="1908" width="${1080*t/S.duration}" height="12" fill="${YELLOW}"/>${transition(t)}</svg>`;
}
window.compile=compile; window.draw=t=>{document.body.innerHTML=frame(t);};
