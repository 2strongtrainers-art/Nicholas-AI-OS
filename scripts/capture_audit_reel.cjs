'use strict';
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module'),{execFileSync}=require('node:child_process');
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
  const page=await context.newPage();
  const homeResponse=await page.goto('https://www.trivalley.fit/?utm_source=trivalley_qa&tv_qa_capture='+Date.now(),{waitUntil:'domcontentloaded',timeout:45000});
  const publicHtml=await homeResponse.text();
  const servedLayoutFix=publicHtml.includes('form.prepend(heading)');
  const button=page.locator('#tv-coaching-hero .primary');await button.waitFor();
  if(await button.getAttribute('href')!=='/coaching#tv-coaching-application')throw new Error('Live application route changed');
  await button.click();
  await page.waitForURL('https://www.trivalley.fit/coaching#tv-coaching-application',{timeout:30000});
  await page.waitForFunction(()=>document.activeElement?.id==='tv-coaching-application',null,{timeout:15000});
  await page.locator('#tv-online-coaching-conversion-v1').waitFor();
  await page.locator('#tv-ask-nick-launch').waitFor();
  await page.evaluate(()=>document.fonts.ready);
  // Prepare the shot after native and custom layout have settled. This is a
  // reframed destination recording, not a page-load-speed measurement.
  await page.waitForTimeout(1600);
  await page.locator('#form-7cd5eadd-6db0-4e9f-9200-ab0e38475a88').evaluate(f=>f.scrollIntoView({block:'start',behavior:'auto'}));
  await page.waitForTimeout(300);
  const evidence=await page.evaluate(()=>{const h=document.getElementById('tv-coaching-application'),f=document.getElementById('form-7cd5eadd-6db0-4e9f-9200-ab0e38475a88'),field=[...f.querySelectorAll('input:not([type="hidden"])')].find(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'});return{url:location.href,focusedId:document.activeElement.id,formFields:f.elements.length,headingTop:h.getBoundingClientRect().top,firstFieldTop:field?.getBoundingClientRect().top,headingBelongsToForm:f.contains(h),formTop:f.getBoundingClientRect().top,viewportHeight:innerHeight,documentWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth};});
  if(evidence.formFields!==8||evidence.documentWidth>evidence.viewportWidth+2)throw new Error('Capture acceptance failed');
  if(!Number.isFinite(evidence.firstFieldTop)||evidence.firstFieldTop< -1||evidence.firstFieldTop>=evidence.viewportHeight)throw new Error('Application is not visibly framed: '+JSON.stringify(evidence));
  await page.waitForTimeout(2400);
  await page.evaluate(()=>window.scrollBy({top:180,behavior:'smooth'}));
  await page.waitForTimeout(3400);
  await page.evaluate(()=>{document.getElementById('tv-coaching-application').scrollIntoView({block:'start',behavior:'smooth'});});
  await page.waitForTimeout(1800);
  const video=page.video();await context.close();
  const source=await video.path();const final=path.join(dir,'application.webm');fs.renameSync(source,final);
  const duration=Number(execFileSync('ffprobe',['-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',final],{encoding:'utf8'}).trim());
  if(duration<7.2)throw new Error('Recording is shorter than the required clip');
  fs.writeFileSync(path.join(dir,'capture.json'),JSON.stringify({observedAt:new Date().toISOString(),clip:'application.webm',trimStartSeconds:duration-7.2,clipSeconds:7.2,source:'Owner public website, recorded read-only',recordingType:'Reframed destination; not a page-load or navigation-time measurement',actions:['Open homepage','Click existing local-coaching link','Observe application heading focus','Reframe the destination after layout settles','Scroll blank form'],formSubmitted:false,hasPrivateData:false,servedLayoutFix,...evidence},null,2));
  console.log(JSON.stringify({status:'CAPTURED',directory:dir,...evidence}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
