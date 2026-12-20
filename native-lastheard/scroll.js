// FF_LASTHEARD — size to the real header and first 15 rows (including wrapped rows).
const LAST_HEARD_VISIBLE=15;
function sizeLastHeard(){
 const viewport=$("lastheard_scroll"), body=$("calls");
 if(!viewport||!body)return;
 if(body.rows.length<=LAST_HEARD_VISIBLE){viewport.style.maxHeight="";return;}
 const bottom=body.rows[LAST_HEARD_VISIBLE-1].getBoundingClientRect().bottom;
 const top=viewport.getBoundingClientRect().top;
 const horizontalScrollbar=viewport.offsetHeight-viewport.clientHeight;
 viewport.style.maxHeight=Math.ceil(bottom-top+viewport.scrollTop+horizontalScrollbar)+"px";
}
function renderLastHeard(list){
 const viewport=$("lastheard_scroll"),body=$("calls");
 if(!viewport)return;
 const previous=viewport.scrollTop;
 const threshold=viewport.getBoundingClientRect().top+body.closest("table").tHead.getBoundingClientRect().height;
 const anchor=previous>0?Array.from(body.rows).find(row=>row.getBoundingClientRect().bottom>threshold):null;
 const key=anchor?.dataset.callKey;
 const offset=anchor?anchor.getBoundingClientRect().top-threshold:0;
 body.replaceChildren();
 if(!list.length){
  const tr=document.createElement("tr"),td=document.createElement("td");
  td.colSpan=7;td.textContent="No decoded P25 voice calls yet.";tr.append(td);body.append(tr);
 }else for(const c of list){
  const tr=document.createElement("tr");
  tr.dataset.callKey=JSON.stringify([c.time,c.direction,c.source,c.target,c.event,c.duration,c.ber]);
  for(const v of [new Date(c.time*1000).toLocaleTimeString(),c.direction,c.source,c.target,c.event,c.duration==null?"—":c.duration+" s",c.ber==null?"—":c.ber+"%"])row(tr,"td",v);
  body.append(tr);
 }
 sizeLastHeard();
 if(previous>0){
  const match=key?Array.from(body.rows).find(row=>row.dataset.callKey===key):null;
  if(match){
   const now=viewport.getBoundingClientRect().top+body.closest("table").tHead.getBoundingClientRect().height;
   viewport.scrollTop+=match.getBoundingClientRect().top-now-offset;
  }else viewport.scrollTop=previous;
 }else viewport.scrollTop=0;
}
if($("lastheard_scroll")){
 window.addEventListener("resize",sizeLastHeard);
 if(typeof ResizeObserver!=="undefined")new ResizeObserver(sizeLastHeard).observe($("calls").closest("table"));
 if(document.fonts)document.fonts.ready.then(sizeLastHeard);
}
