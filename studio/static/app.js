const $=s=>document.querySelector(s);
let state,selected='',activeReport;
function el(tag,text,cls){let e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function message(t){$('#message').textContent=t;setTimeout(()=>{if($('#message').textContent===t)$('#message').textContent=''},6000)}
function page(id){document.querySelectorAll('.page').forEach(e=>e.hidden=e.id!==id);document.querySelectorAll('[data-page]').forEach(e=>e.classList.toggle('selected',e.dataset.page===id));$('#crumb').textContent=id[0].toUpperCase()+id.slice(1)}
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>page(b.dataset.page));
async function request(path,body){let r=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});let d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d}
async function run(f){try{await f()}catch(e){message(e.message)}}
async function refresh(){state=await request('state');if(typeof renderAgency==='function')renderAgency();if(typeof renderMedia==='function')renderMedia();if(!state.channels.some(c=>c.id===selected))selected=state.channels[0]?.id||'';render()}
function channel(){return state.channels.find(c=>c.id===selected)}
function render(){
 let c=channel(),sel=$('#channelSelect');sel.replaceChildren();state.channels.forEach(x=>{let o=el('option',x.name+' · '+x.platform);o.value=x.id;sel.append(o)});sel.value=selected;
 $('#empty').hidden=!!c;$('#dashboard').hidden=!c;$('.toolbar label').hidden=!c;
 $('#aiStatus').textContent=state.ai_configured?'AI configured · '+state.model:'AI unavailable until an API key is configured.';
 $('#ai').disabled=false;$('#ai').title=state.ai_configured?'Generate an AI report':'Configure an API key in Settings';
 $('#aiNotice').textContent=state.ai_configured?'OpenAI is configured. AI requests may incur charges.':'Live AI is not configured. Generate analysis works locally. Open Settings for AI setup.';
 $('#consentLabel').hidden=true;$('#consent').checked=false;
 $('#kpis').replaceChildren();$('#chart').replaceChildren();$('#result').replaceChildren();
 if(c){
 c.metrics.forEach(m=>{let k=el('div','','kpi');let val=m.recent.toLocaleString('en-IN')+(m.key==='ctr'?'%':m.key==='avg_seconds'?' s':'');k.append(el('small',m.label),el('strong',val),el('span',m.change===null?'No baseline':(m.change>0?'+':'')+m.change+'% vs earlier', 'change '+(m.change<0?'down':'')));$('#kpis').append(k)});
 chart(c.videos);
 let latest=state.reports.find(r=>r.channel_id===c.id);if(latest)reportView(latest,$('#result'),false);
 }
 let lib=$('#library');lib.replaceChildren();if(!state.channels.length)lib.append(el('p','No channels imported yet.'));
 state.channels.forEach(x=>{let row=el('div','','entry');row.append(el('b',x.name),el('p',x.platform+' · '+x.videos.length+' videos'));let b=el('button','View overview','outline');b.onclick=()=>{selected=x.id;render();page('overview')};row.append(b);lib.append(row)});
 let list=$('#reportList');list.replaceChildren();if(!state.reports.length)list.append(el('p','Generate an analysis from Overview to save your first report.'));
 state.reports.forEach(r=>{let row=el('div','','entry'),c=state.channels.find(x=>x.id===r.channel_id);row.append(el('b',c?.name||'Channel'),el('p',r.mode.toUpperCase()+' · '+new Date(r.created).toLocaleString()));let b=el('button','View report','outline');b.onclick=()=>{let d=$('#reportDetail');d.hidden=false;d.replaceChildren();reportView(r,d,true)};row.append(b);list.append(row)});
}
function chart(v){
 let ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg');s.setAttribute('viewBox','0 0 760 235');let max=Math.max(1,...v.map(x=>x.views)),width=665/v.length;
 function shape(tag,attrs,txt){let e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));if(txt!==undefined)e.textContent=txt;s.append(e);return e}
 for(let i=0;i<=4;i++){let y=190-i*42;shape('line',{x1:78,x2:748,y1:y,y2:y,stroke:'#e0e8ec','stroke-dasharray':'4 4'});shape('text',{x:70,y:y+4,'text-anchor':'end',fill:'#607585','font-size':11},Math.round(max*i/4).toLocaleString('en-IN'))}
 v.forEach((x,i)=>{let h=x.views/max*168;let bar=shape('rect',{x:80+i*width,y:190-h,width:Math.max(1,width*.72),height:h,rx:Math.min(4,width/4),fill:i<Math.floor(v.length/2)?'#88b9b1':'#087f72'});let t=document.createElementNS(ns,'title');t.textContent=x.title+' · '+x.views;bar.append(t)});
 shape('text',{x:78,y:218,fill:'#607585','font-size':12},v[0].date);shape('text',{x:748,y:218,fill:'#607585','font-size':12,'text-anchor':'end'},v[v.length-1].date);$('#chart').append(s)
}
function reportView(r,container,exportButton){
 let c=r.content;container.append(el('div',r.mode==='ai'?'AI REPORT':'LOCAL ANALYSIS','eyebrow'),el('p',c.summary));
 c.recommendations.forEach((x,i)=>{let row=el('div','','recommendation');row.append(el('b',(i+1)+'. '+x.title),el('p','Evidence · '+x.evidence),el('p','Action · '+x.action),el('p','Measure · '+x.measurement));container.append(row)});
 container.append(el('p','Limitations · '+c.limitations,'muted'));
 if(exportButton){let b=el('button','Export report','outline');b.onclick=()=>{let text=c.summary+'\n\n'+c.recommendations.map(x=>[x.title,'Evidence: '+x.evidence,'Action: '+x.action,'Measure: '+x.measurement].join('\n')).join('\n\n')+'\n\n'+c.limitations;let u=URL.createObjectURL(new Blob([text],{type:'text/plain'}));let a=el('a');a.href=u;a.download='creatorpulse-report.txt';a.click();URL.revokeObjectURL(u)};container.append(b)}
}
$('#channelSelect').onchange=e=>{selected=e.target.value;render()};
$('#demo').onclick=()=>run(async()=>{let d=await request('demo',{});selected=d.id;await refresh();message('Demo channel loaded.')});
$('#import').onsubmit=e=>{e.preventDefault();let f=new FormData(e.target);run(async()=>{let d=await request('channel',{name:f.get('name'),platform:f.get('platform'),csv:await f.get('csv').text()});selected=d.id;await refresh();e.target.reset();page('overview');message('Channel imported.')})};
async function generate(mode){if(!channel())return;let b=mode==='ai'?$('#ai'):$('#local');b.disabled=true;message('Generating report…');try{await request('report',{channel_id:selected,mode,language:$('#language').value,consent:mode==='ai'&&$('#consent').checked});await refresh();message('Report saved.')}finally{b.disabled=false}}
$('#local').onclick=()=>run(()=>generate('local'));
$('#ai').onclick=()=>{if(!state.ai_configured){page('settings');message('Live AI requires an OpenAI API key. Local analysis is available from Overview.');return}if($('#consentLabel').hidden){$('#consentLabel').hidden=false;message('Confirm permission, then select Generate with AI again.');return}if(!$('#consent').checked){message('Please confirm permission first.');return}run(()=>generate('ai'))};
run(refresh);
$('#portalImport').onsubmit=e=>{e.preventDefault();let f=new FormData(e.target);run(async()=>{let d=await request('portal-import',{csv:await f.get('csv').text()});await refresh();e.target.reset();message(d.count+' submissions imported.')})};
