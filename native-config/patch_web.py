from pathlib import Path
import sys
nginx=Path(sys.argv[1]);web=Path(sys.argv[2]);s=nginx.read_text()
if "location = /api/config" not in s:
    # Add exactly one config API location to each server, with HTTP blocked.
    needle="    location = /api/admin { return 403; }"
    assert needle in s
    s=s.replace(needle,needle+"\n    location = /api/config { return 403; }\n    location = /admin/config/ { return 302 https://$host/admin/config/; }",1)
    anchor="    location = /api/admin {\n"
    assert anchor in s
    loc=''
    for path,file,typ in [('/admin/config/','config.html','text/html'),('/admin/config.js','config.js','text/javascript'),('/admin/config.css','config.css','text/css')]:
        loc+=f'''    location = {path} {{
        auth_basic "FrankenFox Administration";
        auth_basic_user_file /etc/frankenfox/admin.htpasswd;
        root /opt/frankenfox-native/web;
        try_files /{file} =404;
        default_type {typ};
        add_header Cache-Control no-store;
    }}
'''
    loc+='''    location = /api/config {
        auth_basic "FrankenFox Administration";
        auth_basic_user_file /etc/frankenfox/admin.htpasswd;
        client_max_body_size 8k;
        proxy_set_header Host $http_host;
        proxy_read_timeout 80s;
        proxy_pass http://unix:/run/frankenfox-config/config.sock:;
    }
'''
    s=s.replace(anchor,loc+anchor,1)
    nginx.write_text(s)
for name in ("admin.html","dashboard.html"):
    p=web/name;s=p.read_text()
    if '/admin/config/' not in s:
        assert '</nav>' in s
        p.write_text(s.replace('</nav>','<a href="/admin/config/">Configuration</a></nav>',1))
