// Checks pending/success/error state and repeat-click protection in isolation.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const fake={};
const source=fs.readFileSync(path.join(__dirname,'../public/workspace.js'),'utf8').replace(/\ninit\(\);\s*$/,'');
const ctx={document:{querySelector:()=>fake},window:{addEventListener(){}},Intl,console};
vm.createContext(ctx);vm.runInContext(source,ctx);
(async()=>{
 const b={disabled:false,textContent:'Test development database'},r={dataset:{},textContent:''};
 ctx.b=b;ctx.r=r;
 let resolve;ctx.mock=new Promise(f=>resolve=f);
 vm.runInContext("api=()=>mock",ctx);
 const waiting=vm.runInContext("runDatabaseCheck(b,r)",ctx);
 assert.equal(b.disabled,true);assert.equal(r.dataset.state,'pending');
 await vm.runInContext("runDatabaseCheck(b,r)",ctx);
 resolve({ok:true,fixture_round_trip:true,rolled_back:true,private_table_grants:'none'});await waiting;
 assert.equal(r.dataset.state,'success');assert.match(r.textContent,/^Passed:/);assert.equal(b.disabled,false);
 vm.runInContext("api=async()=>({ok:true})",ctx);
 await vm.runInContext("runDatabaseCheck(b,r)",ctx);
 assert.equal(r.dataset.state,'error');
 vm.runInContext("api=async()=>{throw Error('Connection unavailable')}",ctx);
 await vm.runInContext("runDatabaseCheck(b,r)",ctx);
 assert.equal(r.dataset.state,'error');assert.match(r.textContent,/Connection unavailable/);assert.equal(b.textContent,'Test development database');
 console.log('PASS: inline database feedback pending, success, incomplete check and error states');
})().catch(e=>{console.error(e);process.exitCode=1});
