// Rebuild from the existing FIT pin, not a new scraped dataset. Only factual
// identifiers/names and derived muscle categories are retained; no instructions/media.
import {pathToFileURL} from "node:url";
import {readFileSync,writeFileSync} from "node:fs";
const {EXDB}=await import(pathToFileURL(process.argv[2]).href);
const ledger=JSON.parse(readFileSync(process.argv[3],"utf8")).entries;
const canon=new Map(ledger.map(e=>[e.id,e.name]));
if(EXDB.length!==1324||canon.size!==1324||EXDB.some(e=>!canon.has(e.id)))throw Error("Catalogue pin mismatch");
const key={
  abs:["abs"],abdominals:["abs"],"lower abs":["abs"],obliques:["obliques"],
  core:["abs","obliques"],quads:["quads"],quadriceps:["quads"],lats:["lats"],
  "latissimus dorsi":["lats"],calves:["calves"],soleus:["calves"],
  pectorals:["chest"],chest:["chest"],"upper chest":["chest"],glutes:["glutes"],
  hamstrings:["hamstrings"],triceps:["triceps"],biceps:["biceps"],brachialis:["biceps"],
  forearms:["forearms"],"grip muscles":["forearms"],"wrist flexors":["forearms"],
  "wrist extensors":["forearms"],wrists:["forearms"],traps:["traps"],trapezius:["traps"],
  rhomboids:["rhomboids"],"upper back":["rhomboids","traps"],"lower back":["lower back"],
  spine:["lower back"],"rear deltoids":["rear delts"],"front deltoids":["front delts"],
  "side deltoids":["side delts"]
};
const unique=a=>[...new Set(a)];
const rules=[
  [/deadlift.*(romanian|stiff)|(?:romanian|stiff.leg).*deadlift/,["hamstrings","glutes"],["lower back","forearms"]],
  [/deadlift/,["glutes","hamstrings"],["quads","lower back","traps","forearms"]],
  [/leg press|(?:^| )squat(?!.*(?:curl|press))|lunge|split squat|step.up/,["quads","glutes"],["hamstrings","abs"]],
  [/leg curl|nordic curl/,["hamstrings"],[]],
  [/leg extension/,["quads"],[]],
  [/calf raise|calf press/,["calves"],[]],
  [/(bench press|chest press|push.up|chest fly|pec deck|pectoral fly)/,["chest"],["front delts","triceps"]],
  [/reverse fly|rear delt|face pull/,["rear delts"],["rhomboids","traps"]],
  [/lateral raise|side raise/,["side delts"],["traps"]],
  [/front raise/,["front delts"],["side delts"]],
  [/overhead press|military press|shoulder press|arnold press|push press/,["front delts","side delts"],["triceps","traps"]],
  [/pull.up|chin.up|lat pull.?down|pullover/,["lats"],["biceps","forearms","rhomboids"]],
  [/row(?!.*(?:machine cardio|rowing ergometer))|seal pull/,["lats","rhomboids"],["rear delts","biceps","forearms","traps"]],
  [/shrug/,["traps"],[]],
  [/triceps.*(extension|pushdown|press)|pushdown|kickback.*triceps|skull crusher/,["triceps"],[]],
  [/biceps curl|hammer curl|preacher curl|concentration curl/,["biceps"],["forearms"]],
  [/wrist curl|wrist roller/,["forearms"],[]]
];
const rows=EXDB.map(ex=>{
  const n=ex.n.toLowerCase();
  let p=key[ex.tg]||[],s=unique(ex.sm.flatMap(m=>key[m]||[])),status="catalogue-derived";
  if(ex.bp==="cardio"||/\b(stretch|stretching|mobility|foam roll|roll out|massage)\b/.test(n)||ex.tg==="cardiovascular system"){
    p=[];s=[];status="non-strength";
  }else{
    const explicit=rules.find(([match])=>match.test(n));
    // Constrain heuristics to the catalogue's actual general target: avoid
    // "squat curl" and similarly ambiguous names inflating unrelated regions.
    if(explicit){
      const allowed=explicit[1].some(m=>p.includes(m))||
        (ex.tg==="delts"&&explicit[1].some(m=>m.endsWith("delts")))||
        (ex.tg==="upper back"&&explicit[1].some(m=>["lats","rhomboids","traps"].includes(m)));
      if(allowed){p=explicit[1];s=explicit[2];status="movement-rule";}
    }
    if(ex.tg==="delts"&&!p.length){p=["front delts","side delts"];status="review-required";}
    if(!p.length){s=[];status="outside-map";}
    else if(ex.tg==="spine"||ex.tg==="upper back")status=status==="movement-rule"?status:"review-required";
  }
  if(ex.id==="0002"){p=["obliques"];s=[];status="movement-rule";}
  if(ex.id==="0003"){p=["abs","obliques"];s=[];status="movement-rule";}
  if(ex.id==="1459"||ex.id==="0085"){p=["hamstrings","glutes"];s=["lower back","forearms"];status="movement-rule";}
  if(["0739","1425","1464","1463","0740"].includes(ex.id)){p=["quads","glutes"];s=["hamstrings"];status="movement-rule";}
  return [ex.id,canon.get(ex.id),unique(p),unique(s).filter(m=>!p.includes(m)),status];
});
const out="// Derived from existing FIT exercise IDs, pinned OpenGym 678bf5b. See HEATMAP.md.\nexport const CATALOG_ROWS = [\n"+rows.map(x=>"  "+JSON.stringify(x)).join(",\n")+"\n];\n";
writeFileSync("src/heatmap-catalog.mjs",out);
console.log("Mapped",rows.length,Object.fromEntries([...new Set(rows.map(r=>r[4]))].map(k=>[k,rows.filter(r=>r[4]===k).length])));
