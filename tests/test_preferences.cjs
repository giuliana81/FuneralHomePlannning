// Offline regression coverage for the selected-fields funeral preference document.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert'),path=require('node:path');
const fake={textContent:'',classList:{toggle(){},add(){}}};
const ctx={document:{querySelector:()=>fake,body:fake},window:{addEventListener(){}},Intl,console};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../public/workspace.js'),'utf8').replace(/\ninit\(\);\s*$/,''),ctx);
const result=vm.runInContext(`
current={id:1,kind:'family',owner:1,name:'Demo',rev:7};me={id:1,name:'Fixture'};
data={arrangement:{title:'<script>fake</script>',for:'Myself',disposition:'Cremation',embalming:'Prefer no embalming',decision:'OPTIONAL-ALIAS',questions:'OPTIONAL-QUESTION',merchandise:'Sample urn',remains:'Example location',culture:'Culture note'},legacy:{wishes:'PRIVATE-LEGACY'},notes:[{note:'PRIVATE-NOTE'}],budget:{limit:99999}};
route='preferences';
const screenWithPlan=screen();
const limited=preferenceDocument(data.arrangement,['care']);
const expanded=preferenceDocument(data.arrangement,['contact','questions']);
route='arrangements'; const formScreen=screen();
data={};route='preferences';const empty=screen();
({screenWithPlan,limited,expanded,formScreen,empty})
`,ctx);
assert(result.formScreen.includes('name="embalming"'));
assert(result.formScreen.includes('name="viewing"'));
assert(result.formScreen.includes('name="remains"'));
assert(result.screenWithPlan.includes('Prefer no embalming'));
assert(result.screenWithPlan.includes('Sample urn'));
assert(result.screenWithPlan.includes('id="preference-print" disabled'));
assert(result.screenWithPlan.includes('&lt;script&gt;fake&lt;/script&gt;'));
assert(!result.screenWithPlan.includes('<script>fake</script>'));
for(const secret of ['OPTIONAL-ALIAS','OPTIONAL-QUESTION','PRIVATE-LEGACY','PRIVATE-NOTE','99999']){
 assert(!result.screenWithPlan.includes(secret),secret+' unexpectedly included');
}
assert(result.limited.includes('Cremation')&&!result.limited.includes('Sample urn')&&!result.limited.includes('Culture note'));
assert(result.expanded.includes('OPTIONAL-ALIAS')&&result.expanded.includes('OPTIONAL-QUESTION')&&!result.expanded.includes('Cremation'));
assert(result.empty.includes('No saved preferences yet')&&!result.empty.includes('id="preference-print"'));
console.log('PASS: funeral preference field coverage, explicit selection, default exclusions, empty state and escaped rendering');
// Exercise selection and confirmation event handlers without relying on a browser.
const controls={
 '#preference-document':{innerHTML:''},'#preference-confirm':{checked:false},'#preference-print':{disabled:true}
};
const choices=[{checked:true,dataset:{preferenceSection:'care'}},{checked:false,dataset:{preferenceSection:'contact'}}];
let printed=0;
ctx.document.querySelector=s=>controls[s]||null;
ctx.document.querySelectorAll=s=>s==='[data-preference-section]'?choices:[];
ctx.window.print=()=>printed++;
vm.runInContext(`data={arrangement:{disposition:'Cremation',decision:'OPTIONAL-ALIAS'}};bind()`,ctx);
controls['#preference-print'].onclick();assert.equal(printed,0);
controls['#preference-confirm'].checked=true;controls['#preference-confirm'].onchange();assert.equal(controls['#preference-print'].disabled,false);
choices[1].checked=true;choices[1].onchange();assert(controls['#preference-print'].disabled);assert(!controls['#preference-confirm'].checked);assert(controls['#preference-document'].innerHTML.includes('OPTIONAL-ALIAS'));
controls['#preference-print'].onclick();assert.equal(printed,0);
controls['#preference-confirm'].checked=true;controls['#preference-confirm'].onchange();controls['#preference-print'].onclick();assert.equal(printed,1);
console.log('PASS: selection changes reset review; print action requires review confirmation');
