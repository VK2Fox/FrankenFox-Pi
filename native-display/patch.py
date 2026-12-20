from pathlib import Path
import sys
root=Path(sys.argv[1]);web=root/'web';src=Path(__file__).parent
def replace(s,old,new):
 if old not in s:raise ValueError("Unexpected Test 4 source: "+old)
 return s.replace(old,new,1)
def api(s):
 s=replace(s,'import settings_tools # FF_TEST4','import settings_tools # FF_TEST4\nimport display_settings # FF_DISPLAY')
 s=replace(s,'return {"expert":','return {"display":display_settings.get(),"expert":')
 s=replace(s,'("expert_save","backup","hostname","wifi")','("expert_save","backup","hostname","wifi","display_save")')
 s=replace(s,'(settings_tools.handle(d) if advanced else p25_tools.handle(d))','(display_settings.save(d) if d.get("action")=="display_save" else settings_tools.handle(d) if advanced else p25_tools.handle(d))')
 return s
def html(s):
 s=replace(s,'<button type="button" data-tab="system">','<button type="button" data-tab="display">Display</button><button type="button" data-tab="system">')
 s=replace(s,'<form id="form">',(src/'panel.html').read_text()+'<form id="form">')
 return s.replace('V1.0 Test 4','V1.0 Test 4.2')
def js(s):
 s=replace(s,'$("nav_result").textContent=s;','$("nav_result").textContent=s;$("display_result").textContent=s;')
 s=replace(s,'renderTG();loadAdvanced(d);','renderTG();loadAdvanced(d);loadDisplay(d);')
 s=replace(s,'currentTab=tab;form.hidden','currentTab=tab;$("display_panel").hidden=tab!=="display";form.hidden')
 s=replace(s,'if(e.target.dataset.tab){const changed=','if(e.target.dataset.tab){if(currentTab==="display"&&JSON.stringify(displayValues())!==JSON.stringify(displayOriginal)&&!window.confirm("Discard unsaved display changes?"))return;const changed=')
 return replace(s,'tabs(location.hash===',(src/'panel.js').read_text()+'\ntabs(location.hash===')
for p,f in [(root/'config_api.py',api),(web/'config.html',html),(web/'config.js',js)]:
 s=p.read_text()
 if 'FF_DISPLAY' not in s:p.write_text(f(s))
