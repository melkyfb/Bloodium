#!/usr/bin/env python3
"""Trusted synthetic content realm in its real seccomp child."""
import json, os, subprocess, time
from pathlib import Path
lab=Path(os.environ['EXTENSION_LAB']).resolve()
manifest={'manifest_version':3,'name':'Realm sample','version':'1','content_scripts':[{'matches':['https://example.com/*'],'js':['content.js']}]}
req={'manifest_json':json.dumps(manifest),'html':'<div id="out">original</div>',
     'page_scripts':['var pageSecret="private";'],
     'url':'https://example.com/','grant_origin':'https://example.com',
     'sources':[{'path':'content.js','code':'var extensionSecret="secret";document.getElementById("out").textContent=typeof pageSecret;'}],
     'post_page_scripts':['console.log(typeof extensionSecret,pageSecret,document.getElementById("out").textContent);']}
def run(req):
    p=subprocess.Popen([str(lab)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        inherited=int(next(v.split(':')[1] for v in Path('/proc/self/status').read_text().splitlines() if v.startswith('Seccomp_filters:')))
        for _ in range(100):
            status=dict(line.split(':',1) for line in Path(f'/proc/{p.pid}/status').read_text().splitlines() if ':' in line)
            if int(status.get('Seccomp_filters','0'))>inherited and status['NoNewPrivs'].strip()=='1':break
            time.sleep(.01)
        assert int(status['Seccomp_filters'])>inherited
        assert set(os.listdir(f'/proc/{p.pid}/fd'))=={'0','1','2'}
        out,err=p.communicate(json.dumps(req).encode(),timeout=10)
        assert p.returncode==0,(p.returncode,err)
        return json.loads(out)
    finally:
        if p.poll() is None:p.kill();p.wait()
r=run(req)
assert r['applied'] and r['page_console']=='undefined private undefined\n' and '>undefined</div>' in r['rendered_dom']
print('ok - sandboxed one-shot realm updates shared DOM snapshot without sharing JS globals')
r=run({**req,'grant_origin':''})
assert not r['applied'] and '>original</div>' in r['rendered_dom']
print('ok - no simulated origin grant, no injected script')
r=run({**req,'sources':[{'path':'content.js','code':'document.getElementById("out").textContent="bad";nonexistent();'}]})
assert not r['applied'] and '>original</div>' in r['rendered_dom']
print('ok - failed content script rolls back its DOM snapshot')
r=run({**req,'manifest_json':json.dumps({**manifest,'permissions':['storage']})})
assert not r['applied']
print('ok - unsupported Chrome API permission cannot execute in the realm lab')
