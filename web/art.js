// Detailed, layered versions of the most-used props, with independently animated parts. Overrides props.js.
let NOW=0;
const baseState=propState;
propState=(p,t)=>{NOW=t;return {...baseState(p,t),t,age:t-(p.showAt??p.born)};};
const O=`stroke="${INK}" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"`;
const grad=(id,a,b)=>`<linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
const gloss=(d,o=.35)=>`<path d="${d}" fill="#fff" opacity="${o}"/>`;
const floorShadow=(y,w)=>`<ellipse cy="${y}" rx="${w}" ry="16" fill="${INK}" opacity=".14"/>`;

PROPS.phone=(p,st)=>{
  const id='ph'+p.uid, buzz=st.press>0||(st.run>0&&st.run<.5)?Math.sin(st.t*90)*7:0, rows=p.items?.length?p.items:[];
  let s=`<defs>${grad(id+'b','#4a5063','#17181C')}${grad(id+'s','#eef2ff','#c7d2fe')}<clipPath id="${id}c"><rect x="-99" y="-188" width="198" height="376" rx="24"/></clipPath></defs>
  <g transform="translate(${buzz} 0)"><rect x="-106" y="-198" width="232" height="420" rx="44" fill="${INK}" opacity=".85"/>
  <rect x="122" y="-120" width="12" height="70" rx="5" fill="#4a5063" ${O}/><rect x="-128" y="-130" width="12" height="44" rx="5" fill="#4a5063" ${O}/>
  <rect x="-116" y="-210" width="232" height="420" rx="44" fill="url(#${id}b)" ${O}/><rect x="-99" y="-188" width="198" height="376" rx="24" fill="url(#${id}s)"/><g clip-path="url(#${id}c)">`;
  for(let i=0;i<10;i++){const y=-130+i*86-st.scroll*300;
    s+=`<rect x="-84" y="${y}" width="168" height="72" rx="18" fill="#fff"/><circle cx="-56" cy="${y+36}" r="18" fill="${[BLUE,RED,MINT,YELLOW][i%4]}"/>`+
      (rows.length?T(-30,y+45,rows[i%rows.length],fit(rows[i%rows.length],108,26),INK,'Body','start'):`<rect x="-28" y="${y+20}" width="92" height="11" rx="5" fill="${INK}"/><rect x="-28" y="${y+44}" width="68" height="9" rx="4" fill="#9AA0AA"/>`);}
  if(st.run>0){const y=lerp(-260,-168,back(st.run*3));s+=`<rect x="-90" y="${y}" width="180" height="70" rx="20" fill="${INK}"/><circle cx="-60" cy="${y+35}" r="16" fill="${RED}"/>`+T(-60,y+43,'!',24,'#fff')+T(18,y+43,p.label||'New alert',fit(p.label||'New alert',116,25),'#fff');}
  s+=`</g><rect x="-36" y="-180" width="72" height="22" rx="11" fill="${INK}"/><circle cx="22" cy="-169" r="6" fill="#3b4a7a"/>`+gloss('M-99-164q0-24 24-24h50L-99 60z',.28);
  if(st.broken)s+=`<path d="M10-40L-99-150M10-40L99-110M10-40L-70 130M10-40L90 90M10-40L0-188M-40-90l-8 62 38 50 60-20" fill="none" stroke="${INK}" stroke-width="5"/>`;
  return s+'</g>';
};
PROPS.robot=(p,st)=>{
  const id='rb'+p.uid, look=Math.sin(st.t*1.7)*9, blink=(st.t%3.1)<.12, wob=Math.sin(st.t*7)*(st.run>0?14:4), wave=st.run>0&&st.run<1?-70+Math.sin(st.t*14)*28:st.broken?40:12;
  const arm=side=>`<g transform="translate(${side*84} 70) rotate(${side>0?wave:-12})"><path d="M0 0l${side*34} 34l${side*6} 40" fill="none" stroke="${INK}" stroke-width="30" stroke-linecap="round"/><path d="M0 0l${side*34} 34l${side*6} 40" fill="none" stroke="#AAB6D9" stroke-width="15" stroke-linecap="round"/><circle cx="${side*34}" cy="34" r="12" fill="${YELLOW}" ${O}/><path d="M${side*40-17} 92q-4-24 17-22M${side*40+17} 92q4-24-17-22" fill="none" ${O}/></g>`;
  let s=`<defs>${grad(id,'#ffffff','#8fa1d6')}</defs>`+floorShadow(175,110)+arm(-1)+arm(1)+
   `<rect x="-78" y="60" width="156" height="98" rx="30" fill="url(#${id})" ${O}/><circle cy="108" r="24" fill="${st.broken?RED:st.run>0?MINT:YELLOW}" ${O}/>`+gloss('M-66 82q4-14 22-14h24l-34 62z')+
   `<rect x="-20" y="42" width="40" height="22" fill="#6b7596" ${O}/><g transform="rotate(${st.broken?14:Math.sin(st.t*1.3)*3} 0 45)"><path d="M0-112q${wob} -20 ${wob} -48" fill="none" ${O}/><circle cx="${wob}" cy="-166" r="18" fill="${st.broken?RED:YELLOW}" ${O}/>
   <rect x="-138" y="-60" width="30" height="62" rx="12" fill="#6b7596" ${O}/><rect x="108" y="-60" width="30" height="62" rx="12" fill="#6b7596" ${O}/>
   <rect x="-116" y="-114" width="232" height="164" rx="54" fill="url(#${id})" ${O}/>`+gloss('M-100-62q6-38 46-40h50l-92 66z')+`<rect x="-90" y="-86" width="180" height="112" rx="36" fill="#1D212B" ${O}/>`;
  for(const x of [-42,42]) s+=st.broken?`<path d="M${x-16}-58l32 32m0-32l-32 32" stroke="${RED}" stroke-width="10"/>`:blink?`<path d="M${x-20}-42h40" stroke="#7DF9FF" stroke-width="9"/>`:`<circle cx="${x}" cy="-42" r="22" fill="#7DF9FF"/><circle cx="${x+look}" cy="-42" r="9" fill="${INK}"/>`;
  return s+`<path d="M-34 2q34 ${st.broken?-18:20} 68 0" fill="none" stroke="#7DF9FF" stroke-width="8" stroke-linecap="round"/></g>`+(p.label?T(0,222,p.label,fit(p.label,260,34)):'');
};
PROPS.laptop=(p,st)=>{
  const open=back(clamp((st.age-.1)/.6)), id='lt'+p.uid, rows=p.items?.length?p.items:['','',''], cx=Math.sin(st.t*2.3)*90, cy=-90+Math.cos(st.t*3.1)*40;
  let s=`<defs>${grad(id,'#e9edf7','#9aa6c4')}</defs>`+floorShadow(150,270)+
   `<g transform="translate(0 80) scale(1 ${Math.max(.05,open)}) translate(0 -80)"><rect x="-200" y="-200" width="400" height="280" rx="24" fill="${INK}"/><rect x="-180" y="-182" width="360" height="240" rx="10" fill="${st.broken?'#2a0f12':'#fff'}"/><rect x="-180" y="-182" width="360" height="36" fill="#E8EEFF"/>`;
  [RED,YELLOW,MINT].forEach((c,i)=>s+=`<circle cx="${-160+i*24}" cy="-164" r="7" fill="${c}"/>`);
  rows.slice(0,3).forEach((r,i)=>{const y=-128+i*58;s+=`<rect x="-160" y="${y}" width="320" height="44" rx="12" fill="${st.press>0&&i===1?YELLOW:'#F1F3F7'}"/>`+(r?T(-144,y+31,r,fit(r,288,28),INK,'Body','start'):`<rect x="-144" y="${y+17}" width="${250-i*60}" height="10" rx="5" fill="#9AA0AA"/>`);});
  s+=st.broken?`<path d="M-180-90l70 40 30-60 60 100 50-50 150 70" fill="none" stroke="#fff" stroke-width="6"/>`+T(0,30,'ERROR',52,RED,'Display'):`<path d="M${cx} ${cy}l0 36 10-9 8 17 11-5-8-16 14-1z" fill="${INK}" stroke="#fff" stroke-width="3"/>`;
  s+=gloss('M-180-182h120L-180 0z',.22)+`<circle cy="-192" r="4" fill="#6b7596"/></g><path d="M-205 80H205L255 140H-255Z" fill="url(#${id})" ${O}/>`;
  for(let r=0;r<3;r++)for(let c=0;c<11;c++){const hit=st.run>0&&st.run<1&&Math.floor(st.t*18)%33===r*11+c;s+=`<rect x="${-176+c*32-r*4}" y="${89+r*12+(hit?3:0)}" width="24" height="8" rx="2" fill="${hit?YELLOW:'#4a5063'}"/>`;}
  return s+`<rect x="-44" y="126" width="88" height="10" rx="4" fill="#7b86a6"/><path d="M-255 140h510v8q0 8-12 8h-486q-12 0-12-8z" fill="#6b7596" ${O}/>`;
};
PROPS.money=(p,st)=>{
  let s=floorShadow(78,140);
  for(let i=3;i>=0;i--){const f=i===0?Math.sin(st.t*5)*5:0;s+=`<g transform="translate(${-18+i*11} ${14-i*20}) rotate(${(i%2?3:-3)+f*.4})"><rect x="-118" y="-52" width="236" height="104" rx="14" fill="${i%2?'#8FDDB4':'#B8EFD2'}" ${O}/><rect x="-98" y="-34" width="196" height="68" rx="8" fill="none" stroke="#2f8f68" stroke-width="5"/><circle r="27" fill="#fff" stroke="#2f8f68" stroke-width="6"/>${T(0,13,'$',36,'#2f8f68','Display')}</g>`;}
  s+=`<rect x="-22" y="-100" width="44" height="156" rx="5" fill="${YELLOW}" ${O}/>`;
  if(st.run>0&&st.run<1)for(let i=0;i<7;i++){const k=(st.run*1.4+i/7)%1;s+=`<circle cx="${(i-3)*48}" cy="${-80-Math.sin(k*3.14)*170}" r="18" fill="${YELLOW}" ${O}/>`;}
  return s+T(0,140,p.label||'',fit(p.label||' ',280,46),INK,'Display');
};
// Library asset: its shapes assemble one by one, then react to beats.
PROPS.asset=(p,st)=>{
  if(!p.svg)return '';
  const doc=new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg">${p.svg}</svg>`,'image/svg+xml').documentElement;
  let parts=[...doc.children];while(parts.length===1&&parts[0].tagName==='g'&&!parts[0].getAttribute('transform')&&parts[0].children.length){
    const g=parts[0];parts=[...g.children].map(c=>{for(const a of g.attributes)if(!c.hasAttribute(a.name))c.setAttribute(a.name,a.value);return c;});}
  const x=new XMLSerializer();
  const body=parts.map((c,i)=>{const k=back((st.age-i*.45/parts.length)/.3),live=st.run>0&&st.run<1?Math.sin(st.t*14+i*1.7)*.35:0;
    return k<=0?'':`<g transform="translate(12 12) scale(${k}) translate(${-12+live} ${-12-live})">${x.serializeToString(c)}</g>`;}).join('');
  return floorShadow(180,130)+`<g transform="rotate(${st.broken?14:Math.sin(st.age*1.6)*(st.run>0?5:0)}) scale(14) translate(-12 -12)">${body}</g>`+(p.label?T(0,222,p.label,fit(p.label,320,38)):'');
};
