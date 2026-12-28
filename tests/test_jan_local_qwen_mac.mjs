// Evaluate the embedded pure JSON logic in Node with a mocked Foundation read.
// This verifies serialization and rejection logic, not Apple JXA interoperability.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';
const shell=readFileSync(fileURLToPath(new URL('../scripts/jan_local_qwen_mac.sh',import.meta.url)),'utf8');
const code=shell.split("<<'JXA'\n")[1].split('\nJXA\n')[0];
const model='unsloth/Qwen3.5-9B-GGUF';
const root=mkdtempSync(join(tmpdir(),'qwen-native-tests-'));
const file=(name,value)=>{
  const p=join(root,name); writeFileSync(p,typeof value==='string'?value:JSON.stringify(value)); return p;
};
const invoke=(...args)=>runInNewContext(code+'\nrun(args)',{
  args,ObjC:{import(){},unwrap(x){return x;}},
  $:{NSString:{stringWithContentsOfFileEncodingError(p){return readFileSync(p,'utf8');}},NSUTF8StringEncoding:4}
});
const completion=(content='LOCAL_QWEN_OK',id=model,reason='stop')=>({
  model:id,choices:[{finish_reason:reason,message:{content,tool_calls:[]}}],usage:{prompt_tokens:10,completion_tokens:2}
});
test('local candidate selection only; reject missing or ambiguous choices',()=>{
  const p=file('models',{data:[{id:model},{id:'Qwen3.5-2B'},{id:'GPT-OSS'},{id:model}]});
  assert.deepEqual(JSON.parse(invoke('models',p)),[model]);
  assert.equal(invoke('select',p,''),model);
  assert.throws(()=>invoke('select',p,'Qwen3.5-2B'));
  assert.throws(()=>invoke('select',file('ambiguous',{data:[{id:model},{id:'Qwen3.5-9B-Q4_K_M'}]}),''));
});
test('JSON prompt is data, escaped and bounded; no tools in request',()=>{
  const prompt='Line 1\n"quotes" \\ shell $(touch x)';
  const out=JSON.parse(invoke('request',model,file('prompt',prompt)));
  assert.equal(out.messages[1].content,prompt);
  assert.equal(out.model,model); assert.equal(out.max_tokens,512);
  assert.equal(out.stream,false); assert.equal('tools' in out,false);
  assert.throws(()=>invoke('request',model,file('big','x'.repeat(12001))));
  assert.throws(()=>invoke('request','Qwen3.5-2B',file('prompt','hello')));
});
test('response validates exact model and rejects unfinished or tool output',()=>{
  assert.equal(invoke('answer',file('ok',completion()),model),'LOCAL_QWEN_OK');
  for(const bad of [completion('wrong','Qwen3.5-2B'),completion('truncated',model,'length'),completion(''),{},{
    model,choices:[{finish_reason:'stop',message:{content:'ok',tool_calls:[{function:{name:'send'}}]}}]
  }]) assert.throws(()=>invoke('answer',file('bad',bad),model));
});
test('three-case proof records local-only metadata and does not expose raw prompts/answers',()=>{
  const cases=[['marker','LOCAL_QWEN_OK'],['arithmetic','83'],['format',Array.from({length:40},(_,i)=>String(i+1)).join(', ')]];
  const checks=cases.map(([name,answer])=>invoke('check',file('answer',completion(answer)),model,name,'5'));
  const receipt=invoke('receipt',file('checks',checks.join('\n')),model);
  const r=JSON.parse(receipt);
  assert.equal(r.status,'VERIFIED_SCOPE'); assert.equal(r.checks.length,3);
  assert.equal(r.paid_provider_calls,0); assert.equal(r.tool_execution,false);
  assert.equal(r.receiver_acknowledgment,'unobserved'); assert.equal(receipt.includes('LOCAL_QWEN_OK'),false);
  assert.equal(invoke('verdict',file('receipt',receipt)),'PASS');
  checks[0]=invoke('check',file('failed',completion('oops')),model,'marker','5');
  assert.equal(JSON.parse(invoke('receipt',file('checks',checks.join('\n')),model)).status,'FAILED_QA');
});
test.after(()=>rmSync(root,{recursive:true,force:true}));
