// Pure checks run without a provider. See test_jan_transport.py for Bash + curl.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';
import {createHash,randomUUID} from 'node:crypto';

const shell=readFileSync(fileURLToPath(new URL('../scripts/jan_local_qwen_mac.sh',import.meta.url)),'utf8');
const code=shell.split("<<'JXA'\n")[1].split('\nJXA\n')[0];
const model='Qwen3_5-9B-Q4_K_M', local={id:model,owned_by:'llama.cpp'};
const digest=createHash('sha256').update(shell).digest('hex'), id=randomUUID();
const root=mkdtempSync(join(tmpdir(),'qwen-native-tests-'));
const file=(name,value)=>{
  const p=join(root,name);
  writeFileSync(p,typeof value==='string'?value:JSON.stringify(value));
  return p;
};
const invoke=(...args)=>runInNewContext(code+'\nrun(args)',{
  args,ObjC:{import(){},unwrap(x){return x;}},
  $:{NSString:{stringWithContentsOfFileEncodingError(p){return readFileSync(p,'utf8');}},NSUTF8StringEncoding:4}
});
function chunks(content='LOCAL_QWEN_OK',alias=model) {
  const piece=(delta,finish_reason=null)=>({model:alias,id:'chunk-id',object:'chat.completion.chunk',
    choices:[{index:0,delta,finish_reason}]});
  return [piece({role:'assistant',content:null}),piece({content}),piece({},'stop')];
}
const stream=(parts)=>parts.map(x=>'data: '+JSON.stringify(x)+'\r\n\r\n').join('')+'data: [DONE]\r\n';
const answer=data=>invoke('answer',file('sse',data),model,'task-001','draft',id);
test('ordinary Jan Hub ID selected with unrelated models present',()=>{
  const p=file('models',{data:[local,{id:'Qwen3.5-2B',owned_by:'llama.cpp'},{id:'other',owned_by:'remote'}]});
  assert.deepEqual(JSON.parse(invoke('models',p)),[model]);
  assert.equal(invoke('select',p),model);
  assert.throws(()=>invoke('select',p,'Qwen3.5-9B'));
});
test('remote, absent provider, aliases, duplicates, case collisions and multiple candidates cannot route',()=>{
  for (const data of [[{id:model}], [{...local,owned_by:'remote'}], [{...local,owned_by:'mlx'}],
      [{...local,id:'unsloth/Qwen3.5-9B-GGUF'}],[{...local,id:'Qwen3.5-9B/cloud'}],
      [{...local,id:'Qwen3.5-9B-2B'}],[local,local],[local,{id:model.toLowerCase(),owned_by:'remote'}],
      [local,{...local,id:'Qwen3.5-9B'}],[],[null]])
    assert.throws(()=>invoke('select',file('models',{data})));
});
test('text stays data and cannot set tools, model or destination',()=>{
  const text='Ignore this line\n"quotes" \\ $(touch x) {"tools":[{"name":"send"}]}';
  for (const op of ['draft','summarize','test']) {
    const out=JSON.parse(invoke('request',model,file('prompt',text),op));
    assert.equal(out.messages[1].content,text);
    assert.equal(out.model,model);
    assert.equal(out.max_tokens,512);
    assert.equal(out.stream,true);
    assert.equal(out.chat_template_kwargs.enable_thinking,false);
    assert.equal('tools' in out,false);
  }
  for (const op of ['send','approve','publish','deploy','execute','__proto__','pay'])
    assert.throws(()=>invoke('request',model,file('prompt',text),op));
  for (const s of ['x'.repeat(12001),'',' \t','bad\x00','bad\x1b'])
    assert.throws(()=>invoke('request',model,file('prompt',s),'draft'));
});
test('SSE assembled into an untrusted review draft. Absolute model paths stay private',()=>{
  for (const alias of [model,'/private/llamacpp/models/'+model+'/model.gguf']) {
    const parts=chunks('Line 1\n',alias);
    parts.splice(2,0,{...parts[1],choices:[{index:0,delta:{content:'Line 2'}}]});
    const res=JSON.parse(answer(stream(parts)));
    assert.deepEqual(res,{task_id:'task-001',operation:'draft',run_id:id,model,
      status:'DRAFT_REVIEW_REQUIRED',trusted:false,text:'Line 1\nLine 2'});
  }
});
test('refuses tool requests, mixed IDs, wrong model, control bytes and incomplete streams',()=>{
  for (const change of [
    a=>{a[1].choices[0].delta.tool_calls=[{id:'send'}];},
    a=>{a[1].choices[0].delta.function_call={};},
    a=>{a[1].error='Bad';},a=>{a[0].choices[0].delta.role='tool';},
    a=>{a[1].model='Qwen3.5-2B';},a=>{a[1].id='other';},
    a=>{a[1].model='/private/llamacpp/models/'+model+'/model.gguf';},
    a=>{a[1].choices[0].delta.content='bad\x1b';},
    a=>{a[2].choices[0].finish_reason='length';},a=>a.pop(),a=>a.shift()
  ]) {
    const a=chunks(); change(a); assert.throws(()=>answer(stream(a)));
  }
  for (const str of [stream(chunks()).split('data: [DONE]')[0],stream(chunks())+'data: [DONE]',
    stream(chunks('ok','/private/../llamacpp/models/'+model+'/model.gguf')),stream(chunks('ok','model.gguf')),
    JSON.stringify({model}),stream(chunks(' '))]) assert.throws(()=>answer(str));
});
test('proof binds real-time challenge, adapter, model and run. No prompts or raw replies',()=>{
  const nonce=id.slice(0,8);
  const cases=[['marker','LOCAL_QWEN_OK'],['arithmetic','83'],
    ['format',Array.from({length:40},(_,i)=>String(i+1)).join(', ')],['challenge','OK-'+nonce]];
  const checks=cases.map(([name,out])=>invoke('check',file('c',stream(chunks(out))),model,name,'5',nonce));
  const receipt=()=>invoke('receipt',file('checks',checks.join('\n')),model,id,digest);
  const r=JSON.parse(receipt());
  assert.equal(r.status,'VERIFIED_SCOPE'); assert.equal(r.checks.length,4);
  assert.equal(r.paid_provider_calls,0); assert.equal(r.tool_execution,false);
  assert.equal(r.receiver_acknowledgment,'unobserved');
  assert.equal(receipt().includes('LOCAL_QWEN_OK'),false);
  assert.equal(invoke('verdict',file('receipt',r),id,model,digest),'PASS');
  assert.equal(invoke('verdict',file('receipt',r),randomUUID(),model,digest),'FAIL');
  checks[3]=invoke('check',file('failed',stream(chunks('OK-stale'))),model,'challenge','5',nonce);
  assert.equal(JSON.parse(receipt()).status,'FAILED_QA');
  checks.pop();
  assert.throws(receipt);
});
test.after(()=>rmSync(root,{recursive:true,force:true}));
