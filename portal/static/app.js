const $=s=>document.querySelector(s);
function element(tag,text,cls){let e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e}
function show(items,id){
 $('#report').hidden=false;$('#metrics').replaceChildren();$('#advice').replaceChildren();
 items.forEach(x=>{let c=element('div','','card');c.append(element('small',x.label),element('strong',x.recent.toLocaleString('en-IN')),element('small',x.change===null?'No baseline':x.change+'% change'));$('#metrics').append(c);
 let a=element('div','','finding');a.append(element('b',x.label),element('span',x.advice));$('#advice').append(a)});
 $('#share').href='/?report='+encodeURIComponent(id);
}
$('#form').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target),button=e.target.querySelector('button');button.disabled=true;$('#error').textContent='';try{
 let r=await fetch('/api/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({platform:f.get('platform'),csv:await f.get('file').text(),consent:!!f.get('consent')})});
 let d=await r.json();if(!r.ok)throw Error(d.error);show(d.analysis,d.id);$('#report').scrollIntoView({behavior:'smooth'});
}catch(err){$('#error').textContent=err.message}finally{button.disabled=false}};
let id=new URLSearchParams(location.search).get('report');
if(id)fetch('/api/report/'+encodeURIComponent(id)).then(async r=>{let d=await r.json();if(!r.ok)throw Error(d.error);show(d.analysis,id)}).catch(e=>$('#error').textContent=e.message);
fetch('/api/overview').then(r=>r.json()).then(d=>{
 let root=$('#overview');root.replaceChildren(element('p',d.submissions+' submissions'));
 Object.entries(d.platforms).forEach(([platform,g])=>{
 let row=element('div','','finding');row.append(element('b',platform),element('span',g.videos+' videos · '+g.views.toLocaleString('en-IN')+' views · Average view change '+(g.mean_view_change===null?'unavailable':g.mean_view_change+'%')));root.append(row)
 });
}).catch(()=>{$('#overview').textContent='Overview is temporarily unavailable.'});
