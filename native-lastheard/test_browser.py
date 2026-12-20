"""Build a self-contained browser fixture with synthetic radio events."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
h=(root/'web/dashboard.html').read_text()
j=(root/'web/app.js').read_text()
h=h.replace('<script defer src="/assets/app.js"></script>','').replace('<link rel="stylesheet" href="/assets/style.css">','<style>main{width:90%;margin:auto}table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid gray}body{font:14px Arial}</style>')
h=h.replace('</body>', '''<script>
const sample=Array.from({length:50},(_,i)=>({time:1000-i,direction:'Network',source:'VK2FOX',target:'TG 505',event:'End',duration:'2.5',ber:'0.1'}));
window.fetch=async()=>({ok:true,json:async()=>({activity:{calls:sample},timestamp:1234})});
</script><script>'''+j+'''</script><script>
function verify(){
 try{
 const v=document.getElementById('lastheard_scroll'),rows=document.getElementById('calls').rows;
 renderLastHeard(sample);
 const check=()=>{if(rows.length!==50||v.scrollHeight<=v.clientHeight||Math.abs(v.getBoundingClientRect().top+v.clientHeight-rows[14].getBoundingClientRect().bottom)>2)throw Error('Expected 15 visible rows');};
 check();
 document.querySelector('main').style.width='350px';sizeLastHeard();check();
 const first=()=>{const y=v.getBoundingClientRect().top+v.querySelector('thead').getBoundingClientRect().height;return [...rows].find(r=>r.getBoundingClientRect().bottom>y).dataset.callKey;};
 v.scrollTop=700;const before=first();
 renderLastHeard([{...sample[0],time:1001},...sample.slice(0,49)]);
 if(before!==first())throw Error('Scroll anchor lost');
 renderLastHeard(sample.slice(0,5));if(v.style.maxHeight||v.scrollHeight>v.clientHeight+1)throw Error('Short list constrained');
 renderLastHeard([]);if(v.style.maxHeight||rows.length!==1)throw Error('Empty list constrained');
 document.body.dataset.testResult='PASS';
 }catch(e){document.body.dataset.testResult='FAIL: '+e.message;}
}
setTimeout(verify,150);
</script></body>''')
(root/'browser-test.html').write_text(h)
