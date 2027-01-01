#!/usr/bin/env python3
"""Synthetic MV3 manifests; no extension scripts run and no browser profile is read."""
import json, os, subprocess
from pathlib import Path
inspector=Path(os.environ['INSPECTOR']).resolve()
base={
    'manifest_version':3,'name':'Bloodium test extension','version':'1.2.3',
    'permissions':['storage','activeTab'],'optional_permissions':['tabs'],
    'host_permissions':['https://*.example.com/*'],'optional_host_permissions':['https://other.example/*'],
    'content_scripts':[{'matches':['https://*.example.com/articles/*'],'exclude_matches':['https://admin.example.com/*'],'js':['scripts/content.js'],'css':['style.css']}],
    'background':{'service_worker':'worker.js'},'action':{'default_popup':'popup.html'}
}
def run(m,args=('--inspect',)):
    raw=m if isinstance(m,bytes) else json.dumps(m).encode()
    return subprocess.run([str(inspector),*args],input=raw,capture_output=True,timeout=10)
def inspect(m,args=('--inspect',)):
    r=run(m,args)
    assert r.returncode==0,(r.stderr,r.stdout)
    return json.loads(r.stdout)
report=inspect(base)
assert report['manifest_version']==3 and report['name']==base['name'] and report['version']=='1.2.3'
assert report['permissions']==['storage','activeTab'] and report['optional_permissions']==['tabs']
assert report['background_worker']=='worker.js' and report['popup']=='popup.html'
assert report['runtime_enabled']==False
print('ok - MV3 metadata and requested permissions inspected without execution')
for raw in [b'{"manifest_version":3,"manifest_version":2,"name":"X","version":"1"}',
            b'{"manifest_version":3,"name":"X","version":"1","action":{"default_popup":"x","default_popup":"y"}}',
            b'{"manifest_version":3,"name":"X","version":"1","permissi\\u006fns":[],"permissions":[]}',
            b'{"manifest_version":3,"name":"X","version":"1"} trailing',
            b'{"manifest_version":3,"name":"\\ud800","version":"1"}',
            b'x'*65537]:
    r=run(raw);assert r.returncode!=0 and not r.stdout
print('ok - duplicate, malformed, unpaired surrogate and oversized manifests rejected')
for overrides in [{'manifest_version':2},{'version':'01.0'},{'version':'1.2.65536'},{'version':'0.0'},{'version':1},{'name':''},
                  {'background':{'service_worker':'../escape.js'}},{'action':{'default_popup':'https://evil.invalid/popup'}},{'action':{'default_popup':'CON.html'}},{'action':{'default_popup':'a./popup.html'}},
                  {'content_scripts':[{'matches':['https://example.com/*'],'js':['%2e%2e/a.js']}]},
                  {'content_scripts':[{'matches':['https://example.com/*'],'js':['C:\\evil.js']}]},
                  {'content_scripts':[{'matches':['https://example.com/*'],'js':[]}]},
                  {'host_permissions':['https://foo.*.example.com/*']},
                  {'host_permissions':['https://example.com:444/*']}]:
    r=run({**base,**overrides});assert r.returncode!=0 and not r.stdout,overrides
print('ok - unsupported versions, unsafe resource paths and invalid patterns rejected')
def preview(url,origin=None,m=base):
    args=['--preview-url',url]
    if origin is not None:args+=['--grant-origin',origin]
    return inspect(m,args)
url='https://www.example.com/articles/a'
assert preview(url)['scripts']==[]
assert preview(url,'https://www.example.com')['scripts']==['scripts/content.js']
assert preview('https://example.com/articles/a','https://example.com')['scripts']==['scripts/content.js']
assert preview('https://admin.example.com/articles/a','https://admin.example.com')['scripts']==[]
assert preview('https://example.com.evil.invalid/articles/a','https://example.com.evil.invalid')['scripts']==[]
assert preview('https://www.example.com/not-articles','https://www.example.com')['scripts']==[]
assert preview('https://www.example.com:8443/articles/a','https://www.example.com')['scripts']==[]
assert preview('https://www.example.com:8443/articles/a','https://www.example.com:8443')['scripts']==['scripts/content.js']
assert preview('http://www.example.com/articles/a','http://www.example.com')['scripts']==[]
assert preview('https://www.example.com:0/articles/a','https://www.example.com')['scripts']==[]
assert preview('https://www.example.com:0443/articles/a','https://www.example.com')['scripts']==[]
assert preview('about:blank','null')['scripts']==[]
assert preview('file:///etc/passwd','null')['scripts']==[]
print('ok - explicit exact-origin approval, path, subdomain and exclusion rules enforced')
broad={**base,'content_scripts':[{'matches':['<all_urls>'],'js':['a.js']}]}
assert preview('http://127.0.0.1:8080/a','http://127.0.0.1:8080',broad)['scripts']==['a.js']
assert preview('file:///tmp/a','null',broad)['scripts']==[]
assert preview('https://other.example/a',None,broad)['scripts']==[]
print('ok - broad declarations never grant access on their own')
for extra in [{'world':'MAIN'},{'all_frames':True},{'match_about_blank':True},{'run_at':'document_start'},{'include_globs':['*secret*']}]:
    m={**base,'content_scripts':[{'matches':['https://www.example.com/*'],'js':['a.js'],**extra}]}
    report=preview(url,'https://www.example.com',m)
    assert report['scripts']==[] and report['unsupported']
print('ok - unsupported execution features fail closed')
print('all extension manifest/permission laboratory checks passed')
