#!/usr/bin/env python3
"""Public HTTPS broker policy; a synthetic worker exercises hostile reply framing offline."""
import json, os, subprocess, tempfile
from pathlib import Path
broker=Path(os.environ['BROKER']).resolve()
network=Path(os.environ['NETWORK']).resolve()
def run(worker,url):
    return subprocess.run([str(broker),'--experimental-https',str(worker),url],capture_output=True,timeout=16)
with tempfile.TemporaryDirectory(prefix='bloodium-public-web-') as name:
    root=Path(name); log=root/'calls'; worker=root/'worker'
    worker.write_text(f"""#!/usr/bin/python3
import json,sys
from pathlib import Path
with Path({str(log)!r}).open('a') as f:f.write(sys.argv[2]+'\\n')
url=sys.argv[2]; result={{'url':url,'html':'<p>safe</p>','status':200,'redirects':0}}
if url.endswith('/redirect'):result.update(url='https://other.example/final',redirects=1)
if url.endswith('/forged'):result.update(url='https://other.example/final')
if url.endswith('/downgrade'):result.update(url='http://example.com/',redirects=1)
if url.endswith('/large'):result.update(html='x'*65537)
if url.endswith('/max'):result.update(html='x'*65536)
if url.endswith('/forgedfont'):result.update(fonts=[{{'family':'demo','base':'https://other.example/','href':'/f.ttf','url':'https://other.example/f.ttf','mime':'font/ttf','data':'AQID'}}])
if url.endswith('/style'):result.update(styles=[{{'href':'/a.css','url':'https://example.com/a.css','css':'body{{color:red}}'}}])
if url.endswith('/forgedstyle'):result.update(styles=[{{'href':'/a.css','url':'https://other.example/a.css','css':'body{{color:red}}'}}])
if url.endswith('/oversizestyle'):result.update(styles=[{{'href':'/a.css','url':'https://example.com/a.css','css':'x'*131073}}])
if url.endswith('/duplicate'):print('{{"url":"https://example.com/","html":"","status":200,"redirects":0,"redirects":1}}',end='');sys.exit(0)
sys.stdout.write(json.dumps(result,separators=(',',':')))
""")
    worker.chmod(0o700)
    for url in ['http://example.com/','https://user@example.com/','https://example.com:444/','https://example.com/a\r\nb']:
        r=run(worker,url);assert r.returncode!=0 and not r.stdout
    assert not log.exists()
    print('ok - HTTPS broker rejects invalid or credentialed addresses before worker spawn')
    r=run(worker,'https://example.com/redirect');assert r.returncode==0 and json.loads(r.stdout)['url']=='https://other.example/final'
    r=run(worker,'https://example.com/ok');assert r.returncode==0 and json.loads(r.stdout)['html']=='<p>safe</p>'
    r=run(worker,'https://example.com/max');assert r.returncode==0 and len(json.loads(r.stdout)['html'])==65536
    print('ok - public HTTPS acquisition returns bounded validated final URL and HTML')
    r=run(worker,'https://example.com/style');assert r.returncode==0 and len(json.loads(r.stdout)['styles'])==1
    for suffix in ['forged','downgrade','large','duplicate','forgedstyle','oversizestyle','forgedfont']:
        r=run(worker,'https://example.com/'+suffix);assert r.returncode!=0 and not r.stdout,(suffix,r.stdout,r.stderr)
    print('ok - forged final address, downgrade, oversized and duplicate metadata fail closed')
    r=run(network,'https://127.0.0.1/');assert r.returncode!=0 and not r.stdout
    print('ok - actual HTTPS worker denies private/loopback destination')
