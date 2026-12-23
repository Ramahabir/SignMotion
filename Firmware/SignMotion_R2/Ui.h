#pragma once
// Single self-contained page in flash. All controls issue the same commands as USB.
static const char PAGE[] = R"SMUI(<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f5f3ed"><title>SignMotion · Hand controller</title>
<link rel="icon" href="data:,">
<style>
:root{--ink:#173934;--dim:#536963;--paper:#f5f3ed;--teal:#006a5b;--accent:#ed844e;--edge:#d5dbd3;--soft:#e1efe9;--red:#9d2e23}
*{box-sizing:border-box} [hidden]{display:none!important}
body{margin:0;background:var(--paper);font:16px/1.42 system-ui,sans-serif;color:var(--ink)}
main,.bar{width:min(100% - 48px,1000px);margin:auto}
header{position:sticky;top:0;background:var(--paper);z-index:2;border-bottom:1px solid var(--edge)}
.bar,.row,nav,.actions,.brand{display:flex;align-items:center;gap:10px}
.bar,.apart{justify-content:space-between}
.bar{height:72px}.brand{font-weight:750;font-size:22px;letter-spacing:-1px}
.logo{display:flex;align-items:center;gap:3px;transform:rotate(-10deg)}
.logo i{width:5px;border-radius:5px;background:var(--teal);height:20px}
.logo i:first-child{height:12px}.logo i:nth-child(2){height:27px}.logo i:last-child{height:16px;background:var(--accent)}
button,input,select{font:inherit;color:inherit;border-radius:10px;border:1px solid #bccbc2;background:#fff;padding:11px 15px;min-height:44px;min-width:0}
button{font-weight:650;cursor:pointer;transition:background .2s}
button:hover:enabled{background:var(--soft)}
button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
button:disabled,select:disabled,input:disabled{opacity:.49;cursor:default}
button.major{background:var(--teal);color:#fff;border-color:var(--teal)}
button.major:hover:enabled{background:#004d43}
button.stop{background:var(--red);color:white;border-color:var(--red)}
button.stop:hover{background:#782014}
nav{gap:26px}nav button{border:0;background:none;padding:14px 0;color:var(--dim);border-radius:0;border-bottom:3px solid transparent}
nav button[aria-pressed=true]{color:var(--ink);border-color:var(--teal)}
p,h1,h2{margin:0}h1{font-size:clamp(28px,4vw,42px);line-height:1.2;letter-spacing:-1.5px;font-weight:680}
h2{font-size:22px;letter-spacing:-.6px;font-weight:660}p,small{color:var(--dim)}small{font-size:14px}
main{padding:12px 0 32px}
.title{margin:24px 0 16px;display:grid;gap:8px}
.grid{display:grid;grid-template-columns:1fr 1.2fr;gap:18px;align-items:start}
.panel,.readout{border-radius:20px;padding:24px}
.feel{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.feel button{display:grid;gap:2px;justify-items:center;padding:10px 4px}.feel b{font-size:22px;line-height:1}
#levels{display:grid;grid-template-columns:repeat(13,1fr);gap:4px}#levels span{text-align:center;font-size:13px;font-weight:650;color:var(--dim)}#levels i{display:block;height:6px;border-radius:3px;background:var(--edge);margin-top:3px}#levels .l1 i{background:#a9d3c6}#levels .l2 i{background:#4fa48f}#levels .l3 i{background:var(--teal)}
.keypad .approx{border-style:dashed}
.panel{background:#fffefa;border:1px solid var(--edge);display:grid;gap:16px}
.readout{background:#123f3b;color:#fff;position:relative;overflow:hidden}
.readout small{color:#c8e0d8}.readout .metric{color:#fbab79}
.metric{font:600 14px/1.4 ui-monospace,monospace;letter-spacing:.03em}
#art{width:100%;max-height:306px;display:block;object-fit:contain}
.track{height:5px;background:#35625c;border-radius:4px;flex:1;overflow:hidden}
.track span{display:block;height:100%;background:#fea873;transition:width .35s}
#link{font-size:14px;font-weight:600}
#link:before{content:'';display:inline-block;height:9px;width:9px;background:currentColor;border-radius:50%;margin-right:7px}
#notice{margin:12px 0 0;font-weight:600;color:var(--red)}
label,.label{font-size:14px;font-weight:660;display:block}
input,select{width:100%}input{font-size:23px;text-transform:uppercase;font-weight:650;letter-spacing:3px}
.keypad{display:grid;grid-template-columns:repeat(8,1fr);gap:7px}
.keypad button{background:#ebf3ee;color:var(--teal);padding:7px;border:1px solid #cbddd2;font-size:19px}
.row>*{min-width:0}.grow>*{flex:1}
.field{display:grid;gap:6px}
#steps{display:flex;flex-wrap:wrap;gap:6px;min-height:34px;margin:4px 0 12px}
#steps span{border-radius:7px;text-align:center;min-width:31px;background:#28534f;padding:5px 8px}
#steps .current{background:#ffbd8b;color:#153b36}
hr{margin:0;border:0;border-top:1px solid var(--edge)}
#channels{display:grid;grid-template-columns:1fr;gap:6px}
#channels button{text-align:left;display:flex;align-items:center;justify-content:space-between}
button[aria-pressed=true]:not(nav button){background:var(--soft);border-color:var(--teal)}
#pulse{font-size:36px;letter-spacing:-1px;line-height:1.1}
#service .row button{padding-inline:6px}
#help{background:#eeeae0;padding:14px 18px;border-radius:12px;margin-top:18px;font-size:14px}
#help b{color:var(--ink)}
@media(max-width:760px){
 main,.bar{width:calc(100% - 28px)}.bar{height:62px}.brand{font-size:18px}.actions{gap:8px}
 button,select{padding:10px 11px}#link{font-size:13px}.grid{grid-template-columns:100%;gap:12px}
 .title{margin:16px 0 12px}.title p{font-size:14px}.panel,.readout{padding:16px}
 #art{width:44%;height:145px;float:left;margin:0 10px 0 -6px}
 #steps{margin:16px 0 8px;min-height:22px}
 #channels{grid-template-columns:1fr 1fr}
 #channels button{display:grid;gap:2px;font-size:14px}
 #channels .metric{font-size:12px}
 #teach .panel:first-child{padding:12px;gap:8px}
}
@media(max-width:375px){.logo{display:none}.brand{font-size:16px}#link:before{display:none}button{font-size:14px}}
</style></head>
<body>
<header><div class="bar">
  <div class="brand"><span class="logo" aria-hidden="true"><i></i><i></i><i></i><i></i></span>SignMotion</div>
  <div class="actions"><span id="link" role="status">Connecting</span><button id="off" class="stop" data-cmd="OFF">Disable</button></div>
</div></header>
<main>
<nav aria-label="Control mode"><button id="practiceTab" aria-pressed="true">Practice</button><button id="setupTab" aria-pressed="false">Calibration</button></nav>
<p id="notice" role="alert"></p>
<section id="practice">
 <div class="title"><h1>Learn fingerspelling</h1><p>Watch the hand, copy the shape, then say how it felt. The pace follows you.</p></div>
 <div class="grid">
  <div class="readout">
   <div class="row apart"><b id="live">Hand at rest</b><span class="metric" id="stage">Idle</span></div>
   <canvas id="art" width="640" height="520" aria-label="Drawing of the commanded hand position"></canvas>
   <div id="steps"></div>
   <div class="row"><small id="count">Ready</small><div class="track"><span id="progress"></span></div></div>
  </div>
  <div class="panel">
   <div class="row apart"><h2>Lesson</h2><button class="major" id="arm" data-cmd="ARM">Start hand</button></div>
   <button id="learn" class="major" data-cmd="LEARN">Show me a letter</button>
   <div class="field"><span class="label" id="ask">How did it feel?</span>
    <div class="feel"><button id="hard" data-cmd="FEEL HARD">Hard<small>Slow down</small></button><button id="okay" data-cmd="FEEL OKAY">Okay<small>Keep going</small></button><button id="easy" data-cmd="FEEL EASY">Easy<small>Speed up</small></button></div>
   </div>
   <div id="levels" aria-label="Comfort per letter"></div>
   <hr>
   <div class="field">
    <label for="word">Spell a word</label>
    <div class="row"><input id="word" autocomplete="off" spellcheck="false" value="WOW" aria-describedby="validation"><button id="clear">Clear</button></div>
    <small id="validation"></small>
   </div>
   <div class="keypad" id="keys"></div>
   <button id="play" class="major">Spell it</button>
   <div class="row grow">
    <div class="field"><label for="pace">Pace</label><select id="pace"><option value="1">Slowest</option><option value="2">Slower</option><option value="3">Normal</option><option value="4">Faster</option><option value="5">Fastest</option></select></div>
    <div class="field"><label for="repeat">Repeat</label><select id="repeat"><option value="1">Once</option><option value="2">Twice</option><option value="3">3 times</option></select></div>
    <div class="field"><label for="yaw">Turn</label><select id="yaw"><option value="-20">Left</option><option value="0">Front</option><option value="20">Right</option></select></div>
   </div>
   <div class="row grow"><button data-cmd="GREET" id="greet">Wave</button><button data-cmd="LOVE" id="love">I love you</button><button id="rest" data-cmd="REST">Rest</button></div>
  </div>
 </div>
</section>
<section id="teach" hidden>
 <div class="title"><h1>Calibrate each axis</h1><p>Start with the horn detached. Teach one unloaded servo at a time. Check the fit with servo power off.</p></div>
 <div class="grid">
  <div class="panel"><div class="row apart"><h2>Channels</h2><span id="saved" class="metric"></span></div><div id="channels"></div></div>
  <div id="service" class="panel">
   <div class="row apart"><h2 id="axis">Index</h2><span class="metric" id="limits"></span></div>
   <p id="guidance"></p>
   <div id="idleButtons" class="row grow"><button id="cal" class="major">Teach axis</button><button id="test">Test saved</button></div>
   <div id="pulse" class="metric"></div>
   <div id="jogs" class="row grow"><button data-cmd="JOG -25">−25</button><button data-cmd="JOG -10">−10</button><button data-cmd="JOG 10">+10</button><button data-cmd="JOG 25">+25</button></div>
   <div id="marks" class="row grow"><button id="start" data-cmd="MARK START">Mark start</button><button id="end" data-cmd="MARK END">Mark end</button></div>
   <button id="save" class="major" data-cmd="SAVE">Save &amp; disable</button>
   <div id="bench" class="row grow"><button data-cmd="MOVE 0">0%</button><button data-cmd="MOVE 25">25%</button><button data-cmd="MOVE 50">50%</button><button data-cmd="MOVE 75">75%</button><button data-cmd="MOVE 100">100%</button></div>
   <small id="serviceTip"></small>
  </div>
 </div>
</section>
<p id="help"><b>Keep fingers clear of the joints.</b> The button on the case cuts servo power at once. The hand also switches off after 60 idle seconds.</p>
</main>
<script>
'use strict';
const el=id=>document.getElementById(id);
const channels=['Index','Middle','Ring','Pinky','Thumb swing','Thumb lift','Wrist','Spread'];
const letters='ABILSUVWYCDFO',approx='CDFO';
const rule='Uses '+[...letters].sort().join(' ')+' and the digits 4 and 5. Dashed keys are approximations.';
const canvas=el('art'), ctx=canvas.getContext('2d');
let state=null,selected=0,teaching=false,pending=false,waiting=false,epoch=0;

function draw(pos,enabled){
  const c=ctx;
  c.clearRect(0,0,640,520);
  c.save();
  c.translate(320,265);
  c.globalAlpha=enabled?1:.46;
  c.lineJoin='round';c.lineCap='round';
  function line(x,y,dx,dy,color,size){
    c.beginPath();c.moveTo(x,y);c.lineTo(x+dx,y+dy);
    c.strokeStyle=color;c.lineWidth=size;c.stroke();
  }
  function disk(x,y,r,color){
    c.beginPath();c.arc(x,y,r,0,Math.PI*2);
    c.fillStyle=color;c.fill();
  }
  const bone='#f6e9cf',joint='#123f3b',hot='#ffae79';
  line(0,130,0,81,'#719a8c',130);
  c.beginPath();c.moveTo(-117,-18);c.lineTo(110,-18);c.lineTo(110,75);
  c.quadraticCurveTo(110,162,54,171);c.lineTo(-45,171);
  c.quadraticCurveTo(-119,161,-119,79);c.fillStyle='#97c4b5';c.fill();
  const s=pos[7]/100;
  [[90,.21*s],[30,0],[-30,-.17*s],[-90,-.25*s]].forEach(([x,lean],i)=>{
    const curl=pos[i]/100, extent=[176,198,182,133][i], y=-30, reach=extent-curl*(extent+92);
    const dx=curl>.5?0:Math.sin(lean)*reach, dy=-reach*Math.cos(lean);
    line(x,y,dx,dy,joint,58);line(x,y,dx,dy,curl>.4?hot:bone,45);
    disk(x,y,8,joint);
  });
  const angle=(pos[4]*1.6-90)*Math.PI/180, size=150*(1-.25*pos[5]/100);
  const tx=-Math.sin(angle)*size,ty=-Math.cos(angle)*size;
  line(100,96,tx,ty,joint,64);line(100,96,tx,ty,pos[5]>20?hot:bone,50);
  disk(100,96,9,joint);
  c.restore();
}
function tab(setup){
  teaching=setup;
  el('practice').hidden=setup;el('teach').hidden=!setup;
  el('practiceTab').setAttribute('aria-pressed',!setup);
  el('setupTab').setAttribute('aria-pressed',setup);
  if(state) render(state);
}
el('practiceTab').onclick=()=>tab(false);
el('setupTab').onclick=()=>tab(true);
function validate(){
  const input=el('word').value.toUpperCase();
  const valid=/^[ABCDFILOSUVWY45]{1,12}$/.test(input);
  el('validation').textContent=valid?rule:'Not in the set yet. '+rule;
  el('validation').style.color=valid?'':'var(--red)';
  el('word').setAttribute('aria-invalid',!valid);
  el('play').disabled=!valid||!state||state.mode!=='Armed'||!state.web||state.step!=='Idle';
}
el('word').oninput=validate;
el('clear').onclick=()=>{el('word').value='';validate();el('word').focus()};
for(const key of 'ABCDFILOSUVWY45'){
  const button=document.createElement('button');button.textContent=key;if(approx.includes(key)){button.className='approx';button.title='Approximation'}
  button.onclick=()=>{if(el('word').value.length<12)el('word').value+=key;validate()};
  el('keys').append(button);
}
channels.forEach((name,i)=>{
  if(!name)return;
  const b=document.createElement('button');b.id='ch'+i;b.textContent=i+' · '+name;
  const hint=document.createElement('span');hint.className='metric';b.append(hint);
  b.onclick=()=>{selected=i;render(state)};el('channels').append(b);
});
for(const key of letters){const m=document.createElement('span');m.textContent=key;m.append(document.createElement('i'));el('levels').append(m)}
function render(s){
  const off=['Off','Fault'].includes(s.mode),active=s.mode==='Armed',cal=s.mode==='Teach',test=s.mode==='Test';
  const own=off||s.web,still=s.step==='Idle',ready=active&&still&&own;
  if(s.ch>=0)selected=s.ch;
  const wrist=selected===6;
  el('link').textContent=s.mode+(own?'':' · USB');
  el('link').style.color=s.mode==='Fault'?'var(--red)':'var(--teal)';
  el('arm').hidden=active;
  el('arm').disabled=!off||s.mask!==255;
  el('rest').disabled=!active||!own;
  el('pace').value=s.pace;[...el('levels').children].forEach((m,i)=>m.className='l'+s.level[i]);
  el('repeat').value=s.repeat;
  el('yaw').value=s.view;
  for(const id of ['pace','repeat','yaw','love','greet','learn'])el(id).disabled=!ready;
  for(const id of ['hard','okay','easy'])el(id).disabled=!ready||s.last==='-';
  el('ask').textContent=s.last==='-'?'How did it feel?':'How did '+s.last+' feel?';
  el('live').textContent=s.mode==='Fault'?'Stopped':s.mask!==255?'Calibration needed':s.note;
  el('stage').textContent=s.step;
  draw(s.pos,active);
  el('steps').replaceChildren();
  [...s.queue].forEach((letter,i)=>{
    const tag=document.createElement('span');tag.textContent=letter==='*'?'ILY':letter;
    if(i===s.index)tag.className='current';el('steps').append(tag);
  });
  el('count').textContent=s.queue?'Pass '+s.round+' / '+s.repeat:off?'Outputs off':'Waiting';
  el('progress').style.width=s.queue?100*(s.index+1)/s.queue.length+'%':'0';
  let done=0;
  channels.forEach((name,i)=>{
    if(!name)return;
    const b=el('ch'+i),ok=s.mask&(1<<i);
    if(ok)done++;
    b.disabled=!off;b.setAttribute('aria-pressed',i===selected);
    b.lastElementChild.textContent=ok?s.ranges[i].join(' → '):'Unset';
  });
  el('saved').textContent=done+' / 8 saved';
  el('axis').textContent=channels[selected];
  el('limits').textContent=wrist?'1250–1750 μs':'600–2400 μs';
  el('guidance').textContent=active?'Disable the hand to work on one axis.':
    !own?'USB is in control. Use Disable before switching.':s.mode==='Fault'?s.note:
    test?'Move within the saved range. Disable to finish.':cal?
    (wrist?'Mark left and right on opposite sides of 1500 μs. Keep the midpoint within 25 μs.':
    (selected===4?'Start: thumb points straight out. End: 70° past vertical, across the palm.':selected===5?'Start: thumb flat along the palm. End: lifted 62°.':selected===7?'Start: fingers parallel. End: index 12° outward.':'Start: finger straight, cord just taut. End: both joints near 83°.')+' Jog in small steps and stop before binding.'):
    'Teach starts at 1500 μs. Test starts at the saved open position or wrist center.';
  el('idleButtons').hidden=!off;el('test').disabled=!(s.mask&(1<<selected));
  el('pulse').hidden=!cal&&!test;el('pulse').textContent=s.us+' μs';
  for(const id of ['jogs','marks','save'])el(id).hidden=!cal||!own;
  el('bench').hidden=!test||!own;
  for(const b of el('bench').children)b.disabled=!still;
  el('start').textContent=(wrist?'Mark left':'Mark open')+(s.mark[0]?' · '+s.mark[0]:'');
  el('end').textContent=(wrist?'Mark right':'Mark closed')+(s.mark[1]?' · '+s.mark[1]:'');
  el('save').disabled=!s.mark[0]||!s.mark[1];
  el('serviceTip').textContent=cal?'Disable discards unsaved changes. Save writes both limits to the board.':
    test?'Target '+s.bench+'% · '+s.step:'Pulse endpoints are in microseconds. Both directions are supported.';
  validate();
}
async function request(command){
  if(!command&&(waiting||pending))return;
  if(command&&pending&&command!=='OFF')return;
  const token=++epoch;
  if(command){pending=true;el('notice').textContent=''}
  waiting=true;
  const cancel=new AbortController(),timeout=setTimeout(()=>cancel.abort(),3500);
  try{
    const response=await fetch(command?'/command':'/status',{
      method:command?'POST':'GET',headers:command?{'X-SignMotion':command}:{},
      cache:'no-store',signal:cancel.signal});
    if(!response.ok)throw Error();
    const data=await response.json();
    if(token!==epoch)return;
    const initial=!state;
    state=data;
    if(initial)tab(data.mask!==255||data.ch>=0);else render(data);
    if(data.error)el('notice').textContent=data.error;
    else if(initial)el('notice').textContent='';
  }catch{
    if(token!==epoch)return;
    state=null;el('link').textContent='Offline';el('link').style.color='var(--red)';
    el('notice').textContent='Link lost. Press the power button on the case and reconnect to SignMotion.';
    for(const b of document.querySelectorAll('section button,select'))b.disabled=true;
  }finally{
    clearTimeout(timeout);
    if(token===epoch){
      if(command)pending=false;
      waiting=false;
      if(state){
        for(const b of document.querySelectorAll('section button,select'))b.disabled=false;
        render(state);
      }
    }
  }
}
document.querySelectorAll('[data-cmd]').forEach(b=>b.onclick=()=>request(b.dataset.cmd));
el('cal').onclick=()=>request('CAL '+selected);
el('test').onclick=()=>request('TEST '+selected);
el('pace').onchange=e=>request('PACE '+e.target.value);
el('repeat').onchange=e=>request('REPEAT '+e.target.value);
el('yaw').onchange=e=>request('VIEW '+e.target.value);
el('play').onclick=()=>request('PLAY '+el('word').value.toUpperCase());
for(const b of document.querySelectorAll('section button,select'))b.disabled=true;
request();setInterval(()=>request(),650);
</script></body></html>)SMUI";
