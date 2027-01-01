// Animates the redrawn pictures: parts assemble, then each keeps its own motion, on a tilting 3D card.
function drawing(layers,u,t){
  return layers.map((l,i)=>{
    const k=(u-i*.035)/.35;if(k<=0)return '';
    const e=back(k),w=Math.sin(t*6+i);let x=0,y=0,r=0,s=1,o=1;
    if(l.anim==='drop')y=-(1-e)*500;else if(l.anim==='slideL')x=-(1-e)*800;else if(l.anim==='slideR')x=(1-e)*800;else s=Math.max(0,e);
    if(k>1){if(l.anim==='spin')r=t*300;else if(l.anim==='swing')r=w*8;else if(l.anim==='float')y+=w*14;else if(l.anim==='pulse')s*=1+.07*w;
      else if(l.anim==='blink')o=Math.sin(t*9+i)>-.6?1:.25;else if(l.anim==='press')s*=1-.1*Math.max(0,Math.sin(u*3.2-i))**8;}
    const text=l.text.map(q=>T(q.x,q.y,q.s,q.size,q.color)).join('');
    return `<g opacity="${o}" transform="translate(${x+l.cx} ${y+l.cy}) rotate(${r}) scale(${s}) translate(${-l.cx} ${-l.cy})"><g stroke-linejoin="round" stroke-linecap="round">${l.svg}</g>${text}</g>`;}).join('');
}
const prevPlan=plan,prevScreen=screen;
plan=()=>{
  const P=prevPlan();if(!S.art||!S.art.length)return P;
  const taken=[];for(const a of S.art.map((a,i)=>({t:Math.max(.2,a.t),d:3.4,art:i})).sort((a,b)=>a.t-b.t)){
    if(taken.length)a.t=Math.max(a.t,taken.at(-1).t+taken.at(-1).d+.2);taken.push(a);}
  P.screens=P.screens.filter(s=>taken.every(m=>s.t+s.d<=m.t-.2||s.t>=m.t+m.d)).concat(taken).sort((a,b)=>a.t-b.t);
  P.screens.forEach((s,i)=>s.i=i);return P;
};
screen=t=>{
  const s=PLAN.screens.find(s=>t>=s.t-.14&&t<s.t+s.d);if(!s||s.art===undefined)return prevScreen(t);
  const a=S.art[s.art],u=t-(s.t-.14),side=s.i%2?-1:1,zoom=lerp(.82,1,ease(u/.4))+.1*ease((u-1.8)/1.4);
  const sc=S.scenes.findLast(x=>x.t0<=t)||S.scenes[0],p=actorPose(sc,Object.values(sc.A)[0],t);fury(p,t);talking(p,t);
  const hx=side>0?150:930;Object.assign(p,{x:hx,floor:FLOOR,face:side,lift:0,crouch:0,lean:side*14,walk:null,point:side>0?1:0,look:[side,-.4]});
  p.hands=[null,null];p.hands[side>0?1:0]=[hx+side*230,FLOOR-420];
  return `<div style="position:absolute;left:0;top:340px;width:1080px;height:1105px;overflow:hidden;perspective:1600px;background:radial-gradient(circle at 50% 45%,#fff,#FFE98A)">
    <svg width="1000" height="1000" viewBox="-520 -520 1040 1040" style="position:absolute;left:40px;top:20px;overflow:visible;transform:rotateY(${side*lerp(32,4,ease(u/1))-side*u*3}deg) rotateX(${lerp(12,2,ease(u/.8))}deg) scale(${zoom});filter:drop-shadow(${-side*18}px 26px 0 rgba(23,24,28,.18))">${drawing(a.layers,u,t)}</svg>
    <svg width="1080" height="1105" viewBox="0 340 1080 1105" style="position:absolute;left:0;top:0"><g transform="translate(${hx} 1435) scale(.62) translate(${-hx} ${-FLOOR})">${drawActor(p)}</g></svg></div>`;
};
window.sketch=layers=>{document.body.innerHTML=`<div style="width:1080px;height:1080px;background:#fff"><svg width="1080" height="1080" viewBox="-520 -520 1040 1040">${drawing(layers,9,0)}</svg></div>`;};
