'use strict';
const $=id=>document.getElementById(id);
const day=new Image(),night=new Image(),house=new Image();
day.src='art/kitchen-day.png';
night.src='art/kitchen-night.png';
house.src='art/title-house.png';
let s,custom=null,shown=false;
const names=[
['Keg',0,55,13,43],['Fridge',3,14,18,41],['Coffee',21,28,10,17],['Sink',32,31,20,14],
['Gnome',52,18,8,15],['Hoodie',81,14,7,29],['Mike',67,31,14,29],['Camera',51,51,10,12],
['News',53,63,16,10],['Chair',30,56,12,35],['Hall',89,10,11,60],['Mug',44,52,7,13]];
for(const [title,x,y,w,h] of names){
 const b=document.createElement('button'); b.className='spot';b.style.cssText='left:'+x+'%;top:'+y+'%;width:'+w+'%;height:'+h+'%';
 b.innerHTML='<span>'+title+'</span>';b.setAttribute('aria-label',title);b.onclick=()=>inspect(title);$('spots').append(b)
}
function toggle(on){shown=on;$('spots').classList.toggle('show',shown);$('targets').setAttribute('aria-pressed',String(shown));$('targets').textContent=shown?'Hide spots':'Show spots'}
$('targets').onclick=()=>toggle(!shown);
$('reset').onclick=()=>$('confirm').showModal();
$('cancel').onclick=()=>$('confirm').close();
$('again').onclick=()=>{$('confirm').close();start()};
// Title screen: the house itself, as a snapshot on the fridge. Shown once per page load.
function title(){
 s={phase:'title',hp:2,ch:0,delay:false,card:false,mounted:false,breakfast:'',party:'',group:false,mike:false};
 $('sheet').hidden=true;$('scene').hidden=false;toggle(false);
 for(const id of ['spots','status','targets'])$(id).hidden=true;$('cap').hidden=false;
 $('art').src=house.src;$('art').alt='A pixel snapshot of 312: a two-story white house with dark shutters, a brick chimney and overgrown bushes by the front steps.';
 say('312  /  One Friday in September','You live here. So do the guys. Mike is already in the kitchen with his camera.',[['Start Friday',start],['Pixel lab',openLab]],'A short kitchen test. A couple of minutes, three endings.');
 $('hint').textContent='This is a test build. Scenes and dialogue are samples, not memories.'
}
function start(){
 for(const id of ['spots','status','targets'])$(id).hidden=false;$('cap').hidden=true;
 s={phase:'coffee',hp:2,ch:0,delay:false,card:false,mounted:false,breakfast:'',party:'',group:false,mike:false};
 $('sheet').hidden=true;$('scene').hidden=false;$('targets').hidden=false;toggle(false);render()
}
function say(speaker,line,actions=[],extra=''){
 $('speaker').textContent=speaker;$('dialogue').textContent=line;$('extra').textContent=extra;$('buttons').replaceChildren();
 for(const [i,[label,handler]] of actions.entries()){
 const b=document.createElement('button');b.textContent=label;if(!i)b.className='primary';b.onclick=handler;$('buttons').append(b)}
}
function render(){
 let am=s.phase==='coffee';const img=am?day:night;
 if($('art').src!==img.src)$('art').src=img.src;
 $('art').alt=(am?'Morning. ':'House party. ')+'Mike is at the kitchen table with his camera and the Berea News. A keg is on the left below the fridge.';
 $('clock').textContent=(am?'8:50 AM':s.delay?'12:30 AM':'11:30 PM')+'  /  KITCHEN';
 $('stats').textContent='HP '+s.hp+'   /   CHA '+s.ch;
 $('hint').textContent='Click around the kitchen. Only decisions advance time. Press H to reveal the spots.';
 if(am)say('Highway Mike  /  Friday morning','“You got ten minutes? You’re gonna want to hear what the mayor did.”',[
 ['Coffee + Berea News',()=>breakfast('news')],['Just coffee',()=>breakfast('coffee')],['Head to class',()=>breakfast('class')]],'Reading costs ten minutes. Class starts in ten. It’s a ten-minute walk.');
 else if(s.phase==='party'){
 const line=s.delay?'Robby has spent the entire hour standing by the door with his hand on the knob. “Well?”':'Robby’s got his hand on the doorknob. “Let’s open it up.” From the kitchen, Rod yells, “Robby don’t do it.”';
 let a=[['Open it up',()=>openParty('open')],['Keep it closed',()=>openParty('closed')]];
 if(!s.delay)a.push(['Give it an hour',()=>{s.delay=true;render()}]);
 say('The mixer  /  Who gets in?',line,a,s.delay?'Somebody hung a sign on the door that says “ASK ROBBY.”':s.breakfast==='news'?'You were ten minutes late. +1 HP, +1 Charisma. You can tell that story cold.':s.breakfast==='coffee'?'You made it to class with coffee. +1 HP.':'You got to class on time. You remember very little of it.')
 }else if(s.phase==='photo'){
 let line=s.card?'The self-timer buys ten seconds. Find something flat and steady across from the table.':'“Get everybody together. I’ll take it.” Which is why Mike’s missing from every picture on the fridge.';
 say('One good picture  /  Get Mike in the shot',line,[['Let Mike take it',()=>finish(false,false)],['Hint',hint]],s.card?'Selected • Mike’s camera. Click a spot to try it.':s.party==='open'?'There are strangers in your kitchen. One of them is giving a tour.':'The Gams got in anyway. Steve would like to know where his hammock went.');
 $('hint').textContent='Click the room to solve the photo puzzle. You can always let Mike take it instead.'
 }else if(s.phase==='gather'){
 let a=[];
 if(s.ch)a.push(['Tell the mayor story',()=>finish(true,true)]);
 if(s.party==='closed')a.push(['Ask Rod for pancakes',()=>finish(true,true)]);
 a.push(['Yell “PICTURE!”',()=>finish(true,false)]);
 say('Ten-second timer  /  Round everyone up','The keg is level. The camera’s pointed at the table. Mike finally sits down. How do you get everybody else in here?',a,s.party==='open'?'Rod’s busy explaining to a stranger that he doesn’t live here.':'Rod’s in a good mood. He’s looking for the Bisquick.')
 }
}
function breakfast(k){s.breakfast=k;s.hp+=Number(k!=='class');s.ch=Number(k==='news');s.phase='party';render()}
function openParty(k){s.party=k;s.phase='photo';render()}
function back(line,who){say(who,line,[['Back',render]])}
function hint(){back(s.card?'Move the red cup. That silver keg is the most stable piece of furniture in this house.':'Look at the camera by Mike’s mug. Maybe it can take the picture itself.','A little help')}
function inspect(t){
 if(s.phase==='photo'){
 if(t==='Camera'){s.card=true;render();return}
 if(s.card&&t==='Keg'){s.phase='gather';s.mounted=true;render();return}
 if(t==='Mike')return back('“You want me IN it? You know there’s a timer on that thing, right?”','Highway Mike');
 if(s.card)return back(({Fridge:'It shakes every time the compressor kicks in.',Sink:'You’re about to find out whether this camera is waterproof.',Gnome:'An enthusiastic volunteer. A very small head.',Chair:'Three good legs. You need four.',News:'The paper’s on the table. You need to face the table.',Hoodie:'Rod’s pockets are deep. The lens would see lint.'})[t]||'That won’t hold a camera steady. Look across the room for something flat and silver.','Try another spot')
 }
 const am=s.phase==='coffee';
 const facts={
 'Mike':am?'“You gonna eat that?” You haven’t opened the fridge yet.':'“If Chelsea calls, I left for Hamilton ten minutes ago.”',
 'Fridge':am?'Your leftovers are gone. On the lid, in Mike’s handwriting, it says “Pretty good.”':'Three pictures of the house. Mike took all three. He’s in none of them.',
 'Coffee':am?'The pot has been on since Thursday. It’s down to about a shot.':'The pot is empty. Somehow it’s still on.',
 'Gnome':'Mike’s ND gnome. He has seen things. He has agreed to say nothing.',
 'Sink':'Bottom of the pile, there’s a clean plate. That’s the working theory.',
 'Hoodie':'Rod’s red zip-up. One pocket holds a receipt for a single Fat Tire. A nice little treat.',
 'Keg':'The only level surface in the house. Somebody’s got a cup on it.',
 'Chair':'Don’t lean back. Actually, don’t lean forward either.',
 'Hall':am?'Ten minutes to class if you leave right now.':'From somewhere down the hall, Rod asks who’s going to Taco Bell.',
 'Camera':'Mike’s camera. Flash on. Ten-second timer. Six hundred pictures of everyone but Mike.',
 'News':am?'The free Berea News. Somehow they deliver a copy for every person who has ever lived here.':s.ch?'You’ve memorized the story. You’ve also rehearsed where to pause.':'This morning’s paper is thoroughly marinated.',
 'Mug':am?'That’s yours. You can tell by the chip.':'It’s still your mug. It’s no longer your drink.'};
 back(facts[t],t==='Mike'?'Highway Mike':t)
}
function finish(mike,group){
 s.phase='end';s.mike=mike;s.group=group;$('scene').hidden=true;$('sheet').hidden=false;$('targets').hidden=true;drawSheet();
 const line=!mike?'There’s a great picture of everybody on the fridge. On the back, in tiny letters, “Photo by Mike.”':group?(s.ch?'You get as far as “So the mayor of Berea…” and the whole kitchen turns. Mike’s laughing too hard to keep his eyes open. It’s the one you keep.':'Rod flips one pancake. Six guys appear. The timer goes off, and for once the guy who took the picture is in it.'):'Half the house is facing the wrong way. Mike’s grinning right down the lens. You stick it on the fridge anyway.';
 say('Saturday  /  '+(!mike?'Photo by Mike':group?'Everybody made it':'Close enough'),line,[['Play another Friday',start],['Save contact sheet',()=>save($('sheet'),'Friday-at-312.png')],['Pixel lab',openLab]],mike&&!custom?'Try a real group photo in Pixel lab to replace the stand-in in frame 03.':'');
 $('hint').textContent='One kitchen, three possible endings. These are sample scenes and dialogue.'
}
function drawSheet(){
 const c=$('sheet'),x=c.getContext('2d');x.fillStyle='#100f1c';x.fillRect(0,0,c.width,c.height);x.fillStyle='#fff1d8';x.font='italic 900 56px Arial';x.fillText('FRIDAY at 312',50,100);x.fillStyle='#ffab62';x.font='bold 24px monospace';x.fillText('BEREA, OH   /   ROLL 01',813,96);
 for(let i=0;i<29;i++)for(let y of [159,524]){x.fillStyle='#51485c';x.fillRect(35+i*40,y,22,15)}
 const cards=[[day,...(s.ch?[.49,.48]:s.hp>2?[.34,.43]:[.76,.05]),s.ch?'Local news':s.hp>2?'Just coffee':'On time'],[night,...(s.party==='open'?[.76,.08]:[.04,.13]),s.party==='open'?'Open house':'Guest list'],[night,...(s.mike?[.64,.22]:[.425,.43]),!s.mike?'Photo by Mike':s.group?'All of us':'Mike made it']];
 cards.forEach(([img,u,v,title],i)=>{
 const left=43+i*378;x.fillStyle='#fff0d2';x.fillRect(left,198,357,303);x.imageSmoothingEnabled=true;
 if(i===2&&s.mike&&custom){x.imageSmoothingEnabled=false;x.drawImage(custom,left+8,206,341,256)}
 else x.drawImage(img,u*img.width,v*img.height,.24*img.width,.32*img.height,left+8,206,341,256);
 x.fillStyle='#242136';x.font='bold 21px monospace';x.fillText('0'+(i+1)+' / '+title,left+14,489)});
 x.fillStyle='#7ee2c6';x.font='bold 23px monospace';x.fillText((s.delay?'12:30 AM':'11:30 PM')+'   /   '+(s.group?'THE ONE WE KEPT':s.mike?'TEN-SECOND TIMER':'BEHIND THE LENS'),45,617);
 x.fillStyle='#fff1d8';x.fillText('HP '+s.hp+'   CHA '+s.ch,929,617)
}
function save(c,name){let a=document.createElement('a');a.href=c.toDataURL();a.download=name;a.click()}
document.addEventListener('keydown',e=>{if(e.key.toLowerCase()==='h'&&!document.querySelector('dialog[open]')&&s.phase!=='end'&&s.phase!=='title'&&!e.ctrlKey&&!e.metaKey)toggle(!shown)});
// The lab is local. It reads a single selected file, keeps the original untouched,
// and exports a small raster. The game only sees a copy of the selected snapshot.
const swatches='121322 242039 392842 573045 803c48 a1413e ce5543 eb7749 ff9c57 ffc078 ffdda0 fff0ce 402832 71413b 9a5740 bb7453 de946b f4ba8d 153038 20464a 29625f 41857a 79b398 bcd1a0 262956 3d4775 576691 8292ae b0bec4 e1deda 964774 e48091'.split(' ').map(s=>s.match(/../g).map(t=>parseInt(t,16)));
const preview=$('preview');
let src=day,px=.5,py=.5,drag=null,cw,ch,photoName='312',loading=0;
function openLab(){
 $('lab').showModal();paint()
}
$('openLab').onclick=openLab;
$('closeLab').onclick=()=>$('lab').close();
function center(){px=py=.5;$('zoom').value=1;$('light').value=0;paint()}
function clamp(a,min,max){return Math.min(max,Math.max(min,a))}
function paint(){
 if(!src.naturalWidth)return;
 let [w,h]=$('kind').value.split(',').map(Number);
 preview.width=w;preview.height=h;
 preview.style.width='min(100%, '+(40*w/h)+'svh)';
 const sw=src.naturalWidth,sh=src.naturalHeight,k=Math.min(sw/w,sh/h)/Number($('zoom').value);
 cw=k*w/sw;ch=k*h/sh;px=clamp(px,cw/2,1-cw/2);py=clamp(py,ch/2,1-ch/2);
 const ctx=preview.getContext('2d',{willReadFrequently:true});
 ctx.fillStyle='#151522';ctx.fillRect(0,0,w,h);ctx.imageSmoothingQuality='high';
 ctx.drawImage(src,(px-cw/2)*sw,(py-ch/2)*sh,w*k,h*k,0,0,w,h);
 const frame=ctx.getImageData(0,0,w,h),d=frame.data,b=Number($('light').value),mode=$('palette').value;
 for(let i=0;i<d.length;i+=4){
 const r=clamp(d[i]+b,0,255),g=clamp(d[i+1]+b,0,255),bl=clamp(d[i+2]+b,0,255);
 if(mode==='warm'){
 let best=Infinity,bix=0;
 for(let j=0;j<swatches.length;j++){
 const c=swatches[j],v=3*(r-c[0])**2+4*(g-c[1])**2+2*(bl-c[2])**2;
 if(v<best){best=v;bix=j}}
 d.set(swatches[bix],i)
 }else if(mode==='mono'){d[i]=d[i+1]=d[i+2]=Math.round((.299*r+.587*g+.114*bl)/63.75)*63.75}
 else{d[i]=r;d[i+1]=g;d[i+2]=bl}
 }
 ctx.putImageData(frame,0,0);
 $('apply').hidden=w!==160
}
$('file').onchange=async()=>{
 const file=$('file').files[0];if(!file)return;
 const req=++loading,url=URL.createObjectURL(file),img=new Image();img.src=url;
 try{await img.decode();if(req!==loading)return;src=img;photoName=file.name.replace(/\.[^.]+$/,'').replace(/[^\w-]+/g,'-')||'312';center();$('notice').textContent='Drag or use arrow keys to position the crop.'}
 catch{if(req===loading)$('notice').textContent='Cannot open that photo. Try exporting it as a JPEG or PNG.'}
 finally{URL.revokeObjectURL(url)}
};
$('kind').onchange=()=>{center();$('notice').textContent=''};
for(const key of ['palette','zoom','light'])$(key).oninput=paint;
$('recenter').onclick=center;
preview.onpointerdown=e=>{preview.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,px,py]};
preview.onpointermove=e=>{if(!drag)return;px=drag[2]-(e.clientX-drag[0])*cw/preview.clientWidth;py=drag[3]-(e.clientY-drag[1])*ch/preview.clientHeight;paint()};
preview.onlostpointercapture=()=>drag=null;
preview.onkeydown=e=>{let v={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(v){e.preventDefault();px+=v[0]*cw*.035;py+=v[1]*ch*.035;paint()}};
$('apply').onclick=()=>{
 custom=document.createElement('canvas');custom.width=160;custom.height=120;custom.getContext('2d').drawImage(preview,0,0);
 if(s.phase==='end'){drawSheet();$('extra').textContent=s.mike&&!custom?'Try a group photo in Pixel lab.':'';}
 $('notice').textContent='Selected for frame 03 whenever Mike is in the picture. Use Back to game to return.'
};
$('export').onclick=()=>save(preview,photoName+'-'+preview.width+'x'+preview.height+'-'+$('palette').value+'.png');
$('clear').onclick=()=>{loading++;src=day;photoName='312';custom=null;$('file').value='';center();$('notice').textContent='Personal photo cleared.';if(s.phase==='end'){drawSheet();$('extra').textContent=s.mike?'Try a group photo in Pixel lab.':'';}};
day.onload=()=>{if($('lab').open&&src===day)paint()};
night.onload=()=>{if(s&&s.phase==='end')drawSheet()};
title();
