const $=s=>document.querySelector(s);
let data;
function el(tag,text,cls){let e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function render(){
 let root=$('#content'),id=$('#filter').value;root.replaceChildren();
 let channels=data.channels.filter(c=>!id||c.id===id);
 if(!channels.length){root.append(el('div','No channel records are available yet.','panel'));return}
 for(let c of channels){
  let panel=el('section','','panel');panel.append(el('div',c.platform.toUpperCase(),'eyebrow'),el('h2',c.name),el('p',c.videos.length+' video records','muted'));
  let wrap=el('div','','tablewrap'),table=el('table','','recordtable'),head=el('tr');
  ['Date','Video','Impressions','Views','CTR %','Watch time (s)'].forEach(t=>head.append(el('th',t)));
  let thead=el('thead');thead.append(head);table.append(thead);let body=el('tbody');
  c.videos.forEach(v=>{let tr=el('tr');[v.date,v.title,v.impressions,v.views,v.ctr,v.avg_seconds].forEach(x=>tr.append(el('td',String(x))));body.append(tr)});table.append(body);wrap.append(table);panel.append(wrap);
  let reports=data.reports.filter(r=>r.channel_id===c.id);
  panel.append(el('h2','Saved suggestions'));
  if(!reports.length)panel.append(el('p','No suggestions have been saved for this channel.','muted'));
  reports.forEach(r=>{let section=el('div','','recommendation');section.append(el('div',r.mode.toUpperCase()+' · '+new Date(r.created).toLocaleString(),'eyebrow'),el('p',r.content.summary));
   r.content.recommendations.forEach(x=>{let item=el('div','','recommendation');item.append(el('b',x.title),el('p','Evidence · '+x.evidence),el('p','Action · '+x.action),el('p','Measure · '+x.measurement));section.append(item)});
   section.append(el('p','Limitations · '+r.content.limitations,'muted'));panel.append(section)
  });root.append(panel)
 }
}
async function load(){
 try{let r=await fetch('/api/state');if(!r.ok)throw Error();data=await r.json();let filter=$('#filter'),old=filter.value;filter.replaceChildren();let all=el('option','All channels');all.value='';filter.append(all);data.channels.forEach(c=>{let o=el('option',c.name+' · '+c.platform);o.value=c.id;filter.append(o)});filter.value=data.channels.some(c=>c.id===old)?old:'';$('#status').textContent='';render()}catch(e){$('#status').textContent='Could not load records. Please refresh.'}
}
$('#filter').onchange=render;$('#refresh').onclick=load;load();
