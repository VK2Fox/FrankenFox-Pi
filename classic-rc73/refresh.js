/* RC7.3: auto-refresh only the public dashboard and admin overview.
   Native live AJAX panels continue unchanged. Never refresh config or POST pages. */
(function(){
  'use strict';
  function intervalFor(path,search){if(search)return 0;if(path==='/'||path==='/index.php')return 60;if(path==='/admin/'||path==='/admin/index.php'||path==='/admin')return 120;return 0;}
  function canRefresh(s){return !s.paused&&!s.dirty&&!s.hidden&&!s.editing&&!s.dialog&&s.idle>=15&&s.remaining<=0;}
  if(typeof module==='object'&&module.exports){module.exports={intervalFor,canRefresh};return;}
  function boot(){
    const interval=intervalFor(location.pathname,location.search);
    if(!interval||document.getElementById('ff73-refresh'))return;
    const header=document.querySelector('.ff-hamhub-header,.header');if(!header)return;
    let paused=false,dirty=false,lastActivity=Date.now(),next=Date.now()+interval*1000;
    const bar=document.createElement('div');bar.id='ff73-refresh';bar.className='ff73-refresh';
    const label=document.createElement('span');label.setAttribute('aria-live','off');
    const button=document.createElement('button');button.type='button';button.textContent='Pause refresh';
    const now=document.createElement('button');now.type='button';now.textContent='Refresh now';
    bar.append(label,button,now);header.append(bar);
    const activity=()=>{lastActivity=Date.now();};
    ['pointerdown','keydown','touchstart','wheel'].forEach(e=>document.addEventListener(e,activity,{passive:true}));
    document.addEventListener('input',e=>{if(e.target.closest('form,input,select,textarea,[contenteditable]'))dirty=true;});
    document.addEventListener('change',e=>{if(e.target.closest('form,input,select,textarea,[contenteditable]'))dirty=true;});
    function state(){
      const a=document.activeElement;
      return {paused,dirty,hidden:document.hidden,editing:!!(a&&a.matches('input,select,textarea,[contenteditable]')),dialog:!!document.querySelector('dialog[open],[role=dialog][aria-modal=true]'),idle:(Date.now()-lastActivity)/1000,remaining:Math.ceil((next-Date.now())/1000)};
    }
    function refresh(){// GET navigation avoids replaying a previous POST.
      location.replace(location.pathname);
    }
    function tick(){
      const s=state();
      if(s.paused){label.textContent='Auto-refresh paused';return;}
      if(s.dirty){label.textContent='Auto-refresh paused · unsaved edits';return;}
      if(s.hidden||s.editing||s.dialog||s.idle<15){label.textContent='Auto-refresh waiting for idle';return;}
      label.textContent='Auto-refresh in '+Math.max(0,s.remaining)+'s';
      if(canRefresh(s))refresh();
    }
    button.addEventListener('click',()=>{paused=!paused;next=Date.now()+interval*1000;button.textContent=paused?'Resume refresh':'Pause refresh';tick();});
    now.addEventListener('click',()=>{if(dirty&&!confirm('Refresh and discard unsaved changes?'))return;refresh();});
    setInterval(tick,1000);tick();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot,{once:true});else boot();
})();
