// DOM-free smoke test: executes every workspace screen with fictional fixtures.
// Not a substitute for browser interaction or accessibility testing.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert'),path=require('node:path');
const fake={onclick:null,setAttribute(){},textContent:'',classList:{toggle(){},add(){}}};
const code=fs.readFileSync(path.join(__dirname,'../public/workspace.js'),'utf8').replace(/\ninit\(\);\s*$/,'');
const ctx={document:{querySelector:()=>fake,body:fake},window:{addEventListener(){}},localStorage:{getItem(){return null}},Intl,console,crypto:require('node:crypto').webcrypto};
vm.createContext(ctx);vm.runInContext(code,ctx);
const result=vm.runInContext(`
current={id:1,kind:'family',owner:1,name:'Demo',rev:0};me={id:1,name:'Test'};
data={arrangement:{title:'<script>test</script>'},notes:[{name:'<img src=x>',note:'Example'}],cases:[{name:'Case example',status:'New'}],catalog:[{name:'Urn',amount:100,category:'Urn'}]};
const results=[];
for(const [name] of navFamily){route=name;results.push([name,screen()]);}
current.kind='professional';
for(const [name] of navPro){route=name;results.push([name,screen()]);}
results
`,ctx);
for(const [name,html] of result){assert(html.length>100,name+' did not render');assert(!html.includes('<script>test</script>'),'Unescaped script');assert(!html.includes('<img src=x>'),'Unescaped image');}
console.log('PASS: '+result.length+' workspace screen render templates, escaping of fictional content');
