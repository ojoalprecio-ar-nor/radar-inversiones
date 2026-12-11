/* Ayudas comunes de las calculadoras: formato, lectura de campos y datos en vivo. */
(function(){
const nf=(v,d=0)=>v==null||!isFinite(v)?'—':new Intl.NumberFormat('es-AR',{minimumFractionDigits:d,maximumFractionDigits:d}).format(v);
window.F={
  nf,
  ars:v=>v==null||!isFinite(v)?'—':(v<0?'−':'')+'$ '+nf(Math.abs(v),Math.abs(v)<100?2:0),
  usd:v=>v==null||!isFinite(v)?'—':(v<0?'−':'')+'US$ '+nf(Math.abs(v),Math.abs(v)<1000?2:0),
  pct:(v,d=1)=>v==null||!isFinite(v)?'—':nf(v,d)+' %',
  v:id=>{const e=document.getElementById(id);if(!e)return 0;const s=String(e.value).trim();if(e.type==='date'||e.tagName==='SELECT')return e.value;
    const n=parseFloat(s.replace(/\s/g,'').replace(/\.(?=\d{3}(\D|$))/g,'').replace(',','.'));return isFinite(n)?n:0},
  set:(id,v)=>{const e=document.getElementById(id);if(e&&v!=null)e.value=typeof v==='number'?String(Math.round(v*100)/100).replace('.',','):v},
  k:(t,v,s,main)=>`<div class="k${main?' main':''}"><small>${t}</small><b>${v}</b>${s?`<span>${s}</span>`:''}</div>`,
  full:h=>`<div class="full">${h}</div>`,
};
const cache={};
const get=(u)=>cache[u]||(cache[u]=fetch(u).then(r=>{if(!r.ok)throw 0;return r.json()}));
window.DATOS={
  dolar:()=>get('https://dolarapi.com/v1/dolares').then(j=>{const d={};j.forEach(x=>d[x.casa]={compra:x.compra,venta:x.venta,fecha:x.fechaActualizacion});return d}),
  inflacion:()=>get('https://api.argentinadatos.com/v1/finanzas/indices/inflacion'),
  plazoFijo:()=>get('https://api.argentinadatos.com/v1/finanzas/tasas/plazoFijo'),
  valora:()=>get('../../data.json'),
};
function correr(){try{const r=window.CALC&&window.CALC();if(r!=null)document.getElementById('res').innerHTML=r}catch(e){document.getElementById('res').innerHTML='<div class="full">Revisá los datos ingresados.</div>'}}
window.recalc=correr;
document.addEventListener('input',e=>{if(e.target.closest('.calc'))correr()});
document.addEventListener('change',e=>{if(e.target.closest('.calc'))correr()});
document.addEventListener('DOMContentLoaded',async()=>{correr();if(window.INIT){try{await window.INIT()}catch(e){}correr()}});
})();
