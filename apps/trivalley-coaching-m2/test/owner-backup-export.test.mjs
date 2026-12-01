import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
const source=readFileSync(new URL('../supabase/companion/coach-login-client.mjs',import.meta.url),'utf8');
const start=source.indexOf('// Portable off-provider backup;');
const end=source.indexOf('el("verifyBackup").addEventListener',start);
assert.ok(start>=0&&end>start);
const backupSource=source.slice(start,end);
const PASS='synthetic-only-passphrase-2026';
const payload={format:'trivalley-coaching-private-backup-v1',siteId:'9e6343d9-5a1c-45e2-8596-f73408e38402',revision:2,payload:Object.fromEntries(['programs','programVersions','assignments','workouts','checkins','deletionRequests','exerciseCatalog'].map(k=>[k,[]])),memberships:[],ownerAliases:[],audit:[]};
function harness(options={}){
  const elements=new Map(),events=new Map(),requests=[],shares=[],revoked=[],urls=new Map();
  let urlCount=0;
  class Element{
    constructor(){this.value='';this.hidden=false;this.disabled=false;this.children=[];this.handlers={};this.parentNode={before(){},after(){}}}
    setAttribute(k,v){this[k]=v}removeAttribute(k){delete this[k]}append(...x){this.children.push(...x)}
    focus(){this.focused=true}addEventListener(k,v){this.handlers[k]=v}
  }
  const root=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)};
  const ctx=vm.createContext({console,crypto:options.noCrypto?{}:webcrypto,TextEncoder,TextDecoder,Uint8Array,File,btoa,atob,Date,URL:{createObjectURL(f){const u='blob:synthetic-'+(++urlCount);urls.set(u,f);return u},revokeObjectURL(u){revoked.push(u);urls.delete(u)}},window:{prompt(){throw Error('Export must not use native prompt')},addEventListener(k,v){events.set(k,v)}},document:{createElement(){return new Element()}},navigator:{canShare:()=>!options.noShare,share:async x=>{shares.push(x);if(options.cancelShare)throw Error('cancelled')}},el:root,token:options.noSession?null:'synthetic-owner-session',apiGet:async path=>{requests.push(path);if(options.failApi)throw Error('mock network error');return options.badPayload?{}:payload}});
  vm.runInContext(backupSource,ctx);
  return {ctx,requests,shares,revoked,urls,events,root,get:n=>vm.runInContext(n,ctx),async click(a=PASS,b=a){const x=vm.runInContext('exportPass',ctx),y=vm.runInContext('exportConfirm',ctx);x.value=a;y.value=b;await root('backupNow').handlers.click()}};
}
test('short or mismatched input never reaches API and clears password fields',async()=>{
  const h=harness();await h.click('short');assert.equal(h.requests.length,0);assert.match(h.root('backupResult').textContent,/16–256/);
  await h.click(PASS,PASS+'x');assert.equal(h.requests.length,0);assert.match(h.root('backupResult').textContent,/do not match/);
  assert.equal(h.get('exportPass.value'),'');assert.equal(h.get('exportConfirm.value'),'');
});
test('encryption unavailable or no session stops before network',async()=>{
  for(const o of [{noCrypto:true},{noSession:true}]){const h=harness(o);await h.click();assert.equal(h.requests.length,0);assert.equal(h.get('saveActions.hidden'),true)}
});
test('valid input creates compatible encrypted file; share requires separate click',async()=>{
  const h=harness();await h.click();
  assert.deepEqual(h.requests,['/v1/coach/backup']);assert.equal(h.shares.length,0);assert.equal(h.get('saveActions.hidden'),false);
  assert.equal(h.get('exportPass.value'),'');assert.equal(h.get('exportConfirm.value'),'');
  const f=h.get('pendingBackupFile');assert.match(f.name,/rev2\.tvfitbackup$/);
  const raw=await f.text();assert.ok(!raw.includes(PASS));assert.ok(!raw.includes('memberships'));
  const p=JSON.parse(raw);assert.equal(p.iterations,350000);assert.equal(p.cipher,'AES-256-GCM');assert.equal(p.revision,2);
  const salt=Uint8Array.from(Buffer.from(p.salt,'base64')),iv=Uint8Array.from(Buffer.from(p.iv,'base64'));
  const material=await webcrypto.subtle.importKey('raw',new TextEncoder().encode(PASS),{name:'PBKDF2'},false,['deriveKey']);
  const key=await webcrypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:350000,hash:'SHA-256'},material,{name:'AES-GCM',length:256},false,['decrypt']);
  const clear=await webcrypto.subtle.decrypt({name:'AES-GCM',iv,additionalData:new TextEncoder().encode('trivalley-encrypted-owner-backup-v1')},key,Buffer.from(p.ciphertext,'base64'));
  assert.deepEqual(JSON.parse(new TextDecoder().decode(clear)),payload);
  await h.get('shareBackup').handlers.click();assert.equal(h.shares.length,1);assert.match(h.root('backupResult').textContent,/Confirm you saved/);
});
test('unsupported sharing keeps explicit download available; cancelled sharing retains file',async()=>{
  const h=harness({noShare:true});await h.click();assert.equal(h.get('shareBackup.hidden'),true);assert.ok(h.get('downloadBackup.href'));assert.equal(h.shares.length,0);
  const c=harness({cancelShare:true});await c.click();await c.get('shareBackup').handlers.click();assert.match(c.root('backupResult').textContent,/cancelled or unavailable/);assert.ok(c.get('pendingBackupFile'));assert.ok(c.get('downloadBackup.href'));
});
test('API failure or invalid payload does not offer an export',async()=>{
  for(const o of [{failApi:true},{badPayload:true}]){const h=harness(o);await h.click();assert.equal(h.get('saveActions.hidden'),true);assert.equal(h.get('pendingBackupFile'),null);assert.match(h.root('backupResult').textContent,/protected API/)}
});
test('pagehide and session end clear ephemeral ciphertext, URL, and passphrase inputs',async()=>{
  const h=harness();await h.click();h.get('exportPass').value=PASS;h.events.get('pagehide')();assert.equal(h.get('pendingBackupFile'),null);assert.equal(h.get('exportPass.value'),'');assert.equal(h.get('saveActions.hidden'),true);assert.equal(h.revoked.length,1);assert.match(source,/el\("endSession"\)\.addEventListener\("click",\(\)=>\{\s*clearBackupDraft\(\)/);
});
