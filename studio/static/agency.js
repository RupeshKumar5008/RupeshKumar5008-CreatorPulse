const agencyForms={prospect:'#prospectForm',experiment:'#experimentForm',worklog:'#worklogForm',idea:'#ideaForm',research:'#researchForm'};
const editing={};
function renderAgency(){
 let records=state.agency_records||[];
 document.querySelectorAll('.channelOptions').forEach(sel=>{
  let old=sel.value;sel.replaceChildren();let empty=el('option','Select a channel');empty.value='';sel.append(empty);
  state.channels.forEach(c=>{let o=el('option',c.name+' · '+c.platform);o.value=c.id;sel.append(o)});sel.value=state.channels.some(c=>c.id===old)?old:'';
 });
 let logs=records.filter(r=>r.kind==='worklog'),hours=logs.reduce((a,r)=>a+r.hours,0),cost=logs.reduce((a,r)=>a+r.cost,0),revenue=logs.reduce((a,r)=>a+r.revenue,0);
 let money=n=>'Rs. '+n.toLocaleString('en-IN',{maximumFractionDigits:2});
 let totals=[['Prospects',records.filter(r=>r.kind==='prospect').length],['Hours logged',hours],['Revenue',money(revenue)],['After direct costs',money(revenue-cost)]];
 let root=$('#agencyTotals');root.replaceChildren();totals.forEach(([label,val])=>{let k=el('div','','kpi');k.append(el('small',label),el('strong',String(val)));root.append(k)});
 for(let kind of Object.keys(agencyForms)){
  let list=$('#'+kind+'List');list.replaceChildren();let items=records.filter(r=>r.kind===kind);
  if(!items.length)list.append(el('p','No records yet.','muted'));
  items.forEach(r=>{
   let row=el('div','','entry'),channel=state.channels.find(c=>c.id===r.channel_id)?.name||'Channel';
   let title=kind==='prospect'?r.name:kind==='experiment'||kind==='idea'?r.title:kind==='research'?r.creator:channel+' · '+r.date;
   let detail=kind==='prospect'?[r.platform,r.status,r.notes]:kind==='experiment'?[channel,r.status,'Review '+r.review_date,r.hypothesis,r.action,'Measure '+r.metric,r.result]:kind==='idea'?[channel,r.status,r.hook,r.story]:kind==='research'?[channel,r.reference,r.observation,r.takeaway]:[r.hours+' hours',money(r.cost)+' cost',money(r.revenue)+' revenue',r.notes];
   row.append(el('b',title),el('p',detail.filter(Boolean).join(' · ')));
   let edit=el('button','Edit record','outline');edit.onclick=()=>{
    let form=$(agencyForms[kind]);editing[kind]=r.id;
    Object.entries(r).forEach(([k,v])=>{if(form.elements.namedItem(k))form.elements.namedItem(k).value=v});
    form.querySelector('button').textContent='Update record';form.scrollIntoView({behavior:'smooth',block:'center'});
   };row.append(edit);list.append(row)
  });
 }
}
for(let [kind,selector] of Object.entries(agencyForms)){
 $(selector).onsubmit=e=>{e.preventDefault();let form=e.target,d=Object.fromEntries(new FormData(form));d.kind=kind;
  if(editing[kind])d.id=editing[kind];
  run(async()=>{await request(editing[kind]?'agency-update':'agency',d);delete editing[kind];form.reset();form.querySelector('button').textContent=kind==='prospect'?'Save prospect':kind==='experiment'?'Save experiment':kind==='idea'?'Save idea':kind==='research'?'Save research':'Save delivery entry';await refresh();message('Agency record saved.')})
 };
}

async function draftIdeas(mode){
 let brief=$('#ideaBrief').value.trim();
 if(!brief){message('Enter a creator brief first.');return}
 if(mode==='ai'&&!state.ai_configured){page('settings');message('Live AI requires an OpenAI API key. Draft ideas works locally.');return}
 if(mode==='ai'&&!$('#ideaConsent').checked){$('#ideaConsentLabel').hidden=false;message('Confirm permission to send the brief to OpenAI.');return}
 let d=await request('ideas',{brief,language:$('#ideaLanguage').value,mode,consent:mode==='ai'&&$('#ideaConsent').checked});
 let root=$('#ideaDrafts');root.replaceChildren();
 d.ideas.forEach(x=>{let row=el('div','','recommendation');row.append(el('b',x.title),el('p','Hook · '+x.hook),el('p',x.story));let b=el('button','Use this idea','outline');b.onclick=()=>{let f=$('#ideaForm');['title','hook','story'].forEach(k=>f.elements[k].value=x[k]);f.scrollIntoView({behavior:'smooth',block:'center'})};row.append(b);root.append(row)});
 $('#ideaConsent').checked=false;$('#ideaConsentLabel').hidden=true;
}
$('#draftIdeas').onclick=()=>run(()=>draftIdeas('local'));
$('#aiIdeas').onclick=()=>run(()=>draftIdeas('ai'));
