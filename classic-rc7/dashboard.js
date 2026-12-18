/* RC7: augment native dashboard nodes; never replace tables, forms or AJAX callbacks. */
(function () {
  'use strict';
  const tidy = s => String(s || '').replace(/\s+/g, ' ').trim();
  function classifyColor(value) {
    const m = String(value).match(/rgba?\(\s*(\d+),\s*(\d+),\s*(\d+)/i);
    if (!m) return 'unknown';
    const [r,g,b] = m.slice(1,4).map(Number);
    if (g >= 100 && g > r * 1.5 && g > b * 1.5) return 'enabled';
    if (Math.max(r,g,b)-Math.min(r,g,b)<18 && r>=55 && r<=200) return 'disabled';
    return 'unknown';
  }
  function activity(rows) {
    const valid = rows.filter(r => r.length >= 6 && r[0] && r[1] && r[2]);
    const live = valid.find(r => /^TX\s+(?:\d+\+?|∞)\s+sec\b/i.test(r[5]));
    const row = live || valid[0];
    if (!row) return {state:'idle', label:'No activity reported', detail:'Waiting for gateway traffic', target:'—', targetDetail:'No target reported'};
    const src = tidy(row[4]).toLowerCase();
    const state = live ? (src==='rf' ? 'rf' : /^net(?:work)?$/.test(src) ? 'network':'live') : 'idle';
    const label = live ? (state==='rf' ? 'RF receive reported' : state==='network' ? 'Network stream reported' : 'Live stream reported') : 'No live stream reported';
    return {state,label,detail: row[2]+' · '+row[1]+' · '+row[4]+(live?' · '+row[5]:' · last heard'),target:row[3]||'—',targetDetail:(live?'Current':'Last heard')+' · '+row[1]};
  }
  function duration(seconds) {
    if (!Number.isFinite(seconds)||seconds<0) return 'Unavailable';
    const mins=Math.floor(seconds/60), days=Math.floor(mins/1440), hrs=Math.floor(mins%1440/60);
    return (days?days+'d ':'')+hrs+'h '+mins%60+'m';
  }
  // Export pure helpers only in Node for fixture tests.
  if (typeof module==='object' && module.exports) {module.exports={classifyColor,activity,duration};return;}
  function boot() {
    const header=document.querySelector('.container > .ff-hamhub-header');
    const gateway=document.getElementById('lastHerd')||document.getElementById('lh');
    const repeater=document.getElementById('repeaterInfo');
    if (!header || (!gateway && !repeater) || document.getElementById('ff7-overview')) return;
    const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n;};
    const overview=el('section','ff7-overview');overview.id='ff7-overview';overview.setAttribute('aria-label','Hotspot overview');
    const card=(label,wide)=>{const box=el('div','ff7-card'+(wide?' ff7-wide':'')), title=el('span','ff7-label',label), value=el('strong','ff7-value','Waiting…'), detail=el('span','ff7-detail');box.append(title,value,detail);overview.append(box);return {box,value,detail};};
    const stream=card('Gateway activity',true), target=card('Talkgroup / target',true);
    const temp=card('CPU temperature'), mem=card('Memory used'), up=card('Uptime'), modem=card('Modem setup');
    modem.value.textContent='Pi-Star';modem.detail.textContent='Existing protected configuration';
    const config=el('a','ff7-action','Configure modem');config.href='/admin/configure.php';modem.box.append(config);
    const modes=el('div','ff7-card ff7-modes'), list=el('div','ff7-mode-list');modes.append(el('span','ff7-label','Digital modes · configured state'),list);overview.append(modes);
    const status=el('div','ff7-health-status','System health loading…');overview.append(status);
    header.after(overview);
    let lastRefresh=0;
    function refreshActivity() {
      if(!gateway) {stream.value.textContent='Unavailable';target.value.textContent='Unavailable';return;}
      const table=gateway.querySelector('table');
      if(!table){stream.value.textContent='Unavailable';target.value.textContent='Unavailable';return;}
      const rows=Array.from(table.rows).filter(r=>r.cells.length&&r.cells[0].tagName==='TD').map(r=>Array.from(r.cells).map(c=>tidy(c.textContent)));
      const a=activity(rows);
      stream.value.textContent=a.label;stream.value.dataset.state=a.state;stream.detail.textContent=a.detail;
      target.value.textContent=a.target;target.detail.textContent=a.targetDetail;
      lastRefresh=Date.now();
    }
    function refreshModes() {
      list.replaceChildren();
      // Find the native Modes Enabled table by its heading, not by order or guessed config.
      const table=repeater&&Array.from(repeater.querySelectorAll('table')).find(t=>Array.from(t.querySelectorAll('th,caption')).some(c=>/^Modes Enabled\b/i.test(tidy(c.textContent))));
      if(!table){list.append(el('span','ff7-detail','Mode cards unavailable; refer to native radio status.'));return;}
      for(const td of table.querySelectorAll('td')){
        const name=tidy(td.textContent);
        if(!/^(?:D-Star|DMR|M17|NXDN|P25|YSF|DMR XMode|YSF XMode|FM|POCSAG|FM Network)$/i.test(name))continue;
        const state=classifyColor(getComputedStyle(td).backgroundColor);
        const tile=el('div','ff7-mode');tile.dataset.state=state;
        tile.append(el('strong','',name),el('span','',state==='enabled'?'Enabled':state==='disabled'?'Disabled':'Unconfirmed'));list.append(tile);
      }
      if(!list.children.length)list.append(el('span','ff7-detail','Mode cards unavailable; refer to native radio status.'));
    }
    refreshActivity();refreshModes();
    if(gateway)new MutationObserver(refreshActivity).observe(gateway,{childList:true,subtree:true,characterData:true});
    if(repeater)new MutationObserver(refreshModes).observe(repeater,{childList:true,subtree:true,characterData:true});
    setInterval(()=>{if(lastRefresh && Date.now()-lastRefresh>12000){stream.value.textContent='Activity feed stale';stream.value.dataset.state='stale';stream.detail.textContent='Native dashboard has not refreshed recently';target.value.textContent='—';target.detail.textContent='Waiting for current activity';}},3000);
    async function health() {
      try {
        const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),6000);
        let response;
        try {response=await fetch('/frankenfox-rc7-health.php',{cache:'no-store',signal:controller.signal});} finally {clearTimeout(timeout);}
        if(!response.ok) throw Error('Health unavailable');
        const d=await response.json();
        temp.value.textContent=Number.isFinite(d.temperature_c)?d.temperature_c.toFixed(1)+' °C':'Unavailable';
        mem.value.textContent=Number.isFinite(d.memory_used_percent)?d.memory_used_percent.toFixed(1)+'%':'Unavailable';
        up.value.textContent=duration(d.uptime_seconds);
        status.textContent='System metrics updated '+new Date().toLocaleTimeString()+' · RF activity is reported from Pi-Star logs';
      }catch(e){for(const c of [temp,mem,up])c.value.textContent='Unavailable';status.textContent='System metrics unavailable · retrying';}
      setTimeout(health,15000);
    }
    health();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot,{once:true});else boot();
})();
