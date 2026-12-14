import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const root = path.resolve(process.argv[2] || 'upstream/frontend/dist');
const screenshot = process.argv[3] || '/tmp/trivalley-browser.png';
const types = { '.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.webmanifest':'application/manifest+json' };
let server;
let url = process.env.TV_LIVE_URL ? process.env.TV_LIVE_URL.replace(/\/?$/, '/') : '';
if (!url) {
server = http.createServer((req,res) => {
  const pathname = new URL(req.url, 'http://localhost').pathname;
  const relative = decodeURIComponent(pathname).replace(/^\/+/, '') || 'index.html';
  const filepath = path.resolve(root, relative);
  if (!(filepath === root || filepath.startsWith(root + path.sep)) || !fs.existsSync(filepath) || !fs.statSync(filepath).isFile()) {
    res.writeHead(404, {'Content-Type':'text/plain'});res.end('Not found');return;
  }
  res.writeHead(200, {'Content-Type':types[path.extname(filepath)] || 'application/octet-stream', 'Cache-Control':'no-store'});
  fs.createReadStream(filepath).pipe(res);
});
await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
url = 'http://127.0.0.1:' + server.address().port + '/';
}
const chrome = [process.env.CHROME_PATH,'/usr/bin/google-chrome','/usr/bin/google-chrome-stable','/usr/bin/chromium','/usr/bin/chromium-browser'].find(p => p && fs.existsSync(p));
if (!chrome) throw new Error('No Chrome/Chromium executable available for actual-browser QA');
let browser;
let observedPage;
const findings = [];
const deliveryDiagnostics = [];
const libraryV3 = process.env.TV_EXPECT_LIBRARY_V3 === '1';
const expectCompactVerse = process.env.TV_EXPECT_COMPACT_VERSE === '1';
const expectV4 = process.env.TV_EXPECT_V4 === '1';
try {
  browser = await puppeteer.launch({executablePath:chrome,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
  const page = await browser.newPage();
  observedPage = page;
  page.on('requestfailed', request => deliveryDiagnostics.push({url:request.url(),failure:request.failure()?.errorText}));
  page.on('response', async response => {
    if (!/\/(?:tv-sw\.js|tv-release\.json|manifest\.json)(?:\?|$)/.test(response.url())) return;
    const record={url:response.url(),status:response.status(),contentType:response.headers()['content-type'],retryAfter:response.headers()['retry-after'],requestId:response.headers()['x-wix-request-id']};
    if (!response.ok() || record.contentType?.includes('text/html')) {
      try {record.bodyPrefix=(await response.text()).slice(0,300)} catch {}
    }
    deliveryDiagnostics.push(record);
  });
  await page.setViewport({width:390,height:844,deviceScaleFactor:2,isMobile:true,hasTouch:true});
  let intentionalOffline = false;
  page.on('pageerror',e => findings.push('PAGEERROR: '+e.message));
  page.on('console',m => {
    if(m.type()==='warn' || m.type()==='warning') deliveryDiagnostics.push({console:m.type(),text:m.text()});
    if(m.type()==='error' && !(intentionalOffline && m.text().includes('ERR_INTERNET_DISCONNECTED'))) findings.push('CONSOLE: '+m.text());
  });
  const response = await page.goto(url,{waitUntil:'networkidle0',timeout:25000});
  if (process.env.TV_EXPECTED_JS) {
    const script = await page.evaluate(() => [...document.scripts].find(s => s.src.includes('/assets/index-'))?.src || '');
    if (!script.includes(process.env.TV_EXPECTED_JS)) throw new Error('Live host is not serving the expected release: ' + script);
  }
  if (response.status() !== 200) throw new Error('App HTTP '+response.status());
  await page.waitForFunction(() => (document.querySelector('h1')?.textContent?.includes('TriValley FIT') || document.querySelector('h1')?.textContent?.includes('Today')),{timeout:18000});
  const initial = await page.evaluate(() => ({title:document.title, text:document.body.innerText.slice(0,1800), unit:JSON.parse(localStorage.getItem('gym_state_v1')||'{}').unit}));
  if (expectV4) {
    await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-today-hero"]'), {timeout:10000});
    const hero = await page.evaluate(() => {
      const btn = document.querySelector('[data-testid="tv-start-primary"]');
      const root = document.querySelector('[data-testid="tv-today-hero"]');
      return {text:btn?.textContent || '', rect: btn?.getBoundingClientRect().toJSON(),
        screenHeight: innerHeight, sideways: document.documentElement.scrollWidth > innerWidth + 2,
        sourceVisible: !!document.querySelector('.tv-v4-topbar a[aria-label*="corresponding source"]')};
    });
    if (!hero.text.includes('Choose a workout') || hero.rect.bottom > hero.screenHeight
      || hero.sideways || !hero.sourceVisible) {
      throw new Error('v4 Home hero, viewport reflow, or source link failed: ' + JSON.stringify(hero));
    }
  }
  await page.screenshot({path:screenshot,fullPage:true});
  if (!initial.text.includes('Ready to train?')) throw new Error('First-use onboarding missing: '+initial.text.slice(0,450));
  if (!initial.text.includes('Choose a workout')) throw new Error('No immediate workout action in onboarding');
  if (initial.text.includes('Let the Coach build it')) throw new Error('Fake AI Coach visible');
  if (initial.unit && initial.unit !== 'lb') throw new Error('US-first weight unit default missing');

  // Real first-day Bible verse: appears once, can be dismissed, revisited and opted out of.
  await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-daily-verse"]'), {timeout:12000});
  if (expectCompactVerse) {
    const banner = await page.$eval('[data-testid="tv-daily-verse"]', node => ({
      isBanner: node.classList.contains('tv-verse-banner') || node.classList.contains('tv-home-verse-card'),
      inline: getComputedStyle(node).position !== 'fixed',
      hasFullModal: !!document.querySelector('[aria-modal="true"]')
    }));
    if (!banner.isBanner || banner.hasFullModal || (expectV4 && !banner.inline)) throw new Error('Daily verse blocks first-run workout dashboard');
  }
  const verseBefore = await page.evaluate(() => ({
    reference: document.querySelector('.tv-verse-ref')?.textContent,
    quote: document.querySelector('.tv-verse-quote')?.textContent,
    day: localStorage.getItem('tv_daily_verse_last_shown_v1')
  }));
  if (!verseBefore.reference?.includes('KJV') || !verseBefore.quote || !/^\d{4}-\d{2}-\d{2}$/.test(verseBefore.day || '')) {
    throw new Error('Verse reference, source or once-per-day storage missing');
  }
  await page.click('[data-testid="tv-verse-dismiss"]');
  await page.waitForFunction(() => !document.querySelector('[data-testid="tv-daily-verse"]'), {timeout:4000});
  await page.reload({waitUntil:'networkidle0', timeout:20000});
  await page.waitForFunction(() => (document.querySelector('h1')?.textContent?.includes('TriValley FIT') || document.querySelector('h1')?.textContent?.includes('Today')), {timeout:12000});
  if (await page.$('[data-testid="tv-daily-verse"]')) throw new Error('Verse repeats after dismissal on same local day');
  await page.click('[data-testid="tv-client-more"] summary');
  await page.click('[data-testid="tv-daily-verse-trigger"]');
  await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-daily-verse"]'), {timeout:4000});
  const reread = await page.$eval('.tv-verse-ref', node => node.textContent);
  if (reread !== verseBefore.reference) throw new Error('Manual revisit changed the same-day verse');
  if (expectCompactVerse && !await page.$('[data-testid="tv-daily-verse"] [role="dialog"][aria-modal="true"]')) {
    throw new Error('Manual scripture details did not reopen the accessible full dialog');
  }
  await page.click('[data-testid="tv-verse-dismiss"]');

  await page.evaluate(()=>{location.hash='#/plan'});
  await page.waitForSelector('[data-testid="tv-ready-programs"]');
  const clicked = await page.evaluate(() => {
    const button=[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Load starter plan'));
    if(!button)return false;button.click();return true;
  });
  if(!clicked)throw new Error('Starter plan button missing');
  await page.waitForFunction(() => {
    const s=JSON.parse(localStorage.getItem('gym_state_v1')||'{}');
    return Array.isArray(s.routines) && s.routines.length===3 && Object.keys(s.week||{}).length>=3 && s.unit==='lb';
  },{timeout:10000});
  await page.evaluate(()=>{location.hash='#/home'});
  await page.reload({waitUntil:'networkidle0',timeout:20000});
  await page.waitForFunction(() => (document.querySelector('h1')?.textContent?.includes('TriValley FIT') || document.querySelector('h1')?.textContent?.includes('Today')),{timeout:15000});
  const persisted=await page.evaluate(() => JSON.parse(localStorage.getItem('gym_state_v1')||'{}').routines?.length);
  if(persisted!==3)throw new Error('Starter plan was not persisted after reload');
  await page.evaluate(()=>{location.hash='#/workout'});
  await page.waitForFunction(()=>document.body.innerText.includes('Start workout'),{timeout:12000});
  const workout=await page.evaluate(()=>document.body.innerText);
  if(!workout.includes('Push Day'))throw new Error('Push Day not accessible in workout chooser');

  // Real workout acceptance: start a planned routine, mark a set, finish early, and confirm saved history.
  const selected=await page.evaluate(() => {
    const item=[...document.querySelectorAll('button')].find(el=>el.textContent.trim()==='Start Push Day');
    if(!item)return false;item.click();return true;
  });
  if(!selected)throw new Error('Cannot select Push Day from workout chooser');
  await page.waitForFunction(()=>document.body.innerText.includes('Quick check-in'),{timeout:10000});
  const skipped=await page.evaluate(() => {
    const b=[...document.querySelectorAll('button')].find(el=>el.textContent.includes('Start without weighing in'));
    if(!b)return false;b.click();return true;
  });
  if(!skipped)throw new Error('Cannot skip optional bodyweight check-in');
  await page.waitForFunction(() => JSON.parse(localStorage.getItem('gym_state_v1')||'{}').active?.entries?.length>=1,{timeout:10000});
  await page.evaluate(() => [...document.querySelectorAll('button')].find(b => b.textContent === 'One exercise')?.click());
  await page.waitForSelector('.setrow [role="checkbox"]');
  const setChecked=await page.evaluate(() => {
    const box=document.querySelector('.setrow [role="checkbox"]');
    if(!box)return false;box.click();return true;
  });
  if(!setChecked)throw new Error('Cannot find exercise set checkbox');
  await page.waitForFunction(() => JSON.parse(localStorage.getItem('gym_state_v1')||'{}').active?.entries?.[0]?.sets?.[0]?.done===true,{timeout:10000});
  await page.evaluate(() => document.querySelector('button[aria-label="Finish"]')?.click());
  await page.waitForFunction(()=>document.body.innerText.includes('Finish early?'),{timeout:10000});
  const confirmed=await page.evaluate(() => {
    const b=[...document.querySelectorAll('button')].find(el=>el.textContent.trim()==='Save partial workout');
    if(!b)return false;b.click();return true;
  });
  if(!confirmed)throw new Error('Cannot confirm finishing workout');
  await page.waitForFunction(() => {
    const s=JSON.parse(localStorage.getItem('gym_state_v1')||'{}');
    return !s.active && s.workouts?.length===1 && s.workouts[0].entries?.some(e=>e.sets.some(x=>x.done));
  },{timeout:10000});
  await page.evaluate(() => {
    const b=[...document.querySelectorAll('button')].find(el=>el.textContent.trim()==='Nice!');
    b?.click();
  });
  const recorded=await page.evaluate(()=>JSON.parse(localStorage.getItem('gym_state_v1')||'{}').workouts?.length);
  if(recorded!==1)throw new Error('Workout not recorded after finish');

  await page.evaluate(()=>{location.hash='#/settings'});
  await page.waitForFunction(()=>document.querySelector('h1')?.textContent?.includes('Settings'),{timeout:12000});
  const settings=await page.evaluate(()=>document.body.innerText);
  // Settings opt-out prevents tomorrow's auto-popup without removing the manual reading option.
  const switchedOff = await page.evaluate(() => {
    const row = document.querySelector('[data-testid="tv-verse-settings"]');
    const toggle = row?.querySelector('[role="switch"]');
    if (!toggle) return false;
    toggle.click();
    return localStorage.getItem('tv_daily_verse_enabled_v1') === 'false';
  });
  if (!switchedOff) throw new Error('Daily Bible verse opt-out switch failed');
  await page.evaluate(() => { localStorage.setItem('tv_daily_verse_last_shown_v1', '1999-01-01') });
  await page.reload({waitUntil:'networkidle0',timeout:20000});
  if (await page.$('[data-testid="tv-daily-verse"]')) throw new Error('Disabled verse still auto-popup on a new day');
  await page.evaluate(() => {
    document.querySelector('[data-testid="tv-verse-settings"] [role="switch"]')?.click();
  });
  await page.waitForFunction(() => localStorage.getItem('tv_daily_verse_enabled_v1') === 'true', {timeout:4000});
  if (expectV4) {
    await page.evaluate(() => { location.hash = '#/home' });
    await page.waitForFunction(() => !!document.querySelector('.tv-home-verse-card'), {timeout:5000});
    await page.click('[data-testid="tv-verse-dismiss"]');
  } else {
    await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-daily-verse"]'), {timeout:4000});
    await page.click('[data-testid="tv-verse-dismiss"]');
  }

  if(!settings.includes('Local workout storage'))throw new Error('Settings incorrectly presents this as a demo');
  if(settings.includes('Reset demo data'))throw new Error('Destructive demo reset remains exposed');
  if(settings.includes('Meet the Coach'))throw new Error('Simulated AI coach remains visible');

  await page.evaluate(() => { location.hash = '#/library' });
  await page.waitForFunction(() => (document.querySelector('h1')?.textContent?.includes('Exercises') || document.querySelector('h1')?.textContent?.includes('Exercise Library')), {timeout:12000});
  const catalogue = await page.evaluate(() => document.body.innerText);
  if (!catalogue.includes(expectV4 ? 'guided movement notes' : libraryV3 ? 'guided exercise references' : 'step-by-step form notes')) throw new Error('Exercise library guidance label missing for the expected release');
  if (catalogue.includes('with animations') || catalogue.includes('no animation')) throw new Error('Exercise library still promises missing media');

  if (libraryV3) {
  // TriValley library v3 acceptance: browse, search, clear, persist favorites and history views.
  await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-library"]'), {timeout:10000});
  const libraryCount = await page.evaluate(() => document.querySelectorAll('[data-testid="tv-exercise-card"]').length);
  if (libraryCount !== 16) throw new Error('Recommended Main 16 must be the initial collection: ' + libraryCount);
  await page.type('[data-testid="tv-library-search"]', 'Air Bike');
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="tv-exercise-card"]').length > 0
    && [...document.querySelectorAll('.tv-exercise-name')].some(el => el.textContent.toLowerCase().includes('air bike')), {timeout:6000});
  await page.click('[data-testid="tv-library-clear"]');
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="tv-exercise-card"]').length >= 20, {timeout:6000});

  const savedId = await page.$eval('[data-testid="tv-exercise-card"]', card => card.getAttribute('data-ex-id'));
  if (!savedId) throw new Error('Exercise ID missing for favorite persistence');
  await page.click('[data-testid="tv-favorite-toggle"]');
  await page.waitForFunction(id => (JSON.parse(localStorage.getItem('gym_state_v1')||'{}').favoriteExercises || []).includes(id),
    {timeout:6000}, savedId);
  await page.click('[data-testid="tv-mode-favorites"]');
  await page.waitForFunction(id => document.querySelectorAll('[data-testid="tv-exercise-card"]').length === 1 &&
    document.querySelector('[data-testid="tv-exercise-card"]')?.getAttribute('data-ex-id') === id,
    {timeout:6000}, savedId);
  await page.reload({waitUntil:'networkidle0',timeout:20000});
  await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-library"]'), {timeout:12000});
  await page.click('[data-testid="tv-mode-favorites"]');
  await page.waitForFunction(id => document.querySelector('[data-testid="tv-exercise-card"]')?.getAttribute('data-ex-id') === id,
    {timeout:6000}, savedId);

  await page.click('[data-testid="tv-mode-plan"]');
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="tv-exercise-card"]').length > 0, {timeout:6000});
  await page.click('[data-testid="tv-mode-recent"]');
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="tv-exercise-card"]').length > 0, {timeout:6000});
  await page.click('[data-testid="tv-mode-all"]');
  await page.click('[data-testid="tv-library-filters"]');
  const panel = await page.$eval('[data-testid="tv-library-filters"]', el => el.getAttribute('aria-expanded'));
  if (panel !== 'true' || !await page.$('#tv-library-advanced')) throw new Error('Accessible filters failed to expand');
  if (expectV4) {
    const overlay = await page.$('[data-testid="tv-filter-overlay"] [role="dialog"][aria-modal="true"]');
    if (!overlay) throw new Error('v4 filter sheet did not open as an accessible modal');
    const portalAttached = await page.$eval('[data-testid="tv-filter-overlay"]', element => element.parentElement === document.body);
    if (!portalAttached) throw new Error('v4 filters must portal to document.body to avoid transformed app positioning');
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !document.querySelector('[data-testid="tv-filter-overlay"]'), {timeout:4000});
    await page.click('[data-testid="tv-library-filters"]');
    const pointer = await page.$eval('[data-testid="tv-filters-done"]', el => {
      const r = el.getBoundingClientRect();
      const x = Math.max(0, Math.min(innerWidth - 1, r.left + r.width / 2));
      const y = Math.max(0, Math.min(innerHeight - 1, r.top + r.height / 2));
      const hit = document.elementFromPoint(x, y);
      return {
        visible: r.top >= 0 && r.bottom <= innerHeight + 1,
        hitDone: hit === el || el.contains(hit),
        x, y, r: {top:r.top,bottom:r.bottom,width:r.width,height:r.height},
        hitTag:hit?.tagName, hitClass:hit?.getAttribute?.('class'),
        scroll:window.scrollY
      };
    });
    console.log(JSON.stringify({filterTapTarget:pointer}));
    if (!pointer.visible || !pointer.hitDone) throw new Error('Apply filters must be visible and receive pointer taps: ' + JSON.stringify(pointer));
    await page.click('[data-testid="tv-filters-done"]');
    const afterDone = await page.evaluate(() => ({
      panelVisible: !!document.querySelector('[data-testid="tv-filter-overlay"]'),
      filterExpanded: document.querySelector('[data-testid="tv-library-filters"]')?.getAttribute('aria-expanded'),
      focus: document.activeElement?.getAttribute('data-testid') || document.activeElement?.tagName,
      overlayText: document.querySelector('[data-testid="tv-filter-overlay"]')?.textContent?.slice(0, 110),
    }));
    console.log(JSON.stringify({filterDoneProbe: afterDone}));
    await page.waitForFunction(() => !document.querySelector('[data-testid="tv-filter-overlay"]'), {timeout:5000});
    const dimensions = await page.evaluate(() => ({
      width: document.documentElement.scrollWidth, viewport: innerWidth,
      visibleCards: document.querySelectorAll('[data-testid="tv-exercise-card"]').length
    }));
    if (dimensions.width > dimensions.viewport + 2 || dimensions.visibleCards < 20) {
      throw new Error('v4 library horizontal overflow or missing cards: ' + JSON.stringify(dimensions));
    }
  }
  await page.screenshot({path:screenshot.replace('.png', '-library.png'),fullPage:true});
  console.log(JSON.stringify({status:'LIBRARY_V3_PASS',libraryCount,favoritePersisted:savedId,planFilter:true,recentFilter:true,search:true,filterPanel:true}));

  }

  if (expectV4) {
    // A responsive browser smoke is not a substitute for physical iOS VoiceOver QA.
    const responsive = [];
    for (const width of [320, 375, 390, 430]) {
      await page.setViewport({width, height:844, deviceScaleFactor:2, isMobile:true, hasTouch:true});
      await page.evaluate(() => {location.hash = '#/library'});
      await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-exercise-card"]'), {timeout:6000});
      const library = await page.evaluate(() => ({
        viewport:innerWidth, document:document.documentElement.scrollWidth,
        card:document.querySelector('[data-testid="tv-exercise-card"]')?.getBoundingClientRect().width
      }));
      await page.evaluate(() => {location.hash = '#/home'});
      await page.waitForFunction(() => !!document.querySelector('[data-testid="tv-today-hero"]'), {timeout:6000});
      const home = await page.evaluate(() => ({
        viewport:innerWidth, document:document.documentElement.scrollWidth,
        button:document.querySelector('[data-testid="tv-start-primary"]')?.getBoundingClientRect().toJSON()
      }));
      if (library.document > library.viewport + 2 || home.document > home.viewport + 2 ||
        (width >= 375 && home.button.bottom > 844)) {
        throw new Error('Responsive v4 failure: ' + JSON.stringify({width,library,home}));
      }
      responsive.push({width,homeVisible:home.button.bottom <= 844,libraryNoOverflow:true});
    }
    console.log(JSON.stringify({status:'RESPONSIVE_V4_PASS',responsive}));
    await page.setViewport({width:390,height:844,deviceScaleFactor:2,isMobile:true,hasTouch:true});
  }

  await page.waitForFunction(async () => { const r=await navigator.serviceWorker?.getRegistration(); return r?.active?.scriptURL?.endsWith('/tv-sw.js') },{timeout:25000});
  const worker = await page.evaluate(async () => {
    if (!('serviceWorker' in navigator)) return {supported:false};
    const ready=await Promise.race([navigator.serviceWorker.ready,new Promise((_,reject)=>setTimeout(()=>reject(new Error('SW not ready')),15000))]);
    return {supported:true,script:ready.active?.scriptURL,scope:ready.scope};
  });
  if(!worker.script?.endsWith('/tv-sw.js'))throw new Error('Incorrect service worker: '+JSON.stringify(worker));

  await page.goto(url,{waitUntil:'networkidle0',timeout:20000});
  intentionalOffline = true;
  await page.setOfflineMode(true);
  await page.reload({waitUntil:'domcontentloaded',timeout:20000});
  await page.waitForFunction(()=>(document.querySelector('h1')?.textContent?.includes('TriValley FIT') || document.querySelector('h1')?.textContent?.includes('Today')),{timeout:15000});
  const offline=await page.evaluate(()=>({text:document.body.innerText.slice(0,160),saved:JSON.parse(localStorage.getItem('gym_state_v1')||'{}').routines?.length}));
  if(offline.saved!==3)throw new Error('Offline reload lost workout plan');

  // A deliberately offline reload may log ERR_INTERNET_DISCONNECTED for a speculative
  // browser request even while our cached app renders correctly. It is not a UI failure.
  const unexpectedFindings = findings.filter(x => !x.includes('net::ERR_INTERNET_DISCONNECTED'));
  if (unexpectedFindings.length) throw new Error('Browser runtime errors: '+unexpectedFindings.slice(0,8).join(' | '));
  console.log(JSON.stringify({status:'BROWSER_SMOKE_PASS',initialTitle:initial.title,initialUnit:initial.unit,plans:3,workoutChooser:true,loggedSets:1,finishedWorkouts:1,settingsNoDemo:true,worker,offline,chrome,screenshot},null,2));
} catch (error) {
  let workerState;
  try {
    workerState = await observedPage?.evaluate(async () => ({
      href:location.href,
      supported:'serviceWorker' in navigator,
      controller:navigator.serviceWorker?.controller?.scriptURL,
      registrations:await navigator.serviceWorker?.getRegistrations().then(rows => rows.map(row => ({scope:row.scope,active:row.active?.scriptURL,waiting:row.waiting?.scriptURL,installing:row.installing?.scriptURL})))
    }));
  } catch (diagnosticError) { workerState={error:String(diagnosticError)}; }
  console.error(JSON.stringify({status:'BROWSER_DELIVERY_DIAGNOSTICS',error:String(error),workerState,findings,deliveryDiagnostics}));
  throw error;
} finally {
  if(browser)await browser.close();
  if (server) await new Promise(resolve=>server.close(resolve));
}

