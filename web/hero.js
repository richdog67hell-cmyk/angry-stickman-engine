// Real 3D hero objects (Three.js), chosen by what the story is about.
const KINDS={laptop:'laptop laptops macbook chromebook pc computer computers windows desktop',gpu:'gpu gpus graphics nvidia geforce rtx radeon',
  robot:'robot robots humanoid humanoids robotics',phone:'phone phones smartphone iphone android app apps whatsapp'};
const kindOf=w=>{const k=w.toLowerCase().replace(/[^a-z]/g,'');return Object.keys(KINDS).find(n=>KINDS[n].split(' ').includes(k));};
let GL=null;
const mat=(color,o={})=>new THREE.MeshStandardMaterial({color,roughness:.38,metalness:.35,...o});
const glow=color=>new THREE.MeshBasicMaterial({color});
function add(parent,geo,m,x=0,y=0,z=0){const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);parent.add(o);return o;}
function slab(w,h,d,r){const s=new THREE.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);
  s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);
  const g=new THREE.ExtrudeGeometry(s,{depth:d,bevelEnabled:true,bevelSize:.03,bevelThickness:.03,bevelSegments:3});g.translate(0,0,-d/2);return g;}
const ball=r=>new THREE.SphereGeometry(r,32,20), tube=(r,h)=>new THREE.CylinderGeometry(r,r,h,32);
function screenTexture(shot){
  const c=document.createElement('canvas');c.width=1024;c.height=640;const g=c.getContext('2d');
  const tx=new THREE.CanvasTexture(c);tx.encoding=THREE.sRGBEncoding;
  tx.paint=(scroll)=>{g.fillStyle='#E8EEFF';g.fillRect(0,0,c.width,c.height);
    if(shot){const h=shot.img.height*c.width/shot.img.width;g.drawImage(shot.img,0,-Math.min(scroll,Math.max(0,h-c.height)),c.width,h);}
    else{['#2456E6','#FFFFFF','#FFFFFF','#FFFFFF'].forEach((col,i)=>{g.fillStyle=col;g.fillRect(40,40+i*145,944,115);});}
    tx.needsUpdate=true;};
  return tx;
}
const BUILD={
 laptop(shot){const root=new THREE.Group(),alu=mat('#c3c9d6',{metalness:.7}),dark=mat('#1b1e27');
   const base=new THREE.Group();root.add(base);add(base,slab(4,2.7,.14,.18),alu).rotation.x=-Math.PI/2;
   const keys=[];for(let r=0;r<5;r++)for(let c=0;c<13;c++)keys.push(add(base,new THREE.BoxGeometry(.22,.06,.2),dark,-1.62+c*.27,.12,-.95+r*.26));
   add(base,new THREE.BoxGeometry(1.25,.02,.7),mat('#aab1c2'),0,.11,.8);
   const lid=new THREE.Group();lid.position.set(0,.12,-1.33);root.add(lid);add(lid,slab(4,2.6,.08,.18),alu,0,1.3,0);
   const tx=screenTexture(shot);add(lid,new THREE.PlaneGeometry(3.74,2.34),new THREE.MeshBasicMaterial({map:tx}),0,1.3,.085);
   root.position.y=-.9;
   return {root,y:.35,step(u){lid.rotation.x=lerp(1.5,-.2,back(u/.8));keys.forEach((k,i)=>k.position.y=.12-(Math.floor(u*16)*7%keys.length===i?.035:0));tx.paint(Math.max(0,u-1)*220);}};},
 phone(shot){const root=new THREE.Group();add(root,slab(1.9,3.9,.2,.3),mat('#23262f',{metalness:.8,roughness:.25}));
   const tx=screenTexture(shot);tx.repeat.set(.32,1);tx.offset.set(.34,0);add(root,new THREE.PlaneGeometry(1.74,3.7),new THREE.MeshBasicMaterial({map:tx}),0,0,.14);
   add(root,slab(.55,.14,.02,.07),mat('#000000'),0,1.7,.16);add(root,new THREE.BoxGeometry(.08,.5,.1),mat('#8b92a5'),1,.5,0);
   const back2=add(root,slab(.9,.9,.1,.2),mat('#3a3f4d'),-.35,1.35,-.18);for(const [x,y] of [[-.18,.18],[.18,.18],[-.18,-.18]])add(back2,ball(.15),mat('#05070c',{metalness:1,roughness:.08}),x,y,-.08);
   return {root,y:0,spin:true,step(u){tx.paint(Math.max(0,u-.8)*120);}};},
 gpu(){const root=new THREE.Group(),shroud=mat('#262a35',{metalness:.6}),silver=mat('#b9c0cf',{metalness:.9,roughness:.25}),gold=mat('#e8b53c',{metalness:1,roughness:.3});
   add(root,new THREE.BoxGeometry(4.5,1.9,.07),mat('#0f5c3c'),0,0,-.33);
   for(let i=0;i<34;i++)add(root,new THREE.BoxGeometry(.035,1.78,.4),silver,-2.1+i*.127,0,-.08);
   add(root,slab(4.4,1.82,.2,.25),shroud,0,0,.2);
   const fans=[-1.42,0,1.42].map(x=>{add(root,new THREE.TorusGeometry(.66,.07,12,48),silver,x,0,.34);add(root,new THREE.CircleGeometry(.65,48),mat('#0a0c12'),x,0,.335);
     const f=new THREE.Group();f.position.set(x,0,.4);root.add(f);for(let i=0;i<9;i++){const arm=new THREE.Group();arm.rotation.z=i/9*6.283;f.add(arm);const b=add(arm,slab(.44,.2,.02,.08),mat('#454b5c'),.36,0,0);b.rotation.x=.45;}
     add(f,tube(.17,.1),gold,0,0,.04).rotation.x=Math.PI/2;return f;});
   for(let i=0;i<26;i++)if(i!==7)add(root,new THREE.BoxGeometry(.065,.28,.04),gold,-1.5+i*.095,-1.08,-.33);
   add(root,new THREE.BoxGeometry(.1,2.25,.75),silver,-2.32,.08,0);for(let i=0;i<3;i++)add(root,new THREE.BoxGeometry(.06,.4,.3),mat('#0a0c12'),-2.39,.6-i*.55,0);
   const led=add(root,new THREE.BoxGeometry(3.2,.08,.06),glow('#00e5ff'),.2,.98,.22);
   root.scale.setScalar(.92);
   return {root,y:0,step(u,t){fans.forEach(f=>f.rotation.z=-t*13);led.material.color.setHSL((t*.25)%1,1,.55);}};},
 robot(){const root=new THREE.Group(),white=mat('#eef1f8',{roughness:.25}),joint=mat('#3a4050',{metalness:.8}),cyan=glow('#52f2ff'),accent=mat('#2456E6');
   add(root,slab(1.35,1.35,.72,.38),white,0,0,0);add(root,new THREE.TorusGeometry(.28,.06,12,40),accent,0,.12,.41);const core=add(root,ball(.18),glow('#FFD100'),0,.12,.36);
   add(root,tube(.38,.3),joint,0,-.82,0);add(root,slab(1,.38,.55,.16),white,0,-1.1,0);add(root,tube(.17,.28),joint,0,.8,0);
   const head=new THREE.Group();head.position.y=1.4;root.add(head);add(head,slab(1.45,1.02,.8,.42),white);add(head,slab(1.18,.68,.06,.3),mat('#0b0e16',{metalness:.9,roughness:.1}),0,0,.43);
   const eyes=[-.27,.27].map(x=>add(head,ball(.13),cyan,x,.06,.48));add(head,new THREE.TorusGeometry(.16,.028,8,24,Math.PI),cyan,0,-.1,.49).rotation.z=Math.PI;
   for(const s of [-1,1]){add(head,tube(.22,.18),accent,s*.82,0,0).rotation.z=Math.PI/2;}
   add(head,tube(.035,.4),joint,0,.72,0);const tip=add(head,ball(.11),glow('#F0533D'),0,.97,0);
   const arms=[-1,1].map(s=>{const a=new THREE.Group();a.position.set(s*.86,.42,0);root.add(a);add(a,ball(.23),joint);add(a,tube(.15,.62),white,0,-.4,0);add(a,ball(.16),joint,0,-.75,0);
     const e=new THREE.Group();e.position.y=-.75;a.add(e);add(e,tube(.17,.56),white,0,-.36,0);add(e,ball(.17),joint,0,-.72,0);for(const f of [-.1,.1])add(e,slab(.09,.34,.12,.04),joint,f,-.96,0);return {a,e,s};});
   for(const s of [-1,1]){add(root,ball(.19),joint,s*.34,-1.35,0);add(root,tube(.17,.62),white,s*.34,-1.72,0);add(root,slab(.46,.22,.66,.09),joint,s*.34,-2.1,.1);}
   root.position.y=.2;
   return {root,y:.15,step(u,t){head.rotation.y=Math.sin(t*1.8)*.35;head.rotation.z=Math.sin(t*1.1)*.07;const blink=(t%2.8)<.12?.1:1;eyes.forEach(e=>e.scale.y=blink);
     tip.scale.setScalar(1+.25*Math.sin(t*9));core.scale.setScalar(1+.18*Math.sin(t*6));
     arms.forEach(({a,e,s})=>{const wave=s>0?ease(u/.5):0;a.rotation.z=s*(.16+wave*2.1);e.rotation.z=s*wave*(.7+Math.sin(t*11)*.45);});}};},
};
function setup(){
  const r=new THREE.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});r.setSize(1080,1105);r.outputEncoding=THREE.sRGBEncoding;
  const cam=new THREE.PerspectiveCamera(34,1080/1105,.1,60),scene=new THREE.Scene();
  scene.add(new THREE.HemisphereLight('#ffffff','#59648c',.85));
  for(const [c,i,x,y,z] of [['#ffffff',.9,3,5,6],['#8fb4ff',.8,-6,2,-2],['#ffd9a0',.45,5,-3,2]]){const l=new THREE.DirectionalLight(c,i);l.position.set(x,y,z);scene.add(l);}
  GL={r,cam,scene,models:{}};
}
const basePlan=plan, baseScreen=screen;
plan=()=>{
  const P=basePlan(), count={};
  for(const w of S.words){const k=kindOf(w.w);if(k)count[k]=(count[k]||0)+1;}
  const main=Object.keys(count).sort((a,b)=>count[b]-count[a])[0]||null;
  for(const w of S.words){const k=kindOf(w.w);if(!k||w.t0<.3)continue;
    if(P.screens.every(s=>w.t0>s.t+s.d+.6||w.t0+3<s.t-.6))P.screens.push({t:w.t0,d:3,model:k});if(P.screens.length>=9)break;}
  P.screens.sort((a,b)=>a.t-b.t).forEach((s,i)=>{s.i=i;s.main=main;if(!s.demo&&!s.model)s.model=main;});
  return P;
};
screen=t=>{
  const lead=.14,s=PLAN.screens.find(s=>t>=s.t-lead&&t<s.t+s.d);if(!s)return '';
  if(s.demo){const html=baseScreen(t);return s.main&&s.main!=='phone'?html.replace(/border-radius:70px;background:#17181C/g,'border-radius:70px;background:transparent').replace(/background:#2b2f3a/g,'background:transparent'):html;}
  if(!s.model)return baseScreen(t);
  return `<div id="hero" style="position:absolute;left:0;top:340px;width:1080px;height:1105px;background:radial-gradient(circle at 50% 42%,#f4f7ff,#7f97ee)"></div>`;
};
const drawNow=window.draw;
window.draw=t=>{
  drawNow(t);const box=document.getElementById('hero');if(!box)return;
  const s=PLAN.screens.find(s=>t>=s.t-.14&&t<s.t+s.d),u=t-(s.t-.14);if(!GL)setup();
  const key=s.model, m=GL.models[key]||(GL.models[key]=BUILD[key](S.shot&&S.shotImage?{img:S.shotImage}:null));
  GL.scene.children.filter(c=>c.userData.hero).forEach(c=>GL.scene.remove(c));m.root.userData.hero=true;GL.scene.add(m.root);
  m.step(u,t);const side=s.i%2?-1:1;
  m.root.rotation.y=side*lerp(1.3,.4,ease(u/.9))-side*u*.22;m.root.rotation.x=key==='laptop'?.12:.08;
  const dist=lerp(13,key==='laptop'?9.6:key==='gpu'?10.2:key==='robot'?9.6:8.6,ease(u/.6))-ease((u-1.6)/1.2)*1.2;
  GL.cam.position.set(0,(key==='laptop'?2:.5),dist);GL.cam.lookAt(0,m.y-.1,0);
  GL.r.render(GL.scene,GL.cam);box.appendChild(GL.r.domElement);
  // the presenter stays in the shot, pointing at the object
  const sc=S.scenes.findLast(x=>x.t0<=t)||S.scenes[0],p=actorPose(sc,Object.values(sc.A)[0],t);fury(p,t);talking(p,t);
  const hx=side>0?150:930;Object.assign(p,{x:hx,floor:FLOOR,face:side,lift:0,crouch:0,lean:side*14,walk:null,point:side>0?1:0,look:[side,-.4]});
  p.hands=[null,null];p.hands[side>0?1:0]=[hx+side*230,FLOOR-420];
  box.insertAdjacentHTML('beforeend',`<svg width="1080" height="1105" viewBox="0 340 1080 1105" style="position:absolute;left:0;top:0"><g transform="translate(${hx} 1435) scale(.62) translate(${-hx} ${-FLOOR})">${drawActor(p)}</g></svg>`);
};
const compileFx=window.compile;
window.compile=story=>{const events=compileFx(story);for(const s of PLAN.screens)if(s.model&&!s.demo)events.push({t:s.t,sfx:'boom'});
  if(story.shot){S.shotImage=new Image();S.shotImage.src=story.shot.data;}return events;};

// ---- Objects designed at run time from a parts list ----
function geometry(p){
  const [a,b,c]=p.size;
  if(p.shape==='box'){const r=Math.min(p.round,a/2.2,b/2.2);return r>.02?slab(a,b,c,r):new THREE.BoxGeometry(a,b,c);}
  if(p.shape==='sphere')return ball(a);
  if(p.shape==='cylinder')return new THREE.CylinderGeometry(a,b,c,36);
  if(p.shape==='cone')return new THREE.ConeGeometry(a,b,36);
  if(p.shape==='torus')return new THREE.TorusGeometry(a,b,14,48);
  if(p.shape==='capsule')return new THREE.CapsuleGeometry(a,b,8,20);
  if(p.shape==='lathe')return new THREE.LatheGeometry(p.points.map(([x,y])=>new THREE.Vector2(Math.max(0,x),y)),48);
  const s=new THREE.Shape(p.points.map(([x,y])=>new THREE.Vector2(x,y)));
  const g=new THREE.ExtrudeGeometry(s,{depth:p.depth,bevelEnabled:true,bevelSize:.02,bevelThickness:.02,bevelSegments:2});g.translate(0,0,-p.depth/2);return g;
}
function assemble(parts,parent,moving){
  const rad=v=>v*Math.PI/180;
  for(const p of parts){
    const holder=new THREE.Group();holder.position.set(...p.pos);parent.add(holder);
    const m=p.shape==='group'?null:(p.glow?new THREE.MeshBasicMaterial({color:p.color}):mat(p.color,{metalness:p.metal,roughness:p.rough,transparent:p.opacity<1,opacity:p.opacity,side:THREE.DoubleSide}));
    const geo=m&&geometry(p);
    for(let i=0;i<p.count;i++){
      const slot=new THREE.Group();holder.add(slot);
      if(p.around)slot.rotation[p.around]=i/p.count*Math.PI*2;else slot.position.set(p.step[0]*i,p.step[1]*i,p.step[2]*i);
      const o=m?new THREE.Mesh(geo,m):new THREE.Group();o.rotation.set(...p.rot.map(rad));slot.add(o);
      if(p.shape==='group')assemble(p.children,o,moving);
    }
    if(p.anim)moving.push({o:holder,a:p.anim,home:holder.position.clone()});
  }
}
function custom(spec){
  const root=new THREE.Group(),inner=new THREE.Group(),moving=[];root.add(inner);assemble(spec.parts,inner,moving);
  const box=new THREE.Box3().setFromObject(inner),size=box.getSize(new THREE.Vector3()),mid=box.getCenter(new THREE.Vector3());
  inner.position.sub(mid);root.scale.setScalar(4/Math.max(size.x,size.y,size.z,.1));
  return {root,y:0,step(u,t){for(const {o,a,home} of moving){const w=Math.sin(t*a.speed*5),k=a.axis;
    if(a.type==='spin')o.rotation[k]=t*a.speed*6.283;else if(a.type==='swing')o.rotation[k]=w*a.amount*Math.PI/180;
    else if(a.type==='open')o.rotation[k]=ease(u/1.1)*a.amount*Math.PI/180;else if(a.type==='bob')o.position.y=home.y+w*Math.min(a.amount,30)/100;
    else if(a.type==='slide')o.position[k]=home[k]+w*Math.min(a.amount,100)/100;else if(a.type==='pulse')o.scale.setScalar(1+.15*w);
    else if(a.type==='blink')o.visible=w>-.75;}}};
}
const fixedPlan=plan;
plan=()=>{
  const P=fixedPlan();if(!S.objects||!S.objects.length)return P;
  // designed objects win over everything they overlap
  const mine=S.objects.map((o,i)=>({t:o.t,d:3.4,model:'x'+i,main:'x0'}));
  const taken=[];for(const m of mine.sort((a,b)=>a.t-b.t))if(!taken.length||m.t>=taken.at(-1).t+taken.at(-1).d)taken.push(m);
  P.screens=P.screens.filter(s=>taken.every(m=>s.t+s.d<=m.t-.2||s.t>=m.t+m.d)).concat(taken).sort((a,b)=>a.t-b.t);
  P.screens.forEach((s,i)=>s.i=i);return P;
};
const compileHero=window.compile;
window.compile=story=>{(story.objects||[]).forEach((o,i)=>BUILD['x'+i]=()=>custom(o.spec));return compileHero(story);};
window.preview=spec=>{
  if(!GL)setup();const m=custom(spec);m.root.rotation.set(.22,.6,0);m.step(1.2,.4);
  const hold=new THREE.Group();hold.add(m.root);GL.scene.add(hold);GL.cam.position.set(0,1,10);GL.cam.lookAt(0,0,0);GL.r.render(GL.scene,GL.cam);
  const url=GL.r.domElement.toDataURL('image/png');GL.scene.remove(hold);
  document.body.innerHTML=`<div style="width:1080px;height:1105px;background:#aebcf0"><img src="${url}"></div>`;
};
