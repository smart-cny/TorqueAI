const gaugeKeys = [
  ['rpm','RPM',''],['speed','Speed',' mph'],['coolant_temp','Coolant',' °C'],
  ['engine_load','Load',' %'],['short_term_fuel_trim_b1','STFT B1',' %'],
  ['long_term_fuel_trim_b1','LTFT B1',' %'],['short_term_fuel_trim_b2','STFT B2',' %'],
  ['long_term_fuel_trim_b2','LTFT B2',' %'],['maf','MAF',' g/s'],['timing_advance','Timing','°']
];
const deviceSel=document.getElementById('device'), statusEl=document.getElementById('status');
function esc(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function fmt(v){return typeof v==='number'?(Math.abs(v)>=100?Math.round(v):v.toFixed(1)):'—'}
async function json(url){const r=await fetch(url);if(!r.ok)throw new Error(`${r.status}`);return r.json()}
async function loadDevices(){const d=await json('/api/devices');deviceSel.innerHTML='<option value="">All devices</option>'+d.devices.map(x=>`<option>${esc(x)}</option>`).join('')}
function renderGauges(samples){const s=samples.at(-1)||{};document.getElementById('gauges').innerHTML=gaugeKeys.map(([k,l,u])=>`<div class="gauge"><div class="label">${l}</div><div class="value">${fmt(s[k])}${u}</div></div>`).join('')}
function renderChart(samples){const c=document.getElementById('chart'),x=c.getContext('2d'),w=c.width,h=c.height;x.clearRect(0,0,w,h);x.strokeStyle='#31454e';x.lineWidth=1;for(let i=0;i<6;i++){let y=20+i*(h-40)/5;x.beginPath();x.moveTo(40,y);x.lineTo(w-15,y);x.stroke()}const data=samples.filter(s=>typeof s.rpm==='number');if(data.length<2)return;const max=Math.max(1000,...data.map(s=>s.rpm));x.strokeStyle='#70b7db';x.lineWidth=3;x.beginPath();data.forEach((s,i)=>{const px=40+i*(w-60)/(data.length-1),py=h-20-(s.rpm/max)*(h-40);i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke();x.fillStyle='#9eb0b8';x.font='20px system-ui';x.fillText(`RPM · max ${Math.round(max)}`,50,32)}
function renderFindings(rows){document.getElementById('findings').innerHTML=rows.length?rows.map(f=>`<div class="finding ${esc(f.severity)}"><strong>${esc(f.code)}</strong><div>${esc(f.message)}</div><div class="meta">${new Date(f.created_ms).toLocaleString()}</div></div>`).join(''):'No findings yet.'}
function renderSessions(rows){document.getElementById('sessions').innerHTML=rows.length?rows.map(s=>`<div class="session"><strong>Session #${s.id}</strong> · ${s.sample_count} samples<br>${new Date(s.started_ms).toLocaleString()}${s.ended_ms?' – '+new Date(s.ended_ms).toLocaleTimeString():' · active'}</div>`).join(''):'No sessions yet.'}
async function refresh(){try{const q=deviceSel.value?`?device_id=${encodeURIComponent(deviceSel.value)}`:'';const [a,b,c]=await Promise.all([json('/api/latest'+q),json('/api/findings'+q),json('/api/sessions'+q)]);renderGauges(a.samples);renderChart(a.samples);renderFindings(b.findings);renderSessions(c.sessions);statusEl.textContent=`Updated ${new Date().toLocaleTimeString()}`}catch(e){statusEl.textContent=`Offline: ${e.message}`}}
deviceSel.addEventListener('change',refresh);loadDevices().then(refresh);setInterval(refresh,5000);
