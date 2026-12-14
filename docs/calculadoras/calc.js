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

/* Anotarse al resumen diario sin salir de la calculadora (misma tabla lista_espera que la página principal). */
(function(){
async function anotar(ev){
  ev.preventDefault();
  const f=ev.target,inp=f.querySelector('input'),b=f.querySelector('button'),msg=f.parentElement.querySelector('.anotar-msg'),SIT=window.VALORA_SITIO||{};
  const email=inp.value.trim();
  if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)){msg.textContent='Revisá el email: parece incompleto.';inp.focus();return}
  if(!SIT.listaEspera||!SIT.supabaseUrl){msg.textContent='No pudimos anotarte ahora. Probá de nuevo en un rato.';return}
  b.disabled=true;b.textContent='Anotando…';
  try{
    if(!window.supabase)await new Promise((ok,mal)=>{const s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js';s.onload=ok;s.onerror=mal;document.head.appendChild(s)});
    const sb=window.supabase.createClient(SIT.supabaseUrl,SIT.supabaseKey,{auth:{persistSession:false}});
    const {error}=await sb.from('lista_espera').insert({email:email.slice(0,200),sigue:null,resumen:true,premium:false});
    if(error)throw error;
    f.reset();b.textContent='¡Listo, quedaste anotado!';msg.textContent='Te llega desde el próximo día hábil. Revisá también la carpeta de spam la primera vez.';
  }catch(e){b.disabled=false;b.textContent='Anotarme gratis';msg.textContent='No pudimos anotarte ahora. Probá de nuevo en un rato.'}
}
document.addEventListener('submit',e=>{if(e.target.classList.contains('anotar'))anotar(e)});
document.addEventListener('click',async e=>{
  const b=e.target.closest('[data-copiar]');if(!b)return;
  const u=b.dataset.copiar;
  if(navigator.share&&matchMedia('(pointer:coarse)').matches){try{await navigator.share({title:document.title,url:u})}catch(_){}return}
  try{await navigator.clipboard.writeText(u);b.textContent='¡Enlace copiado!'}catch(_){prompt('Copiá este enlace:',u)}
  setTimeout(()=>b.textContent='Copiar enlace',2500);
});
})();
