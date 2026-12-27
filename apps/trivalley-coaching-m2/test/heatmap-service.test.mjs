import test from "node:test";import assert from "node:assert/strict";import {randomUUID} from "node:crypto";
import {CoachingService,InMemoryCoachingStore} from "../src/domain.mjs";
import {eraseClientState} from "../src/deletion.mjs";
import {validateOfflineQueue} from "../src/offline-backup.mjs";
import {createOfflineWorkoutQueue} from "../src/offline-queue.mjs";
const orgId="synthetic-org",now=()=> "2026-12-27T20:00:00.000Z";
function fixture(){
 const store=new InMemoryCoachingStore(),svc=new CoachingService({store,now});
 const coach={sub:"coach-a",orgId,role:"coach"},a={sub:"client-a",orgId,role:"client"},b={sub:"client-b",orgId,role:"client"}, outsider={sub:"coach-b",orgId,role:"coach"};
 for(const person of [coach,a,b,outsider])store.seedMember({id:person.sub,orgId,role:person.role});
 for(const id of ["0739","1459","0586","0585","0025"])store.seedExercise(id);
 const program=svc.createProgram(coach,{title:"Legs",exercises:["0739","1459","0586"].map(exerciseId=>({exerciseId,sets:3,reps:8,restSeconds:60}))});
 svc.publishProgram(coach,program.id);
 const assignment=svc.assignProgram(coach,{clientId:a.sub,programId:program.id});
 return {store,svc,coach,a,b,outsider,assignment};
}
const set=(exerciseId,setIndex,plannedExerciseId)=>({exerciseId,setIndex,reps:8,weight:0,unit:"lb",...(plannedExerciseId?{plannedExerciseId}:{})});
const workout=(assignmentId,sets)=>({sessionId:randomUUID(),assignmentId,performedAt:now(),sets,durationMinutes:30});
test("actual private service leg logging, idempotency, coach read, zero chest and isolation",()=>{
 const {svc,coach,a,b,outsider,assignment}=fixture(),w=workout(assignment.id,["0739","1459","0586"].flatMap(id=>[1,2,3].map(i=>set(id,i))));
 const before=svc.heatmapFor(a,a.sub);assert.equal(before.heat.muscles.quads.heat,0);
 svc.logWorkout(a,w);assert.equal(svc.logWorkout(a,w).reused,true);
 const after=svc.heatmapFor(a,a.sub);
 for(const m of ["quads","glutes","hamstrings"])assert.ok(after.heat.muscles[m].heat>0);
 assert.equal(after.heat.muscles.chest.heat,0);assert.equal(after.recent.length,1);
 const view=svc.heatmapFor(coach,a.sub);assert.deepEqual(view.heat,after.heat);assert.equal(view.recent,undefined);assert.equal(view.habits,undefined);
 assert.throws(()=>svc.heatmapFor(b,a.sub),e=>e.status===404);assert.throws(()=>svc.heatmapFor(outsider,a.sub),e=>e.status===404);
});
test("approved same-muscle swap is logged under actual exercise, unapproved swap and duplicate planned slot rejected",()=>{
 const {svc,a,assignment}=fixture();
 const valid=workout(assignment.id,[set("0585",1,"0739")]);
 assert.equal(svc.logWorkout(a,valid).record.sets[0].plannedExerciseId,"0739");
 assert.equal(svc.heatmapFor(a,a.sub).heat.muscles.glutes.heat,0);
 assert.throws(()=>svc.logWorkout(a,workout(assignment.id,[set("0025",1,"0739")])),e=>e.code==="INVALID_SUBSTITUTION");
 assert.throws(()=>svc.logWorkout(a,workout(assignment.id,[set("0739",1),set("0585",1,"0739")])),e=>e.code==="DUPLICATE_SET");
 const event={eventId:randomUUID(),payload:valid,status:"pending",attempts:0};assert.equal(validateOfflineQueue([event])[0].payload.sets[0].plannedExerciseId,"0739");
});
test("owner settings validated, client denied; optional habit consent, exports and erasure",()=>{
 const {svc,store,coach,a,b}=fixture();
 svc.saveHeatmapSettings(coach,{targets:{quads:6}});svc.saveHeatmapSettings(coach,{exerciseId:"0739",primary:["quads"],secondary:["glutes"]});
 assert.equal(svc.heatmapFor(a,a.sub).config.targets.quads,6);
 assert.throws(()=>svc.saveHeatmapSettings(a,{targets:{quads:3}}),e=>e.status===403);
 assert.throws(()=>svc.saveHeatmapSettings(coach,{targets:{quads:0}}),e=>e.status===422);
 const values={water:{actual:40,goal:64},steps:{actual:4000,goal:7000}};
 const habit={date:"2026-12-27",values,consent:"OPTIONAL_HABITS_V1"};
 assert.throws(()=>svc.saveHabits(a,{...habit,consent:false}),e=>e.code==="HABIT_CONSENT_REQUIRED");
 svc.saveHabits(a,habit);assert.deepEqual(svc.heatmapFor(a,a.sub).habits,values);
 assert.equal(svc.heatmapFor(b,b.sub).habits,null);assert.equal(svc.clientExport(a).habits.length,1);assert.equal(svc.clientExport(b).habits.length,0);
 const req=svc.requestDataDeletion(a,{requestId:randomUUID(),confirmation:"REQUEST_MY_DATA_DELETION"});eraseClientState(store,coach,req.record.requestId);
 assert.equal(store.habitEntries.size,0);
});
test("substitution validation failure preserves pending event for review",async()=>{
 const queueData=[];let stored=queueData;const q=createOfflineWorkoutQueue({read:async()=>stored,write:async v=>{stored=v},send:async()=>({status:422})});
 await q.enqueue(workout(randomUUID(),[set("0585",1,"0739")]));const result=await q.flush();
 assert.equal(result.blocked,1);assert.equal(stored[0].reason,"VALIDATION_CHANGED");assert.doesNotThrow(()=>validateOfflineQueue(stored));
});
