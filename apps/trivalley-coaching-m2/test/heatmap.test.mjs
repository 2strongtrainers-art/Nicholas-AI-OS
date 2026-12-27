import test from 'node:test';import assert from 'node:assert/strict';
import {MUSCLES,MUSCLE_CATALOG,mapping,normalizeConfig,alternatives,computeHeat,dailyScore,headline,DECAY,dayKey} from '../src/heatmap.mjs';
const now=new Date('2026-12-27T20:00:00.000Z');
const session=(id,when,ex,count=1)=>({sessionId:id,performedAt:when,sets:Array.from({length:count},(_,i)=>({exerciseId:ex,setIndex:i+1,reps:8}))});
const today=ex=>session(ex,'2026-12-27T19:00:00.000Z',ex,3);
test('all 1324 distinct pinned IDs classified; no duplicate primary/secondary or invalid muscle',()=>{
 assert.equal(Object.keys(MUSCLE_CATALOG).length,1324);
 for(const m of Object.values(MUSCLE_CATALOG)){assert.ok(m.name);assert.ok([...m.primary,...m.secondary].every(x=>MUSCLES.includes(x)));assert.equal(new Set([...m.primary,...m.secondary]).size,m.primary.length+m.secondary.length);if(!m.primary.length)assert.ok(['non-strength','outside-map'].includes(m.status))}
});
test('common compounds and isolations have anatomically reasonable targets',()=>{
 assert.deepEqual(mapping('0043').primary,['quads','glutes']);
 assert.deepEqual(mapping('0032').primary,['glutes','hamstrings']);
 assert.deepEqual(mapping('0025').primary,['chest']);
 assert.ok(mapping('0027').primary.includes('rhomboids'));
 assert.deepEqual(mapping('0405').primary,['front delts','side delts']);
 assert.deepEqual(mapping('2330').primary,['lats']);assert.deepEqual(mapping('0294').primary,['biceps']);
 assert.deepEqual(mapping('0200').primary,['triceps']);assert.deepEqual(mapping('0739').primary,['quads','glutes']);
 assert.deepEqual(mapping('0586').primary,['hamstrings']);assert.deepEqual(mapping('0605').primary,['calves']);
});
test('completed sets use primary 1.0 and secondary .4, decayed by PT date',()=>{
 const w=[today('0739'),today('1459'),today('0586'),session('old','2026-12-26T19:00:00.000Z','0739',2)];
 const m=computeHeat(w,{now}).muscles;
 assert.equal(m.quads.weightedSets,5);assert.equal(m.quads.decayedSets,3+2*DECAY[1]);
 assert.equal(m.glutes.weightedSets,8);assert.equal(m.hamstrings.weightedSets,8);assert.equal(m.chest.heat,0);
 assert.equal(m.quads.lastTrained,'2026-12-27');assert.ok(m.quads.heat>0&&m.quads.heat<1);
 assert.equal(dayKey(new Date('2026-12-27T04:00:00Z')),'2026-12-26');
});
test('duplicate session, zero reps, future and eighth day do not increase heat',()=>{
 const w=today('0043');w.sets.push({exerciseId:'0043',reps:0});
 const old=session('past','2026-12-20T19:00:00.000Z','0025',14);
 const future=session('future','2026-12-28T19:00:00.000Z','0025',14);
 const m=computeHeat([w,w,old,future],{now}).muscles;
 assert.equal(m.quads.weightedSets,3);assert.equal(m.chest.heat,0);assert.equal(m.chest.lastTrained,'2026-12-20');
});
test('editable targets and overrides validated; high heat capped',()=>{
 const config=normalizeConfig({targets:{quads:2},overrides:{'0043':{primary:['quads'],secondary:[]}}});
 const m=computeHeat([today('0043')],{now,config}).muscles;
 assert.equal(m.quads.heat,1);assert.equal(m.glutes.heat,0);
 assert.throws(()=>normalizeConfig({targets:{quads:0},overrides:{}}));assert.throws(()=>normalizeConfig({targets:{},overrides:{'0043':{primary:['quads'],secondary:['quads']}}}));
 assert.ok(alternatives('0043',['0025','0739','0585','0043'],config).every(x=>x.primary.includes('quads')));
 assert.equal(alternatives('0043',['0025'],config).length,0);
});
test('no score until goals and real values; capped daily score and truthful headline',()=>{
 const habits={water:{actual:64,goal:64},protein:{actual:120,goal:120},sleep:{actual:7,goal:7},steps:{actual:5000,goal:5000}};
 assert.equal(dailyScore(0,4,habits),40);assert.equal(dailyScore(2,4,habits),70);assert.equal(dailyScore(4,4,habits),100);
 assert.equal(dailyScore(4,4,{...habits,water:{actual:64}}),null);
 assert.equal(dailyScore(4,0,habits),null);assert.equal(headline(4,4),'Everything done.');
});
