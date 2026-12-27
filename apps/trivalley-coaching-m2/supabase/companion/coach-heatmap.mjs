// Original clean-room vector geometry. Coordinates are authored for this feature;
// no artwork, paths or code from the inspiration or OpenGym's body-map were used.
import {MUSCLES,HABITS,SCORE_FORMULA,dailyScore,headline,mapping,alternatives,computeHeat,dayKey} from "./heatmap.mjs";
const ns="http://www.w3.org/2000/svg";
const svg=(tag,attrs={})=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));return n};
const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const sluggify=n=>n.replaceAll(" ","-");
const titleCase=s=>s?s[0].toUpperCase()+s.slice(1):"";
const silhouette="M60 5 C47 5 42 15 44 28 L47 38 43 44 Q27 44 22 58 L13 89 9 114 4 137 7 151 14 153 20 141 23 119 29 96 35 80 34 106 42 126 36 145 31 170 34 195 38 217 37 242 30 257 Q28 263 39 264 L50 261 53 242 55 218 58 190 60 162 62 190 65 218 67 242 70 261 81 264 Q92 263 90 257 L83 242 82 217 86 195 89 170 84 145 78 126 86 106 85 80 91 96 97 119 100 141 106 153 113 151 116 137 111 114 107 89 98 58 Q93 44 77 44 L73 38 76 28 C78 15 73 5 60 5Z";
// Each string draws the left half; bilateral muscle groups mirror around x=60.
const front=[
 ["front delts","M43 45 Q31 46 26 55 L24 68 Q30 73 35 66 L44 54Z"],
 ["side delts","M26 55 Q19 61 19 77 L25 81 30 69 31 63Z"],
 ["chest","M44 50 Q50 47 59 52 L59 70 Q51 77 40 71 L35 66Z"],
 ["biceps","M30 72 Q34 78 29 95 L23 111 17 106 18 89 22 78Z"],
 ["triceps","M18 78 L22 81 17 99 16 110 12 105 15 89Z"],
 ["forearms","M15 109 Q22 112 21 119 L14 138 8 136 9 122Z"],
 ["lats","M35 75 L40 77 39 88 35 96 32 92Z"],
 ["obliques","M40 81 Q46 84 49 91 L46 112 42 122 36 111 35 98Z"],
 ["abs","M50 76 L59 75 59 88 51 87Z M50 90 L59 91 59 104 49 103Z M49 106 L59 108 59 124 51 120 47 115Z"],
 ["quads","M43 127 Q48 125 52 130 L56 153 53 181 45 194 39 186 35 168 36 150Z M53 133 L59 131 58 157 53 176 54 153Z"],
 ["calves","M39 196 Q43 200 47 197 L51 211 49 236 44 245 39 238 38 218Z"]
];
const back=[
 ["traps","M47 43 L59 40 59 67 55 78 47 69 41 55Z"],
 ["rear delts","M43 47 Q33 46 26 55 L24 67 31 72 41 65 46 58Z"],
 ["side delts","M26 55 Q20 62 19 77 L25 80 31 69 29 63Z"],
 ["rhomboids","M47 67 L58 79 58 91 50 86 42 73Z"],
 ["lats","M42 74 L50 89 57 94 54 108 45 116 37 103 34 88Z"],
 ["lower back","M57 96 L59 97 59 123 50 125 45 117 53 111Z"],
 ["triceps","M30 73 Q34 85 28 100 L20 111 15 104 17 85 22 78Z"],
 ["forearms","M16 109 L22 113 19 127 14 138 8 137 9 124Z"],
 ["obliques","M37 101 L43 113 46 123 40 129 35 114Z"],
 ["glutes","M45 125 Q54 125 59 136 L59 150 Q50 158 39 151 L37 141Z"],
 ["hamstrings","M39 153 Q47 158 52 154 L55 168 52 184 46 195 39 188 35 170Z M53 154 L57 153 58 169 53 187 51 182Z"],
 ["calves","M39 196 Q47 199 51 197 55 210 51 226 L46 240 40 240 39 227 36 210Z"]
];
const colors=[[0,[51,52,52]],[.12,[128,92,36]],[.45,[171,122,40]],[1,[234,193,71]]];
export function heatColor(value){
  const h=Math.min(1,Math.max(0,Number(value)||0));
  if(h===0)return "#333434";
  let i=1;while(i<colors.length-1&&h>colors[i][0])i++;
  const [a,x]=colors[i-1],[b,y]=colors[i],w=(h-a)/(b-a);
  return "rgb("+x.map((v,j)=>Math.round(v+(y[j]-v)*w)).join(",")+")";
}
let serial=0;
export function createMuscleBoard(root){
  const instance="mh"+(++serial),wrap=node("div",undefined,"mh-body-grid"),detail=node("div",undefined,"mh-detail");
  detail.setAttribute("aria-live","polite");
  const regions=new Map(MUSCLES.map(m=>[m,[]]));
  let selected=null,current=null;
  const show=m=>{
    selected=m;
    const r=current?.muscles?.[m];detail.replaceChildren();
    const head=node("strong",titleCase(m)),sets=node("span",r? r.weightedSets+" / "+r.target+" weighted sets · 7 days":"No data available");
    const last=node("small",r?.lastTrained?"Last trained "+r.lastTrained:"No completed sets recorded");
    detail.append(head,sets,last);
    for(const [name,groups] of regions)for(const g of groups)g.setAttribute("aria-pressed",String(name===m));
  };
  for(const [side,data] of [["Front",front],["Back",back]]){
    const fig=node("figure",undefined,"mh-figure");
    const drawing=svg("svg",{viewBox:"0 0 120 268",role:"group","aria-label":side+" anatomical muscle map"});
    drawing.append(svg("path",{d:silhouette,fill:"#202222",stroke:"#555553","stroke-width":".65"}));
    drawing.append(svg("path",{d:"M60 8 Q48 8 47 24 L49 36 60 40 71 36 73 24 Q72 8 60 8Z",fill:"#292a2a",stroke:"#444545","stroke-width":".6"}));
    for(const [muscle,d] of data){
      const g=svg("g",{id:instance+"-"+side.toLowerCase()+"-muscle-"+sluggify(muscle),"data-muscle":muscle,tabindex:"0",role:"button",class:"mh-muscle","aria-label":titleCase(muscle),"aria-pressed":"false"});
      g.append(svg("path",{d}),svg("path",{d,transform:"translate(120 0) scale(-1 1)"}));
      g.addEventListener("click",()=>show(muscle));g.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();show(muscle)}});
      regions.get(muscle).push(g);drawing.append(g);
    }
    fig.append(drawing,node("figcaption",side,"mh-caption"));wrap.append(fig);
  }
  // A separate labelled legend makes colour-independent access available to keyboard
  // and screen-reader users even when a small muscle is difficult to tap.
  const legend=node("div",undefined,"mh-legend");legend.append(node("span","0 · Not trained"),node("i"),node("span","Target met · 100%"));
  const select=node("select",undefined,"mh-region-select");select.setAttribute("aria-label","Select muscle for details");
  select.append(node("option","Choose a muscle"));
  for(const m of MUSCLES){const opt=node("option",titleCase(m));opt.value=m;select.append(opt);}
  select.addEventListener("change",()=>{if(MUSCLES.includes(select.value))show(select.value)});
  detail.append(node("strong","Tap any muscle"),node("span","Sets, target and last trained date"),node("small","Based on completed resistance sets."));
  root.replaceChildren(wrap,legend,select,detail);
  return {update(heat){current=heat;for(const [m,groups] of regions){const row=heat?.muscles?.[m];for(const g of groups){
    g.style.fill=heatColor(row?.heat??0);g.classList.toggle("mh-glow",(row?.heat??0)>=.85);
    g.dataset.heat=String(row?.heat??0);g.setAttribute("aria-label",titleCase(m)+": "+(row?row.weightedSets+" of "+row.target+" weighted sets; "+Math.round(row.heat*100)+" percent heat":"unavailable"));
  }}if(selected)show(selected);}};
}
export function combineHeat({server,queued=[],draft=null,now=new Date()}){
  const config=server?.config??{targets:{},overrides:{}};
  const recent=[...(server?.recent??[]),...queued.filter(x=>x.status==="pending").map(x=>x.payload),...(draft&&draft.sets.length?[draft]:[])];
  if(!server)return {heat:null,recent:[],config};
  const heat=computeHeat(recent,{now,config});
  for(const m of MUSCLES){
    const old=server.heat?.muscles?.[m]?.lastTrained;
    if(old&&(heat.muscles[m].lastTrained===null||old>heat.muscles[m].lastTrained))heat.muscles[m].lastTrained=old;
  }
  return {heat,recent,config};
}
export function renderHabitInputs(root,values,onChange,enabled=true){
  root.replaceChildren();
  for(const habit of HABITS){
    const card=node("div",undefined,"mh-habit");
    card.append(node("strong",habit.label),node("small",habit.unit));
    for(const [field,label] of [["actual","Logged"],["goal","Your goal"]]){
      const input=node("input");input.type="number";input.min=field==="goal"?(habit.id==="sleep"?".1":"1"):"0";input.step=habit.id==="sleep"?".1":"1";input.inputMode=habit.id==="sleep"?"decimal":"numeric";
      input.max=({water:1000,protein:1000,sleep:24,steps:200000})[habit.id];
      input.value=values?.[habit.id]?.[field]??"";input.placeholder="—";input.disabled=!enabled;input.setAttribute("aria-label",habit.label+" "+label+" ("+habit.unit+")");
      input.addEventListener("input",()=>onChange(habit.id,field,input.value===""||!input.validity.valid?null:Number(input.value)));
      const lab=node("label",label);lab.append(input);card.append(lab);
    }
    root.append(card);
  }
}
export function updateDaily(root,{done,total,next,habits,loggedToday=false}){
  const score=dailyScore(done,total,habits);
  root.querySelector("[data-hm-headline]").textContent=headline(done,total,titleCase(next));
  root.querySelector("[data-hm-completed]").textContent=total?done+" / "+total+" completed":"Choose a program below";
  const ring=root.querySelector("[data-hm-ring]");ring.style.setProperty("--score",(score??0)+"%");ring.setAttribute("aria-label",score===null?"Daily score not available":"Daily score "+score+" of 100");
  root.querySelector("[data-hm-score]").textContent=score===null?"—":String(score);
  root.querySelector("[data-hm-score-note]").textContent=score===null?"Set habit goals and enter today’s actuals to calculate.":loggedToday?"Today’s score":"Today's selected workout";
}
export {HABITS,SCORE_FORMULA,mapping,alternatives,dayKey};
