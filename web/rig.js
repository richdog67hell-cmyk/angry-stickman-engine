// Jointed cartoon presenter. Pure functions: pose in, SVG out. Arms and legs use 2-bone IK.
const INK='#17181C', SKIN='#FFFFFF', YELLOW='#FFD100', RED='#F0533D', BLUE='#2456E6', MINT='#12A579';
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const lerp=(a,b,k)=>a+(b-a)*k;
const ease=k=>{k=clamp(k);return k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2;};
const back=k=>{k=clamp(k);const c=1.7;return 1+(c+1)*Math.pow(k-1,3)+c*Math.pow(k-1,2);};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ARM=[112,112], LEG=[98,98], REACH=ARM[0]+ARM[1];

function ik(sx,sy,tx,ty,a,b,bend){
  let dx=tx-sx,dy=ty-sy,d=Math.hypot(dx,dy)||1;
  const dd=clamp(d,Math.abs(a-b)+1,a+b-.5); tx=sx+dx/d*dd; ty=sy+dy/d*dd;
  const ang=Math.atan2(ty-sy,tx-sx)+bend*Math.acos(clamp((a*a+dd*dd-b*b)/(2*a*dd),-1,1));
  return {j:[sx+Math.cos(ang)*a,sy+Math.sin(ang)*a],e:[tx,ty]};
}
const limb=(s,m,e,w,c=INK)=>`<path d="M${s} L${m} L${e}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;

function face(p){
  const E={ // brow inner dy, brow outer dy, eye ry, resting mouth curve
    neutral:[0,0,11,6], happy:[-6,-4,10,18], angry:[14,-8,9,-10], shocked:[-18,-16,16,0],
    confused:[-14,6,11,-4], smug:[4,-6,6,12], sad:[-12,6,9,-14], think:[-10,2,9,0]}[p.emotion||'neutral'];
  const lx=p.look[0]*7, ly=p.look[1]*6; let s='';
  for(const side of [-1,1]){
    const x=side*27;
    s+= p.blink ? `<path d="M${x-11} -4h22" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>`
      : `<ellipse cx="${x+lx}" cy="${-4+ly}" rx="8" ry="${E[2]}" fill="${INK}"/><circle cx="${x+lx+3}" cy="${-8+ly}" r="2.6" fill="#fff"/>`;
    const by=p.emotion==='confused'&&side>0?-10:0;
    s+=`<path d="M${side*11} ${-31+E[0]+by} L${side*43} ${-31+E[1]+by}" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>`;
  }
  const o=p.mouth.open, v=p.mouth.shape, y=33;
  if(o<.12) s+=`<path d="M-19 ${y} Q0 ${y+E[3]} 19 ${y}" fill="none" stroke="${INK}" stroke-width="7" stroke-linecap="round"/>`;
  else{
    const w=v==='round'?14:v==='wide'?27:21, h=(v==='round'?22:v==='wide'?13:19)*o+4;
    s+=`<ellipse cx="0" cy="${y+3}" rx="${w}" ry="${h}" fill="${INK}"/>`;
    if(h>12) s+=`<ellipse cx="0" cy="${y+3+h*.55}" rx="${w*.55}" ry="${h*.3}" fill="${RED}"/>`;
  }
  if(p.emotion==='shocked') s+=`<path d="M62 -46q12 18 0 26q-12-8 0-26" fill="${BLUE}"/>`;
  if(p.emotion==='angry') s+=`<path d="M46 -62l12 12m0-12l-12 12" stroke="${RED}" stroke-width="7" stroke-linecap="round"/>`;
  return s;
}

// p: {x,floor,face(±1),lift,crouch,lean,walk(phase|null),run,hands:[[x,y]|null,[x,y]|null],point,emotion,mouth,look,blink,headTilt,color,breath}
function drawActor(p){
  const hipY=p.floor-192+p.crouch-p.lift, hipX=p.x;
  const lean=p.lean, shY=hipY-132+p.breath, shX=hipX+lean;
  const headX=shX+lean*.35, headY=shY-98;
  let s=`<ellipse cx="${p.x}" cy="${p.floor+10}" rx="${92-Math.min(40,p.lift*.3)}" ry="13" fill="#17181C" opacity=".12"/>`;
  const feet=[-1,1].map(side=>{
    let fx=p.x+side*42, fy=p.floor-p.lift;
    if(p.walk!==null){const c=p.walk+(side>0?Math.PI:0); fx=p.x+side*14+Math.sin(c)*(p.run?92:58)*p.face; fy-=Math.max(0,Math.cos(c))*(p.run?64:32);}
    return [fx,fy];
  });
  for(const [i,f] of feet.entries()){
    const side=i?1:-1, k=ik(hipX+side*20,hipY,f[0],f[1],LEG[0],LEG[1],-p.face*(p.walk!==null?1:side*p.face));
    s+=limb([hipX+side*20,hipY],k.j,k.e,25)+`<ellipse cx="${k.e[0]+p.face*14}" cy="${k.e[1]}" rx="33" ry="15" fill="${INK}"/>`;
  }
  const arms=[-1,1].map((side,i)=>{
    const sx=shX+side*46, sy=shY+14;
    let t=p.hands[i];
    if(!t){const sw=p.walk!==null?Math.sin(p.walk+(side>0?0:Math.PI))*70*p.face:0; t=[sx+side*38+sw,sy+188];}
    const bend = (t[1]<sy-10? -side : side)*-1;
    const k=ik(sx,sy,t[0],t[1],ARM[0],ARM[1],bend); return {s:[sx,sy],...k};
  });
  const hand=(a,i)=>{
    let h=`<circle cx="${a.e[0]}" cy="${a.e[1]}" r="19" fill="${SKIN}" stroke="${INK}" stroke-width="7"/>`;
    if(p.point===i){const d=Math.atan2(a.e[1]-a.j[1],a.e[0]-a.j[0]);
      h+=limb([a.e[0]+Math.cos(d)*8,a.e[1]+Math.sin(d)*8],[a.e[0]+Math.cos(d)*24,a.e[1]+Math.sin(d)*24],[a.e[0]+Math.cos(d)*40,a.e[1]+Math.sin(d)*40],13);}
    return h;
  };
  s+=`<path d="M${shX-56} ${shY+4} Q${shX} ${shY-30} ${shX+56} ${shY+4} L${hipX+46} ${hipY+14} Q${hipX} ${hipY+30} ${hipX-46} ${hipY+14}Z" fill="${p.color}" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>`;
  s+=`<path d="M${shX-12} ${shY+2}l-3 46M${shX+12} ${shY+2}l3 46" stroke="#fff" stroke-width="5" stroke-linecap="round"/>`;
  for(const [i,a] of arms.entries()) s+=limb(a.s,a.j,a.e,33,INK)+limb(a.s,a.j,[lerp(a.j[0],a.e[0],.55),lerp(a.j[1],a.e[1],.55)],19,p.color)+hand(a,i);
  const red=Math.round(190*(p.headRed||0)),headFill=`rgb(255,${Math.max(65,255-red)},${Math.max(65,255-red)})`,hs=p.headScale||1;\n  s+=`<g transform="translate(${headX+(p.shake||0)} ${headY}) rotate(${p.headTilt}) scale(${hs})"><circle r="84" fill="${headFill}" stroke="${INK}" stroke-width="10"/>
   <path d="M-52-66q14-46 52-24q8-30 40 0q-22-6-30 10q-30-6-62 14z" fill="${INK}"/><g transform="translate(${p.face*8} 2)">${face(p)}</g></g>`;
  return s;
}
