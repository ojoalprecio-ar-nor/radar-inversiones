# -*- coding: utf-8 -*-
"""Definición de cada calculadora: textos para Google, campos, cálculo (JavaScript) y preguntas frecuentes."""
from datetime import date

ANIO = date.today().year  # el título del aguinaldo se actualiza solo cada año

CATS = [("inversiones", "Inversiones"), ("ahorro", "Ahorro y plazo fijo"), ("dolar", "Dólar"),
        ("trabajo", "Sueldo y trabajo"), ("deudas", "Deudas y compras")]

C = []

def calc(**k):
    C.append(k)

# ---------------------------------------------------------------- INVERSIONES
calc(slug="interes-compuesto", cat="inversiones",
     title="Calculadora de interés compuesto (con aportes mensuales)",
     h1="Calculadora de interés compuesto",
     desc="Calculá cuánto crece tu plata con interés compuesto y aportes mensuales. Año por año, en cualquier moneda. Gratis y sin registrarte.",
     lead="Poné cuánto tenés hoy, cuánto vas a sumar por mes y el rendimiento anual. Te muestra cuánto tendrías y cuánto es pura ganancia.",
     fields=[("ini", "Monto inicial", "1.000.000", ""), ("ap", "Aporte por mes", "100.000", ""),
             ("tasa", "Rendimiento anual (%)", "30", "En dólares, algo realista es 5 a 8 %"), ("anios", "Años", "10", "")],
     js=r"""
const P=F.v('ini'),A=F.v('ap'),r=F.v('tasa')/100,n=Math.min(60,Math.round(F.v('anios')));const i=Math.pow(1+r,1/12)-1;let v=P,rows=[];
for(let m=1;m<=n*12;m++){v=v*(1+i)+A;if(m%12===0)rows.push([m/12,v,P+A*m])}
const puso=P+A*n*12;
return F.k('Tendrías',F.nf(v),'en '+n+(n===1?' año':' años'),1)+F.k('Pusiste',F.nf(puso))+F.k('Ganado por intereses',F.nf(v-puso),puso?F.pct((v/puso-1)*100,0)+' más de lo que pusiste':'')
 +F.full('<div class="tbl"><table><thead><tr><th>Año</th><th>Pusiste</th><th>Tendrías</th><th>Intereses</th></tr></thead><tbody>'+rows.map(x=>`<tr><td>${x[0]}</td><td>${F.nf(x[2])}</td><td><b>${F.nf(x[1])}</b></td><td class="up">${F.nf(x[1]-x[2])}</td></tr>`).join('')+'</tbody></table></div>');""",
     body="""<h2>¿Qué es el interés compuesto?</h2><p>Es cuando los intereses que ganás se suman al capital y al período siguiente también generan intereses. Al principio crece despacio, pero con los años la curva se acelera: por eso el tiempo pesa más que el monto.</p>
<h2>Fórmula</h2><div class="formula">Valor final = Inicial × (1 + i)<sup>n</sup> + Aporte × [(1 + i)<sup>n</sup> − 1] ÷ i</div><p>Donde <b>i</b> es la tasa mensual (equivalente a la anual) y <b>n</b> la cantidad de meses. La calculadora aplica el aporte al final de cada mes.</p>
<h2>Ejemplo</h2><p>Con US$ 1.000 iniciales, US$ 100 por mes y 7 % anual, en 20 años tendrías unos US$ 55.000, de los cuales US$ 25.000 los pusiste vos y el resto son intereses.</p>""",
     faq=[("¿Qué tasa pongo si invierto en mi moneda local?", "Si tu moneda tiene inflación alta, la tasa nominal parece grande pero la inflación se come gran parte. Para ver si ganás de verdad, usá la calculadora de rendimiento real."),
          ("¿Y si invierto en dólares?", "Un índice como el S&P 500 rindió históricamente cerca de 10 % anual en dólares, con años muy malos en el medio. Para planificar es más prudente usar 6 a 8 %."),
          ("¿Por qué conviene empezar antes?", "Porque cada año extra multiplica todo lo anterior. Diez años más de tiempo suelen valer más que duplicar el aporte.")],
     rel=["meta-de-ahorro", "rendimiento-real", "libertad-financiera", "dividendos-cedear"])

calc(slug="dividendos-cedear", cat="inversiones",
     title="Calculadora de dividendos de CEDEARs (neto de retención)",
     h1="Calculadora de dividendos de CEDEARs",
     desc="Calculá cuánto cobrás por mes en dividendos de CEDEARs, descontando la retención del 30 % de EE.UU., y cuánto necesitás invertir para cobrar un monto mensual.",
     lead="Cuánto te pagan tus acciones por mes, ya descontada la retención, y cuánto tenés que invertir para cobrar lo que querés.",
     fields=[("cap", "Capital invertido (US$)", "10.000", ""), ("y", "Dividendo anual (%)", "4", "Lo ves en la ficha de cada empresa en Valora"),
             ("ret", "Retención en EE.UU. (%)", "30", "En CEDEARs suele ser 30 %"), ("meta", "Quiero cobrar por mes (US$)", "100", "")],
     js=r"""
const c=F.v('cap'),y=F.v('y')/100,t=F.v('ret')/100,m=F.v('meta');const anual=c*y*(1-t);
const nec=y>0?m*12/(y*(1-t)):0;
return F.k('Cobrás por mes',F.usd(anual/12),'neto, en promedio',1)+F.k('Por año',F.usd(anual),'bruto '+F.usd(c*y))+F.k('Retención',F.usd(c*y*t),'por año')
 +F.k('Para cobrar '+F.usd(m)+' por mes',F.usd(nec),'de capital, con '+F.pct(y*100,1)+' de dividendo');""",
     body="""<h2>¿Cómo se cobran los dividendos de un CEDEAR?</h2><p>El CEDEAR representa una parte de una acción de EE.UU. Cuando la empresa paga dividendo, el banco que emite el CEDEAR lo cobra y te lo acredita en dólares, en proporción a tu ratio, después de descontar la retención impositiva de EE.UU. (en general, 30 % para residentes argentinos).</p>
<h2>Fórmula</h2><div class="formula">Dividendo neto anual = Capital × Rendimiento × (1 − Retención)<br>Capital necesario = Cobro mensual × 12 ÷ [Rendimiento × (1 − Retención)]</div>
<h2>Ejemplo</h2><p>Con US$ 10.000 en acciones que rinden 4 %, cobrás US$ 400 por año brutos, US$ 280 netos: unos US$ 23 por mes.</p>
<p>Para cobrar todos los meses, combiná empresas que pagan en meses distintos. Lo podés armar en el <a href="../../#calendario">calendario de dividendos de Valora</a>.</p>""",
     faq=[("¿Todas las empresas pagan todos los meses?", "No. La mayoría paga cada 3 meses. Por eso conviene combinar 3 empresas con ciclos distintos."),
          ("¿Un dividendo muy alto es mejor?", "No siempre. Arriba de 7 % puede ser señal de que el precio cayó por problemas y el dividendo se recorte."),
          ("¿Cuándo tengo que tener el CEDEAR para cobrar?", "Antes de la fecha de corte (ex-dividendo). El pago llega unas semanas después.")],
     rel=["interes-compuesto", "libertad-financiera", "cedear-a-pesos", "rendimiento-real"])

calc(slug="cedear-a-pesos", cat="inversiones",
     title="Conversor de CEDEAR a pesos: precio justo según el ratio y el dólar",
     h1="Conversor de CEDEARs: ¿cuánto debería valer en pesos?",
     desc="Calculá el precio en pesos de un CEDEAR según el precio de la acción en EE.UU., su ratio y el dólar MEP. Descubrí si lo estás pagando caro.",
     lead="Elegí el CEDEAR y te muestra cuánto debería valer en pesos. Si ponés el precio de tu broker, te dice qué dólar estás pagando.",
     fields=[("tk", "CEDEAR", "", "", "select"), ("cant", "Cantidad de CEDEARs", "10", ""),
             ("broker", "Precio en tu broker ($, opcional)", "", "Para saber si está caro")],
     init=r"""
const d=await DATOS.valora();window.VAL=d;const s=document.getElementById('tk');
const L=Object.values(d.activos).filter(a=>a.ratio&&a.precio&&a.clase!=='cripto'&&a.moneda!=='ARS').sort((a,b)=>a.tk.localeCompare(b.tk));
s.innerHTML=L.map(a=>`<option value="${a.tk}">${a.tk} · ${(a.nombre||'').slice(0,34)}</option>`).join('');s.value=L.find(a=>a.tk==='KO')?'KO':L[0].tk;""",
     js=r"""
if(!window.VAL)return F.full('Cargando precios…');const a=VAL.activos[F.v('tk')];if(!a)return '';const mep=VAL.mep,r=a.ratio,c=F.v('cant'),b=F.v('broker');
const usdC=a.precio/r,ars=usdC*mep;let x='';
if(b>0){const ccl=b*r/a.precio,dif=(ccl/mep-1)*100;x=F.k('Dólar implícito que pagás',F.ars(ccl),(dif>=0?'+':'')+F.pct(dif,1)+' contra el MEP',0)+F.full(Math.abs(dif)<3?'El precio de tu broker está alineado con el dólar MEP.':dif>0?'Lo estás pagando <b class="dn">más caro</b> que comprando dólares MEP y la acción afuera.':'Lo estás pagando <b class="up">más barato</b> que el MEP.')}
return F.k('Precio justo en pesos',F.ars(ars),'por CEDEAR',1)+F.k('Precio de la acción',F.usd(a.precio),'en EE.UU.')+F.k('Ratio',F.nf(r,r%1?2:0)+' : 1',r+' CEDEARs = 1 acción')+F.k('Total por '+F.nf(c)+' CEDEARs',F.ars(ars*c),F.usd(usdC*c))+x
 +F.full(`<span class="dato">Precio de la acción y dólar MEP (${F.ars(mep)}) del radar Valora. <a href="../../#${a.tk}">Ver análisis de ${a.tk}</a>.</span>`);""",
     body="""<h2>¿Cómo se calcula el precio de un CEDEAR?</h2><p>Cada CEDEAR equivale a una fracción de la acción original según su ratio. Por ejemplo, el ratio de Coca-Cola es 5:1: 5 CEDEARs equivalen a 1 acción.</p>
<div class="formula">Precio CEDEAR en pesos = Precio de la acción en US$ ÷ Ratio × Dólar (MEP o CCL)</div>
<h2>Para qué sirve</h2><p>Si el precio de tu broker da un dólar implícito bastante más alto que el MEP, estás pagando un sobreprecio. Suele pasar en CEDEARs con poco volumen.</p>""",
     faq=[("¿De dónde salen los ratios?", "De la lista oficial de BYMA. Cuando una empresa divide sus acciones, el ratio puede cambiar."),
          ("¿Qué dólar uso, MEP o CCL?", "Los CEDEARs se arbitran con el contado con liquidación (CCL), que suele estar muy cerca del MEP."),
          ("¿Un CEDEAR me protege del dólar?", "Sí: su precio en pesos sigue al dólar financiero y además a la acción.")],
     rel=["dividendos-cedear", "conversor-dolar", "interes-compuesto", "rendimiento-real"])

calc(slug="libertad-financiera", cat="inversiones",
     title="Calculadora de libertad financiera: ¿cuánto necesito para vivir de rentas?",
     h1="¿Cuánto necesito para vivir de mis inversiones?",
     desc="Calculá cuánto capital necesitás para vivir de rentas con la regla del 4 % y en cuántos años llegás con tu ahorro mensual.",
     lead="Con tus gastos de hoy, te dice cuánto capital necesitás para vivir de las inversiones y cuántos años te faltan.",
     fields=[("gas", "Gastos por mes (US$)", "1.500", ""), ("ret", "Retiro anual seguro (%)", "4", "La regla clásica es 4 %"),
             ("ten", "Ya tengo invertido (US$)", "5.000", ""), ("ap", "Ahorro por mes (US$)", "300", ""), ("rend", "Rendimiento real anual (%)", "5", "Descontada la inflación del dólar")],
     js=r"""
const g=F.v('gas'),w=F.v('ret')/100,t=F.v('ten'),a=F.v('ap'),r=F.v('rend')/100;const obj=w>0?g*12/w:0;const i=Math.pow(1+r,1/12)-1;let v=t,m=0;while(v<obj&&m<1200){v=v*(1+i)+a;m++}
return F.k('Necesitás',F.usd(obj),'invertidos',1)+F.k('Te faltan',m>=1200?'más de 100 años':F.nf(m/12,1)+' años',m>=1200?'subí el ahorro mensual':'ahorrando '+F.usd(a)+' por mes')+F.k('Avance hoy',F.pct(obj?t/obj*100:0,1),'');""",
     body="""<h2>La regla del 4 %</h2><p>Estudios sobre carteras de acciones y bonos de EE.UU. mostraron que retirar 4 % del capital por año (ajustado por inflación) aguantó 30 años en casi todos los escenarios históricos. Por eso se usa como referencia: <b>capital necesario = gastos anuales × 25</b>.</p>
<div class="formula">Capital = Gastos mensuales × 12 ÷ Tasa de retiro</div><p>Si querés más margen, usá 3 o 3,5 %. Si tu horizonte es más corto, podés usar algo más.</p>""",
     faq=[("¿Qué rendimiento pongo?", "El rendimiento real (después de inflación). Para una cartera diversificada en dólares, 4 a 6 % es una referencia razonable."),
          ("¿Funciona en mi moneda local?", "Sí, pero si tu moneda tiene inflación alta es más estable pensarlo en dólares, porque la inflación cambia mucho de un año a otro."),
          ("¿Cuenta el dividendo?", "Sí. Los dividendos forman parte del rendimiento total.")],
     rel=["interes-compuesto", "meta-de-ahorro", "dividendos-cedear", "rendimiento-real"])

calc(slug="intereses-cripto", cat="inversiones",
     title="Calculadora de intereses en cripto y USDT (diario, mensual y anual)",
     h1="Calculadora de intereses en USDT y cripto",
     desc="Calculá cuánto ganás por día, mes y año con el interés de Nexo, Binance u otras plataformas. Y al revés: qué tasa te pagan según el pago diario.",
     lead="Las plataformas pagan intereses todos los días. Mirá cuánto ganás, o averiguá tu tasa real con el pago de un día.",
     fields=[("monto", "Saldo (en la moneda)", "1.000", "USDT, BTC, SOL…"), ("tasa", "Tasa anual (%)", "7,5", "La que te muestra la plataforma"),
             ("pago", "Pago de un día (opcional)", "", "Para averiguar tu tasa real"), ("saldo2", "Saldo ese día (opcional)", "", "")],
     js=r"""
const s=F.v('monto'),a=F.v('tasa')/100,d=Math.pow(1+a,1/365)-1;const p=F.v('pago'),s2=F.v('saldo2');let x='';
if(p>0&&s2>0){const dr=p/(s2-p);x=F.k('Tu tasa real',F.pct((Math.pow(1+dr,365)-1)*100,2),'anual, con el pago de un día',1)}
return F.k('Por día',F.nf(s*d,s*d<1?6:2),'',!x)+F.k('Por mes',F.nf(s*(Math.pow(1+d,30)-1),2),'')+F.k('En un año',F.nf(s*a,2),'con interés compuesto diario')+x;""",
     body="""<h2>¿Cómo pagan intereses las plataformas cripto?</h2><p>Plataformas como Nexo o Binance muestran una tasa anual, pero la acreditan todos los días. Como el interés se suma al saldo, al día siguiente también genera interés (interés compuesto diario).</p>
<div class="formula">Pago diario = Saldo × [(1 + Tasa anual)<sup>1/365</sup> − 1]</div>
<h2>¿El "hasta X %" es lo que me pagan?</h2><p>No necesariamente. El máximo suele exigir cobrar en el token de la plataforma o dejar el dinero a plazo fijo. Con el pago de un día podés calcular tu tasa real.</p>""",
     faq=[("¿Es seguro?", "Tiene riesgos: la plataforma presta tu dinero. No es un banco ni tiene garantía de depósitos."),
          ("¿Por qué el USDT paga más que el bitcoin?", "Porque hay más demanda de préstamos en dólares digitales."),
          ("¿El interés cuenta para el fondo de emergencia?", "Sí, si la cuenta es flexible y podés retirar cuando quieras.")],
     rel=["interes-compuesto", "rendimiento-real", "plazo-fijo", "conversor-dolar"])

calc(slug="rendimiento-real", cat="inversiones",
     title="Calculadora de rendimiento real: ¿le ganaste a la inflación?",
     h1="Calculadora de rendimiento real (descontando inflación)",
     desc="Calculá si tu inversión le ganó a la inflación. Rendimiento real a partir del rendimiento nominal y la inflación del mismo período.",
     lead="Ganar 50 % no sirve si los precios subieron 60 %. Acá ves cuánto ganaste de verdad.",
     fields=[("nom", "Rendimiento de tu inversión (%)", "40", "En el período"), ("inf", "Inflación del mismo período (%)", "30", "")],
     js=r"""
const n=F.v('nom')/100,i=F.v('inf')/100;const r=((1+n)/(1+i)-1)*100;
return F.k('Rendimiento real',(r>=0?'+':'')+F.pct(r,2),r>=0?'Le ganaste a la inflación':'Perdiste poder de compra',1)+F.full(r>=0?'<b class="up">Ganaste poder de compra.</b>':'<b class="dn">Tu plata compra menos que antes.</b>');""",
     body="""<h2>Fórmula</h2><div class="formula">Rendimiento real = (1 + rendimiento) ÷ (1 + inflación) − 1</div><p>No es lo mismo que restar: con 40 % de rendimiento y 30 % de inflación, el real es 7,7 %, no 10 %.</p>""",
     faq=[("¿De dónde saco la inflación?", "Del instituto de estadística de tu país (en Argentina, el INDEC; en México, el INEGI; en España, el INE). Podés usar la calculadora de inflación para ver la acumulada entre dos meses."),
          ("¿Y en dólares?", "El dólar también tiene inflación (en EE.UU. ronda 2 a 3 % anual)."),
          ("¿Un plazo fijo le gana a la inflación?", "Depende del mes. Comparalo con la calculadora de plazo fijo.")],
     rel=["inflacion", "plazo-fijo", "interes-compuesto", "plazo-fijo-vs-dolar"])

# ---------------------------------------------------------------- AHORRO
calc(slug="plazo-fijo", cat="ahorro",
     title="Calculadora de plazo fijo con tasas de hoy de cada banco",
     h1="Calculadora de plazo fijo",
     desc="Calculá cuánto ganás con un plazo fijo en pesos con la tasa actual de cada banco (BCRA). Interés, TEA y si le gana a la inflación.",
     lead="Elegí el banco o poné la tasa, el monto y los días. Las tasas se actualizan solas desde el BCRA.",
     fields=[("monto", "Monto ($)", "1.000.000", ""), ("dias", "Días", "30", "Mínimo 30"), ("banco", "Banco", "", "", "select"), ("tna", "TNA (%)", "", "Tasa nominal anual")],
     init=r"""
const L=(await DATOS.plazoFijo()).filter(b=>b.tnaClientes>0).sort((a,b)=>b.tnaClientes-a.tnaClientes);window.PF=L;
const s=document.getElementById('banco');s.innerHTML='<option value="">Elegir banco</option>'+L.map((b,i)=>`<option value="${i}">${b.entidad.replace(/BANCO DE LA |BANCO |S\.A\.U?\.?|S\.A\./g,'').trim().slice(0,30)} · ${F.nf(b.tnaClientes*100,2)} %</option>`).join('');
const bna=L.findIndex(b=>/NACION/.test(b.entidad));s.value=String(bna>=0?bna:0);F.set('tna',L[bna>=0?bna:0].tnaClientes*100);
s.addEventListener('change',()=>{if(s.value!=='')F.set('tna',PF[+s.value].tnaClientes*100);recalc()});
try{const inf=await DATOS.inflacion();window.INF=inf[inf.length-1]}catch(e){}""",
     js=r"""
const m=F.v('monto'),d=Math.max(1,F.v('dias')),t=F.v('tna')/100;const int=m*t*d/365,tea=(Math.pow(1+t*d/365,365/d)-1)*100,tem=t*30/365*100;let x='';
if(window.INF&&INF.fecha){const r=((1+tem/100)/(1+INF.valor/100)-1)*100;x=F.full(`Rinde ${F.pct(tem,2)} por mes. La última inflación mensual (INDEC, ${INF.fecha.slice(5,7)}/${INF.fecha.slice(0,4)}) fue ${F.pct(INF.valor,1)}: ${r>=0?'<b class="up">le gana</b>':'<b class="dn">le pierde</b>'} por ${F.pct(Math.abs(r),2)} por mes.`)}
return F.k('Ganás',F.ars(int),'en '+d+' días',1)+F.k('Cobrás al final',F.ars(m+int))+F.k('TEA',F.pct(tea,2),'si renovás todo el año')+x
 +(window.PF?F.full('<span class="dato">Tasas para clientes publicadas por el BCRA (vía ArgentinaDatos).</span>'):'');""",
     body="""<h2>Fórmula del plazo fijo</h2><div class="formula">Interés = Monto × TNA × Días ÷ 365</div><p>La <b>TEA</b> (tasa efectiva anual) muestra cuánto ganarías en un año si renovás capital e intereses cada vez.</p>
<h2>¿Conviene?</h2><p>El plazo fijo conviene cuando su tasa mensual es mayor que la inflación esperada y cuando no esperás un salto del dólar. Para compararlo con comprar dólares, usá la calculadora de plazo fijo contra dólar.</p>""",
     faq=[("¿Qué es la TNA?", "La tasa nominal anual. La tasa mensual es TNA × 30 ÷ 365."),
          ("¿Hay plazo fijo UVA?", "Sí: ajusta por inflación más una tasa chica, con un plazo mínimo de 90 días."),
          ("¿Está garantizado?", "Los depósitos tienen garantía de SEDESA hasta un tope por persona y por banco.")],
     rel=["plazo-fijo-vs-dolar", "inflacion", "rendimiento-real", "interes-compuesto"])

calc(slug="plazo-fijo-vs-dolar", cat="ahorro",
     title="¿Plazo fijo o dólar? Calculadora del dólar de equilibrio",
     h1="¿Conviene plazo fijo o comprar dólares?",
     desc="Calculá a qué precio tendría que estar el dólar al vencimiento para que dé lo mismo hacer un plazo fijo o comprar dólares MEP. Con tasas y dólar de hoy.",
     lead="Te dice el dólar de equilibrio: si al vencimiento el dólar está por debajo, ganó el plazo fijo; si está arriba, ganó el dólar.",
     fields=[("monto", "Monto ($)", "1.000.000", ""), ("dias", "Días", "30", ""), ("tna", "TNA del plazo fijo (%)", "", ""), ("mep", "Dólar MEP hoy ($)", "", "")],
     init=r"""
const [L,D]=await Promise.all([DATOS.plazoFijo(),DATOS.dolar()]);const b=L.find(x=>/NACION/.test(x.entidad))||L[0];F.set('tna',b.tnaClientes*100);F.set('mep',D.bolsa.venta);""",
     js=r"""
const m=F.v('monto'),d=F.v('dias'),t=F.v('tna')/100,p=F.v('mep');if(!p)return F.full('Cargando el dólar…');const fin=m*(1+t*d/365),eq=p*(1+t*d/365);
return F.k('Dólar de equilibrio',F.ars(eq),'en '+d+' días',1)+F.k('Con plazo fijo',F.ars(fin),'al vencimiento')+F.k('Con dólares hoy',F.usd(m/p),'a '+F.ars(p))+F.k('Suba que "aguanta"',F.pct((eq/p-1)*100,2),'del dólar en '+d+' días')
 +F.full(`Si en ${d} días el dólar MEP está <b>debajo de ${F.ars(eq)}</b>, ganó el plazo fijo. Si está arriba, ganó el dólar.`);""",
     body="""<h2>Fórmula</h2><div class="formula">Dólar de equilibrio = Dólar hoy × (1 + TNA × Días ÷ 365)</div><p>Es la "tasa de devaluación" que el plazo fijo te paga. Si esperás que el dólar suba más que eso, conviene dolarizarse.</p>""",
     faq=[("¿Qué dólar uso?", "El MEP, que es el que podés comprar legalmente en tu banco o broker."),
          ("¿Y si combino?", "Muchos dividen: una parte en pesos para gastos cercanos y otra en dólares para el largo plazo."),
          ("¿Por qué cambia todos los días?", "Porque el dólar y las tasas cambian. La calculadora usa los valores de hoy.")],
     rel=["plazo-fijo", "conversor-dolar", "inflacion", "rendimiento-real"])

calc(slug="meta-de-ahorro", cat="ahorro",
     title="Calculadora de meta de ahorro: ¿cuánto ahorrar por mes?",
     h1="¿Cuánto tengo que ahorrar por mes para llegar a mi meta?",
     desc="Calculá cuánto ahorrar por mes para juntar un monto (un terreno, un auto, un viaje) en el plazo que elijas, con o sin rendimiento.",
     lead="Ponés la meta, lo que ya tenés y el plazo. Te dice cuánto separar cada mes.",
     fields=[("meta", "Meta", "20.000", "En la moneda que quieras"), ("ten", "Ya tengo", "2.000", ""), ("anios", "Plazo (años)", "3", ""), ("tasa", "Rendimiento anual (%)", "5", "0 si lo guardás sin invertir")],
     js=r"""
const M=F.v('meta'),P=F.v('ten'),n=Math.max(1,Math.round(F.v('anios')*12)),i=Math.pow(1+F.v('tasa')/100,1/12)-1;const fvP=P*Math.pow(1+i,n);
const pmt=Math.max(0,i>0?(M-fvP)*i/(Math.pow(1+i,n)-1):(M-P)/n);
return F.k('Ahorrá por mes',F.nf(pmt,0),'durante '+n+' meses',1)+F.k('Ponés en total',F.nf(P+pmt*n,0))+F.k('Te dan los intereses',F.nf(Math.max(0,M-P-pmt*n),0));""",
     body="""<h2>Fórmula</h2><div class="formula">Ahorro mensual = (Meta − Lo que tenés × (1+i)<sup>n</sup>) × i ÷ [(1+i)<sup>n</sup> − 1]</div><p>Si la meta es en dólares (un terreno, un auto), calculala en dólares: si tu moneda tiene inflación alta, el objetivo se mueve todos los meses.</p>""",
     faq=[("¿Dónde guardo el ahorro para una meta corta?", "Para menos de un año, en algo que no baje: dólares, caución o fondo money market."),
          ("¿Y para 3 a 5 años?", "Podés sumar una parte en bonos o índices, sabiendo que pueden tener caídas."),
          ("¿Conviene automatizarlo?", "Sí: separar el ahorro apenas cobrás funciona mucho mejor que ahorrar lo que sobra.")],
     rel=["interes-compuesto", "libertad-financiera", "plazo-fijo", "intereses-cripto"])

# ---------------------------------------------------------------- DÓLAR
calc(slug="conversor-dolar", cat="dolar",
     title="Conversor de dólar hoy: oficial, blue, MEP, CCL, tarjeta y cripto",
     h1="Conversor de dólar a pesos (todas las cotizaciones de hoy)",
     desc="Convertí pesos a dólares y dólares a pesos con todas las cotizaciones de hoy: oficial, blue, MEP, contado con liquidación, tarjeta y cripto.",
     lead="Elegí si convertís pesos o dólares. Las cotizaciones se actualizan solas.",
     fields=[("monto", "Monto", "100", ""), ("dir", "Convertir", "", "", "select:usd2ars=Dólares a pesos|ars2usd=Pesos a dólares")],
     init=r"""window.DOL=await DATOS.dolar();""",
     js=r"""
if(!window.DOL)return F.full('Cargando cotizaciones…');const m=F.v('monto'),dir=F.v('dir');const N={oficial:'Oficial',blue:'Blue',bolsa:'MEP (bolsa)',contadoconliqui:'Contado con liqui',tarjeta:'Tarjeta',cripto:'Cripto',mayorista:'Mayorista'};
return Object.entries(N).filter(([k])=>DOL[k]).map(([k,n],i)=>{const d=DOL[k];const v=dir==='ars2usd'?F.usd(m/d.venta):F.ars(m*d.compra);return F.k(n,v,dir==='ars2usd'?'comprando a '+F.ars(d.venta):'vendiendo a '+F.ars(d.compra),i===2)}).join('')
 +F.full('<span class="dato">Cotizaciones de DolarApi, actualizadas '+new Date(DOL.blue.fecha).toLocaleString('es-AR',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+'.</span>');""",
     body="""<h2>¿Qué dólar me conviene?</h2><ul><li><b>MEP:</b> el que comprás legalmente desde tu banco o broker. Es el tipo de cambio legal para operar desde cuentas propias.</li><li><b>Blue:</b> el del mercado informal.</li><li><b>Contado con liqui (CCL):</b> el que se usa para sacar dólares al exterior y para los CEDEARs.</li><li><b>Tarjeta:</b> el que pagás en compras en el exterior con tarjeta (oficial más percepciones).</li><li><b>Cripto:</b> el precio del USDT en exchanges.</li></ul>""",
     faq=[("¿Por qué hay tantos dólares?", "Por las regulaciones cambiarias: cada vía legal o informal tiene su precio."),
          ("¿Compra o venta?", "Si comprás dólares, pagás el precio de venta. Si vendés, cobrás el de compra."),
          ("¿Cada cuánto se actualiza?", "Cada vez que abrís la página.")],
     rel=["dolar-tarjeta", "plazo-fijo-vs-dolar", "cedear-a-pesos", "intereses-cripto"])

calc(slug="dolar-tarjeta", cat="dolar",
     title="Calculadora dólar tarjeta: cuánto pagás en pesos una compra en dólares",
     h1="Calculadora de dólar tarjeta",
     desc="Calculá cuánto vas a pagar en pesos una compra en dólares con tarjeta (Netflix, Amazon, viajes) y si conviene pagar con dólares propios.",
     lead="Poné el monto en dólares y compará pagar en pesos al dólar tarjeta contra pagar con dólares comprados al MEP.",
     fields=[("usd", "Compra (US$)", "50", "")],
     init=r"""window.DOL=await DATOS.dolar();""",
     js=r"""
if(!window.DOL||!DOL.tarjeta)return F.full('Cargando cotizaciones…');const u=F.v('usd'),t=DOL.tarjeta.venta,m=DOL.bolsa.venta;const dif=u*t-u*m;
return F.k('Pagando en pesos',F.ars(u*t),'dólar tarjeta '+F.ars(t),1)+F.k('Pagando con dólares MEP',F.ars(u*m),'dólar MEP '+F.ars(m))+F.k(dif>0?'Ahorrás pagando en dólares':'Ahorrás pagando en pesos',F.ars(Math.abs(dif)),'')
 +F.full(dif>0?'Si tenés dólares, conviene <b>pagar el resumen en dólares</b> (débito automático en dólares o transferencia).':'Hoy conviene pagar en pesos al dólar tarjeta.');""",
     body="""<h2>¿Qué es el dólar tarjeta?</h2><p>Es el dólar oficial más las percepciones impositivas que se cobran en compras en el exterior con tarjeta. Las percepciones a cuenta de Ganancias se pueden recuperar si presentás declaración jurada.</p><p>Si tenés dólares ahorrados, en general conviene pagar el resumen directamente en dólares.</p>""",
     faq=[("¿Se pueden recuperar las percepciones?", "Si sos contribuyente de Ganancias o Bienes Personales, se computan como pago a cuenta. Si no, podés pedir la devolución a ARCA."),
          ("¿Aplica a suscripciones como Netflix o Spotify?", "Sí, a los servicios digitales en dólares."),
          ("¿Cuándo se toma el valor del dólar?", "El del día del cierre o del pago del resumen, según el banco.")],
     rel=["conversor-dolar", "cuotas-o-contado", "plazo-fijo-vs-dolar", "tarjeta-pago-minimo"])

# ---------------------------------------------------------------- TRABAJO
calc(slug="aguinaldo", cat="trabajo",
     title=f"Calculadora de aguinaldo (SAC) {ANIO}: cuánto cobrás",
     h1="Calculadora de aguinaldo (SAC)",
     desc="Calculá tu aguinaldo de junio o diciembre: 50 % del mejor sueldo del semestre, proporcional a los días trabajados. Bruto y neto.",
     lead="Poné tu mejor sueldo bruto del semestre y los días que trabajaste. Te da el aguinaldo bruto y lo que cobrás en mano.",
     fields=[("sueldo", "Mejor sueldo bruto del semestre ($)", "1.500.000", ""), ("sem", "Semestre", "", "", "select:2=Segundo (julio a diciembre)|1=Primero (enero a junio)"),
             ("dias", "Días trabajados en el semestre", "184", "Si trabajaste todo el semestre, dejalo así")],
     js=r"""
const s=F.v('sueldo'),tot=F.v('sem')==='1'?181:184,d=Math.min(F.v('dias'),tot);const sac=s/2*d/tot;
return F.k('Aguinaldo bruto',F.ars(sac),d<tot?'proporcional a '+d+' días':'semestre completo',1)+F.k('En mano (aprox.)',F.ars(sac*0.83),'descontando 17 % de aportes')+F.k('Fecha límite de pago',F.v('sem')==='1'?'30 de junio':'18 de diciembre','con 4 días hábiles de gracia');""",
     body="""<h2>¿Cómo se calcula el aguinaldo?</h2><p>Es el 50 % de la mejor remuneración mensual del semestre (Ley 23.041). Si no trabajaste el semestre completo, se paga proporcional a los días trabajados.</p>
<div class="formula">Aguinaldo = Mejor sueldo del semestre ÷ 2 × Días trabajados ÷ Días del semestre</div><p>Se paga en dos cuotas: la primera vence el 30 de junio y la segunda el 18 de diciembre.</p>""",
     faq=[("¿Se descuentan aportes?", "Sí: jubilación, obra social y PAMI (17 % en total). En sueldos altos también Ganancias."),
          ("¿Cuenta el sueldo con horas extra?", "Se toma la mejor remuneración mensual, incluyendo conceptos remunerativos habituales."),
          ("¿Y si me fui de la empresa?", "Te corresponde el proporcional en la liquidación final.")],
     rel=["sueldo-neto", "vacaciones", "indemnizacion", "meta-de-ahorro"])

calc(slug="sueldo-neto", cat="trabajo",
     title="Calculadora de sueldo neto: de bruto a lo que cobrás en mano",
     h1="Calculadora de sueldo neto",
     desc="Pasá tu sueldo bruto a neto: descuentos de jubilación (11 %), PAMI (3 %) y obra social (3 %). Para empleados en relación de dependencia.",
     lead="Poné el sueldo bruto y te muestra cada descuento y lo que cobrás en mano.",
     fields=[("bruto", "Sueldo bruto ($)", "1.500.000", ""), ("sind", "Cuota sindical (%)", "0", "Si estás afiliado, suele ser 2 a 3 %")],
     js=r"""
const b=F.v('bruto'),sd=F.v('sind')/100;const j=b*.11,p=b*.03,o=b*.03,s=b*sd;
return F.k('Cobrás en mano',F.ars(b-j-p-o-s),'',1)+F.k('Jubilación (11 %)',F.ars(j))+F.k('PAMI (3 %)',F.ars(p))+F.k('Obra social (3 %)',F.ars(o))+(s?F.k('Sindicato',F.ars(s)):'')
 +F.full('No incluye el impuesto a las Ganancias, que solo aplica a sueldos altos, ni los topes máximos de aportes.');""",
     body="""<h2>Descuentos del recibo de sueldo</h2><ul><li>Jubilación (SIPA): 11 %</li><li>Ley 19.032 (PAMI): 3 %</li><li>Obra social: 3 %</li><li>Cuota sindical: según el convenio, si estás afiliado</li></ul><div class="formula">Neto = Bruto × (1 − 0,17) − otros descuentos</div>""",
     faq=[("¿Qué es el sueldo bruto?", "El total remunerativo antes de descuentos: básico, antigüedad, presentismo, horas extra."),
          ("¿Las sumas no remunerativas tienen descuentos?", "En general no aportan a jubilación, pero sí pueden tener aporte a obra social según el convenio."),
          ("¿Por qué mi neto es distinto?", "Puede haber Ganancias, sindicato, adelantos o conceptos del convenio.")],
     rel=["aguinaldo", "vacaciones", "indemnizacion", "meta-de-ahorro"])

calc(slug="vacaciones", cat="trabajo",
     title="Calculadora de vacaciones: días y cuánto cobrás",
     h1="Calculadora de vacaciones",
     desc="Calculá cuántos días de vacaciones te corresponden según tu antigüedad y cuánto cobrás: el sueldo se divide por 25, no por 30.",
     lead="Según la Ley de Contrato de Trabajo, los días dependen de tu antigüedad y cada día se paga dividiendo el sueldo por 25.",
     fields=[("sueldo", "Sueldo bruto ($)", "1.500.000", ""), ("ant", "Antigüedad (años)", "3", "Al 31 de diciembre")],
     js=r"""
const s=F.v('sueldo'),a=F.v('ant');const d=a<5?14:a<10?21:a<20?28:35;const dia=s/25;
return F.k('Días de vacaciones',d+' días corridos','',1)+F.k('Cobrás por vacaciones',F.ars(dia*d),F.ars(dia)+' por día')+F.k('Plus frente a un mes normal',F.ars(dia*d-s/30*d),'por dividir por 25 en vez de 30');""",
     body="""<h2>Días según antigüedad (art. 150 LCT)</h2><ul><li>Menos de 5 años: 14 días corridos</li><li>De 5 a 10 años: 21 días</li><li>De 10 a 20 años: 28 días</li><li>Más de 20 años: 35 días</li></ul><h2>¿Cuánto se cobra?</h2><div class="formula">Vacaciones = Sueldo ÷ 25 × Días de vacaciones</div><p>Se pagan al comenzar las vacaciones. Si trabajaste menos de medio año, te corresponde un día cada 20 trabajados.</p>""",
     faq=[("¿Cuándo se pagan?", "Antes de empezar las vacaciones."),
          ("¿Se pueden partir?", "Sí, si hay acuerdo con el empleador."),
          ("¿Y si me voy sin tomarlas?", "Te pagan las vacaciones no gozadas proporcionales en la liquidación final.")],
     rel=["aguinaldo", "sueldo-neto", "indemnizacion", "meta-de-ahorro"])

calc(slug="indemnizacion", cat="trabajo",
     title="Calculadora de indemnización por despido sin causa (estimación)",
     h1="Calculadora de indemnización por despido",
     desc="Estimá tu indemnización por despido sin causa: antigüedad (art. 245), preaviso, integración del mes, aguinaldo y vacaciones proporcionales.",
     lead="Una estimación para saber de qué orden es el monto. Para el número exacto consultá con un abogado laboral o tu gremio.",
     fields=[("sueldo", "Mejor sueldo bruto mensual ($)", "1.500.000", "Del último año"), ("ing", "Fecha de ingreso", "2020-03-01", "", "date"),
             ("egr", "Fecha de despido", "2026-12-11", "", "date"), ("pre", "¿Te dieron preaviso?", "", "", "select:no=No|si=Sí")],
     js=r"""
const s=F.v('sueldo'),i=new Date(F.v('ing')+'T12:00'),e=new Date(F.v('egr')+'T12:00');if(!(e>i))return F.full('Revisá las fechas.');
const meses=(e.getFullYear()-i.getFullYear())*12+(e.getMonth()-i.getMonth())-(e.getDate()<i.getDate()?1:0);let anios=Math.floor(meses/12);if(meses%12>3)anios++;anios=Math.max(1,anios);
const ind=s*anios;const pre=F.v('pre')==='si'?0:(meses<6?s/2:meses<60?s:2*s);
const dm=new Date(e.getFullYear(),e.getMonth()+1,0).getDate(),integ=F.v('pre')==='si'?0:s/30*(dm-e.getDate());
const semIni=e.getMonth()<6?new Date(e.getFullYear(),0,1):new Date(e.getFullYear(),6,1),dSem=Math.round((e-semIni)/864e5)+1,sacP=s/2*dSem/(e.getMonth()<6?181:184);
const antA=meses/12,dv=antA<5?14:antA<10?21:antA<20?28:35,dAnio=Math.round((e-new Date(e.getFullYear(),0,1))/864e5)+1,vac=s/25*dv*dAnio/365;
const sacPI=(pre+integ)/12,tot=ind+pre+integ+sacP+vac+sacPI;
return F.k('Total estimado',F.ars(tot),'bruto',1)+F.k('Antigüedad (art. 245)',F.ars(ind),anios+(anios===1?' sueldo':' sueldos'))+F.k('Preaviso',F.ars(pre),pre?'':'te lo dieron')+F.k('Integración del mes',F.ars(integ))+F.k('Aguinaldo proporcional',F.ars(sacP+sacPI))+F.k('Vacaciones proporcionales',F.ars(vac))
 +F.full('No incluye topes del convenio, multas ni los cambios particulares de cada caso. Es una estimación orientativa.');""",
     body="""<h2>¿Qué incluye la indemnización por despido sin causa?</h2><ul><li><b>Antigüedad (art. 245 LCT):</b> un mejor sueldo mensual por cada año trabajado o fracción mayor a 3 meses. Puede tener un tope según el convenio.</li><li><b>Preaviso:</b> si no te avisaron con anticipación: 15 días en el período de prueba, 1 mes con menos de 5 años de antigüedad y 2 meses con más.</li><li><b>Integración del mes de despido:</b> los días que faltan para terminar el mes, si no hubo preaviso.</li><li><b>Liquidación final:</b> aguinaldo y vacaciones proporcionales.</li></ul><p>La ley laboral tuvo cambios recientes. Usá esta calculadora como referencia y confirmá con un profesional.</p>""",
     faq=[("¿Qué sueldo se toma?", "La mejor remuneración mensual, normal y habitual del último año (o de todo el tiempo trabajado si es menos)."),
          ("¿Cuánto tienen para pagarme?", "En general, 4 días hábiles desde el fin de la relación laboral."),
          ("¿Tributa Ganancias?", "La indemnización por antigüedad está exenta.")],
     rel=["aguinaldo", "vacaciones", "sueldo-neto", "meta-de-ahorro"])

# ---------------------------------------------------------------- DEUDAS
calc(slug="cuotas-o-contado", cat="deudas",
     title="¿Cuotas o contado? Calculadora con inflación",
     h1="¿Conviene pagar en cuotas o al contado?",
     desc="Calculá si te conviene pagar en cuotas sin interés o al contado con descuento, teniendo en cuenta la inflación mensual. Con la inflación de hoy.",
     lead="Con inflación, las cuotas fijas pierden valor mes a mes. Acá comparás lo que realmente pagás en cada opción.",
     fields=[("precio", "Precio de lista ($)", "1.000.000", ""), ("cuotas", "Cantidad de cuotas", "6", ""), ("rec", "Recargo de las cuotas (%)", "0", "0 si son sin interés"),
             ("desc", "Descuento por contado (%)", "10", ""), ("inf", "Inflación mensual esperada (%)", "", "Por defecto, la última del INDEC")],
     init=r"""const inf=await DATOS.inflacion();F.set('inf',inf[inf.length-1].valor);""",
     js=r"""
const p=F.v('precio'),n=Math.max(1,Math.round(F.v('cuotas'))),r=F.v('rec')/100,ds=F.v('desc')/100,i=F.v('inf')/100;const c=p*(1+r)/n;let vp=0;for(let k=1;k<=n;k++)vp+=c/Math.pow(1+i,k);const cont=p*(1-ds);
const gana=vp<cont?'cuotas':'contado';
return F.k('Conviene',gana==='cuotas'?'Cuotas':'Contado','ahorrás '+F.ars(Math.abs(cont-vp))+' en valor de hoy',1)+F.k('Contado',F.ars(cont))+F.k('Cuotas en valor de hoy',F.ars(vp),n+' cuotas de '+F.ars(c))
 +F.full(`El descuento que "empata" las cuotas es ${F.pct((1-vp/p)*100,1)}: si te ofrecen más descuento por contado, conviene contado.`);""",
     body="""<h2>¿Cómo se compara?</h2><p>Cada cuota que pagás en el futuro vale menos por la inflación. Se calcula su <b>valor presente</b> y se compara con el precio de contado.</p><div class="formula">Valor de hoy de las cuotas = Σ Cuota ÷ (1 + inflación mensual)<sup>mes</sup></div><p>Si el valor presente de las cuotas es menor que el precio de contado, conviene cuotas (y si tenés la plata, mientras tanto la podés invertir).</p>""",
     faq=[("¿Y si la inflación baja?", "Las cuotas pierden ventaja. Probá con una inflación más baja para ver el escenario."),
          ("¿Las cuotas tienen costo oculto?", "A veces el precio en cuotas es más alto que el de contado. Poné ese recargo en la calculadora."),
          ("¿Qué pasa si no llego a pagar?", "Si financiás el resumen de la tarjeta, los intereses son muy altos. Mirá la calculadora de pago mínimo.")],
     rel=["inflacion", "tarjeta-pago-minimo", "prestamo", "dolar-tarjeta"])

calc(slug="inflacion", cat="deudas",
     title="Calculadora de inflación: actualizar un monto por IPC (INDEC)",
     h1="Calculadora de inflación (actualizar por IPC)",
     desc="Actualizá un monto por inflación entre dos meses con el IPC oficial del INDEC. Inflación acumulada y valor de hoy. Datos actualizados.",
     lead="Elegí el monto y los meses. Te dice cuánto vale hoy y cuánta inflación hubo en el medio.",
     fields=[("monto", "Monto ($)", "100.000", ""), ("desde", "Desde (mes)", "", "", "select"), ("hasta", "Hasta (mes)", "", "", "select")],
     init=r"""
const L=await DATOS.inflacion();window.INFL=L;const ops=L.slice(-180).map(x=>x.fecha.slice(0,7)).reverse();const M=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
const h=ops.map(m=>`<option value="${m}">${M[+m.slice(5)-1]} ${m.slice(0,4)}</option>`).join('');document.getElementById('desde').innerHTML=h;document.getElementById('hasta').innerHTML=h;
document.getElementById('hasta').value=ops[0];document.getElementById('desde').value=ops[12]||ops[ops.length-1];""",
     js=r"""
if(!window.INFL)return F.full('Cargando datos del INDEC…');const a=F.v('desde'),b=F.v('hasta');if(!a||!b)return '';const [x,y]=a<b?[a,b]:[b,a];let f=1,n=0;
INFL.forEach(e=>{const m=e.fecha.slice(0,7);if(m>x&&m<=y){f*=1+e.valor/100;n++}});const mo=F.v('monto');
const MM=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'],lab=m=>MM[+m.slice(5)-1]+' '+m.slice(0,4);
return F.k('Equivale a',F.ars(mo*f),'en '+lab(y),1)+F.k('Inflación acumulada',F.pct((f-1)*100,1),n+' meses')+F.k('Promedio mensual',F.pct(n?(Math.pow(f,1/n)-1)*100:0,2),'')
 +F.full('<span class="dato">IPC del INDEC (vía ArgentinaDatos). La inflación de un mes se publica a mediados del mes siguiente.</span>');""",
     body="""<h2>¿Cómo se calcula la inflación acumulada?</h2><p>No se suman los porcentajes: se multiplican. Tres meses de 2 % dan 6,12 %, no 6 %.</p><div class="formula">Acumulada = (1 + i₁) × (1 + i₂) × … × (1 + iₙ) − 1</div><p>Sirve para actualizar alquileres, deudas, sueldos o comparar precios de distintos años.</p>""",
     faq=[("¿De dónde salen los datos?", "Del índice de precios al consumidor (IPC) del INDEC."),
          ("¿Incluye el mes de inicio?", "Se aplica la inflación de los meses posteriores al mes de inicio, hasta el mes final inclusive."),
          ("¿Sirve para alquileres?", "Para contratos que ajustan por IPC, sí como referencia. Revisá lo que dice tu contrato.")],
     rel=["rendimiento-real", "cuotas-o-contado", "plazo-fijo", "sueldo-neto"])

calc(slug="prestamo", cat="deudas",
     title="Calculadora de préstamos personales: cuota y total a pagar",
     h1="Calculadora de préstamo (sistema francés)",
     desc="Calculá la cuota de un préstamo personal con sistema francés, el total a pagar y cuánto son intereses. Con IVA sobre intereses.",
     lead="Poné el monto, la tasa y los meses. Te dice la cuota fija y cuánto terminás pagando.",
     fields=[("monto", "Monto ($)", "1.000.000", ""), ("tna", "TNA (%)", "60", "La tasa nominal anual que figura en la oferta"), ("meses", "Cuotas (meses)", "12", ""),
             ("iva", "IVA sobre intereses", "", "", "select:si=Sí (21 %)|no=No")],
     js=r"""
const P=F.v('monto'),n=Math.max(1,Math.round(F.v('meses'))),i=F.v('tna')/100/12,iva=F.v('iva')==='si'?1.21:1;const c=i>0?P*i/(1-Math.pow(1+i,-n)):P/n;let s=P,ti=0,rows=[];
for(let k=1;k<=n;k++){const it=s*i,am=c-it;s-=am;ti+=it;if(k<=3||k===n)rows.push([k,c+it*(iva-1),it,am,Math.max(0,s)])}
return F.k('Primera cuota',F.ars(c+P*i*(iva-1)),iva>1?'con IVA sobre intereses':'',1)+F.k('Total a pagar',F.ars(c*n+ti*(iva-1)))+F.k('Intereses',F.ars(ti*iva),F.pct(ti*iva/P*100,0)+' de lo que pediste')
 +F.full('<div class="tbl"><table><thead><tr><th>Cuota</th><th>Pagás</th><th>Interés</th><th>Capital</th><th>Debés</th></tr></thead><tbody>'+rows.map(r=>`<tr><td>${r[0]}</td><td>${F.ars(r[1])}</td><td>${F.ars(r[2])}</td><td>${F.ars(r[3])}</td><td>${F.ars(r[4])}</td></tr>`).join('')+'</tbody></table></div>');""",
     body="""<h2>Sistema francés</h2><p>Es el más común en préstamos personales: la cuota (sin impuestos) es siempre la misma. Al principio pagás más intereses y al final más capital.</p><div class="formula">Cuota = Monto × i ÷ [1 − (1 + i)<sup>−n</sup>]</div><p>Para comparar préstamos, mirá el <b>CFTEA</b> (costo financiero total), que incluye intereses, impuestos y gastos.</p>""",
     faq=[("¿TNA o TEA?", "La TNA sirve para calcular la cuota. La TEA y el CFT muestran el costo real anual."),
          ("¿Conviene con inflación alta?", "Si la cuota es fija y la inflación supera la tasa, la deuda se licúa. Si no, es caro."),
          ("¿Puedo cancelar antes?", "En general sí, con una comisión si falta mucho para terminar.")],
     rel=["tarjeta-pago-minimo", "cuotas-o-contado", "inflacion", "meta-de-ahorro"])

calc(slug="tarjeta-pago-minimo", cat="deudas",
     title="Calculadora de pago mínimo de la tarjeta: cuánto pagás de intereses",
     h1="¿Qué pasa si pago el mínimo de la tarjeta?",
     desc="Calculá cuántos meses tardás en cancelar la tarjeta pagando el mínimo y cuánto pagás de intereses (con IVA). Comparalo con pagar un monto fijo.",
     lead="Pagar el mínimo parece cómodo, pero la deuda puede durar años. Mirá cuánto te cuesta.",
     fields=[("saldo", "Saldo del resumen ($)", "500.000", ""), ("tna", "TNA de financiación (%)", "80", "Figura en el resumen"), ("min", "Pago mínimo (% del saldo)", "10", ""),
             ("fijo", "O pagar fijo por mes ($)", "100.000", "Para comparar")],
     js=r"""
const S=F.v('saldo'),i=F.v('tna')/100/12*1.21,pm=F.v('min')/100,fx=F.v('fijo');
const sim=f=>{let s=S,m=0,int=0;while(s>1&&m<600){const it=s*i;int+=it;s+=it;const p=Math.min(s,f(s));s-=p;m++}return [m,int]};
const [m1,i1]=sim(s=>Math.max(s*pm,1000)),[m2,i2]=fx>0?sim(()=>fx):[0,0];
return F.k('Pagando el mínimo',m1>=600?'más de 50 años':F.nf(m1)+' meses','intereses: '+F.ars(i1),1)+(fx>0?F.k('Pagando '+F.ars(fx)+' por mes',m2>=600?'no alcanza':F.nf(m2)+' meses','intereses: '+F.ars(i2)):'')+F.k('Interés mensual con IVA',F.pct(i*100,2),'');""",
     body="""<h2>¿Cómo funciona?</h2><p>Lo que no pagás del resumen genera intereses a la tasa de financiación, más 21 % de IVA sobre esos intereses. Si solo pagás el mínimo, una parte grande del pago se va en intereses y el saldo baja muy despacio.</p><div class="formula">Interés del mes = Saldo × TNA ÷ 12 × 1,21</div>""",
     faq=[("¿Qué conviene si no llego a pagar todo?", "Pagar lo máximo que puedas, y si la deuda es grande, pasarla a un préstamo personal con tasa más baja."),
          ("¿El pago mínimo es siempre 10 %?", "Depende del banco y del monto. Fijate en tu resumen."),
          ("¿Se suman las compras nuevas?", "Sí. Esta calculadora supone que no hacés compras nuevas.")],
     rel=["prestamo", "cuotas-o-contado", "dolar-tarjeta", "inflacion"])


# ---------------------------------------------------------------- PREGUNTAS EXTRA
# Escritas como la gente las busca en Google. Los ejemplos con números salen de la misma fórmula de cada calculadora.
EXTRA_FAQ = {
    "interes-compuesto": [
        ("¿Qué diferencia hay entre interés simple y compuesto?", "Con interés simple los intereses se calculan siempre sobre el capital inicial. Con interés compuesto se suman al capital y también generan intereses. Por ejemplo, 100.000 al 10 % anual durante 10 años llegan a 200.000 con interés simple y a unos 259.374 con interés compuesto."),
        ("¿La calculadora capitaliza por mes o por año?", "Por mes, con la tasa mensual equivalente a la anual que pongas. Así, un año sin aportes da exactamente la tasa anual.")],
    "dividendos-cedear": [
        ("¿Cuánto tengo que invertir para cobrar US$ 100 por mes en dividendos?", "Con acciones que rinden 4 % anual y una retención de 30 %, unos US$ 42.857. La calculadora lo hace con el dividendo y la retención que pongas."),
        ("¿Dónde veo cuánto paga cada empresa?", "En la ficha de cada empresa en Valora y en el calendario de dividendos, que muestra en qué meses paga cada una.")],
    "cedear-a-pesos": [
        ("¿Qué es el ratio de un CEDEAR?", "Es cuántos CEDEARs equivalen a una acción original. Con un ratio de 5:1, necesitás 5 CEDEARs para tener una acción."),
        ("¿Por qué sube un CEDEAR si la acción no se movió?", "Porque su precio en pesos también sigue al dólar financiero. Si sube el contado con liquidación, sube el CEDEAR aunque la acción en EE.UU. esté quieta.")],
    "libertad-financiera": [
        ("¿Cuánto necesito para vivir de rentas con US$ 2.000 por mes?", "Con la regla del 4 %, unos US$ 600.000: 25 veces lo que gastás en un año."),
        ("¿Qué es el movimiento FIRE?", "Viene del inglés: independencia financiera y retiro temprano. La idea es ahorrar e invertir una parte grande de lo que ganás para llegar a ese capital antes de la edad jubilatoria.")],
    "intereses-cripto": [
        ("¿Cuánto me pagan por día con 1.000 USDT al 10 % anual?", "Unos 0,26 USDT por día y cerca de 7,86 USDT por mes, con el interés compuesto diario que usan las plataformas."),
        ("¿Qué diferencia hay entre APR y APY?", "El APR es la tasa anual sin capitalizar. El APY ya incluye el interés compuesto, por eso con pagos diarios es un poco más alto que el APR.")],
    "rendimiento-real": [
        ("¿Qué es el rendimiento real?", "Es lo que ganaste después de descontar la inflación: cuánto más podés comprar con tu plata que antes."),
        ("¿Puede dar negativo?", "Sí. Si la inflación fue mayor que tu rendimiento, perdiste poder de compra aunque tengas más pesos que al principio.")],
    "plazo-fijo": [
        ("¿Cuánto me da un plazo fijo de 1 millón a 30 días?", "Depende de la tasa. Con una TNA de 30 %, ganás unos $ 24.658 en 30 días (1.000.000 × 0,30 × 30 ÷ 365). La calculadora ya trae la tasa de hoy de cada banco."),
        ("¿Qué pasa cuando vence?", "Te acreditan el capital y los intereses en la cuenta, o se renueva solo si elegiste la renovación automática.")],
    "plazo-fijo-vs-dolar": [
        ("¿Qué es el dólar de equilibrio?", "Es el precio del dólar al vencimiento con el que da lo mismo haber hecho el plazo fijo o haber comprado dólares."),
        ("¿Me das un ejemplo?", "Con el dólar a $ 1.000 y un plazo fijo de 30 días al 30 % de TNA, el dólar de equilibrio es $ 1.024,66. Si al vencimiento el dólar está más abajo, ganó el plazo fijo.")],
    "meta-de-ahorro": [
        ("¿Cuánto tengo que ahorrar por mes para juntar US$ 10.000 en 3 años?", "Sin rendimiento, unos US$ 278 por mes. Si lo invertís al 5 % anual, alcanza con unos US$ 258."),
        ("¿Y si no llego con lo que puedo ahorrar?", "Probá con más años o con un monto inicial: la calculadora te muestra al instante cuánto baja el ahorro mensual.")],
    "conversor-dolar": [
        ("¿Qué diferencia hay entre el dólar MEP y el blue?", "El MEP se compra de forma legal desde tu banco o broker, con bonos. El blue es el del mercado informal."),
        ("¿Qué es la brecha cambiaria?", "Es cuánto más caro está un dólar que el oficial, en porcentaje.")],
    "dolar-tarjeta": [
        ("¿Cuánto pago en pesos una compra de US$ 100 con tarjeta?", "US$ 100 por el dólar tarjeta del día. La calculadora toma la cotización de hoy y te muestra también cuánto pagarías con dólares MEP."),
        ("¿Conviene pagar el resumen con dólares propios?", "Si el dólar MEP está más barato que el dólar tarjeta, sí: pagás la parte en dólares del resumen con dólares y no te cobran percepciones.")],
    "aguinaldo": [
        ("¿Cómo se calcula el aguinaldo proporcional?", "Mejor sueldo ÷ 2 × días trabajados ÷ días del semestre. Con un mejor sueldo de $ 1.500.000 y 92 días trabajados de los 184 del segundo semestre, el aguinaldo bruto es $ 375.000."),
        ("¿Se toma el sueldo bruto o el neto?", "El bruto: la mejor remuneración mensual del semestre antes de descuentos. Después se le descuentan los aportes.")],
    "sueldo-neto": [
        ("¿Cuánto cobro en mano con un bruto de $ 1.500.000?", "$ 1.245.000 si no tenés cuota sindical ni Ganancias: los aportes de jubilación, PAMI y obra social suman 17 % ($ 255.000)."),
        ("¿La calculadora descuenta Ganancias?", "No. El impuesto a las Ganancias solo aplica a sueldos altos y depende de tu situación familiar.")],
    "vacaciones": [
        ("¿Cuánto cobro de vacaciones con un sueldo de $ 1.500.000?", "Con menos de 5 años de antigüedad te corresponden 14 días: $ 1.500.000 ÷ 25 × 14 = $ 840.000 brutos."),
        ("¿Por qué se divide por 25 y no por 30?", "Lo dice la Ley de Contrato de Trabajo (art. 155) para el sueldo mensual. Por eso cada día de vacaciones vale más que un día común.")],
    "indemnizacion": [
        ("¿Sirve para un despido con causa?", "No. Si el despido tiene una causa justificada no corresponde la indemnización por antigüedad ni el preaviso, pero sí la liquidación final con aguinaldo y vacaciones proporcionales.")],
    "cuotas-o-contado": [
        ("¿Conviene pagar en 12 cuotas sin interés?", "Si no hay recargo y la inflación es positiva, casi siempre sí: las últimas cuotas valen menos que hoy. Fijate antes si hay descuento por pagar al contado."),
        ("¿Qué inflación pongo?", "La mensual que esperás para los próximos meses. Podés partir de la última que publicó el INDEC.")],
    "inflacion": [
        ("¿Qué es el IPC?", "El índice de precios al consumidor. Mide cuánto cambia el precio de una canasta de bienes y servicios que compran los hogares."),
        ("¿Cuánto valen hoy mis pesos de hace un año?", "Poné el monto y los meses y la calculadora lo actualiza con la inflación de cada mes publicada por el INDEC.")],
    "prestamo": [
        ("¿Cuánto pago por un préstamo de $ 1.000.000 en 12 cuotas?", "Depende de la tasa. Con una TNA de 60 %, la cuota pura es de unos $ 112.825, y la primera queda en unos $ 123.325 con el IVA sobre los intereses."),
        ("¿Qué es el CFT?", "El costo financiero total. Suma intereses, impuestos y gastos, y es el número para comparar préstamos entre bancos.")],
    "tarjeta-pago-minimo": [
        ("¿Cuánto interés pago si debo $ 500.000 en la tarjeta?", "Con una TNA de financiación de 80 %, unos $ 40.333 en un mes, IVA incluido. La calculadora te muestra cuántos meses tardás en cancelarla."),
        ("¿Qué pasa si no pago ni el mínimo?", "El banco suma intereses punitorios y la deuda pasa a estar en mora, lo que también afecta tu historial de crédito.")],
}
for _c in C:
    _c["faq"] = list(_c["faq"]) + EXTRA_FAQ.get(_c["slug"], [])
