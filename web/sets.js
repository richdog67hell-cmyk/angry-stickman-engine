// Backgrounds: light editorial illustration, drawn wider than the frame so camera moves never expose edges.
const FLOOR=1340;
const P=(d,f,extra='')=>`<path d="${d}" fill="${f}" ${extra}/>`;
const B=(x,y,w,h,f,r=10,o=1)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}" opacity="${o}"/>`;
const floorLine=c=>B(-600,FLOOR,2280,900,c,0)+`<path d="M-600 ${FLOOR}H1680" stroke="#17181C" stroke-width="7"/>`;
const SETS={
 studio:()=>`<circle cx="540" cy="800" r="520" fill="#FFF6CC"/>`+floorLine('#F3F4F6'),
 office:()=>B(90,380,420,420,'#E8EEFF',20)+`<path d="M300 380v420M90 590h420" stroke="#fff" stroke-width="16"/>`+B(660,520,360,18,'#C9CDD4')+B(660,760,360,18,'#C9CDD4')+[0,1,2,3,4].map(i=>B(690+i*52,420+(i%2)*26,38,100-(i%2)*26,['#B9C7F5','#FFE27A','#BDEBD6'][i%3],6)).join('')+B(930,1190,80,150,'#FFD9D2')+P('M970 1190q-90-90-20-170q30 70 20 170q10-130 80-140q0 100-80 140','#9FDCC3')+floorLine('#F3F1EC'),
 server_room:()=>[-220,40,300,560,820,1080].map((x,k)=>B(x,420,200,920,'#E3E7EF',16)+Array.from({length:9},(_,i)=>B(x+20,450+i*96,160,70,'#fff',8)+`<circle cx="${x+48+(k+i)%3*26}" cy="${485+i*96}" r="8" fill="#9FDCC3"/>`).join('')).join('')+floorLine('#EEF0F5'),
 city:()=>[[-200,760,220],[60,560,190],[280,880,210],[520,640,170],[720,820,230],[980,500,200],[1200,780,220]].map(([x,y,w],i)=>B(x,y,w,FLOOR-y,i%2?'#E3E9FB':'#EDEFF4',8)+Array.from({length:12},(_,j)=>B(x+24+(j%3)*(w-90)/2,y+34+Math.floor(j/3)*90,38,46,'#fff',4)).join('')).join('')+`<circle cx="860" cy="360" r="70" fill="#FFE27A"/>`+floorLine('#E6E8EE'),
 lab:()=>B(-600,980,2280,30,'#C9CDD4',0)+[60,260,800,930].map((x,i)=>P(`M${x+30} 860h50v50l45 70h-140l45-70z`,['#BDEBD6','#FFE27A','#E8EEFF','#FFD9D2'][i],'stroke="#C9CDD4" stroke-width="7"')).join('')+B(340,450,400,250,'#F1F3F7',24)+`<path d="M370 640l80-90 70 50 90-120 90 70" fill="none" stroke="#B9C7F5" stroke-width="12"/>`+floorLine('#F3F4F6'),
 space:()=>Array.from({length:60},(_,i)=>`<circle cx="${(i*197)%1600-250}" cy="${(i*331)%1000+250}" r="${2+i%4}" fill="#9AA6D9"/>`).join('')+`<circle cx="860" cy="480" r="110" fill="#E8EEFF"/><ellipse cx="860" cy="480" rx="190" ry="40" fill="none" stroke="#B9C7F5" stroke-width="12"/>`+P(`M-600 ${FLOOR}q1100-110 2280 0v900h-2280z`,'#ECEEF6','stroke="#17181C" stroke-width="7"'),
};
