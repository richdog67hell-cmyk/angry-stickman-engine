// Every prop is drawn around (0,0) and responds to state driven by beats: press, scroll, run, broken, count.
const BOX={phone:[230,420],browser:[520,360],button:[300,110],server:[220,380],database:[220,300],cloud:[340,220],
 neural_net:[560,420],chip:[260,260],robot:[240,300],barrier:[90,440],document:[240,320],chart:[420,320],building:[280,380],
 box:[190,170],terminal:[500,320],bubble:[420,170],magnifier:[240,260],money:[260,180],lock:[200,250],counter:[440,220],card:[440,200],custom:[400,400],laptop:[520,360],asset:[340,340]};
const T=(x,y,s,size=34,fill=INK,font='Body',anchor='middle')=>`<text x="${x}" y="${y}" font-family="${font}" font-weight="700" font-size="${size}" fill="${fill}" text-anchor="${anchor}">${esc(s)}</text>`;
const R=(x,y,w,h,r,fill,extra='')=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${INK}" stroke-width="8" ${extra}/>`;
const fit=(s,w,max)=>Math.min(max,Math.floor(w/Math.max(1,String(s).length*.56)));
const wrapText=(s,n,lines=3)=>{const out=[''];for(const w of String(s).split(/\s+/)){if((out.at(-1)+' '+w).trim().length>n&&out.at(-1))out.push('');out[out.length-1]=(out.at(-1)+' '+w).trim();}return out.slice(0,lines);};

const PROPS={
 phone(p,st){const rows=(p.items&&p.items.length?p.items:['','','','','','']);let s=R(-115,-210,230,420,42,INK)+`<clipPath id="c${p.uid}"><rect x="-99" y="-180" width="198" height="360" rx="18"/></clipPath><rect x="-99" y="-180" width="198" height="360" rx="18" fill="#fff"/><g clip-path="url(#c${p.uid})">`;
   for(let i=0;i<12;i++){const y=-160+i*92-st.scroll*330,r=rows[i%rows.length];s+=`<rect x="-84" y="${y}" width="168" height="76" rx="16" fill="${[ '#E8EEFF','#FFF3BF','#DDF5EC'][i%3]}"/>`+(r?T(0,y+48,r,fit(r,160,28)):`<rect x="-66" y="${y+22}" width="96" height="10" rx="5" fill="${INK}"/><rect x="-66" y="${y+46}" width="130" height="8" rx="4" fill="#9AA0AA"/>`);}
   return s+'</g>'+R(-36,-198,72,12,6,INK);},
 browser(p,st){let s=R(-260,-180,520,360,24,'#fff')+`<path d="M-260-116H260" stroke="${INK}" stroke-width="8"/>`;
   [RED,YELLOW,MINT].forEach((c,i)=>s+=`<circle cx="${-222+i*34}" cy="-148" r="11" fill="${c}"/>`);
   s+=`<rect x="-100" y="-166" width="330" height="36" rx="18" fill="#EEF0F3"/>`+T(65,-140,p.label||'',22);
   const items=p.items||[];
   for(let i=0;i<3;i++){const y=-92+i*82,hot=st.press>0&&i===1;s+=`<rect x="-224" y="${y}" width="448" height="62" rx="14" fill="${hot?YELLOW:'#F1F3F7'}"/>`+(items[i]?T(-204,y+40,items[i],fit(items[i],410,30),INK,'Body','start'):`<rect x="-204" y="${y+26}" width="${300-i*60}" height="10" rx="5" fill="#9AA0AA"/>`);}
   return s;},
 button(p,st){const d=st.press*14,l=p.label||'GO';return `<rect x="-150" y="-41" width="300" height="100" rx="50" fill="${INK}"/>`+R(-150,-55+d,300,100,50,p.color||BLUE)+T(0,8+d,l,fit(l,260,46),'#fff','Display')+(st.press>0?`<circle r="${60+st.press*120}" fill="none" stroke="${YELLOW}" stroke-width="10" opacity="${1-st.press*.8}"/>`:'');},
 server(p,st){let s=R(-110,-190,220,380,22,'#2B303A');for(let i=0;i<4;i++){const y=-166+i*88;s+=R(-84,y,168,68,10,'#fff');for(let j=0;j<3;j++){const on=st.run>0&&Math.floor(st.run*14+i+j)%3===0;s+=`<circle cx="${-52+j*30}" cy="${y+34}" r="9" fill="${on?MINT:'#C9CDD4'}"/>`;}}return s;},
 database(p,st){let s='';for(let i=2;i>=0;i--){const y=-100+i*90;s+=`<path d="M-110 ${y}v70a110 34 0 0 0 220 0v-70" fill="${st.run>i/3?YELLOW:'#DDE6FF'}" stroke="${INK}" stroke-width="8"/><ellipse cx="0" cy="${y}" rx="110" ry="34" fill="#fff" stroke="${INK}" stroke-width="8"/>`;}return s;},
 cloud(p){return `<path d="M-120 90a70 70 0 0 1-10-138a95 95 0 0 1 180-40a75 75 0 0 1 90 80a52 52 0 0 1-20 98z" fill="#E8EEFF" stroke="${INK}" stroke-width="8"/>`+T(5,30,p.label||'',fit(p.label||' ',250,42));},
 neural_net(p,st){const L=[3,5,5,2],pos=L.map((n,i)=>Array.from({length:n},(_,j)=>[-220+i*147,(j-(n-1)/2)*78]));let s='';
   const prog=st.run*(L.length);
   for(let i=0;i<3;i++)for(const a of pos[i])for(const b of pos[i+1]){s+=`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="#C9CDD4" stroke-width="3"/>`;
     const k=prog-i; if(k>0&&k<1) s+=`<circle cx="${lerp(a[0],b[0],k)}" cy="${lerp(a[1],b[1],k)}" r="7" fill="${BLUE}"/>`;}
   pos.forEach((col,i)=>col.forEach((n,j)=>{const lit=prog>i&&(i<3||prog<=3||j===0);s+=`<circle cx="${n[0]}" cy="${n[1]}" r="${lit?29:25}" fill="${lit?(i===3&&j===0?MINT:YELLOW):'#fff'}" stroke="${INK}" stroke-width="7"/>`;}));
   if(p.items){if(p.items[0])s+=T(-220,200,p.items[0],30);if(p.items[1]&&st.run>.95)s+=T(215,-100,p.items[1],36,MINT,'Display');}return s;},
 chip(p,st){let s='';for(let i=0;i<5;i++){const q=-72+i*36;s+=`<path d="M${q}-130v260M-130 ${q}h260" stroke="${INK}" stroke-width="10"/>`;}
   return s+R(-100,-100,200,200,22,'#2B303A')+R(-62,-62,124,124,12,st.run>0&&Math.floor(st.run*10)%2?'#fff':YELLOW)+T(0,18,p.label||'AI',fit(p.label||'AI',110,56),INK,'Display');},
 robot(p,st){return `<path d="M0-110v-40" stroke="${INK}" stroke-width="9"/><circle cy="-160" r="18" fill="${st.broken?RED:YELLOW}" stroke="${INK}" stroke-width="7"/>`+R(-115,-112,230,170,44,'#E8EEFF')+
   (st.broken?`<path d="M-70-55l30 30m0-30l-30 30M40-55l30 30m0-30l-30 30M-45 25l22-14 22 14 22-14 22 14" stroke="${INK}" stroke-width="8" fill="none"/>`:`<circle cx="-48" cy="-40" r="22" fill="${BLUE}"/><circle cx="48" cy="-40" r="22" fill="${BLUE}"/><path d="M-42 12q42 ${30*(st.run?1:.6)} 84 0" stroke="${INK}" stroke-width="8" fill="none"/>`)+
   R(-80,62,160,88,26,'#fff')+T(0,118,p.label||'',fit(p.label||' ',140,32));},
 barrier(p,st){let s=R(-32,-220,64,440,14,st.press>0?RED:YELLOW);for(let i=0;i<5;i++)s+=`<path d="M-28 ${-190+i*88}l56 44" stroke="${INK}" stroke-width="16"/>`;return s+(p.label?T(0,-244,p.label,34,INK,'Display'):'');},
 document(p,st){let s=`<path d="M-120-160H55l65 65V160H-120Z" fill="#fff" stroke="${INK}" stroke-width="8"/><path d="M55-160v65h65" fill="none" stroke="${INK}" stroke-width="8"/>`;
   wrapText(p.label||'',13,2).forEach((l,i)=>s+=T(-90,-100+i*36,l,28,INK,'Body','start'));
   for(let i=0;i<5;i++)s+=`<rect x="-90" y="${-30+i*34}" width="${i%2?130:180}" height="11" rx="5" fill="${st.run>i/5?BLUE:'#C9CDD4'}"/>`;return s;},
 chart(p,st){const v=(p.values&&p.values.length?p.values:[2,4,7]).slice(0,5),mx=Math.max(...v.map(Math.abs))||1,w=380/v.length;let s=`<path d="M-200-150V130H200" fill="none" stroke="${INK}" stroke-width="8"/>`;
   v.forEach((n,i)=>{const h=Math.max(6,Math.abs(n)/mx*240*ease(st.run*1.6-i*.15)),x=-188+i*w;s+=R(x+8,126-h,w-18,h,10,[BLUE,YELLOW,MINT,RED,'#8B5CF6'][i]);if(h>20)s+=T(x+w/2,106-h,n,32);if(p.items&&p.items[i])s+=T(x+w/2,172,p.items[i],fit(p.items[i],w,27));});return s;},
 building(p){let s=R(-125,-170,250,360,10,p.color||'#DDE6FF');for(let i=0;i<4;i++)for(let j=0;j<3;j++)s+=R(-92+j*70,-138+i*66,44,40,6,'#fff');
   return s+R(-35,120,70,70,6,INK)+(p.label?R(-140,-244,280,66,16,'#fff')+T(0,-198,p.label,fit(p.label,250,40),INK,'Display'):'');},
 box(p){return R(-95,-85,190,170,14,p.color||YELLOW)+`<path d="M-95-30H95M0-85v55" stroke="${INK}" stroke-width="8"/>`+T(0,38,p.label||'',fit(p.label||' ',165,36));},
 terminal(p,st){const text=(p.items||['> run']).join('\n'),n=Math.floor(st.run*text.length);let s=R(-250,-160,500,320,22,'#1D212B');
   [RED,YELLOW,MINT].forEach((c,i)=>s+=`<circle cx="${-214+i*32}" cy="-128" r="10" fill="${c}"/>`);
   text.slice(0,n).split('\n').slice(-5).forEach((l,i)=>s+=T(-218,-60+i*48,l,fit(l,420,32),'#8CF0C0','Mono','start'));return s;},
 bubble(p){let s=`<path d="M-200-80h400a26 26 0 0 1 26 26v90a26 26 0 0 1-26 26H-90l-60 46 6-46h-56a26 26 0 0 1-26-26v-90a26 26 0 0 1 26-26z" fill="#fff" stroke="${INK}" stroke-width="8"/>`;
   const l=wrapText(p.label||'...',22);l.forEach((t,i)=>s+=T(0,-l.length*21+32+i*44,t,36));return s;},
 magnifier(){return `<path d="M45 45l90 100" stroke="${INK}" stroke-width="42" stroke-linecap="round"/><circle cx="-20" cy="-30" r="105" fill="#E8EEFF" fill-opacity=".55" stroke="${INK}" stroke-width="18"/><path d="M-80-55q18-42 62-44" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round"/>`;},
 money(p){let s='';for(let i=2;i>=0;i--)s+=R(-120+i*14,-55-i*26,220,110,14,'#BDEBD6')+`<circle cx="${-10+i*14}" cy="${-i*26}" r="30" fill="#fff" stroke="${INK}" stroke-width="6"/>`;return s+T(-10,15,'$',40)+T(0,110,p.label||'',fit(p.label||' ',260,46),INK,'Display');},
 lock(p,st){return `<path d="M-55-20v-55a55 55 0 0 1 110 0v${st.broken?20:55}" fill="none" stroke="${INK}" stroke-width="26"/>`+R(-95,-20,190,145,28,st.broken?RED:YELLOW)+`<circle cy="40" r="20" fill="${INK}"/><path d="M0 40v45" stroke="${INK}" stroke-width="14"/>`;},
 counter(p,st){const to=Number(p.values?.[0]??100),n=to*ease(st.run),txt=(Number.isInteger(to)?Math.round(n).toLocaleString('en-US'):n.toFixed(1));const full=(p.prefix||'')+txt+(p.suffix||'');
   return T(0,30,full,fit(full,500,170),BLUE,'Display')+T(0,100,p.label||'',fit(p.label||' ',460,40));},
 card(p){const l=wrapText(p.label||'',16,2);let s=`<rect x="-206" y="-86" width="432" height="196" rx="14" fill="${INK}"/>`+R(-220,-100,440,200,14,p.color||YELLOW);l.forEach((t,i)=>s+=T(0,(l.length>1?-18:20)+i*70,t,fit(t,400,64),INK,'Display'));return s;},
 custom(p){return p.svg||R(-100,-100,200,200,20,'#eee');},
};
