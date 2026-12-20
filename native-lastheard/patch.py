"""Add a bounded, scrollable Last Heard table to the installed Test 4 dashboard."""
from pathlib import Path
import sys
root=Path(sys.argv[1]); web=root/"web"
html=web/"dashboard.html"; js=web/"app.js"
h=html.read_text(); j=js.read_text()
if 'FF_TEST4' not in h or 'FF_TEST3' not in j:
    raise SystemExit("Requires native Test 4 dashboard")
if 'FF_LASTHEARD' not in h:
    old='<div style="overflow-x:auto"><table><thead><tr><th>Time</th><th>Source</th><th>Callsign / ID</th>'
    new='<div id="lastheard_scroll" role="region" aria-label="Last heard history" tabindex="0"><table><thead><tr><th>Time</th><th>Source</th><th>Callsign / ID</th>'
    assert h.count(old)==1
    h=h.replace(old,new,1)
    h=h.replace('</head>','''<!-- FF_LASTHEARD --><style>
#lastheard_scroll { overflow:auto; scrollbar-gutter:stable; box-sizing:content-box; border:0; padding:0; }
#lastheard_scroll table { margin:0; }
#lastheard_scroll thead th { position:sticky; top:0; z-index:1; background:#132130; }
#lastheard_scroll:focus-visible { outline:2px solid #55d8dc; outline-offset:2px; }
</style></head>''',1)
    h=h.replace('V1.0-test4','V1.0-test4.1')
if 'FF_LASTHEARD' not in j:
    start=j.index('if($("calls")){')
    end=j.index('\n',start)
    j=j[:start]+'if($("calls"))renderLastHeard(d.activity?.calls??[]);'+j[end:]
    j=j.replace('let busy=false;', (Path(__file__).parent/'scroll.js').read_text()+'\nlet busy=false;',1)
html.write_text(h); js.write_text(j)
