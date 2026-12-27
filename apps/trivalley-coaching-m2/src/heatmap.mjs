// Shared, deterministic muscle exposure model (not a physiological recovery score).
import {CATALOG_ROWS} from "./heatmap-catalog.mjs";
export const MUSCLES=Object.freeze(["chest","front delts","side delts","rear delts","biceps","triceps","forearms","lats","traps","rhomboids","lower back","abs","obliques","glutes","quads","hamstrings","calves"]);
export const MUSCLE_CATALOG=Object.freeze(Object.fromEntries(CATALOG_ROWS.map(([id,name,primary,secondary,status])=>[id,Object.freeze({id,name,primary:Object.freeze(primary),secondary:Object.freeze(secondary),status})])));
export const TIME_ZONE="America/Los_Angeles";
export const DEFAULT_TARGET=14;
export const DECAY=Object.freeze([1,.85,.72,.61,.52,.44,.38]);
export const EMPTY_CONFIG=()=>({targets:{},overrides:{}});
export const dayKey=(date,timeZone=TIME_ZONE)=>{
  const parts=new Intl.DateTimeFormat("en-CA",{timeZone,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(date);
  return ["year","month","day"].map(t=>parts.find(x=>x.type===t).value).join("-");
};
const ord=d=>Date.parse(d+"T00:00:00Z")/86400000;
const obj=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
const round=x=>Math.round(x*100)/100;
const validId=id=>typeof id==="string"&&Object.hasOwn(MUSCLE_CATALOG,id);
export function normalizeConfig(config=EMPTY_CONFIG()){
  if(!obj(config)||Object.keys(config).some(k=>!["targets","overrides"].includes(k))||!obj(config.targets)||!obj(config.overrides))throw Error("INVALID_HEATMAP_CONFIG");
  const targets={},overrides={};
  if(Object.keys(config.targets).length>MUSCLES.length||Object.keys(config.overrides).length>1324)throw Error("INVALID_HEATMAP_CONFIG");
  for(const [name,value] of Object.entries(config.targets)){
    if(!MUSCLES.includes(name)||!Number.isInteger(value)||value<1||value>100)throw Error("INVALID_MUSCLE_TARGET");
    targets[name]=value;
  }
  for(const [id,value] of Object.entries(config.overrides)){
    if(!validId(id)||!obj(value)||Object.keys(value).some(k=>!["primary","secondary"].includes(k)))throw Error("INVALID_MUSCLE_MAPPING");
    const {primary,secondary}=value;
    if(!Array.isArray(primary)||!Array.isArray(secondary)||primary.length>17||secondary.length>17||
      [...primary,...secondary].some(m=>!MUSCLES.includes(m))||new Set([...primary,...secondary]).size!==primary.length+secondary.length||
      (!primary.length&&secondary.length))throw Error("INVALID_MUSCLE_MAPPING");
    overrides[id]={primary:[...primary],secondary:[...secondary]};
  }
  return {targets,overrides};
}
export function mapping(id,config=EMPTY_CONFIG()){
  if(!validId(id))return null;
  const base=MUSCLE_CATALOG[id],override=Object.hasOwn(config.overrides,id)?config.overrides[id]:null;
  return override?{...base,...override,status:"coach-reviewed"}:base;
}
export function alternatives(plannedId,allowedIds,config=EMPTY_CONFIG()){
  const plan=mapping(plannedId,config);
  if(!plan?.primary.length)return [];
  return [...new Set(allowedIds)].filter(id=>id!==plannedId).map(id=>mapping(id,config)).filter(m=>m?.primary.length&&m.primary.some(p=>plan.primary.includes(p)))
    .sort((a,b)=>b.primary.filter(p=>plan.primary.includes(p)).length-a.primary.filter(p=>plan.primary.includes(p)).length||a.name.localeCompare(b.name));
}
export function computeHeat(workouts,{now=new Date(),config=EMPTY_CONFIG()}={}){
  now=new Date(now);
  const today=dayKey(now),latest=ord(today);
  const muscles=Object.fromEntries(MUSCLES.map(name=>[name,{name,target:config.targets[name]??DEFAULT_TARGET,weightedSets:0,decayedSets:0,heat:0,lastTrained:null}]));
  let unmappedSets=0,excludedSets=0,completedSets=0;
  const seen=new Set();
  for(const w of workouts||[]){
    if(!w||!Array.isArray(w.sets)||typeof w.sessionId!=="string"||seen.has(w.sessionId))continue;
    const t=new Date(w.performedAt);if(!Number.isFinite(t.getTime())||t>now)continue;
    seen.add(w.sessionId);
    const day=dayKey(t),age=latest-ord(day);
    if(age<0)continue;
    for(const set of w.sets){
      if(!Number.isInteger(set.reps)||set.reps<=0)continue;
      const m=mapping(set.exerciseId,config);
      if(age<7){completedSets++;if(!m){unmappedSets++;continue;}if(!m.primary.length){excludedSets++;continue;}}
      if(!m)continue;
      for(const [region,weight] of [...m.primary.map(x=>[x,1]),...m.secondary.map(x=>[x,.4])]){
        const row=muscles[region];
        if(row.lastTrained===null||day>row.lastTrained)row.lastTrained=day;
        if(age<7){row.weightedSets+=weight;row.decayedSets+=weight*DECAY[age];}
      }
    }
  }
  for(const r of Object.values(muscles)){r.heat=Math.min(1,r.decayedSets/r.target);r.weightedSets=round(r.weightedSets);r.decayedSets=round(r.decayedSets);}
  return {asOf:today,timeZone:TIME_ZONE,muscles,completedSets,unmappedSets,excludedSets};
}
export const SCORE_FORMULA="60% workout + 10% each water, protein, sleep and steps (each capped at 100% of its goal).";
export const HABITS=Object.freeze([{id:"water",label:"Water",unit:"oz"},{id:"protein",label:"Protein",unit:"g"},{id:"sleep",label:"Sleep",unit:"h"},{id:"steps",label:"Steps",unit:"steps"}]);
export function dailyScore(done,total,habits){
  // No plan or unset goals = no invented score. Zero actual is valid.
  if(!Number.isInteger(total)||total<=0||!Number.isInteger(done)||done<0)return null;
  let score=60*Math.min(done/total,1);
  for(const {id} of HABITS){
    const item=habits?.[id];
    if(!item||typeof item.actual!=="number"||!Number.isFinite(item.actual)||item.actual<0||
      typeof item.goal!=="number"||!Number.isFinite(item.goal)||item.goal<=0)return null;
    score+=10*Math.min(item.actual/item.goal,1);
  }
  return Math.round(score);
}
export function headline(done,total,next){
  if(!total)return "Your training starts here.";
  if(done>=total)return "Everything done.";
  return (total-done)+" sets left."+(next?" "+next+" next.":"");
}
