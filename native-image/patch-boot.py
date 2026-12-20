from pathlib import Path
import sys
root=Path(sys.argv[1]);ctl=Path(sys.argv[2]);web=root/"web"
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError("Unexpected source: "+a[:100])
 return s.replace(a,b,1)
p=root/"config_api.py";h=web/"config.html";j=web/"config.js"
s=ctl.read_text();api=p.read_text();html=h.read_text();js=j.read_text()
if "# FF_AUTO_BOOT" in s:
 if "FF_AUTO_BOOT" not in html:raise ValueError("Partial autostart upgrade")
 sys.exit(0)
s=rep(s,'ARM=ETC/"radio-enabled"','ARM=ETC/"radio-enabled"\nAUTO=ETC/"radio-autostart" # FF_AUTO_BOOT')
s=rep(s,'def stop():\n    ARM.unlink','def stop():\n    AUTO.unlink(missing_ok=True)\n    ARM.unlink')
s=rep(s,'if ARM.exists() or active(ENGINE):raise ValueError("Disarm first.")','if ARM.exists() or active(ENGINE):raise ValueError("Disarm first.")\n    AUTO.unlink(missing_ok=True)')
s=rep(s,'def arm(confirmation):','def arm(confirmation,autostart=False):')
s=rep(s,'    print("RF host started for this session. Check journal. It is not enabled at boot.")','''    if autostart:
        atomic(AUTO,"Operator approved automatic RF startup\\n",0o640)
    else:
        AUTO.unlink(missing_ok=True)
    print("RF host started. Automatic startup "+("enabled." if autostart else "disabled."))
def boot():
    # Stale session marker from unclean power loss must never bypass re-probe.
    if active(ENGINE):return
    ARM.unlink(missing_ok=True)
    if not AUTO.is_file():return
    try:
        arm(True,True)
    except BaseException:
        stop()
        raise''')
s=rep(s,'q.add_argument("--confirm-rf",action="store_true")','q.add_argument("--confirm-rf",action="store_true");q.add_argument("--autostart",action="store_true")\n    sub.add_parser("boot")')
s=rep(s,'elif a.cmd=="arm":arm(a.confirm_rf)','elif a.cmd=="arm":arm(a.confirm_rf,a.autostart)\n        elif a.cmd=="boot":boot()')
api=rep(api,'"armed":(ROOT/"radio-enabled").exists(),','"armed":(ROOT/"radio-enabled").exists(),"autostart":(ROOT/"radio-autostart").exists(),')
api=rep(api,'if action=="start" and d.get("confirm") is True:return ["arm","--confirm-rf"]','''if action=="start" and d.get("confirm") is True:
        auto=d.get("autostart",False)
        if type(auto) is not bool:raise ValueError("Invalid autostart")
        return ["arm","--confirm-rf"]+(["--autostart"] if auto else [])''')
html=rep(html,'<div class="actions"><button type="button" id="start">','<!-- FF_AUTO_BOOT --><p><label class="check"><input id="rf_autostart" type="checkbox"> Start radio automatically at boot after this approved configuration</label></p><p class="muted">Stop radio cancels automatic startup. Every boot checks the configured modem first.</p><div class="actions"><button type="button" id="start">')
html=html.replace('V1.0 Test 4.6','V1.0 Image Test 5').replace('config.js?v=wifi46','config.js?v=image5')
js=rep(js,'$("confirm").checked=false;dirty=false;loaded=true;','$("confirm").checked=false;$("rf_autostart").checked=!!d.autostart;dirty=false;loaded=true;')
js=rep(js,'action({action:"start",confirm:true},true)','action({action:"start",confirm:true,autostart:$("rf_autostart").checked},true)')
# checkbox is a session preference, not an unsaved radio configuration edit.
js=rep(js,'if(e.target.id!=="confirm")','if(e.target.id!=="confirm"&&e.target.id!=="rf_autostart")')
ctl.write_text(s);p.write_text(api);h.write_text(html);j.write_text(js)
