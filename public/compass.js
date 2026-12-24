'use strict';
const $=s=>document.querySelector(s);
const questions=[
 ['What brings you here?',['A death has occurred','Planning ahead','Supporting someone else']],
 ['Where are you in the process?',['At home','Hospital or care facility','Hospice','Already working with a funeral home','Not applicable / unsure']],
 ['Do you have arrangements in place?',['Yes','Some preferences','No / not sure']]
];
let i=0,answers=[];
function render(){const q=$('#question');$('#progress').value=Math.min(i+1,3);$('#error').textContent='';$('#back').disabled=i===0;$('#next').hidden=i===3;
 if(i===3){$('#step-title').textContent='Your suggested next steps';const ahead=answers[0]==='Planning ahead';const working=answers[1]==='Already working with a funeral home';q.innerHTML='<ol><li>'+ (ahead?'Discuss preferences with your trusted people.':working?'Review the next steps with your funeral director.':'Follow the guidance of the responsible local professionals for your situation.')+'</li><li>'+(answers[2]==='Yes'?'Locate and review any existing arrangements.':'Explore your options and ask a funeral professional for guidance.')+'</li><li>Use the checklist and budget worksheet to prepare questions.</li></ol><a class="eg-btn" href="planner.html">Open checklist</a><a class="eg-btn quiet" href="workspace.html#arrangements">Start private draft</a>';return}
 $('#step-title').textContent=questions[i][0];q.innerHTML=questions[i][1].map(x=>'<label style="display:flex;align-items:center;gap:10px"><input style="width:auto" type="radio" name="answer" value="'+x+'" '+(answers[i]===x?'checked':'')+'>'+x+'</label>').join('');
}
$('#next').onclick=()=>{let v=$('input[name=answer]:checked');if(!v){$('#error').textContent='Choose the closest answer to continue.';return}answers[i]=v.value;i++;render()};
$('#back').onclick=()=>{if(i>0){i--;render()}};$('#reset').onclick=()=>{i=0;answers=[];render()};$('#gentle').onclick=()=>{const on=document.body.classList.toggle('gentle');$('#gentle').setAttribute('aria-pressed',on);$('#gentle').textContent=on?'Standard mode':'Gentle mode'};
const topics=[['burial cremation funeral service memorial','Funeral planning','funeral-planning.html'],['budget cost price payment','Cost & budgeting','cost-budgeting.html'],['document death certificate records','Important documents','important-documents.html'],['grief bereavement support','Grief support','grief-support.html'],['memorial obituary celebration','Memorial services','memorial-services.html'],['home director funeral provider','Find funeral homes','find.html']];
$('#guide').onsubmit=ev=>{ev.preventDefault();const q=$('#query').value.toLowerCase().split(/\W+/).filter(w=>w.length>2);const found=topics.filter(t=>q.some(w=>t[0].includes(w)));$('#guide-result').innerHTML='<p>Suggested reading:</p><ul>'+(found.length?found:topics).map(t=>'<li><a href="'+t[2]+'">'+t[1]+'</a></li>').join('')+'</ul>'};render();
