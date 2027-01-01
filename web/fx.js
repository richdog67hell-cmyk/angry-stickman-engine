// Phrase-level punch cuts, plus the real product screen on an animated 3D phone.
let PLAN=null;
// Concept demos: when the narration names a thing, that thing happens on the phone. Only specific nouns trigger.
const TRIGGERS={popups:'popup popups pop-ups prompt prompts',notifications:'notification notifications alert alerts spam spams',ads:'ad ads advert adverts advertising advertisement advertisements',
  tracking:'tracking tracks privacy data spying location',password:'password passwords hacked hacker hackers login logins breach',scam:'scam scams scammer scammers fraud phishing',
  money:'price prices subscription subscriptions fee fees charges bill rupees dollars',chat:'chatbot chatbots chat chats messages',update:'update updates download downloads install',
  settings:'settings disable toggle opt-out',battery:'battery storage memory slow'};
const box=(css,body='')=>`<div style="position:absolute;box-sizing:border-box;${css}">${body}</div>`;
const F='font-family:Body;font-weight:800;color:#17181C;';
const pop=k=>clamp(k)?back(clamp(k)):0;
const COL=['#2456E6','#F0533D','#12A579','#8B5CF6','#FF9F1C'];
const dim=o=>box(`inset:0;background:rgba(10,12,20,${o})`);
const head=(text,c='#17181C')=>box(`left:0;top:70px;width:600px;text-align:center;${F}font-size:46px;color:${c}`,text);
const DEMOS={
 popups(u){let s=dim(Math.min(.55,u));const titles=['Make us default?','Try our AI!','Turn on sync?','Allow alerts?','Rate us!','Sign in now','New feature!'];
   titles.forEach((t,i)=>{const k=pop((u-i*.3)/.25);if(!k)return;const x=30+(i*137)%130,y=70+(i*223)%620;
     s+=box(`left:${x}px;top:${y}px;width:420px;height:210px;background:#fff;border:6px solid #17181C;border-radius:30px;box-shadow:0 22px 40px rgba(0,0,0,.4);transform:scale(${k}) rotate(${(i%2?1:-1)*3}deg)`,
       box(`left:26px;top:22px;${F}font-size:38px`,t)+box(`right:20px;top:14px;${F}font-size:40px`,'✕')+box(`left:26px;top:122px;width:170px;height:58px;border-radius:30px;background:#E8EAF0`)+box(`right:24px;top:122px;width:170px;height:58px;border-radius:30px;background:${COL[i%5]};${F}color:#fff;font-size:28px;text-align:center;line-height:58px`,'YES'));});return s;},
 notifications(u){let s=dim(.7);const n=Math.min(9,Math.floor(u/.22)+1),buzz=Math.sin(u*80)*5*(n<9);
   for(let i=0;i<n;i++){const age=n-1-i,k=pop((u-i*.22)/.2);s+=box(`left:${26+buzz}px;top:${140+age*118}px;width:548px;height:102px;border-radius:28px;background:#fff;transform:scale(${k})`,
     box(`left:18px;top:21px;width:60px;height:60px;border-radius:18px;background:${COL[i%5]}`)+box(`left:98px;top:20px;${F}font-size:28px`,['Don’t miss this!','You have 1 new tip','Come back!','Offer inside','Open me now'][i%5])+box(`left:98px;top:66px;width:300px;height:12px;border-radius:6px;background:#C9CDD4`));}
   return s+box(`right:24px;top:40px;min-width:90px;height:90px;border-radius:50px;background:#F0533D;${F}color:#fff;font-size:50px;text-align:center;line-height:90px`,n*11);},
 ads(u){let s=box('inset:0;background:#fff');for(let i=0;i<6;i++){const k=pop((u-i*.28)/.25),y=20+i*150;s+=box(`left:20px;top:${y}px;width:560px;height:136px;border-radius:22px;background:${COL[i%5]};transform:translateX(${(1-k)*(i%2?650:-650)}px)`,
   box(`left:26px;top:38px;${F}color:#fff;font-size:52px`,['BUY NOW!','50% OFF','SALE!','CLICK ME','ONLY TODAY','WIN BIG'][i])+box(`right:18px;top:18px;padding:4px 14px;border-radius:12px;background:#FFD100;${F}font-size:26px`,'AD'));}return s;},
 tracking(u){let s=box('inset:0;background:#10131f')+head('Collecting...','#fff');const items=['Location','Contacts','Photos','History','Microphone','Searches'];
   s+=box('left:225px;top:400px;width:150px;height:150px;border-radius:80px;background:#fff;border:14px solid #F0533D',box(`left:${30+Math.sin(u*4)*26}px;top:32px;width:58px;height:58px;border-radius:30px;background:#17181C`));
   items.forEach((t,i)=>{const a=i/6*6.283,k=(u*.55+i/6)%1,x=300+Math.cos(a)*(1-k)*330,y=475+Math.sin(a)*(1-k)*390;
     s+=box(`left:${x-105}px;top:${y-30}px;width:210px;height:60px;border-radius:30px;background:#FFD100;${F}font-size:28px;text-align:center;line-height:60px;transform:scale(${1-k*.7});opacity:${Math.min(1,(1-k)*3)}`,t);});return s;},
 password(u){const n=Math.min(8,Math.floor(u*7)),bad=u>1.5,sh=bad&&u<2.1?Math.sin(u*70)*14:0;return box(`inset:0;background:${bad?'#3a0d12':'#F1F3F7'}`)+head(bad?'HACKED!':'Sign in',bad?'#fff':'#17181C')+
   box(`left:${50+sh}px;top:230px;width:500px;height:110px;border-radius:24px;background:#fff;border:6px solid ${bad?'#F0533D':'#17181C'};${F}font-size:64px;padding-left:28px;line-height:96px`,'•'.repeat(n))+
   box(`left:200px;top:470px;width:200px;height:170px;border-radius:30px;background:${bad?'#F0533D':'#FFD100'};border:8px solid #17181C`)+box(`left:${bad?170:230}px;top:380px;width:140px;height:110px;border:26px solid ${bad?'#fff':'#17181C'};border-bottom:0;border-radius:90px 90px 0 0;transform:rotate(${bad?-28:0}deg)`);},
 scam(u){const ring=Math.sin(u*45)*9*((u%1)<.6);return box('inset:0;background:#10131f')+head('Incoming call','#fff')+
   [0,1,2].map(i=>{const k=(u*.9+i/3)%1;return box(`left:${300-110-k*180}px;top:${380-110-k*180}px;width:${220+k*360}px;height:${220+k*360}px;border-radius:50%;border:8px solid #F0533D;opacity:${1-k}`);}).join('')+
   box(`left:${190+ring}px;top:270px;width:220px;height:220px;border-radius:120px;background:#F0533D;${F}color:#fff;font-size:150px;text-align:center;line-height:220px`,'?')+box(`left:0;top:540px;width:600px;text-align:center;${F}color:#fff;font-size:40px`,'“Your account is blocked!”')+
   box('left:80px;top:720px;width:140px;height:140px;border-radius:80px;background:#F0533D')+box(`left:380px;top:720px;width:140px;height:140px;border-radius:80px;background:#12A579;transform:scale(${1+.12*Math.sin(u*9)})`);},
 money(u){const n=Math.min(6,Math.floor(u/.35)+1);let s=box('inset:0;background:#F1F3F7')+head('Your bill');for(let i=0;i<n;i++)s+=box(`left:40px;top:${180+i*105}px;width:520px;height:88px;border-radius:22px;background:#fff;transform:scale(${pop((u-i*.35)/.2)})`,
   box(`left:24px;top:24px;${F}font-size:32px`,['Monthly plan','Extra feature','Premium','Add-on','Renewal','Hidden fee'][i])+box(`right:24px;top:18px;${F}color:#F0533D;font-size:44px`,'+ $'));
   return s+box(`left:40px;top:830px;width:${Math.min(520,n*87)}px;height:50px;border-radius:25px;background:#F0533D`);},
 chat(u){let s=box('inset:0;background:#F1F3F7');[[0,'Hi, quick question',1],[.6,'Sure! Ask me anything',0],[1.4,'Is this safe?',1],[2.2,'',0]].forEach(([at,text,me],i)=>{if(u<at)return;
   s+=box(`${me?'right':'left'}:26px;top:${90+i*150}px;max-width:470px;padding:28px 34px;border-radius:38px;background:${me?'#2456E6':'#fff'};${F}color:${me?'#fff':'#17181C'};font-size:34px;transform:scale(${pop((u-at)/.25)})`,text||[0,1,2].map(j=>`<span style="display:inline-block;width:20px;height:20px;margin:6px;border-radius:12px;background:#9AA0AA;transform:translateY(${Math.sin(u*9-j)*8}px)"></span>`).join(''));});return s;},
 update(u){const k=clamp(u/2.4);return box('inset:0;background:#fff')+head(k<1?'Updating...':'Done')+box(`left:200px;top:280px;width:200px;height:200px;border-radius:120px;border:26px solid #E8EAF0;border-top-color:${k<1?'#2456E6':'#12A579'};transform:rotate(${k<1?u*360:0}deg)`)+
   box('left:60px;top:600px;width:480px;height:50px;border-radius:25px;background:#E8EAF0')+box(`left:60px;top:600px;width:${480*k}px;height:50px;border-radius:25px;background:${k<1?'#2456E6':'#12A579'}`)+box(`left:0;top:690px;width:600px;text-align:center;${F}font-size:70px`,Math.round(k*100)+'%');},
 settings(u){let s=box('inset:0;background:#F1F3F7')+head('Settings');['Suggestions','Notifications','Personalised ads','Data sharing'].forEach((t,i)=>{const on=1-ease((u-.5-i*.45)/.2);
   s+=box(`left:30px;top:${200+i*150}px;width:540px;height:124px;border-radius:30px;background:#fff`,box(`left:26px;top:40px;${F}font-size:32px`,t)+box(`right:24px;top:30px;width:120px;height:64px;border-radius:32px;background:${on>.5?'#12A579':'#C9CDD4'}`,box(`left:${6+on*56}px;top:6px;width:52px;height:52px;border-radius:30px;background:#fff`)));});return s;},
 battery(u){const v=Math.max(4,100-u*38),c=v<25?'#F0533D':'#12A579';return box('inset:0;background:#10131f')+head('Running out','#fff')+box('left:150px;top:230px;width:300px;height:520px;border-radius:44px;border:14px solid #fff')+box('left:250px;top:190px;width:100px;height:44px;border-radius:14px;background:#fff')+
   box(`left:184px;top:${264+452*(1-v/100)}px;width:232px;height:${452*v/100}px;border-radius:24px;background:${c}`)+box(`left:0;top:790px;width:600px;text-align:center;${F}color:${c};font-size:84px`,Math.round(v)+'%');},
};
function demoPlan(){
  const out=[]; let free=0;
  for(const w of S.words){const key=w.w.toLowerCase().replace(/[^a-z-]/g,'');
    const kind=Object.keys(TRIGGERS).find(k=>TRIGGERS[k].split(' ').includes(key));
    if(!kind||w.t0<free||(out.length&&out.at(-1).demo===kind&&w.t0-out.at(-1).t<9))continue;
    out.push({t:w.t0,d:3.4,demo:kind,label:key.toUpperCase()}); free=w.t0+3.6; if(out.length>=7)break;}
  return out;
}
function plan(){
  const P={cuts:[],screens:[]}; let last=0;
  for(const g of S.groups){const t=g[0].t0;if(t-last>=1.6){P.cuts.push(t);last=t;}}
  const demos=demoPlan(); P.screens=demos.slice();
  if(!S.shot){P.screens.forEach((s,i)=>s.i=i);return P;}
  const clean=w=>w.toLowerCase().replace(/[^a-z0-9]/g,''), names=S.shot.name.split(/\s+/).map(clean).filter(w=>w.length>2);
  // exactly when the product is named; if it rarely is, also the opening line and the middle
  const when=S.words.filter(w=>names.includes(clean(w.w).replace(/s$/,''))).map(w=>w.t0);
  for(const t of [...when,.5,S.duration*.45,S.duration*.75]){
    if(P.screens.length>=demos.length+3)break;
    const start=S.words.reduce((best,w)=>Math.abs(w.t0-t)<Math.abs(best-t)?w.t0:best,S.words[0].t0);
    if(P.screens.every(s=>Math.abs(s.t-start)>(s.demo?4:6))&&start<S.duration-3)P.screens.push({t:start,d:3.2});
  }
  P.screens.sort((a,b)=>a.t-b.t).forEach((s,i)=>s.i=i);
  return P;
}
function screen(t){
  const lead=.14, s=PLAN.screens.find(s=>t>=s.t-lead&&t<s.t+s.d); if(!s)return '';
  const u=t-(s.t-lead), k=clamp(u/s.d), enter=ease(u/.22), side=s.i%2?-1:1;
  const W=600,H=930, imgH=S.shot?S.shot.height*W/860:H, travel=Math.max(0,imgH-H);
  const from=travel*[0,.3,.55,.15][s.i%4], scroll=Math.min(travel,from+ease((k-.25)/.7)*Math.min(520,travel-from));
  const ry=side*lerp(34,9,ease(u/1.1))-side*k*14, rx=lerp(14,4,ease(u/.9)), zoom=lerp(.86,1,enter)+.07*ease((k-.55)/.45);
  const slab=Array.from({length:14},(_,i)=>`<div style="position:absolute;inset:-18px;border-radius:70px;background:#2b2f3a;transform:translateZ(${-i*3-2}px)"></div>`).join('');
  const phone=`<div style="position:absolute;left:${(1080-W)/2+side*70}px;top:75px;width:${W}px;height:${H}px;transform-style:preserve-3d;transform:translateY(${(1-enter)*160}px) rotateX(${rx}deg) rotateY(${ry}deg) scale(${zoom});opacity:${enter}">
    <div style="position:absolute;inset:-18px;border-radius:70px;box-shadow:${-side*60}px 70px 90px rgba(0,0,0,.35);transform:translateZ(-46px)"></div>${slab}
    <div style="position:absolute;inset:-18px;border-radius:70px;background:#17181C;transform:translateZ(0)"></div>
    <div style="position:absolute;inset:0;border-radius:54px;overflow:hidden;background:#fff;transform:translateZ(2px)">
      ${S.shot?`<img src="${S.shot.data}" style="width:${W}px;display:block;transform:translateY(${-scroll}px)">`:box('inset:0;background:#E8EEFF')}${s.demo?DEMOS[s.demo](Math.max(0,u-lead)):''}
      <div style="position:absolute;inset:0;background:linear-gradient(115deg,transparent 38%,rgba(255,255,255,.22) 48%,transparent 58%);transform:translateX(${lerp(-700,700,k)}px)"></div></div>
    <div style="position:absolute;left:50%;margin-left:-70px;top:14px;width:140px;height:34px;border-radius:20px;background:#17181C;transform:translateZ(5px)"></div>
    <div style="position:absolute;left:${side>0?-50:W-280}px;top:-66px;padding:14px 30px;border-radius:40px;background:#FFD100;border:6px solid #17181C;font:800 34px Body;white-space:nowrap;transform:translateZ(110px)">${esc(s.demo?s.label:S.shot.host)}</div></div>`;
  // the presenter stays in the shot and points at the screen
  const sc=S.scenes.findLast(x=>x.t0<=t)||S.scenes[0], a=Object.values(sc.A)[0], p=actorPose(sc,a,t); fury(p,t); talking(p,t);
  const hx=side>0?150:930; Object.assign(p,{x:hx,floor:FLOOR,face:side,lift:0,crouch:0,lean:side*14,walk:null,point:side>0?1:0,look:[side,-.4]});
  p.hands=[null,null]; p.hands[side>0?1:0]=[hx+side*230,FLOOR-430+Math.sin(u*9)*10];
  return `<div style="position:absolute;left:0;top:340px;width:1080px;height:1105px;overflow:hidden;perspective:1800px;background:radial-gradient(circle at 50% 45%,#dfe7ff,#8fa4ee)">${phone}</div>
    <svg width="1080" height="1920" style="position:absolute;left:0;top:0;pointer-events:none"><g transform="translate(${hx} 1440) scale(.82) translate(${-hx} ${-FLOOR})">${drawActor(p)}</g></svg>`;
}

const baseCamera=camera, baseCompile=window.compile;
window.compile=story=>{for(const sc of story.scenes){sc.edit=(sc.camera||[]).filter(c=>c.shot).sort((a,b)=>a.t-b.t);sc.camera=(sc.camera||[]).filter(c=>!c.shot);}
  const events=baseCompile(story);PLAN=plan();for(const sc of S.scenes)for(const c of sc.edit)if(c.sfx)events.push({t:c.t,sfx:c.sfx});for(const s of PLAN.screens)events.push({t:s.t-.3,sfx:'whoosh'});return events;};
// Hard cut between framings every phrase or two, with a slow push inside each shot.
camera=(sc,t)=>{
  const cut=sc.edit.findLast(c=>c.t<=t);
  if(cut){
    const since=t-cut.t, hx=sc.posA(Object.values(sc.A)[0],t), p=sc.P[cut.target];
    let x=540,y=860,z=1;
    if(cut.shot==='medium'){x=lerp(540,hx,.4);z=1.14;}
    else if(cut.shot==='host'){x=hx+150;y=FLOOR-400;z=1.32;}
    else if(cut.shot==='extreme'){x=hx+40;y=FLOOR-430;z=1.75;}
    else if(cut.shot==='prop'&&p){[x,y]=sc.posP(p,t);z=1.35;}
    z*=1+.05*clamp(since/2)+.05*(1-ease(since/.2));
    const half=540/(z*1.07);
    return [clamp(x,half-60,1140-half),y,z];
  }
  let [x,y,z]=baseCamera(sc,t);
  let n=-1;for(const c of PLAN.cuts){if(c>t)break;n++;}
  const since=t-(n<0?sc.t0:PLAN.cuts[n]), shot=(n+4)%4, hx=sc.posA(Object.values(sc.A)[0],t);
  if(shot===1){x=hx+170;y=FLOOR-400;z*=1.3;}
  else if(shot===2){const p=Object.values(sc.P).find(p=>p.showAt===null||t>=p.showAt);if(p){const [px,py]=sc.posP(p,t);x=lerp(x,px,.7);y=lerp(y,py,.5);}z*=1.2;}
  else if(shot===3){x=lerp(x,hx,.4);z*=1.1;}
  z*=1+.05*clamp(since/2)+.05*(1-ease(since/.2));
  const half=540/(z*1.07);
  return [clamp(x,half-30,1110-half),y,z];
};
window.draw=t=>{document.body.innerHTML=frame(t)+screen(t);};
