// Local browser smoke test. Requires Playwright and Chromium, never real accounts.
const {chromium}=require('playwright'), {spawn,execFileSync}=require('node:child_process'), fs=require('node:fs'), os=require('node:os'), path=require('node:path'), assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'), temp=fs.mkdtempSync(path.join(os.tmpdir(),'eg-browser-')), port=18766, base='http://127.0.0.1:'+port;
const python=process.env.PYTHON||'python3';
const server=spawn(python,['server.py'],{cwd:root,env:{...process.env,PORT:String(port),EVERGUIDE_DB:path.join(temp,'test.db'),EVERGUIDE_OUTBOX:path.join(temp,'outbox'),EVERGUIDE_MAIL_MODE:'outbox',EVERGUIDE_ENV:'development',EVERGUIDE_BASE_URL:base},stdio:'ignore'});
const delay=ms=>new Promise(r=>setTimeout(r,ms));
async function token(purpose){
 for(let i=0;i<100;i++){
  if(fs.existsSync(path.join(temp,'outbox'))){
   for(const file of fs.readdirSync(path.join(temp,'outbox'))){
    const msg=execFileSync(python,['-c','from email import policy; from email.parser import BytesParser; import sys; print(BytesParser(policy=policy.default).parse(open(sys.argv[1],"rb")).get_body().get_content())',path.join(temp,'outbox',file)],{encoding:'utf8'});
    const match=msg.match(new RegExp('http://127\\.0\\.0\\.1:'+port+'/workspace\\.html#'+purpose+'=[A-Za-z0-9_-]{43}'));
    if(match)return match[0];
   }
  }
  await delay(50);
 }
 throw Error('Missing test message');
}
(async()=>{
 let browser;
 try{
  for(let i=0;i<100;i++){try{await fetch(base+'/api/me');break}catch(_){await delay(50)}}
  browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[]; page.on('pageerror',err=>errors.push(err.message));
  await page.goto(base+'/workspace.html');
  await page.getByRole('button',{name:'Create an account',exact:true}).click();
  await page.getByLabel('Display name').fill('Fictional Test');
  await page.getByLabel('Email',{exact:true}).fill('browser@example.test');
  await page.getByLabel('Password (12–128 characters)',{exact:true}).fill('testing-password-123');
  await page.getByRole('button',{name:'Create account',exact:true}).click();
  await page.getByText('If this is a new account', {exact:false}).waitFor();
  await page.getByLabel('Email',{exact:true}).fill('browser@example.test');
  await page.getByLabel('Password',{exact:true}).fill('testing-password-123');
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.getByRole('heading',{name:'Verify your email'}).waitFor();
  await page.goto(await token('verify'));
  await page.getByRole('button',{name:'Verify email',exact:true}).click();
  await page.getByRole('heading',{name:'My planning space'}).waitFor();
  await page.getByRole('button',{name:'Sign out'}).click();
  await page.getByRole('button',{name:'Forgot password?'}).click();
  await page.getByLabel('Email',{exact:true}).fill('browser@example.test');
  await page.getByRole('button',{name:'Send password reset link'}).click();
  await page.getByText('If an eligible account exists', {exact:false}).waitFor();
  await page.goto(await token('reset'));
  await page.getByLabel('New password',{exact:true}).fill('new-testing-password-456');
  await page.getByLabel('Confirm new password',{exact:true}).fill('new-testing-password-456');
  await page.getByRole('button',{name:'Reset password',exact:true}).click();
  await page.getByText('Password reset. Sign in with your new password.', {exact:true}).waitFor();
  await page.getByLabel('Email',{exact:true}).fill('browser@example.test');
  await page.getByLabel('Password',{exact:true}).fill('new-testing-password-456');
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.getByRole('heading',{name:'My planning space'}).waitFor();
  assert.deepEqual(errors,[]);
  console.log('PASS: mobile viewport registration, verification, sign-out, recovery, reset, sign-in');
 }finally{if(browser)await browser.close();server.kill();await new Promise(r=>server.once('exit',r));fs.rmSync(temp,{recursive:true,force:true})}
})().catch(err=>{console.error(err);process.exitCode=1});
