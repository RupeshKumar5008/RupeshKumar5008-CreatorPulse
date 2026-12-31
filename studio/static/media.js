let editingPublication='';
function fillSelect(sel,items,placeholder){
 let e=$(sel),old=e.value;e.replaceChildren();let o=el('option',placeholder);o.value='';e.append(o);
 items.forEach(x=>{let a=el('option',x.name||x.title);a.value=x.id;e.append(a)});e.value=items.some(x=>x.id===old)?old:'';
}
function renderMedia(){
 let assets=state.assets||[],pubs=state.publications||[];
 fillSelect('#videoSelect',assets.filter(x=>x.mime.startsWith('video/')),'Select video');
 fillSelect('#thumbVideoSelect',assets.filter(x=>x.mime.startsWith('video/')),'Select video');
 fillSelect('#thumbSelect',assets.filter(x=>x.mime.startsWith('image/')),'No thumbnail');
 fillSelect('#ideaSelect',(state.agency_records||[]).filter(x=>x.kind==='idea'),'No linked idea');
 let root=$('#assetList');root.replaceChildren();
 if(!assets.length)root.append(el('p','No media uploaded yet.','muted'));
 assets.forEach(a=>{let card=el('div','','assetcard'),preview=el(a.mime.startsWith('video/')?'video':'img');preview.src='/media/'+encodeURIComponent(a.id);if(preview.tagName==='VIDEO')preview.controls=true;else preview.alt=a.name;card.append(preview,el('b',a.name),el('p',a.mime,'muted'));root.append(card)});
 let list=$('#publicationList');list.replaceChildren();
 if(!pubs.length)list.append(el('p','No publications recorded yet.','muted'));
 pubs.forEach(p=>{
  let row=el('div','','entry'),c=state.channels.find(x=>x.id===p.channel_id),idea=state.agency_records.find(x=>x.id===p.idea_id);
  row.append(el('b',p.title),el('p',[c?.name,p.platform,p.status,idea?'Idea: '+idea.title:'',p.views+' views',p.likes+' likes',p.shares+' shares',p.subscribers+' subscribers'].filter(Boolean).join(' · ')));
  if(p.url){let a=el('a','Open published post ↗');a.href=p.url;a.target='_blank';a.rel='noopener';row.append(a)}
  let b=el('button','Update record','outline');b.onclick=()=>{
   editingPublication=p.id;let f=$('#publicationForm');
   Object.entries(p).forEach(([k,v])=>{if(f.elements.namedItem(k))f.elements.namedItem(k).value=v});
   f.querySelector('button').textContent='Update publication';f.scrollIntoView({behavior:'smooth',block:'start'})
  };row.append(b);list.append(row)
 });
}
$('#mediaUpload').onsubmit=e=>{e.preventDefault();let f=e.target,file=f.elements.file.files[0];if(!file)return;
 run(async()=>{
  let mime=file.type||({mp4:'video/mp4',mov:'video/quicktime',webm:'video/webm',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp'}[file.name.split('.').pop().toLowerCase()]);
  let r=await fetch('/api/media-upload?name='+encodeURIComponent(file.name),{method:'POST',headers:{'Content-Type':mime||'application/octet-stream'},body:file});
  let d=await r.json();if(!r.ok)throw Error(d.error);f.reset();await refresh();message('Media uploaded.')
 })};
$('#publicationForm').onsubmit=e=>{e.preventDefault();let f=e.target,d=Object.fromEntries(new FormData(f));if(editingPublication)d.id=editingPublication;
 run(async()=>{await request(editingPublication?'publication-update':'publication',d);editingPublication='';f.reset();f.querySelector('button').textContent='Save publication';await refresh();message('Publication record saved.')})};

$('#thumbVideoSelect').onchange=e=>{
 let v=$('#thumbVideo');if(e.target.value)v.src='/media/'+encodeURIComponent(e.target.value);else v.removeAttribute('src');
 $('#saveFrame').disabled=true;
};
$('#captureFrame').onclick=()=>{
 let v=$('#thumbVideo'),canvas=$('#thumbCanvas'),ctx=canvas.getContext('2d');
 if(!v.videoWidth){message('Select a video and wait for the preview.');return}
 v.pause();let scale=Math.max(1280/v.videoWidth,720/v.videoHeight),w=v.videoWidth*scale,h=v.videoHeight*scale;
 ctx.drawImage(v,(1280-w)/2,(720-h)/2,w,h);
 let title=$('#thumbTitle').value.trim();
 if(title){ctx.fillStyle='rgba(15,35,48,.8)';ctx.fillRect(0,510,1280,210);ctx.fillStyle='white';ctx.font='bold 54px system-ui';let words=title.split(' '),line='',lines=[];
 for(let word of words){let next=line?line+' '+word:word;if(ctx.measureText(next).width>1160&&line){lines.push(line);line=word}else line=next}if(line)lines.push(line);
 lines.slice(0,3).forEach((l,i)=>ctx.fillText(l,60,570+i*60,1160));}
 $('#saveFrame').disabled=false;
};
$('#saveFrame').onclick=()=>run(async()=>{
 let blob=await new Promise(resolve=>$('#thumbCanvas').toBlob(resolve,'image/png'));if(!blob)throw Error('Unable to create thumbnail.');
 let r=await fetch('/api/media-upload?name='+encodeURIComponent('Video thumbnail.png'),{method:'POST',headers:{'Content-Type':'image/png'},body:blob});
 let d=await r.json();if(!r.ok)throw Error(d.error);await refresh();$('#thumbSelect').value=d.id;message('Thumbnail saved.')
});
