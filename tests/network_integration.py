#!/usr/bin/env python3
"""Trusted loopback acquisition with two synthetic servers; never contacts external hosts."""
import gzip, http.server, os, socketserver, subprocess, threading, time, zlib
from pathlib import Path
broker=Path(os.environ['BROKER']).resolve()
network=Path(os.environ['NETWORK']).resolve()
renderer=Path(os.environ['RENDERER']).resolve()
PAGE=b'<html><body><h1>Trusted HTTP fixture</h1><script>document.body.textContent="must not run";</script></body></html>'
hits=[]
class Server(socketserver.ThreadingMixIn,http.server.HTTPServer):
    daemon_threads=True
class Trap(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        hits.append(self.path); self.send_response(200);self.end_headers();self.wfile.write(b'wrong origin')
trap=Server(('127.0.0.1',0),Trap)
threading.Thread(target=trap.serve_forever,daemon=True).start()
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a):pass
    def send(self,body,ctype='text/html; charset=utf-8',status=200,headers=()):
        self.send_response(status)
        if ctype is not None:self.send_header('Content-Type',ctype)
        for n,v in headers:self.send_header(n,v)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        try:self.wfile.write(body)
        except BrokenPipeError:pass
    def do_GET(self):
        p=self.path
        if p=='/ok':self.send(PAGE)
        elif p=='/redirect':self.send(b'',status=302,headers=[('Location','/ok')])
        elif p=='/cross':self.send(b'',status=302,headers=[('Location',f'http://127.0.0.1:{trap.server_address[1]}/private')])
        elif p=='/external':self.send(b'',status=302,headers=[('Location','http://example.invalid/')])
        elif p=='/file':self.send(b'',status=302,headers=[('Location','file:///etc/passwd')])
        elif p=='/badtype':self.send(PAGE,ctype='text/plain')
        elif p=='/missingtype':self.send(PAGE,ctype=None)
        elif p=='/badutf8':self.send(b'\xff')
        elif p=='/large':self.send(b'x'*4073)
        elif p=='/gzip':self.send(gzip.compress(PAGE),headers=[('Content-Encoding','gzip')])
        elif p=='/deflate':self.send(zlib.compress(PAGE),headers=[('Content-Encoding','deflate')])
        elif p=='/gzipbomb':self.send(gzip.compress(b'x'*(16*1024*1024+1)),headers=[('Content-Encoding','gzip')])
        elif p=='/deflatebomb':self.send(zlib.compress(b'x'*(16*1024*1024+1)),headers=[('Content-Encoding','deflate')])
        elif p=='/truncated':
            self.wfile.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 20\r\n\r\nshort');self.close_connection=True
        elif p=='/conflict':
            self.wfile.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 0\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n');self.close_connection=True
        elif p=='/slow':
            time.sleep(8);self.send(PAGE)
        else:self.send(b'unknown',status=404)
server=Server(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_address[1]}'
def fetch(url):
    return subprocess.run([str(broker),'--trusted-loopback',str(network),url],capture_output=True,timeout=12)
try:
    for p in ['/ok','/redirect','/gzip','/deflate']:
        r=fetch(base+p)
        assert r.returncode==0 and r.stdout==PAGE,(p,r.stderr)
        print('ok - loopback '+p)
    raw=fetch(base+'/ok').stdout
    r=subprocess.run([str(broker),'--trusted-local',str(renderer)],input=raw,capture_output=True,timeout=10)
    assert r.returncode==0 and b'Trusted HTTP fixture' in r.stdout and b'must not run' not in r.stdout
    print('ok - acquired HTML rendered in separate sandbox child, scripts off')
    for p in ['/cross','/external','/file','/badtype','/missingtype','/badutf8','/large','/gzipbomb','/deflatebomb','/truncated','/conflict','/missing']:
        r=fetch(base+p)
        assert r.returncode!=0 and not r.stdout,(p,r.stdout,r.stderr)
        print('ok - refused '+p)
    assert hits==[],hits
    print('ok - cross-origin trap server never contacted')
    for url in [base.replace('127.0.0.1','localhost')+'/ok',base.replace('127.0.0.1','127.000.0.1')+'/ok',base+'/ok\r\nInjected: yes','http://example.invalid/','file:///etc/passwd','http://127.0.0.1:0/']:
        r=fetch(url);assert r.returncode!=0 and not r.stdout,url
    print('ok - alternate host, control characters, external and file URLs blocked pre-spawn')
    started=time.monotonic()
    p=subprocess.Popen([str(broker),'--trusted-loopback',str(network),base+'/slow'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        ready=False
        for _ in range(100):
            if p.poll() is not None:break
            children=Path(f'/proc/{p.pid}/task/{p.pid}/children').read_text().split()
            if children:
                child=children[0]
                st=dict(x.split(':',1) for x in Path(f'/proc/{child}/status').read_text().splitlines() if ':' in x)
                limits=Path(f'/proc/{child}/limits').read_text()
                if st.get('NoNewPrivs','').strip()=='1':
                    ready=True;break
            time.sleep(.02)
        assert ready,'worker did not establish no-new-privs'
        assert next(l[len('Max cpu time'):].split()[:2] for l in limits.splitlines() if l.startswith('Max cpu time'))==['15','15']
        assert next(l[len('Max address space'):].split()[:2] for l in limits.splitlines() if l.startswith('Max address space'))==['536870912','536870912']
        assert next(l[len('Max core file size'):].split()[:2] for l in limits.splitlines() if l.startswith('Max core file size'))==['0','0']
        print('ok - network worker obtains resource ceilings and no-new-privileges')
        out,err=p.communicate(timeout=10);elapsed=time.monotonic()-started
        assert p.returncode!=0 and not out and elapsed<7,(elapsed,err)
        assert not Path(f'/proc/{child}').exists()
        print(f'ok - stalled server child interrupted and reaped after {elapsed:.1f}s')
    finally:
        if p.poll() is None:p.kill();p.wait()
finally:
    server.shutdown();trap.shutdown()
