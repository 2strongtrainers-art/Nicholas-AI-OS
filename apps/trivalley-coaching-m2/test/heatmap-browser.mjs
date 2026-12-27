// Local synthetic end-to-end: exact companion HTML/modules, real CoachingService
// and HTTP handler. Only OAuth and provider release-status/metadata reads are fixtures.
// No production URL request, user credential or real client data is permitted.
import http from "node:http";import fs from "node:fs";import path from "node:path";import {fileURLToPath} from "node:url";import {createRequire} from "node:module";import assert from "node:assert/strict";
import {InMemoryCoachingStore,CoachingService} from "../src/domain.mjs";
import {coachingHttpHandler} from "../src/http.mjs";
import {CANONICAL_OWNER_ID} from "../src/owner-permissions.mjs";
const require=createRequire(path.join(process.env.PUPPETEER_DIR||process.cwd(),"package.json"));
const puppeteer=require("puppeteer-core");
const app=path.resolve(path.dirname(fileURLToPath(import.meta.url)),".."),out=path.resolve(process.argv[2]||"/tmp/tv-heatmap-evidence");fs.mkdirSync(out,{recursive:true});
const store=new InMemoryCoachingStore(),svc=new CoachingService({store});
const coach={sub:CANONICAL_OWNER_ID,orgId:"test-org",role:"coach"},client={sub:"synthetic-client",orgId:"test-org",role:"client"};
for(const person of [coach,client])store.seedMember({id:person.sub,orgId:person.orgId,role:person.role,displayName:person.role==="coach"?"Synthetic coach":"Synthetic leg client"});
for(const id of ["0739","1459","0586","0585","0025"])store.seedExercise(id);
const program=svc.createProgram(coach,{title:"Synthetic leg workout",exercises:["0739","1459","0586"].map(exerciseId=>({exerciseId,sets:3,reps:8,restSeconds:60}))});
svc.publishProgram(coach,program.id);svc.assignProgram(coach,{clientId:client.sub,programId:program.id});
// Explicitly lower a synthetic fixture's targets to demonstrate the top gold
// band with a sensible nine-set session. Production default stays 14.
svc.saveHeatmapSettings(coach,{targets:{quads:3,glutes:3,hamstrings:3}});
let api;
const fakeLogin='export const hasWixCallbackResult=()=>false; export const createWixMemberLogin=()=>({hasPending:()=>false,cancel(){},complete:async()=>({accessToken:location.pathname.includes("coach-login.html")?"synthetic-coach-token":"synthetic-client-token"})});export const installWixCallbackObserver=({onResult})=>({inspect:async()=>{await onResult(location.href);return true;}});';
const mounts={
 "/coach-client.html":"supabase/companion/coach-client.html","/coach-login.html":"supabase/companion/coach-login.html",
 "/coach-client.mjs":"supabase/companion/coach-client.mjs","/coach-login-client.mjs":"supabase/companion/coach-login-client.mjs",
 "/coach-heatmap.mjs":"supabase/companion/coach-heatmap.mjs","/coach-heatmap.css":"supabase/companion/coach-heatmap.css",
 "/heatmap.mjs":"src/heatmap.mjs","/heatmap-catalog.mjs":"src/heatmap-catalog.mjs",
 "/coach-offline-queue.mjs":"src/offline-queue.mjs","/coach-offline-backup.mjs":"src/offline-backup.mjs"
};
const json=(res,v)=>{res.writeHead(200,{"content-type":"application/json"});res.end(JSON.stringify(v))};
const server=http.createServer((req,res)=>{
 const u=new URL(req.url,"http://localhost"),p=u.pathname;
 if(p==="/pilot-status")return json(res,{enrollmentEnabled:true,syncEnabled:true,noticeVersion:"synthetic"});
 if(req.method==="GET"&&req.headers.authorization==="Bearer synthetic-coach-token"){
   const fixtures={"/v1/coach/recovery-points":{currentRevision:1,recoveryPoints:[]},"/v1/coach/release-status":{enrollment_enabled:true,workout_sync_enabled:true,privacy_approved:true,backup_verified:true},"/v1/coach/enrolled-clients":{clients:[{id:client.sub,displayName:"Synthetic leg client"}]},"/v1/coach/invitations":{invitations:[]},"/v1/coach/deletion-requests":{requests:[]}};
   if(Object.hasOwn(fixtures,p))return json(res,fixtures[p]);
 }
 if(p.startsWith("/v1/"))return api(req,res);
 if(p==="/coach-login-wix.mjs"){res.writeHead(200,{"content-type":"text/javascript"});return res.end(fakeLogin)}
 if(p.endsWith(".png")){const file=path.join(app,"../trivalley-opengym/branding/icon-192.png");if(fs.existsSync(file)){res.writeHead(200,{"content-type":"image/png"});return fs.createReadStream(file).pipe(res);}res.writeHead(404);return res.end()}
 if(!Object.hasOwn(mounts,p)){res.writeHead(404);return res.end()}
 let body=fs.readFileSync(path.join(app,mounts[p]),"utf8");
 if(p.endsWith(".html"))body=body.replace("connect-src https://www.wixapis.com https://kszzvzysxwetwapbhzgy.supabase.co","connect-src 'self'").replace("<header>","<p style='color:#e4c17c;font-size:12px'>SYNTHETIC PREVIEW ONLY · test targets: 3 quads/glutes/hamstrings; default 14.</p><header>");
 if(p==="/coach-client.mjs"||p==="/coach-login-client.mjs"){
   body=body.replace(/const CALLBACK="[^"]+";/, 'const CALLBACK=location.origin+location.pathname;').replace(/const API="[^"]+";/,'const API=location.origin;');
 }
 res.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":p.endsWith(".css")?"text/css":"text/javascript","cache-control":"no-store"});res.end(body);
});
await new Promise(r=>server.listen(0,"127.0.0.1",r));const origin="http://127.0.0.1:"+server.address().port;
api=coachingHttpHandler({service:svc,allowedOrigins:[origin],verifyIdentity:async token=>token==="synthetic-coach-token"?coach:token==="synthetic-client-token"?client:null});
const executablePath=process.env.CHROME_PATH||["/usr/bin/google-chrome","/usr/bin/chromium"].find(p=>fs.existsSync(p));
const browser=await puppeteer.launch({executablePath,headless:true,args:["--no-sandbox","--disable-dev-shm-usage","--single-process","--no-zygote","--disable-gpu"]});
const errors=[],external=[];
try{
  const page=await browser.newPage();await page.setViewport({width:390,height:844,deviceScaleFactor:2,isMobile:true,hasTouch:true});
  await page.setRequestInterception(true);page.on("request",req=>{if(!req.url().startsWith(origin+"/")&&!req.url().startsWith("data:")){external.push(req.url());req.abort()}else req.continue()});
  page.on("pageerror",e=>errors.push(e.message));
  await page.goto(origin+"/coach-client.html",{waitUntil:"networkidle0"});
  await page.waitForFunction(()=>!document.querySelector("#training").hidden&&document.querySelectorAll(".mh-pill").length===9);
  assert.equal(await page.$eval("#heatmapPanel [data-hm-score]",e=>e.textContent),"—");
  assert.equal(await page.$eval("[data-muscle=quads]",e=>e.dataset.heat),"0");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  assert.ok(await page.evaluate(()=>[...document.querySelectorAll(".mh-setrow")].every(row=>{const a=row.querySelector(".mh-pill").getBoundingClientRect(),b=row.querySelector(".input-reps").getBoundingClientRect(),c=row.querySelector(".input-weight").getBoundingClientRect();return a.right<=b.left&&b.right<=c.left})));
  await page.$eval("#muscleBoard",e=>e.scrollIntoView({block:"center"}));await page.screenshot({path:path.join(out,"03_body_empty.png"),fullPage:false});
  const first=".mh-pill";await page.click(first);
  await page.waitForFunction(()=>Number(document.querySelector("[data-muscle=quads]").dataset.heat)>0);
  assert.equal(await page.$eval(first,e=>e.getAttribute("aria-pressed")),"true");
  assert.equal(await page.$eval("[data-muscle=chest]",e=>e.dataset.heat),"0");
  await page.click(first);assert.equal(await page.$eval(first,e=>e.getAttribute("aria-pressed")),"false");
  assert.equal(await page.$eval("[data-muscle=quads]",e=>e.dataset.heat),"0");
  await page.click(".mh-swap summary");await page.select(".mh-swap select","0585");await page.click(".mh-swap button");
  assert.equal(await page.$eval(".setline",e=>e.dataset.exerciseId),"0585");
  await page.click(".mh-swap summary");await page.select(".mh-swap select","0739");await page.click(".mh-swap button");
  assert.equal(await page.$eval(".setline",e=>e.dataset.exerciseId),"0739");
  await page.click("#completeAllSets");
  assert.equal(await page.$eval("[data-hm-headline]",e=>e.textContent),"Everything done.");
  for(const muscle of ["quads","glutes","hamstrings"])assert.equal(await page.$eval("[data-muscle="+muscle+"]",e=>e.dataset.heat),"1");
  assert.equal(await page.$eval("[data-muscle=chest]",e=>e.dataset.heat),"0");
  await page.waitForFunction(()=>getComputedStyle(document.querySelector("[data-muscle=quads]")).fill==="rgb(234, 193, 71)");
  await page.select(".mh-region-select","quads");assert.ok((await page.$eval(".mh-detail",e=>e.textContent)).includes("3 / 3 weighted sets"));
  await page.$eval("#heatmapPanel",e=>e.scrollIntoView({block:"start"}));await page.screenshot({path:path.join(out,"04_gold_leg_workout.png"),fullPage:false});
  for(const [name,value] of [["Water",64],["Protein",120],["Sleep",7],["Steps",5000]]){
    for(const field of ["Logged","Your goal"]){const input=await page.$('input[aria-label^="'+name+' '+field+'"]');assert.ok(input);await input.type(String(value));}
  }
  await page.waitForFunction(()=>document.querySelector("[data-hm-score]").textContent==="100");
  await page.click("#habitConsent");await page.click("#saveHabits");try{await page.waitForFunction(()=>document.querySelector("#habitStatus").textContent.includes("saved privately"),{timeout:8000});}catch(e){console.log("Habit status",await page.$eval("#habitStatus",e=>e.textContent),errors);throw e}
  await page.click("#saveWorkout");await page.waitForFunction(()=>document.querySelector("#workoutCount").textContent==="1"&&document.querySelector("#queueStatus").textContent.startsWith("0 pending"));
  assert.equal(store.workouts.size,1);assert.equal(store.habitEntries.size,1);assert.equal(svc.heatmapFor(client,client.sub).heat.muscles.chest.heat,0);
  await page.waitForFunction(()=>document.querySelector("[data-hm-score]").textContent==="100");
  await page.$eval("#habitInputs",e=>e.scrollIntoView({block:"center"}));await page.screenshot({path:path.join(out,"05_habits_saved.png"),fullPage:false});
  await page.$eval("#heatmapPanel",e=>e.scrollIntoView({block:"start"}));const panel=await page.$("#heatmapPanel");await panel.screenshot({path:path.join(out,"06_client_full_panel.png")});
  assert.ok(await page.evaluate(()=>[...document.querySelectorAll(".mh-setrow")].every(row=>row.querySelector(".mh-pill").getBoundingClientRect().right<=row.querySelector(".input-reps").getBoundingClientRect().left)));
  await page.setViewport({width:1200,height:880,deviceScaleFactor:1});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  await page.$eval("#heatmapPanel",e=>e.scrollIntoView({block:"start"}));await page.screenshot({path:path.join(out,"07_desktop.png"),fullPage:false});
  await page.setViewport({width:390,height:844,deviceScaleFactor:2,isMobile:true,hasTouch:true});
  await page.goto(origin+"/coach-login.html",{waitUntil:"networkidle0"});
  await page.waitForFunction(()=>document.querySelector(".mh-coach-board summary"));
  await page.click(".mh-coach-board summary");
  await page.waitForFunction(()=>document.querySelector(".mh-coach-board [data-muscle=quads]")?.dataset.heat==="1");
  assert.equal(await page.$eval(".mh-coach-board [data-muscle=chest]",e=>e.dataset.heat),"0");
  assert.ok((await page.$eval(".mh-coach-board",e=>e.textContent)).includes("No logged sets: chest"));
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  await page.$eval(".mh-coach-board",e=>e.scrollIntoView({block:"center"}));await page.screenshot({path:path.join(out,"08_coach_heatmap.png"),fullPage:false});
  await page.click("#loadHeatmapSettings");await page.waitForFunction(()=>!document.querySelector("#heatmapEditor").hidden);
  const target=await page.$('#heatmapTargets input[data-muscle="quads"]');await target.click({clickCount:3});await target.type("14");await page.click("#saveHeatmapTargets");
  await page.waitForFunction(()=>document.querySelector("#heatmapSettingsStatus").textContent.includes("Saved weekly targets"));
  assert.equal(store.heatmapConfig.targets.quads,14);
  assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
  console.log("HEATMAP_BROWSER_PASS: 390px & desktop; independent SVG states; mark/undo; same-muscle swap; optional habits 100/100; one synced private workout; coach view + editable target; zero external requests.");
}finally{await browser.close();server.close()}
