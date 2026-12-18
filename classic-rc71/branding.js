(function(){
  'use strict';
  const replaceBrand=s=>String(s).replace(/\bPi[\s-]?Star\b/gi,'FrankenFox-Pi');
  // Never alter form values, paths, credentials, logs or upstream credits.
  const skip='script,style,noscript,pre,code,textarea,select,input,button,option,.footer,footer,.ff71-credits,[contenteditable]';
  if(typeof module==='object'&&module.exports){module.exports={replaceBrand};return;}
  const logoURL='/css/frankenfox-rc71.svg';
  function textNode(node){
    const parent=node.parentElement;
    if(!parent||parent.closest(skip))return;
    // A base version is not a FrankenFox release number.
    const old=node.nodeValue;
    if(/copyright|©|all rights reserved|licen[cs]ed under|licen[cs]e notice/i.test(old))return;
    const next=replaceBrand(old.replace(/\bPi[\s-]?Star\s*:\s*(?=\d)/gi,'Base software: '));
    if(next!==old)node.nodeValue=next;
  }
  function rename(root){
    if(root.nodeType===Node.TEXT_NODE){textNode(root);return;}
    if(root.nodeType!==Node.ELEMENT_NODE||root.closest(skip))return;
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    let n;while((n=walker.nextNode()))textNode(n);
  }
  function brandHeader(){
    let header=document.querySelector('.container > .header,.header');
    if(!header){header=document.createElement('header');header.className='ff71-standalone';document.body.prepend(header);}
    header.classList.add('ff-hamhub-header');
    let brand=header.querySelector('.ff-hamhub-brand');
    if(!brand){
      brand=document.createElement('div');brand.className='ff-hamhub-brand';
      const label=document.createElement('div'),name=document.createElement('strong'),sub=document.createElement('small');
      name.textContent='FrankenFox-Pi';sub.textContent='VK2FOX Hamhub · Digital voice hotspot';
      label.append(name,sub);brand.append(label);header.prepend(brand);
    }
    if(!brand.querySelector('img.ff71-logo')){
      const img=document.createElement('img');img.src=logoURL;img.alt='FrankenFox logo';img.width=58;img.height=58;img.className='ff71-logo ff-hamhub-mark';
      const old=brand.querySelector('.ff-hamhub-mark');if(old)old.replaceWith(img);else brand.prepend(img);
    }
  }
  function credits(){
    for(const footer of document.querySelectorAll('.footer,footer')){
      if(footer.querySelector('.ff71-credits')||!(/Pi[\s-]?Star/i.test(footer.textContent)))continue;
      const detail=document.createElement('details');detail.className='ff71-credits';
      const summary=document.createElement('summary');summary.textContent='Upstream credits and support';detail.append(summary);
      // Move rather than rewrite the original attribution and support links.
      const body=document.createElement('div');while(footer.firstChild)body.append(footer.firstChild);detail.append(body);footer.append(detail);
    }
  }
  function boot(){
    document.title=replaceBrand(document.title);
    for(const icon of document.querySelectorAll('link[rel~="icon"]'))icon.remove();
    const icon=document.createElement('link');icon.rel='icon';icon.type='image/svg+xml';icon.href=logoURL;document.head.append(icon);
    credits();brandHeader();rename(document.body);
    new MutationObserver(records=>{
      for(const r of records){if(r.type==='characterData')rename(r.target);else for(const n of r.addedNodes)rename(n);}
      const title=replaceBrand(document.title);if(title!==document.title)document.title=title;
    }).observe(document.body,{childList:true,subtree:true,characterData:true});
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot,{once:true});else boot();
})();
