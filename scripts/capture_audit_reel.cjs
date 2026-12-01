'use strict';
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module');
const taskPath=path.resolve(process.argv[2]);
const job=JSON.parse(fs.readFileSync(taskPath,'utf8'));
if(job.visual_mode!=='evidence_reel_v1'||job.capture?.target!=='trivalley-local-application')throw new Error('Unsupported public capture scope');
if(job.automatic_publish!==false||job.allow_paid_media!==false)throw new Error('This capture route is private, no paid media');
const repo=path.resolve(__dirname,'..');
const req=process.env.CAPTURE_NODE_MODULES?createRequire(path.join(process.env.CAPTURE_NODE_MODULES,'package.json')):createRequire(path.join(repo,'tests/trivalley-site/package.json'));
const {chromium,devices}=req('playwright');
const dir=path.join(repo,'output','evidence-'+path.basename(taskPath,'.json'));fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const options={headless:true};
 if(process.env.CAPTURE_SERVERLESS_BROWSER){const {default:c}=await import(process.env.CAPTURE_SERVERLESS_BROWSER);options.executablePath=await c.executablePath();options.args=c.args;}
 const tls=process.env.CAPTURE_LOCAL_PROXY_TLS==='1';
 if(process.env.CAPTURE_USE_ENV_PROXY==='1'){
  const u=new URL(process.env.HTTPS_PROXY||process.env.HTTP_PROXY);options.proxy={server:u.protocol+'//'+u.host};
 }
 if(tls)options.args=[...(options.args||[]),'--ignore-certificate-errors'];
 const browser=await chromium.launch(options);
 try{
  const context=await browser.newContext({...devices['iPhone 14'],viewport:{width:540,height:960},deviceScaleFactor:1,ignoreHTTPSErrors:tls,recordVideo:{dir,size:{width:540,height:960}}});
  const page=await context.newPage();const videoStart=Date.now();
  await page.goto('https://www.trivalley.fit/?utm_source=trivalley_qa',{waitUntil:'domcontentloaded',timeout:45000});
  const button=page.locator('#tv-coaching-hero .primary');await button.waitFor();
  if(await button.getAttribute('href')!=='/coaching#tv-coaching-application')throw new Error('Live application route changed');
  await button.click();
  await page.waitForURL('https://www.trivalley.fit/coaching#tv-coaching-application',{timeout:30000});
  await page.waitForFunction(()=>document.activeElement?.id==='tv-coaching-application',null,{timeout:15000});
  const from=(Date.now()-videoStart)/1000;
  const evidence=await page.evaluate(()=>({url:location.href,focusedId:document.activeElement.id,formFields:document.forms[0].elements.length,documentWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth}));
  if(evidence.formFields!==8||evidence.documentWidth>evidence.viewportWidth+2)throw new Error('Capture acceptance failed');
  await page.waitForTimeout(2400);
  await page.evaluate(()=>window.scrollBy({top:180,behavior:'smooth'}));
  await page.waitForTimeout(3400);
  await page.evaluate(()=>{document.getElementById('tv-coaching-application').scrollIntoView({block:'start',behavior:'smooth'});});
  await page.waitForTimeout(1800);
  const video=page.video();await context.close();
  const source=await video.path();const final=path.join(dir,'application.webm');fs.renameSync(source,final);
  fs.writeFileSync(path.join(dir,'capture.json'),JSON.stringify({observedAt:new Date().toISOString(),clip:'application.webm',trimStartSeconds:from,clipSeconds:7.2,source:'Owner public website, recorded read-only',actions:['Open homepage','Click existing local-coaching link','Observe application heading focus','Scroll blank form'],formSubmitted:false,hasPrivateData:false,...evidence},null,2));
  console.log(JSON.stringify({status:'CAPTURED',directory:dir,...evidence}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
