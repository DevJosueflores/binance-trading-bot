from __future__ import annotations

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import TradingEngine
from .market import synthetic_candles

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

# Desktop screen (same approved design as the apps): graphite / pearl-white,
# platinum + emerald, glass 3D cards. No Binance gold/yellow anywhere.
DASHBOARD = """<!doctype html>
<html lang="pt-BR" data-theme="noite"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Binance Trading Bot — Desktop (Paper)</title>
<link rel="icon" href="/logo.png">
<script>
try{var t=localStorage.getItem('binance-bot-theme');
if(t==='dia'||t==='noite')document.documentElement.dataset.theme=t;}catch(e){}
</script>
<style>
*{box-sizing:border-box}
:root{
 --emerald:#10b981;--emerald-2:#34d399;--danger:#f6465d;
 --radius:20px;
}
html[data-theme="noite"]{
 --bg:#0b0e10;--bg2:#14181b;--text:#f4f6f5;--muted:#9aa7ad;
 --glass:linear-gradient(145deg,rgba(255,255,255,.09),rgba(255,255,255,.03));
 --glass-solid:#171c1f;--platinum:rgba(221,230,234,.28);
 --shadow:0 24px 48px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.14);
 --input:#0e1214;--track:rgba(255,255,255,.10);
 --glow:radial-gradient(900px 500px at 85% -10%,rgba(16,185,129,.20),transparent 60%),
        radial-gradient(700px 500px at -10% 110%,rgba(203,213,219,.14),transparent 60%);
}
html[data-theme="dia"]{
 --bg:#eef1f0;--bg2:#f8faf9;--text:#17201d;--muted:#5c6b66;
 --glass:linear-gradient(145deg,rgba(255,255,255,.92),rgba(255,255,255,.55));
 --glass-solid:#ffffff;--platinum:rgba(120,140,145,.35);
 --shadow:0 24px 44px rgba(35,55,50,.16),inset 0 1px 0 rgba(255,255,255,.95);
 --input:#ffffff;--track:rgba(23,32,29,.10);
 --glow:radial-gradient(900px 500px at 85% -10%,rgba(16,185,129,.16),transparent 60%),
        radial-gradient(700px 500px at -10% 110%,rgba(148,175,184,.22),transparent 60%);
}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
 color:var(--text);background:var(--glow),linear-gradient(160deg,var(--bg2),var(--bg));
 min-height:100vh}
.layout{display:grid;grid-template-columns:248px 1fr;min-height:100vh}
/* ---- sidebar / menus ---- */
aside{padding:26px 18px;border-right:1px solid var(--platinum);
 background:var(--glass);backdrop-filter:blur(18px);
 display:flex;flex-direction:column;gap:22px;position:sticky;top:0;height:100vh}
.brand{text-align:center}
.brand img{width:104px;height:104px;object-fit:cover;border-radius:26px;
 border:1px solid var(--platinum);box-shadow:var(--shadow);
 transform:perspective(600px) rotateX(4deg)}
.brand h1{font-size:19px;margin:14px 0 2px;letter-spacing:.2px}
.brand p{margin:0;color:var(--muted);font-size:12.5px}
nav{display:flex;flex-direction:column;gap:8px}
nav button{all:unset;cursor:pointer;padding:13px 16px;border-radius:14px;
 font-weight:650;font-size:15px;color:var(--muted);border:1px solid transparent;
 transition:all .18s ease}
nav button:hover{color:var(--text);transform:translateX(3px)}
nav button.active{color:var(--text);background:var(--glass);
 border-color:var(--platinum);box-shadow:var(--shadow)}
nav button.active::before{content:"";display:inline-block;width:8px;height:8px;
 border-radius:50%;background:var(--emerald);margin-right:9px;
 box-shadow:0 0 10px var(--emerald)}
.themebox{margin-top:auto}
.themebox p{color:var(--muted);font-size:12px;margin:0 0 8px;text-transform:uppercase;letter-spacing:.12em}
.seg{display:grid;grid-template-columns:1fr 1fr;background:var(--track);
 border:1px solid var(--platinum);border-radius:14px;padding:4px}
.seg button{all:unset;cursor:pointer;text-align:center;padding:9px 0;border-radius:10px;
 font-weight:650;color:var(--muted)}
.seg button.active{background:linear-gradient(145deg,#e8eef0,#c3ced2);color:#14201b;
 box-shadow:0 6px 14px rgba(0,0,0,.25)}
/* ---- main / panels ---- */
main{padding:30px 34px 44px;max-width:1180px;width:100%;margin:0 auto}
.panel{display:none;animation:rise .35s ease}
.panel.active{display:block}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
h2{font-size:27px;margin:0 0 4px}
.sub{color:var(--muted);margin:0 0 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px;margin:16px 0}
.card{background:var(--glass);border:1px solid var(--platinum);border-radius:var(--radius);
 padding:20px;box-shadow:var(--shadow);backdrop-filter:blur(16px);
 transform:perspective(900px);transition:transform .2s ease}
.card:hover{transform:perspective(900px) rotateX(1.2deg) translateY(-2px)}
.card .label{color:var(--muted);font-size:12.5px;text-transform:uppercase;letter-spacing:.11em}
.big{font-size:30px;font-weight:800;margin-top:6px;word-break:break-word}
.pos{color:var(--emerald-2)} .neg{color:var(--danger)}
html[data-theme="dia"] .pos{color:#047857}
.bar{height:12px;border-radius:99px;background:var(--track);overflow:hidden;margin-top:12px;
 border:1px solid var(--platinum)}
.bar>i{display:block;height:100%;width:0;border-radius:99px;transition:width .8s ease;
 background:linear-gradient(90deg,#0b7a5c,var(--emerald),var(--emerald-2));
 box-shadow:0 0 14px rgba(16,185,129,.55)}
.row{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0}
button.act{cursor:pointer;border:1px solid var(--platinum);border-radius:14px;
 padding:12px 20px;font-weight:750;font-size:15px;color:var(--text);
 background:var(--glass);box-shadow:var(--shadow);transition:transform .15s ease}
button.act:hover{transform:translateY(-2px)}
button.act:disabled{opacity:.5;cursor:wait}
button.primary{background:linear-gradient(145deg,var(--emerald-2),#0b7a5c);color:#04150e;border-color:transparent}
button.danger{background:linear-gradient(145deg,#fb7185,var(--danger));color:#fff;border-color:transparent}
.warn{border:1px solid var(--platinum);border-left:5px solid var(--emerald);
 background:var(--glass);border-radius:14px;padding:14px 18px;box-shadow:var(--shadow)}
#chart{width:100%;height:340px;display:block}
#chartMeta{font-size:17px;font-weight:800;margin-top:10px}
.legend{color:var(--muted);font-size:12.5px;margin-top:4px}
pre{white-space:pre-wrap;word-break:break-word;font-size:13px;line-height:1.55;margin:0}
ul.reasons{margin:8px 0 0;padding-left:20px;line-height:1.7}
label.field{display:block;margin:0 0 14px;color:var(--muted);font-size:13.5px;font-weight:650}
label.field input{display:block;width:100%;margin-top:6px;padding:12px 14px;font-size:16px;
 border-radius:12px;border:1px solid var(--platinum);background:var(--input);color:var(--text)}
.formgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0 18px}
.pill{display:inline-block;padding:4px 12px;border-radius:99px;border:1px solid var(--platinum);
 background:var(--glass);font-weight:700;font-size:13px}
@media(max-width:820px){
 .layout{grid-template-columns:1fr}
 aside{position:static;height:auto;padding:18px}
 .brand img{width:72px;height:72px}
 nav{flex-direction:row;flex-wrap:wrap}
 nav button{flex:1;text-align:center;padding:11px 6px}
 main{padding:20px 16px 36px} #chart{height:240px}
}
</style></head><body>
<div class="layout">
<aside>
 <div class="brand">
  <img src="/logo.png" alt="Logo platina e esmeralda do Binance Trading Bot">
  <h1>Binance Trading Bot</h1>
  <p>trader sênior · desktop · paper</p>
 </div>
 <nav aria-label="Menus">
  <button data-panel="inicio" class="active">Início</button>
  <button data-panel="grafico">Gráfico</button>
  <button data-panel="operar">Operar</button>
  <button data-panel="ajustes">Ajustes</button>
 </nav>
 <div class="themebox">
  <p>Tema</p>
  <div class="seg" role="group" aria-label="Tema Noite ou Dia">
   <button id="themeNoite" onclick="setTheme('noite')">Noite</button>
   <button id="themeDia" onclick="setTheme('dia')">Dia</button>
  </div>
 </div>
</aside>
<main>
 <!-- INÍCIO -->
 <section class="panel active" id="panel-inicio">
  <h2>Início</h2>
  <p class="sub">Leitura de gráfico, confluência e gestão de risco para decidir entrada, espera e saída.</p>
  <p class="warn"><strong>Modo simulação (paper).</strong> Nenhuma ordem real é enviada.
  Nunca digite sua senha da Binance aqui — conexão futura é só por API key sem saque.</p>
  <div class="grid">
   <div class="card"><div class="label">Patrimônio (paper)</div><div class="big" id="equity">-</div>
    <div id="pnlLine">-</div></div>
   <div class="card"><div class="label">Progresso da meta</div><div class="big" id="progress">-</div>
    <div class="bar"><i id="progressBar"></i></div><div id="goalLine">-</div></div>
   <div class="card"><div class="label">Preço</div><div class="big" id="price">-</div>
    <div id="symbolLine">-</div></div>
   <div class="card"><div class="label">Estado</div><div class="big" id="mode">-</div>
    <div id="signalLine">-</div></div>
  </div>
  <div class="row">
   <button class="act primary" onclick="act('/api/start',this)">▶ Ligar</button>
   <button class="act" onclick="act('/api/stop',this)">⏸ Parar</button>
   <button class="act" onclick="act('/api/tick',this)">↻ Tick agora</button>
   <button class="act danger" onclick="act('/api/kill',this)">⛔ Kill switch</button>
  </div>
 </section>

 <!-- GRÁFICO -->
 <section class="panel" id="panel-grafico">
  <h2>Gráfico ao vivo</h2>
  <p class="sub">Equity e preço a cada tick, animado, rumo à meta.</p>
  <div class="card">
   <canvas id="chart" width="900" height="340"></canvas>
   <div id="chartMeta">-</div>
   <div class="legend">linha esmeralda/vermelha: equity (paper) · linha platina tracejada: preço</div>
  </div>
  <div class="grid">
   <div class="card"><div class="label">Equity</div><div class="big" id="chartEquity">-</div></div>
   <div class="card"><div class="label">PnL</div><div class="big" id="chartPnl">-</div></div>
   <div class="card"><div class="label">% da meta</div><div class="big" id="chartProgress">-</div></div>
  </div>
  <div class="row"><button class="act" onclick="act('/api/backtest',this)">Backtest demo</button></div>
  <div class="card"><div class="label">Resultado do backtest</div><pre id="backtestOut">—</pre></div>
 </section>

 <!-- OPERAR -->
 <section class="panel" id="panel-operar">
  <h2>Operar</h2>
  <p class="sub">Sinal, score e motivos da decisão — sempre em paper, sem ordem real.</p>
  <div class="grid">
   <div class="card"><div class="label">Sinal</div><div class="big" id="signal">-</div>
    <div id="confidenceLine">-</div></div>
   <div class="card"><div class="label">Score / regime</div><div class="big" id="score">-</div></div>
   <div class="card"><div class="label">Posição</div><div class="big" id="position">-</div>
    <div id="cashLine">-</div></div>
   <div class="card"><div class="label">Risco</div><div class="big" id="riskLine">-</div>
    <div id="riskSub">-</div></div>
  </div>
  <div class="card"><div class="label">Motivos</div><ul class="reasons" id="reasons"></ul>
   <div class="label" style="margin-top:14px">Aguardando</div>
   <ul class="reasons" id="waiting"></ul></div>
  <div class="row">
   <button class="act primary" onclick="act('/api/start',this)">▶ Ligar</button>
   <button class="act" onclick="act('/api/stop',this)">⏸ Parar</button>
   <button class="act" onclick="act('/api/tick',this)">↻ Tick agora</button>
   <button class="act danger" onclick="act('/api/kill',this)">⛔ Kill switch</button>
  </div>
  <div class="card"><div class="label">Log</div><pre id="log"></pre></div>
 </section>

 <!-- AJUSTES -->
 <section class="panel" id="panel-ajustes">
  <h2>Ajustes</h2>
  <p class="sub">Arrancada, objetivo e proteções. Aplicar reinicia a conta paper.</p>
  <div class="card">
   <div class="formgrid">
    <label class="field">Arrancada — capital inicial (USDT)
     <input id="startBalance" type="number" step="any" min="0"></label>
    <label class="field">Objetivo — meta de equity (USDT)
     <input id="targetEquity" type="number" step="any" min="0"></label>
    <label class="field">Perda total máxima (USDT)
     <input id="maxTotalLoss" type="number" step="any" min="0"></label>
    <label class="field">Drawdown máximo (%)
     <input id="maxDrawdown" type="number" step="any" min="0" max="100"></label>
   </div>
   <div class="row"><button class="act primary" onclick="applyGoal(this)">Aplicar e reiniciar paper</button></div>
   <p class="sub" style="margin:0">Opera sozinho a partir da arrancada e só para ao atingir
   o objetivo — antes, só nas proteções de perda/drawdown.</p>
  </div>
  <div class="card" style="margin-top:16px"><div class="label">Tema</div>
   <div class="row">
    <button class="act" onclick="setTheme('noite')">🌙 Noite</button>
    <button class="act" onclick="setTheme('dia')">☀️ Dia</button>
    <span class="pill" id="themeNow">-</span>
   </div>
   <p class="sub" style="margin:0">A escolha fica salva neste computador (localStorage).</p>
  </div>
  <p class="warn" style="margin-top:16px"><strong>Paper:</strong> nenhuma ordem real é enviada
  e nenhuma senha é pedida ou guardada aqui.</p>
  <div class="card" style="margin-top:16px"><div class="label">Status / risco / conexão</div>
   <pre id="status">carregando…</pre></div>
 </section>
</main>
</div>
<script>
const $=id=>document.getElementById(id);
/* menus: troca de painel */
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x===b));
 document.querySelectorAll('.panel').forEach(p=>
  p.classList.toggle('active',p.id==='panel-'+b.dataset.panel));
 if(b.dataset.panel==='grafico'&&window._chart)drawChart(window._chart);
});
/* tema Noite/Dia persistente */
function setTheme(t){
 document.documentElement.dataset.theme=t;
 try{localStorage.setItem('binance-bot-theme',t);}catch(e){}
 $('themeNoite').classList.toggle('active',t==='noite');
 $('themeDia').classList.toggle('active',t==='dia');
 $('themeNow').textContent=t==='dia'?'Dia':'Noite';
 if(window._chart)drawChart(window._chart);
}
setTheme(document.documentElement.dataset.theme||'noite');
/* gráfico ao vivo animado */
let animId=null;
function drawChart(chart){
 window._chart=chart;
 const c=$('chart');if(!c)return;
 const dpr=window.devicePixelRatio||1;
 const W=Math.max(320,c.clientWidth||900),H=340;
 c.width=W*dpr;c.height=H*dpr;
 const x=c.getContext('2d');x.scale(dpr,dpr);
 const pts=(chart&&chart.points)||[];
 const dia=document.documentElement.dataset.theme==='dia';
 const grid=dia?'rgba(23,32,29,.12)':'rgba(221,230,234,.14)';
 const platinum=dia?'#7d929a':'#c9d6db';
 const pnl=chart?chart.pnl_usdt:0;
 const equityColor=pnl<0?'#f6465d':'#10b981';
 function frame(t){
  x.clearRect(0,0,W,H);
  const pad=18;
  x.strokeStyle=grid;x.lineWidth=1;
  for(let i=1;i<4;i++){x.beginPath();x.moveTo(pad,H*i/4);x.lineTo(W-pad,H*i/4);x.stroke();
   x.beginPath();x.moveTo(W*i/4,pad);x.lineTo(W*i/4,H-pad);x.stroke();}
  const upto=Math.max(2,Math.ceil(pts.length*t));
  function line(key,color,dash,fill){
   const vals=pts.map(p=>p[key]).filter(v=>v>0);
   if(vals.length<2)return;
   let lo=Math.min(...vals),hi=Math.max(...vals);if(hi===lo){hi+=1;lo-=1;}
   const xy=i=>{const p=pts[i];
    return [pad+(W-2*pad)*(pts.length===1?0:i/(pts.length-1)),
            H-pad-(H-2*pad)*((p[key]-lo)/(hi-lo))];};
   x.strokeStyle=color;x.lineWidth=3;x.lineJoin='round';x.setLineDash(dash||[]);
   x.beginPath();let started=false,last=null,prev=null;
   for(let i=0;i<Math.min(upto,pts.length);i++){
    if(!(pts[i][key]>0))continue;const[px,py]=xy(i);
    if(!started){x.moveTo(px,py);started=true;}
    else if(i===Math.min(upto,pts.length)-1){x.quadraticCurveTo(prev[0],prev[1],px,py);}
    else{x.quadraticCurveTo(prev[0],prev[1],(prev[0]+px)/2,(prev[1]+py)/2);}
    prev=[px,py];last=[px,py];}
   x.stroke();x.setLineDash([]);
   if(fill&&last){const g=x.createLinearGradient(0,0,0,H);
    g.addColorStop(0,pnl<0?'rgba(246,70,93,.28)':'rgba(16,185,129,.30)');
    g.addColorStop(1,'rgba(16,185,129,0)');
    x.lineTo(last[0],H-pad);x.lineTo(pad,H-pad);x.closePath();
    x.fillStyle=g;x.fill();
    const phase=(Math.sin(Date.now()/280)+1)/2;
    x.beginPath();x.arc(last[0],last[1],8+6*phase,0,7);
    x.strokeStyle=pnl<0?'rgba(246,70,93,'+(0.7*(1-phase)+0.15)+')':'rgba(16,185,129,'+(0.7*(1-phase)+0.15)+')';
    x.lineWidth=2;x.stroke();
    x.beginPath();x.arc(last[0],last[1],5,0,7);
    x.fillStyle=color;x.fill();x.lineWidth=2;x.strokeStyle='#fff';x.stroke();}
  }
  line('price',platinum,[6,5],false);
  line('equity',equityColor,null,true);
  animId=requestAnimationFrame(()=>frame(Math.min(1,t+0.045)));
 }
 if(animId)cancelAnimationFrame(animId);
 frame(pts.length>2?0.08:1);
 $('chartMeta').textContent=(pnl>=0?'+':'')+pnl+' USDT ('+
  (chart&&chart.pnl_pct>=0?'+':'')+(chart?chart.pnl_pct:0)+'%) · '+
  (chart&&chart.progress_pct!==null&&chart.progress_pct!==undefined
   ?chart.progress_pct+'% da meta':'-');
 $('chartMeta').className=pnl>0?'pos':(pnl<0?'neg':'');
}
function fillList(el,items,empty){
 el.textContent='';
 const list=(items&&items.length)?items:[empty];
 list.forEach(txt=>{const li=document.createElement('li');
  li.textContent=txt;el.appendChild(li);});
}
async function refresh(){
 try{
 const s=await (await fetch('/api/status')).json();
 const pnl=s.goal.pnl_usdt;
 $('mode').textContent=s.mode+(s.running?' · rodando':' · parado');
 $('price').textContent=s.last_price||'-';
 $('symbolLine').textContent=(s.config.symbol||'')+' · '+(s.data_source||'');
 $('equity').textContent=s.broker.equity+' USDT';
 $('pnlLine').textContent=(pnl>=0?'+':'')+pnl+' USDT desde a arrancada';
 $('pnlLine').className=pnl>0?'pos':(pnl<0?'neg':'');
 $('goalLine').textContent=s.goal.state+' · '+s.goal.current_equity+' / '+
  s.goal.target_equity_usdt+' USDT · faltam '+s.goal.remaining_usdt;
 $('progress').textContent=s.goal.progress_pct===null?'-':s.goal.progress_pct+'%';
 $('progressBar').style.width=Math.max(0,Math.min(100,s.goal.progress_pct||0))+'%';
 const sig=s.last_signal||{};
 $('signal').textContent=sig.action||'-';
 $('signalLine').textContent='sinal: '+(sig.action||'-');
 $('score').textContent=sig.action?((sig.score>=0?'+':'')+sig.score+' · '+sig.regime):'-';
 $('confidenceLine').textContent=sig.action?
  'confiança '+Math.round((sig.confidence||0)*100)+'%':'aguardando tick';
 fillList($('reasons'),sig.reasons,'sem motivos ainda — rode um tick');
 fillList($('waiting'),sig.waiting_for,'nada pendente');
 $('position').textContent=s.broker.has_position?
  'comprado @ '+s.broker.entry_price:'sem posição';
 $('cashLine').textContent='caixa '+s.broker.cash+' USDT';
 $('riskLine').textContent=s.risk.kill_switch?'KILL ATIVO':'protegido';
 $('riskLine').className='big '+(s.risk.kill_switch?'neg':'pos');
 $('riskSub').textContent='PnL hoje '+s.risk.realized_pnl_today+
  ' USDT · trades hoje '+s.risk.trades_today;
 $('chartEquity').textContent=s.broker.equity+' USDT';
 $('chartPnl').textContent=(pnl>=0?'+':'')+pnl+' USDT';
 $('chartPnl').className='big '+(pnl>0?'pos':(pnl<0?'neg':''));
 $('chartProgress').textContent=s.goal.progress_pct===null?'-':s.goal.progress_pct+'%';
 drawChart(s.chart);
 if(!window._goalFilled){window._goalFilled=true;
  $('startBalance').value=s.config.starting_balance;
  $('targetEquity').value=s.config.target_equity_usdt;
  $('maxTotalLoss').value=s.config.max_total_loss_usdt;
  $('maxDrawdown').value=s.config.max_drawdown_pct;}
 $('status').textContent=JSON.stringify({config:s.config,goal:s.goal,risk:s.risk,
  broker:{cash:s.broker.cash,has_position:s.broker.has_position,
  entry_price:s.broker.entry_price},last_signal:s.last_signal,
  data_source:s.data_source},null,2);
 $('log').textContent=(s.log||[]).join('\\n')||'—';
 }catch(e){$('status').textContent='erro ao ler /api/status: '+e;}
}
async function applyGoal(btn){
 btn.disabled=true;
 try{
  const body={starting_balance:Number($('startBalance').value),
   target_equity_usdt:Number($('targetEquity').value),
   max_total_loss_usdt:Number($('maxTotalLoss').value),
   max_drawdown_pct:Number($('maxDrawdown').value)};
  const r=await fetch('/api/goal-config',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data=await r.json();
  if(!r.ok)alert(data.error||'configuração inválida');
  window._goalFilled=false;await refresh();
 }finally{btn.disabled=false;}
}
async function act(path,btn){
 if(btn)btn.disabled=true;
 try{
  const r=await fetch(path,{method:'POST'});const data=await r.json();
  if(path==='/api/backtest')
   $('backtestOut').textContent=JSON.stringify(data,null,2);
  await refresh();
 }finally{if(btn)btn.disabled=false;}
}
refresh();setInterval(refresh,5000);
</script></body></html>
"""


def make_handler(engine: TradingEngine):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, payload: dict, status: int = 200) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _bytes(self, body: bytes, content_type: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path in {"/", "/index.html"}:
                self._bytes(DASHBOARD.encode("utf-8"),
                            "text/html; charset=utf-8")
            elif self.path in {"/logo.png", "/favicon.ico"}:
                # Logo platina+esmeralda embutido no pacote (sem internet).
                if LOGO_PATH.is_file():
                    self._bytes(LOGO_PATH.read_bytes(), "image/png")
                else:
                    self._json({"error": "logo not found"}, 404)
            elif self.path == "/api/status":
                self._json(engine.status())
            elif self.path == "/health":
                self._json({"ok": True, "mode": engine.config.mode})
            else:
                self._json({"error": "not found"}, 404)

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/api/start":
                engine.start()
                self._json(engine.status())
            elif self.path == "/api/stop":
                engine.stop()
                self._json(engine.status())
            elif self.path == "/api/kill":
                engine.kill()
                self._json(engine.status())
            elif self.path == "/api/tick":
                self._json(engine.tick())
            elif self.path == "/api/backtest":
                self._json(engine.backtest(synthetic_candles(240)))
            elif self.path == "/api/goal-config":
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                    payload = json.loads(self.rfile.read(length) or b"{}")
                    self._json(engine.reconfigure_goal(
                        payload["starting_balance"],
                        payload["target_equity_usdt"],
                        payload.get("max_total_loss_usdt"),
                        payload.get("max_drawdown_pct")))
                except (KeyError, TypeError, ValueError) as exc:
                    self._json({"error": str(exc)}, 400)
            else:
                self._json({"error": "not found"}, 404)

        def log_message(self, format: str, *args) -> None:
            return

    return Handler


def serve(engine: TradingEngine, host: str = "127.0.0.1", port: int = 8765,
          open_browser: bool = False) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(engine))
    url = f"http://{host}:{port}"
    print(f"Desktop: {url}  (paper mode, Ctrl+C to stop)", flush=True)
    if open_browser:
        # Abre a tela desktop no navegador padrão logo após subir.
        def _open() -> None:
            if not webbrowser.open(url):
                print(f"Abra no navegador: {url}", flush=True)

        threading.Timer(0.6, _open).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        engine.stop()
        server.shutdown()
