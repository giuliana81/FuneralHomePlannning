'use strict';
// Account-backed development workspace. All user-supplied text is escaped.
const $=s=>document.querySelector(s), app=$('#app');
const e=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
let me, spaces=[], current, data={}, route='dashboard', saving=false;
const currency=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(Number(n)||0);
const id=()=>crypto.randomUUID();
const starter=['Contact a funeral professional','Discuss preferences with your family','Ask for itemized estimates','Choose a service style','Organize important documents','Confirm arrangements with the director'];
const navFamily=[['dashboard','Overview'],['arrangements','Arrangements'],['preferences','Preference document'],['tasks','Checklists'],['expenses','Budget & contributions'],['circle','Family Circle'],['calendar','Calendar & guests'],['documents','Document inventory'],['legacy','Legacy & advance plans'],['memorial','Memorial studio'],['aftercare','Aftercare'],['settings','Settings']];
const navPro=[['dashboard','Overview'],['cases','Cases & intake'],['appointments','Appointments'],['catalog','Service catalog'],['staff','Team & vendors'],['kiosk','Kiosk preview'],['settings','Settings']];
async function api(path,method='GET',body){
 const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json',...(me?{'X-CSRF-Token':me.csrf}:{})},...(body?{body:JSON.stringify(body)}: {})});
 const v=await r.json();if(!r.ok)throw Error(v.error||'Request failed.');return v;
}
function status(msg,bad=false){const s=$('#status');if(s){s.textContent=msg;s.classList.toggle('eg-error',bad)}}
function title(h,d){return '<div class="eg-heading"><div><h1>'+e(h)+'</h1><p>'+e(d)+'</p></div></div>'}
function field(label,name,value='',type='text',required=false){return '<label>'+e(label)+'<input name="'+name+'" type="'+type+'" value="'+e(value)+'" '+(required?'required ':'')+(type==='number'?'min="0" step="0.01"':type==='password'?'maxlength="128"':type==='email'?'maxlength="254" autocomplete="email"':'maxlength="160"')+'></label>'}
function area(label,name,value=''){return '<label>'+e(label)+'<textarea name="'+name+'" maxlength="3000">'+e(value)+'</textarea></label>'}
function select(label,name,opts,value=''){return '<label>'+e(label)+'<select name="'+name+'">'+opts.map(o=>'<option '+(o===value?'selected':'')+'>'+e(o)+'</option>').join('')+'</select></label>'}
function panel(h,inner){return '<section class="eg-panel"><h2>'+e(h)+'</h2>'+inner+'</section>'}
function form(key,fields,button='Save changes'){return '<form class="eg-form" data-form="'+key+'">'+fields+'<div><button type="submit">'+button+'</button></div></form>'}
function list(key,items,fmt){return '<ul class="eg-list">'+(items.length?items.map((x,i)=>'<li><div>'+fmt(x)+'</div><div class="eg-actions"><button type="button" class="quiet" data-edit="'+key+'" data-index="'+i+'">Edit</button><button type="button" class="quiet" data-remove="'+key+'" data-index="'+i+'" aria-label="Remove item">Remove</button></div></li>').join(''):'<li class="eg-muted">Nothing added yet.</li>')+'</ul>'}
function get(key,def=[]){return data[key]??def}
async function save(next){if(saving)return;saving=true;try{const result=await api('spaces/'+current.id,'PUT',{data:next,rev:current.rev});current.rev=result.rev;data=next;render();status('Saved.')}catch(err){status(err.message,true)}finally{saving=false}}
function change(key,value){return save({...data,[key]:value})}
function add(key,value){return change(key,[...get(key),{id:id(),...value}])}
function download(name,body,type='application/json'){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
const authNotice='<div class="eg-notice">Development preview. Use test accounts only. In local outbox mode, open the email file in data/mail-outbox to find your link. Real email is sent only when a test delivery provider is configured; Resend staging accepts only the configured test inbox.</div>';
const authStatus='<p id="status" role="status" aria-live="polite" class="eg-status"></p>';
function authForm(key,operation){
 const f=$('[data-form='+key+']');
 f.onsubmit=async ev=>{
  ev.preventDefault();const button=f.querySelector('button[type=submit]');button.disabled=true;
  try{await operation(Object.fromEntries(new FormData(f)))}catch(err){status(err.message,true)}finally{button.disabled=false}
 };
}
function clearAuthState(){me=null;current=null;spaces=[];data={};sessionStorage.removeItem('eg-space')}
function auth(register=false,message=''){
 app.innerHTML='<div class="eg-auth">'+title(register?'Create your account':'Welcome to your planning space','Private local development workspace')+authNotice+form('auth',(register?field('Display name','name','','text',true):'')+field('Email','email','','email',true)+field(register?'Password (12–128 characters)':'Password','password','','password',true),register?'Create account':'Sign in')+'<p><button class="quiet" id="toggle-auth">'+(register?'Already have an account? Sign in':'Create an account')+'</button></p><p><button type="button" class="quiet" id="forgot">Forgot password?</button> <button type="button" class="quiet" id="resend">Resend verification</button></p><a href="saved-local.html">View Version 1 browser-saved plans</a>'+authStatus+'</div>';
 $('#toggle-auth').onclick=()=>auth(!register);$('#forgot').onclick=()=>requestLink('forgot');$('#resend').onclick=()=>requestLink('resend');
 authForm('auth',async v=>{
  await api(register?'register':'login','POST',v);
  if(register){auth(false,'If this is a new account, a verification link has been requested. Open the link before signing in.');return}
  await init();
 });
 if(message)status(message);
}
function requestLink(kind,message=''){
 const resend=kind==='resend';
 app.innerHTML='<div class="eg-auth">'+title(resend?'Resend verification':'Recover your password','Enter your account email to request a new link.')+authNotice+form('request-link',field('Email','email',me?.email||'','email',true),resend?'Send verification link':'Send password reset link')+'<p><button type="button" class="quiet" id="return-auth">Back</button></p>'+authStatus+'</div>';
 $('#return-auth').onclick=()=>init();
 authForm('request-link',async v=>{const result=await api(resend?'resend-verification':'forgot-password','POST',v);status(result.message)});
 if(message)status(message);
}
function pendingVerification(){
 app.innerHTML='<div class="eg-auth">'+title('Verify your email','Confirm your address before opening your planning space.')+authNotice+'<p>Signed in as '+e(me.email)+'.</p><div class="eg-actions"><button id="resend-pending">Resend verification</button><button class="quiet" id="check-verification">I have verified my email</button><button class="quiet" id="signout">Sign out</button></div>'+authStatus+'</div>';
 $('#resend-pending').onclick=()=>requestLink('resend');$('#check-verification').onclick=()=>init();
 $('#signout').onclick=async()=>{try{await api('logout','POST',{});clearAuthState();auth()}catch(err){status(err.message,true)}};
}
function tokenPage(kind,token){
 // Remove the token from the browser URL immediately, retaining it only in this closure.
 history.replaceState(null,'',location.pathname);
 const verify=kind==='verify';
 app.innerHTML='<div class="eg-auth">'+title(verify?'Confirm your email':'Choose a new password',verify?'Confirm your HereAfter account email.':'Choose a unique password of 12–128 characters.')+form('token',verify?'':field('New password','password','','password',true)+field('Confirm new password','confirm_password','','password',true),verify?'Verify email':'Reset password')+'<p><button class="quiet" type="button" id="return-auth">Cancel</button></p>'+authStatus+'</div>';
 $('#return-auth').onclick=()=>init();
 authForm('token',async values=>{
  if(!verify&&values.password!==values.confirm_password)throw Error('Passwords do not match.');
  await api(verify?'verify-email':'reset-password','POST',{token,...values});
  if(verify){await init();status('Email verified. You can now sign in.')}
  else{clearAuthState();auth(false,'Password reset. Sign in with your new password.')}
 });
}
async function init(){
 const match=location.hash.match(/^#(verify|reset)=([A-Za-z0-9_-]+)$/);
 if(match){tokenPage(match[1],match[2]);return}
 try{me=await api('me');if(!me.email_verified){current=null;pendingVerification();return}spaces=await api('spaces');let sid=Number(sessionStorage.getItem('eg-space'));await load(spaces.some(s=>s.id===sid)?sid:spaces[0]?.id)}catch(err){clearAuthState();auth()}
}
async function load(sid){if(!sid)return;current=await api('spaces/'+sid);sessionStorage.setItem('eg-space',sid);data=current.data;route=location.hash.slice(1)||'dashboard';render()}
function render(){
 const items=current.kind==='professional'?navPro:navFamily;
 if(!items.some(x=>x[0]===route))route='dashboard';
 app.innerHTML='<div class="eg-heading"><div><span class="eg-tag">'+(current.kind==='family'?'Family planning':'Professional preview')+'</span><h1>'+e(current.name)+'</h1><p>Welcome, '+e(me.name)+'. Take this one step at a time.</p></div><div class="eg-actions"><button class="quiet" id="signout">Sign out</button></div></div><div class="eg-notice">Development preview — all records must be fictional. Shared workspaces are visible to their members.</div><div class="eg-shell"><aside class="eg-sidebar"><label>Workspace<select id="space-select">'+spaces.map(s=>'<option value="'+s.id+'" '+(s.id===current.id?'selected':'')+'>'+e(s.name)+'</option>').join('')+'</select></label><nav aria-label="Workspace navigation">'+items.map(([r,h])=>'<a href="#'+r+'" '+(r===route?'aria-current="page"':'')+'>'+h+'</a>').join('')+'</nav></aside><div><div id="screen">'+screen()+'</div><p id="status" role="status" class="eg-status"></p></div></div>';
 $('#space-select').onchange=async ev=>{try{location.hash='dashboard';await load(Number(ev.target.value))}catch(err){status(err.message,true)}};
 $('#signout').onclick=async()=>{try{await api('logout','POST',{});clearAuthState();auth()}catch(err){status(err.message,true)}};
 bind();
}
// The existing arrangement object is the single source of truth for this draft.
function arrangementScreen(){
 const v=get('arrangement',{});
 const group=(name,fields)=>'<fieldset class="eg-preference-fieldset"><legend>'+e(name)+'</legend>'+fields+'</fieldset>';
 return title('Arrangement preferences','Draft your wishes for discussion with a funeral director. Leave anything undecided or blank.')+
 panel('Your preferences',form('arrangement',
 group('Planning details',field('Plan title','title',v.title)+select('Planning for','for',['Undecided','Loved one','Myself'],v.for)+field('Preferred funeral home','home',v.home)+field('Decision-maker alias (not a legal designation)','decision',v.decision))+
 group('Care and disposition',select('Disposition','disposition',['Undecided','Burial','Cremation','Green burial','Discuss with director'],v.disposition)+select('Embalming preference','embalming',['Undecided','Prefer embalming','Prefer no embalming','Discuss with director'],v.embalming)+select('Viewing preference','viewing',['Undecided','Open casket','Closed casket','Private viewing','No viewing','Discuss with director'],v.viewing)+field('Venue / cemetery','venue',v.venue)+area('Burial location or cremated remains wishes','remains',v.remains))+
 group('Service and remembrance',select('Service type','service',['Undecided','Traditional service','Memorial','Celebration of life','Graveside','No service'],v.service)+area('Religious & cultural wishes','culture',v.culture)+area('Music, readings, clothing & flowers','details',v.details))+
 group('Merchandise and practical needs',area('Casket, urn, keepsake or other merchandise preferences','merchandise',v.merchandise)+area('Transportation, merchandise and other wishes','other',v.other)+area('Questions to discuss with the funeral director','questions',v.questions)), 'Save preferences'))+
 '<div class="eg-actions"><a class="eg-btn" href="#preferences">Review preference document</a><button data-export="arrangement" class="quiet">Download JSON draft</button><button id="import-v1" class="quiet">Import Version 1 browser draft</button></div><p class="eg-muted">Save changes before reviewing your document. This is a discussion draft, not a contract, authorization or order.</p>';
}
const preferenceGroups=[
 {key:'care',label:'Care and disposition',fields:[['Disposition','disposition'],['Embalming','embalming'],['Viewing','viewing'],['Venue / cemetery','venue'],['Burial or cremated remains','remains']]},
 {key:'service',label:'Service and remembrance',fields:[['Service type','service'],['Religious & cultural wishes','culture'],['Music, readings, clothing & flowers','details']]},
 {key:'merchandise',label:'Merchandise and practical needs',fields:[['Casket, urn and merchandise','merchandise'],['Transportation and other wishes','other']]},
 {key:'contact',label:'Preferred provider and decision-maker alias (optional)',fields:[['Preferred funeral home','home'],['Decision-maker alias','decision']]},
 {key:'questions',label:'Questions for the director (optional)',fields:[['Questions','questions']]}
];
const preferenceDefault=['care','service','merchandise'];
function preferenceValue(v){return typeof v==='string'&&v.trim()?v.trim():'Not specified';}
function preferenceDocument(v,selected){
 const row=([label,key])=>'<div class="eg-preference-row"><dt>'+e(label)+'</dt><dd>'+e(preferenceValue(v[key]))+'</dd></div>';
 const sections=preferenceGroups.filter(g=>selected.includes(g.key)).map(g=>'<section class="eg-preference-section"><h3>'+e(g.label)+'</h3><dl>'+g.fields.map(row).join('')+'</dl></section>').join('');
 return '<div class="eg-preference-brand">HereAfter</div><h2>Funeral preference discussion draft</h2><p class="eg-preference-meta">Fictional staging document · Workspace revision '+e(current.rev)+'</p><dl>'+[['Plan title','title'],['Planning for','for']].map(row).join('')+'</dl>'+sections+
 '<p class="eg-preference-disclaimer">Draft for discussion only. This document does not authorize services, establish decision-making authority, place an order, or guarantee pricing or availability. Confirm all arrangements with a funeral professional. Not an executed legal document.</p>';
}
function preferenceScreen(){
 const v=get('arrangement',{});
 if(!v||typeof v!=='object'||!Object.keys(v).length)return title('Preference document','Prepare a printable summary of your saved arrangement wishes.')+
 panel('No saved preferences yet','<p>Save your arrangement preferences first. You can leave any choice undecided.</p><a class="eg-btn" href="#arrangements">Open arrangements</a>');
 const options=preferenceGroups.map(g=>'<label class="eg-preference-choice"><input type="checkbox" data-preference-section="'+g.key+'" '+(preferenceDefault.includes(g.key)?'checked':'')+'><span>'+e(g.label)+'</span></label>').join('');
 return title('Preference document','Review the exact information you intend to provide to a funeral director.')+
 '<section class="eg-panel" id="preference-controls"><h2>Choose what to include</h2><p>Only saved arrangement fields appear here. Family notes, account information, budgets and legacy records are not included. Review free-text fields for information you do not intend to share.</p><fieldset class="eg-preference-fieldset"><legend>Document sections</legend>'+options+'</fieldset><label class="eg-preference-choice"><input type="checkbox" id="preference-confirm"><span>I reviewed this fictional draft and want to create a copy containing these selected details.</span></label><div class="eg-actions"><button type="button" id="preference-print" disabled>Print / save as PDF</button><a href="#arrangements" class="eg-btn quiet">Edit saved preferences</a></div><p class="eg-muted">Use your browser’s print dialog to save a PDF. Nothing is sent automatically. Sharing or revocation through a funeral home portal is not implemented.</p></section>'+
 '<article class="eg-panel eg-preference-document" id="preference-document" aria-label="Preference document preview">'+preferenceDocument(v,preferenceDefault)+'</article>';
}
function screen(){
 const tasks=get('tasks',starter.map(name=>({name,done:false}))), remaining=tasks.filter(x=>!x.done).length;
 const expense=get('expenses').reduce((a,x)=>a+Number(x.amount||0),0);
 if(route==='dashboard')return title('A little progress goes a long way','Your plans, preferences and next steps in one place.')+(current.kind==='family'?'<div class="eg-grid three">'+[['Open tasks',remaining,'tasks'],['Estimated expenses',currency(expense),'expenses'],['Upcoming events',get('events').length,'calendar']].map(([h,v,r])=>'<article class="eg-card"><p>'+h+'</p><div class="eg-kpi">'+v+'</div><a href="#'+r+'">View details →</a></article>').join('')+'</div>'+panel('Start where you are','<div class="eg-grid"><a class="eg-btn" href="compass.html">Find my next step</a><a class="eg-btn quiet" href="#arrangements">Build an arrangement</a><a class="eg-btn quiet" href="#preferences">Review preference document</a><a class="eg-btn quiet" href="#circle">Coordinate with family</a><a class="eg-btn quiet" href="#legacy">Plan for the future</a></div>'): '<div class="eg-grid three">'+[['Cases',get('cases').length,'cases'],['Appointments',get('appointments').length,'appointments'],['Catalog entries',get('catalog').length,'catalog']].map(([h,v,r])=>'<article class="eg-card"><p>'+h+'</p><div class="eg-kpi">'+v+'</div><a href="#'+r+'">Manage →</a></article>').join('')+'</div>');
 if(route==='arrangements')return arrangementScreen();
 if(route==='preferences')return preferenceScreen();
 if(route==='tasks'||route==='aftercare'){const key=route==='tasks'?'tasks':'aftercare';const items=route==='tasks'?tasks:get('aftercare',['Confirm remaining administrative tasks','Organize receipts','Schedule time with support network','Review remembrance wishes'].map(name=>({name,done:false})));return title(route==='tasks'?'Your checklist':'After the service','Complete one manageable task at a time.')+panel('Track your progress','<progress class="eg-progress" max="'+(items.length||1)+'" value="'+items.filter(x=>x.done).length+'"></progress><p>'+items.filter(x=>x.done).length+' of '+items.length+' completed</p><ul class="eg-list">'+items.map((x,i)=>'<li><label><input type="checkbox" data-check="'+key+'" data-index="'+i+'" '+(x.done?'checked':'')+'><span>'+e(x.name)+(x.owner?'<br><small>'+e(x.owner)+'</small>':'')+'</span></label><button class="quiet" data-remove="'+key+'" data-index="'+i+'">Remove</button></li>').join('')+'</ul>'+form(key,field('New task','name','','text',true)+field('Assigned to (optional)','owner'),'Add task'))+(route==='aftercare'?panel('Support resources','<a href="grief-support.html">Grief support guide</a> · <a href="important-documents.html">Document guidance</a>'):'<button data-print class="quiet">Print checklist</button>')}
 if(route==='expenses')return title('Budget & contributions','Enter your own estimated costs; these are not quotes.')+'<div class="eg-grid three"><article class="eg-card"><p>Budget</p><div class="eg-kpi">'+currency(get('budget',{}).limit)+'</div></article><article class="eg-card"><p>Expenses</p><div class="eg-kpi">'+currency(expense)+'</div></article><article class="eg-card"><p>Contributions recorded</p><div class="eg-kpi">'+currency(get('contributions').reduce((a,x)=>a+Number(x.amount),0))+'</div></article></div>'+panel('Set budget',form('budget',field('Budget limit','limit',get('budget',{}).limit,'number',true)))+panel('Expense estimates',list('expenses',get('expenses'),x=>e(x.name)+' — '+currency(x.amount))+form('expenses',field('Item or service','name','','text',true)+field('Estimated amount','amount','','number',true),'Add expense'))+panel('Contribution record (no payment processing)',list('contributions',get('contributions'),x=>e(x.name)+' — '+currency(x.amount))+form('contributions',field('Contributor alias','name','','text',true)+field('Amount','amount','','number',true),'Record contribution'));
 if(route==='circle')return title('Family Circle','Coordinate with invited members and share responsibilities.')+panel('Members','<div id="members">Loading members…</div>'+(current.owner===me.id?'<button id="invite">Create single-use invitation</button><p id="invite-code" class="eg-muted"></p>':''))+panel('Shared notes',list('notes',get('notes'),x=>'<strong>'+e(x.name)+'</strong><p>'+e(x.note)+'</p>')+form('notes',field('Title','name','','text',true)+area('Note','note'),'Add note'));
 if(route==='calendar')return title('Calendar & guests','Organize service plans and track attendance.')+panel('Events',list('events',get('events'),x=>'<strong>'+e(x.name)+'</strong><br>'+e(x.date)+' · '+e(x.location))+form('events',field('Event name','name','','text',true)+field('Date and time','date','','datetime-local',true)+field('Location','location'),'Add event'))+panel('Guest list',list('guests',get('guests'),x=>e(x.name)+' — '+e(x.status))+form('guests',field('Guest alias','name','','text',true)+select('RSVP','status',['Pending','Attending','Not attending']),'Add guest'));
 if(route==='documents')return title('Document inventory','Track documents without uploading sensitive files.')+panel('Inventory',list('documents',get('documents'),x=>e(x.name)+' — '+e(x.status))+form('documents',field('Document type','name','','text',true)+select('Status','status',['Needed','Requested','Located','Reviewed']),'Add document'))+'<p class="eg-notice">Encrypted file uploads and malware scanning are not implemented. Never enter document numbers, passwords or actual records.</p>';
 if(route==='legacy'){const v=get('legacy',{});return title('HereAfter Legacy','Save advance preferences and memories as fictional drafts.')+panel('Advance planning',form('legacy',field('Plan title','title',v.title)+area('Personal wishes and traditions','wishes',v.wishes)+area('Life story and memories','story',v.story)+area('Letter to loved ones','letter',v.letter)+field('Trusted contact alias','contact',v.contact)+field('Review reminder date','review',v.review,'date')))+panel('Memory archive',list('memories',get('memories'),x=>'<strong>'+e(x.name)+'</strong><p>'+e(x.note)+'</p>')+form('memories',field('Memory title','name','','text',true)+area('Memory','note'),'Add memory'))+'<button data-export="legacy" class="quiet">Export preferences</button>'}
 if(route==='memorial'){const v=get('memorial',{});return title('Memorial studio','Create a private, printable remembrance draft.')+panel('Memorial details',form('memorial',field('Name or alias','name',v.name)+field('Life dates','dates',v.dates)+area('Life story / obituary','story',v.story)+area('Service details','service',v.service)))+panel('Memorial preview','<div class="eg-card" style="text-align:center;background:#f4e9ed"><span class="eg-tag">In loving memory</span><h2>'+e(v.name||'A life remembered')+'</h2><p>'+e(v.dates)+'</p><p style="white-space:pre-wrap">'+e(v.story||'Your tribute will appear here.')+'</p><p>'+e(v.service)+'</p></div>')+panel('Private guestbook',list('condolences',get('condolences'),x=>'<strong>'+e(x.name)+'</strong><p>'+e(x.note)+'</p>')+form('condolences',field('Contributor alias','name','','text',true)+area('Message','note'),'Add message'))+'<button data-print>Print memorial</button>'}
 if(route==='cases')return title('Cases & intake','Create fictional cases and track arrangement review.')+panel('Active cases',list('cases',get('cases'),x=>'<strong>'+e(x.name)+'</strong> · '+e(x.status)+'<p>'+e(x.note)+'</p>')+form('cases',field('Case alias','name','','text',true)+select('Stage','status',['New','Review','Consultation','Arrangements','Complete'])+area('Case summary','note'),'Add case'));
 if(route==='appointments')return title('Appointments','Schedule local demonstration consultations.')+panel('Appointments',list('appointments',get('appointments'),x=>e(x.name)+' · '+e(x.date)+' · '+e(x.status))+form('appointments',field('Consultation title','name','','text',true)+field('Date / time','date','','datetime-local',true)+select('Status','status',['Requested','Confirmed','Cancelled']),'Add appointment'));
 if(route==='catalog'||route==='kiosk')return title(route==='kiosk'?'Service selection kiosk':'Service & merchandise catalog','Illustrative entries only; no real availability or sales.')+(route==='catalog'?panel('Manage offerings',list('catalog',get('catalog'),x=>e(x.name)+' — '+currency(x.amount))+form('catalog',field('Service / product name','name','','text',true)+select('Category','category',['Service','Casket','Urn','Keepsake','Other'])+field('Illustrative price','amount','','number',true)+area('Description','note'),'Add offering')):'<div class="eg-grid">'+get('catalog').map(x=>'<article class="eg-card"><span class="eg-tag">'+e(x.category)+'</span><h2>'+e(x.name)+'</h2><p>'+e(x.note)+'</p><p>'+currency(x.amount)+'</p><label><input type="checkbox" class="kiosk-choice" data-price="'+Number(x.amount)+'"> Select</label></article>').join('')+'</div><p id="kiosk-total">Estimate: $0.00</p><button id="clear-kiosk">Clear session</button>');
 if(route==='staff')return title('Team & vendors','Track fictional team and vendor responsibilities.')+panel('Team directory',list('staff',get('staff'),x=>e(x.name)+' — '+e(x.role))+form('staff',field('Staff or vendor alias','name','','text',true)+field('Role or responsibility','role','','text',true),'Add entry'));
 if(route==='settings')return title('Workspace settings','Manage private local development spaces and account data.')+panel('Create a workspace',form('new-space',field('Workspace name','name','','text',true)+select('Workspace type','kind',['family','professional']),'Create workspace'))+panel('Join an existing workspace',form('join',field('Single-use invite code','code','','text',true),'Join workspace'))+panel('Data and privacy','<div class="eg-actions"><button id="export-all">Export workspace JSON</button><a class="eg-btn quiet" href="privacy.html">Privacy information</a></div>')+panel('Delete development account',form('delete-account',field('Confirm password','password','','password',true),'Delete account and owned spaces'));
 return '';
}
function defaultList(key){return key==='tasks'?get(key,starter.map(name=>({name,done:false}))):key==='aftercare'?get(key,['Confirm remaining administrative tasks','Organize receipts','Schedule time with support network','Review remembrance wishes'].map(name=>({name,done:false}))):get(key)}
function bind(){
 document.querySelectorAll('[data-form]').forEach(f=>f.onsubmit=async ev=>{
  ev.preventDefault();const key=f.dataset.form;const v=Object.fromEntries(new FormData(f));
  try{
   if(key==='new-space'||key==='join'){const r=await api(key==='join'?'join':'spaces','POST',v);spaces=await api('spaces');location.hash='dashboard';await load(r.id);return}
   if(key==='delete-account'){if(!confirm('Permanently delete this development account and all owned workspaces? Shared records in other workspaces remain.'))return;await api('delete-account','POST',v);clearAuthState();auth();return}
   if(key==='arrangement')await change(key,{...get('arrangement',{}),...v});
   else if(['budget','legacy','memorial'].includes(key))await change(key,v);
   else if(['tasks','aftercare'].includes(key))await change(key,[...defaultList(key),{...v,done:false,id:id()}]);
   else await add(key,v);
  }catch(err){status(err.message,true)}
 });
 document.querySelectorAll('[data-edit]').forEach(b=>b.onclick=()=>{
  const k=b.dataset.edit,index=Number(b.dataset.index),record=get(k)[index], source=document.querySelector('[data-form="'+k+'"]');
  if(!source||!record)return;
  const dialog=document.createElement('dialog');dialog.className='eg-panel';dialog.innerHTML='<h2>Edit entry</h2><form class="eg-form">'+source.innerHTML+'<button type="button" class="quiet" data-cancel>Cancel</button></form>';
  document.body.append(dialog);
  const f=dialog.querySelector('form');for(const el of f.elements)if(el.name&&record[el.name]!=null)el.value=record[el.name];
  dialog.querySelector('[data-cancel]').onclick=()=>dialog.close();
  f.onsubmit=async(ev)=>{ev.preventDefault();const v=Object.fromEntries(new FormData(f));dialog.close();await change(k,get(k).map((x,i)=>i===index?{...x,...v}:x))};
  dialog.addEventListener('close',()=>dialog.remove());dialog.showModal();
 });
 document.querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>{const k=b.dataset.remove;change(k,defaultList(k).filter((_,i)=>i!==Number(b.dataset.index)))});
 document.querySelectorAll('[data-check]').forEach(b=>b.onchange=()=>{const k=b.dataset.check;change(k,defaultList(k).map((x,i)=>i===Number(b.dataset.index)?{...x,done:b.checked}:x))});
 if($('#preference-print')){
  const preview=$('#preference-document'), approval=$('#preference-confirm'), print=$('#preference-print');
  const choices=[...document.querySelectorAll('[data-preference-section]')];
  const update=()=>{preview.innerHTML=preferenceDocument(get('arrangement',{}),choices.filter(c=>c.checked).map(c=>c.dataset.preferenceSection));approval.checked=false;print.disabled=true};
  choices.forEach(c=>c.onchange=update);
  approval.onchange=()=>{print.disabled=!approval.checked};
  print.onclick=()=>{if(approval.checked)window.print()};
 }
 document.querySelectorAll('[data-print]').forEach(b=>b.onclick=()=>window.print());
 document.querySelectorAll('[data-export]').forEach(b=>b.onclick=()=>download('hereafter-'+b.dataset.export+'.json',JSON.stringify(get(b.dataset.export,{}),null,2)));
 if($('#import-v1'))$('#import-v1').onclick=()=>{try{const raw=JSON.parse(localStorage.getItem('everguide-v1:arrangement')||'null');if(!raw){status('No Version 1 draft found in this browser origin.',true);return}if(!confirm('Import this browser draft into your current shared workspace? It will replace the arrangement preferences. Use fictional data only.'))return;change('arrangement',{title:raw.planName||'',for:raw.planningFor==='Myself (preplanning)'?'Myself':'Loved one',service:raw.service||'Undecided',disposition:raw.disposition||'Undecided',venue:raw.venue||'',other:[raw.casket,raw.urn,...(Array.isArray(raw.extras)?raw.extras:[])].filter(Boolean).join(', ')});}catch(err){status('Draft could not be imported.',true)}};
 if($('#export-all'))$('#export-all').onclick=()=>download('hereafter-workspace.json',JSON.stringify({name:current.name,data},null,2));
 if($('#invite'))$('#invite').onclick=async()=>{try{const r=await api('spaces/'+current.id+'/invite','POST',{});$('#invite-code').textContent='Share privately with one trusted test user. Expires in 24 hours: '+r.code}catch(err){status(err.message,true)}};
 if($('#members'))(async()=>{try{const rows=await api('spaces/'+current.id+'/members');if(!$('#members'))return;$('#members').innerHTML='<ul class="eg-list">'+rows.map(x=>'<li>'+e(x.name)+(x.id===current.owner?' (owner)':current.owner===me.id?'<button class="quiet" data-revoke="'+x.id+'">Revoke access</button>':'')+'</li>').join('')+'</ul>';document.querySelectorAll('[data-revoke]').forEach(b=>b.onclick=async()=>{if(!confirm('Remove this member’s access to the workspace?'))return;try{await api('spaces/'+current.id+'/members','DELETE',{uid:Number(b.dataset.revoke)});render()}catch(err){status(err.message,true)}})}catch(err){status(err.message,true)}})();
 const kiosk=()=>{if($('#kiosk-total'))$('#kiosk-total').textContent='Estimate: '+currency([...document.querySelectorAll('.kiosk-choice:checked')].reduce((n,x)=>n+Number(x.dataset.price),0))};
 document.querySelectorAll('.kiosk-choice').forEach(b=>b.onchange=kiosk);
 if($('#clear-kiosk'))$('#clear-kiosk').onclick=()=>{document.querySelectorAll('.kiosk-choice').forEach(b=>b.checked=false);kiosk()};
}
window.addEventListener('hashchange',()=>{if(/^#(verify|reset)=/.test(location.hash)){init();return}if(me&&current){route=location.hash.slice(1)||'dashboard';render()}});
init();
