// Phrase-level punch cuts, plus the real product screen on an animated 3D phone.
let PLAN=null;
function plan(){
  const P={cuts:[],screens:[]}; let last=0;
  for(const g of S.groups){const t=g[0].t0;if(t-last>=1.6){P.cuts.push(t);last=t;}}
  if(!S.shot)return P;
  const clean=w=>w.toLowerCase().replace(/[^a-z0-9]/g,''), names=S.shot.name.split(/\s+/).map(clean).filter(w=>w.length>2);
  // exactly when the product is named; if it rarely is, also the opening line and the middle
  const when=S.words.filter(w=>names.includes(clean(w.w).replace(/s$/,''))).map(w=>w.t0);
  for(const t of [...when,.5,S.duration*.45,S.duration*.75]){
    if(P.screens.length>=4)break;
    const start=S.words.reduce((best,w)=>Math.abs(w.t0-t)<Math.abs(best-t)?w.t0:best,S.words[0].t0);
    if(P.screens.every(s=>Math.abs(s.t-start)>6)&&start<S.duration-3)P.screens.push({t:start,d:3.2});
  }
  P.screens.sort((a,b)=>a.t-b.t).forEach((s,i)=>s.i=i);
  return P;
}
function screen(t){
  const lead=.14, s=PLAN.screens.find(s=>t>=s.t-lead&&t<s.t+s.d); if(!s)return '';
  const u=t-(s.t-lead), k=clamp(u/s.d), enter=ease(u/.22), side=s.i%2?-1:1;
  const W=600,H=930, imgH=S.shot.height*W/860, travel=Math.max(0,imgH-H);
  const from=travel*[0,.3,.55,.15][s.i%4], scroll=Math.min(travel,from+ease((k-.25)/.7)*Math.min(520,travel-from));
  const ry=side*lerp(34,9,ease(u/1.1))-side*k*14, rx=lerp(14,4,ease(u/.9)), zoom=lerp(.86,1,enter)+.07*ease((k-.55)/.45);
  const slab=Array.from({length:14},(_,i)=>`<div style="position:absolute;inset:-18px;border-radius:70px;background:#2b2f3a;transform:translateZ(${-i*3-2}px)"></div>`).join('');
  const phone=`<div style="position:absolute;left:${(1080-W)/2+side*70}px;top:75px;width:${W}px;height:${H}px;transform-style:preserve-3d;transform:translateY(${(1-enter)*160}px) rotateX(${rx}deg) rotateY(${ry}deg) scale(${zoom});opacity:${enter}">
    <div style="position:absolute;inset:-18px;border-radius:70px;box-shadow:${-side*60}px 70px 90px rgba(0,0,0,.35);transform:translateZ(-46px)"></div>${slab}
    <div style="position:absolute;inset:-18px;border-radius:70px;background:#17181C;transform:translateZ(0)"></div>
    <div style="position:absolute;inset:0;border-radius:54px;overflow:hidden;background:#fff;transform:translateZ(2px)">
      <img src="${S.shot.data}" style="width:${W}px;display:block;transform:translateY(${-scroll}px)">
      <div style="position:absolute;inset:0;background:linear-gradient(115deg,transparent 38%,rgba(255,255,255,.22) 48%,transparent 58%);transform:translateX(${lerp(-700,700,k)}px)"></div></div>
    <div style="position:absolute;left:50%;margin-left:-70px;top:14px;width:140px;height:34px;border-radius:20px;background:#17181C;transform:translateZ(5px)"></div>
    <div style="position:absolute;left:${side>0?-50:W-280}px;top:-26px;padding:14px 30px;border-radius:40px;background:#FFD100;border:6px solid #17181C;font:800 34px Body;white-space:nowrap;transform:translateZ(110px)">${esc(S.shot.host)}</div></div>`;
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
