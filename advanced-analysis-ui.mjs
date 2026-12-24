import {evaluate} from './advanced-analysis.mjs';
import {parseCsv,encodeCsv} from './csv.mjs';
const config={"title":"Comparación territorial de línea base y resultados","note":"Utiliza conteos previamente deduplicados, períodos comparables y la misma moneda. Los cambios no demuestran causalidad ni deben sumarse entre comunidades superpuestas.","fields":[["comunidad","Comunidad"],["periodo_base","Período base"],["periodo_actual","Período actual"],["moneda","Moneda","currency"],["fuente","Fuente"],["metodo_conteo","Método de conteo"],["hogares_base","Hogares base","number"],["hogares_actual","Hogares actuales","number"],["productores_base","Productores base","number"],["productores_actual","Productores actuales","number"],["valor_agricola_base","Valor agrícola base","number"],["valor_agricola_actual","Valor agrícola actual","number"],["valor_productores_base","Valor para productores base","number"],["valor_productores_actual","Valor para productores actual","number"]],"labels":{"community":"Comunidad","baselinePeriod":"Período base","currentPeriod":"Período actual","currency":"Moneda","method":"Método","source":"Fuente","householdsBase":"Hogares base","householdsCurrent":"Hogares actuales","householdsChange":"Cambio hogares","producersBase":"Productores base","producersCurrent":"Productores actuales","producersChange":"Cambio productores","valueBase":"Valor agrícola base","valueCurrent":"Valor agrícola actual","retainedBase":"Valor productores base","retainedCurrent":"Valor productores actual","retainedChange":"Cambio valor productores","shareBase":"Participación base (%)","shareCurrent":"Participación actual (%)","shareChangePp":"Cambio participación (pp)"}};
const $=id=>document.getElementById(id),country=$('country'),status=$('advanced-status'),tbody=$('advanced-rows'),headers=$('advanced-head'),download=$('advanced-export');
let inputs=[],results=[],revision=0;
const keys=Object.keys(config.labels);
const columns=['País',...Object.values(config.labels)];
for(const label of columns){const th=document.createElement('th');th.textContent=label;headers.append(th);}
function render(){
 tbody.replaceChildren();
 for(const r of results){const tr=document.createElement('tr');for(const v of [country.value,...keys.map(k=>r[k])]){const td=document.createElement('td');td.textContent=v==null?'Sin dato':typeof v==='number'?v.toLocaleString('es',{maximumFractionDigits:4}):v;tr.append(td);}tbody.append(tr);}
 download.disabled=!results.length;
}
function clear(){revision++;inputs=[];results=[];status.textContent='';render();}
country.addEventListener('change',clear);$('advanced-clear').addEventListener('click',clear);
const form=$('advanced-form');
form.addEventListener('submit',event=>{
 event.preventDefault();
 try{const row=Object.fromEntries(new FormData(form));const next=[...inputs,row];const evaluated=evaluate(next);inputs=next;results=evaluated;render();status.textContent=results.length+' análisis independientes · país: '+country.value+'.';}
 catch(e){status.textContent=e.message;}
});
download.addEventListener('click',()=>{if(!results.length)return;const csv=encodeCsv([columns,...results.map(r=>[country.value,...keys.map(k=>r[k]??'')])]);const u=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=u;a.download='DeltaX-TerritorialImpact-analisis-avanzado.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});
