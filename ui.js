const $=s=>document.querySelector(s);
const call=(path,options={})=>fetch(path,{...options,headers:{Authorization:'Bearer '+$('#key').value,...options.headers}});
let pending;
$('#go').onclick=async()=>{
 $('#go').disabled=true;
 pending ||= crypto.randomUUID();
 try{
  const response=await call('/api/generate',{method:'POST',headers:{'Idempotency-Key':pending},signal:AbortSignal.timeout(8000)});
  if(!response.ok)throw Error(response.status);
  const {id}=await response.json();
  pending=null;
  const poll=async()=>{
   try{
    const r=await call('/api/jobs/'+id);
    const {state}=await r.json();
    $('#msg').textContent=id+' • '+state;
    if(['running','queued'].includes(state)) setTimeout(poll,3000);
   }catch{$('#msg').textContent='Check job '+id;}
  };
  poll();
 }catch(e){
  $('#msg').textContent='Generation request failed. Retry with the same key. '+e;
  call('/client-error',{method:'POST'}).catch(()=>{});
 }finally{$('#go').disabled=false;}
};
$('#ops').onclick=async function refresh(){
 const r=await call('/metrics');
 if(!r.ok){$('#msg').textContent='Operations access unavailable';return;}
 $('h1').textContent='Operations overview';
 $('#key').hidden=$('#go').hidden=$('#ops').hidden=true;
 $('#msg').textContent='Live • '+new Date().toISOString()+'  /  Traffic over 60 seconds • Job outcomes since setup';
 const {alerts,...stats}=await r.json();
 $('section').replaceChildren();
 for(const [name,value] of Object.entries(stats)){
  const box=document.createElement('article');
  box.textContent=name;
  box.appendChild(document.createElement('b')).textContent=value;
  $('section').append(box);
 }
 $('div').replaceChildren();
 for(const alert of alerts)$('div').appendChild(document.createElement('aside')).textContent='FIRING   /   '+alert;
 setTimeout(refresh,3000);
};
