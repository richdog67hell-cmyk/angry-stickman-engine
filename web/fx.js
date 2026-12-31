// Extra visual energy on top of the choreography: punch-in cuts, 3D artwork pop-ins and full-screen cutaways.
// Artwork: Microsoft Fluent Emoji (MIT licence).
const ICON_WORDS={ 'Mobile phone':'phone phones app apps iphone android whatsapp call', 'Money bag':'money price prices pay paid cost salary rupees dollars cash bank free',
 'Briefcase':'job jobs work office company boss hire', 'Locked':'privacy private password secure security lock', 'Police car light':'warning scam scams danger risk alert fraud',
 'Robot':'ai robot bot chatbot machine', 'Fire':'huge massive insane crazy wild hot', 'Eyes':'watch watching see look check spying', 'Brain':'think brain smart learn learns',
 'Graduation cap':'student students school college exam study', 'Camera':'camera photo photos picture video videos', 'Globe with meridians':'internet world online web google',
 'Alarm clock':'now today time soon minutes second', 'Shield':'safe safety protect protection', 'Magnifying glass tilted left':'search find verify truth',
 'Laptop':'computer laptop software', 'Speech balloon':'chat message messages say says question answer', 'Red question mark':'why how what', 'Cross mark':'wrong never no ban banned fake',
 'Rocket':'new launch launched launches faster fast', 'Battery':'battery charge power', 'Automobile':'car cars drive driving', 'Red heart':'health love doctor' };
const RAGE_ICONS=['Angry face','Collision','Exploding head','Fire'];
const BURSTS=['#FFD100','#F0533D','#2456E6','#12A579','#8B5CF6'];
const iconFor=w=>{const k=w.toLowerCase().replace(/[^a-z]/g,'');return Object.keys(ICON_WORDS).find(n=>ICON_WORDS[n].split(' ').includes(k));};
let PLAN=null;

function plan(){
  const P={cuts:[],pops:[],full:[]};
  let last=0,lastFull=-3,lastPop=-3,n=0;
  for(const g of S.groups){const t=g[0].t0;if(t-last>=1.3){P.cuts.push(t);last=t;}}
  for(const w of S.words){
    const t=w.t0; if(t<1)continue;
    let name=iconFor(w.w); const loud=w.rage===2||/!/.test(w.w);
    if(t-lastFull>=6&&(name||loud)){ name=name||RAGE_ICONS[n%4]; P.full.push({t,name,word:w.w.replace(/[^\w'%$-]/g,''),i:n++}); lastFull=t; lastPop=t; }
    else if(name&&t-lastPop>=2.2){P.pops.push({t,name,i:n++});lastPop=t;}
  }
  return P;
}
const img=(name,x,y,s,rot=0)=>window.ICONS&&window.ICONS[name]?`<image href="${window.ICONS[name]}" x="${-s/2}" y="${-s/2}" width="${s}" height="${s}" transform="translate(${x} ${y}) rotate(${rot})"/>`:'';

function burst(t,f){
  const k=(t-f.t)/1.05; if(k<0||k>=1||!window.ICONS||!window.ICONS[f.name])return '';
  const col=BURSTS[f.i%BURSTS.length]; let s=`<rect width="1080" height="1920" fill="${col}"/>`;
  for(let i=0;i<16;i++){const a=i/16*6.283+t*.7,b=a+.17;s+=`<path d="M540 860L${540+Math.cos(a)*1800} ${860+Math.sin(a)*1800}L${540+Math.cos(b)*1800} ${860+Math.sin(b)*1800}Z" fill="#fff" opacity=".18"/>`;}
  const z=back(k*4)*(1+k*.22), shake=k<.35?Math.sin(t*80)*18*(1-k/.35):0;
  s+=`<g transform="translate(${540+shake} 820) scale(${z})">${img(f.name,0,0,640,Math.sin(t*9)*5)}</g>`;
  const size=Math.min(210,980/(f.word.length*.52));
  s+=`<g transform="translate(540 1290) rotate(-4) scale(${back(k*3.5)})"><text text-anchor="middle" font-family="Display" font-size="${size}" fill="#fff" stroke="#17181C" stroke-width="22" paint-order="stroke">${esc(f.word.toUpperCase())}</text></g>`;
  if(k<.1)s+=`<rect width="1080" height="1920" fill="#fff" opacity="${1-k*10}"/>`;
  return s;
}
function sticker(t,p){
  const u=t-p.t; if(u<0||u>1.5)return '';
  const side=p.i%2?1:-1, k=back(u/.25)*(u>1.25?1-(u-1.25)*4:1);
  return `<g transform="translate(${540+side*330} ${560+Math.sin(u*5)*14}) scale(${Math.max(0,k)})"><circle r="150" fill="#fff" stroke="#17181C" stroke-width="10"/>${img(p.name,0,0,220,side*8*Math.sin(u*7))}</g>`;
}

const baseCamera=camera, baseCaptions=captions, baseCompile=window.compile;
window.compile=story=>{const events=baseCompile(story);PLAN=plan();
  for(const f of PLAN.full)events.push({t:f.t,sfx:'boom'}); for(const p of PLAN.pops)events.push({t:p.t,sfx:'pop'}); return events;};

// Hard cut between framings every phrase or two, with a slow push inside each shot.
camera=(sc,t)=>{
  let [x,y,z]=baseCamera(sc,t);
  let n=-1;for(const c of PLAN.cuts){if(c>t)break;n++;}
  const since=t-(n<0?sc.t0:PLAN.cuts[n]), shot=(n+4)%4;
  const host=Object.values(sc.A)[0], hx=sc.posA(host,t);
  if(shot===1){x=hx+170;y=FLOOR-400;z*=1.45;}
  else if(shot===2){const p=Object.values(sc.P).find(p=>p.showAt===null||t>=p.showAt);if(p){const [px,py]=sc.posP(p,t);x=lerp(x,px,.8);y=lerp(y,py,.6);}z*=1.3;}
  else if(shot===3){x=lerp(x,hx,.4);z*=1.14;}
  z*=1+.05*clamp(since/2)+.07*(1-ease(since/.2));
  const half=540/(z*1.07);
  return [clamp(x,half-60,1140-half),y,z];
};
captions=t=>PLAN.pops.map(p=>sticker(t,p)).join('')+PLAN.full.map(f=>burst(t,f)).join('')+baseCaptions(t);
