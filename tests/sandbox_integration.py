#!/usr/bin/env python3
"""Linux x86-64 sandbox acceptance probes; trusted synthetic data only."""
import os
import struct
import fcntl
import resource
import subprocess
import time
from pathlib import Path

RENDERER = Path(os.environ['RENDERER']).resolve()
PROBE = Path(os.environ['SANDBOX_PROBE']).resolve()
HEADER = struct.Struct('<4sBBBBIIHHI')

def check(name, cond):
    assert cond, name
    print('ok -', name)

def status(pid):
    return dict(line.split(':', 1) for line in Path(f'/proc/{pid}/status').read_text().splitlines() if ':' in line)

def main():
    # The subprocess inherits a harmless synthetic FD; the filter must close it.
    read_fd, write_fd = os.pipe()
    try:
        # Reserve a documented high descriptor without clobbering one in use.
        probe_fd = fcntl.fcntl(read_fd, fcntl.F_DUPFD, 63)
        assert probe_fd == 63, "test descriptor 63 already in use"
        proc = subprocess.run([str(PROBE)], capture_output=True, timeout=10, pass_fds=(probe_fd,))
        check('kernel denies files, sockets, fork, exec, executable pages, over-limit mapping and prlimit', proc.returncode == 0 and b'SANDBOX_OK' in proc.stdout)
    finally:
        for fd in (read_fd, write_fd, 63):
            try: os.close(fd)
            except OSError: pass

    parent_status=status(os.getpid())
    parent_filters=int(parent_status.get('Seccomp_filters','0'))
    body=b'<p>sandbox works</p>'
    data=HEADER.pack(b'BLDM',1,1,0,0,17,22,320,200,len(body))+body
    extra_read, extra_write = os.pipe()
    p = subprocess.Popen([str(RENDERER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=(extra_read,))
    os.close(extra_read)
    os.close(extra_write)
    with p:
        deadline=time.monotonic()+3
        ready=False
        while time.monotonic()<deadline and p.poll() is None:
            try: s=status(p.pid)
            except FileNotFoundError: break
            if int(s['Seccomp'].strip())==2 and int(s.get('Seccomp_filters','0'))>parent_filters and int(s['NoNewPrivs'].strip())==1:
                ready=True;break
            time.sleep(.02)
        check('renderer installs an additional kernel filter before reading HTML', ready)
        check('renderer actually closed inherited non-stdio handles', set(os.listdir(f'/proc/{p.pid}/fd')) <= {'0','1','2'})
        limits=Path(f'/proc/{p.pid}/limits').read_text()
        def limits_for(name):
            return next(line[len(name):].split()[:2] for line in limits.splitlines() if line.startswith(name))
        check('renderer CPU and address-space limit installed before input', limits_for('Max cpu time')==['15','15'] and limits_for('Max address space')==['536870912','536870912'])
        check('renderer core dumps disabled', limits_for('Max core file size')==['0','0'])
        out, err=p.communicate(data, timeout=10)
        check('sandboxed renderer still emits a valid framed text response',p.returncode==0 and HEADER.unpack_from(out)[2]==2 and b'sandbox works' in out[24:])
    # Lower limits inherited from the caller must never be raised.
    def tighten():
        resource.setrlimit(resource.RLIMIT_CPU,(5,5))
        resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    p=subprocess.Popen([str(RENDERER)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,preexec_fn=tighten)
    with p:
        for _ in range(100):
            st=status(p.pid)
            if int(st.get('Seccomp_filters','0'))>parent_filters:break
            time.sleep(.02)
        assert int(st.get('Seccomp_filters','0'))>parent_filters
        limits=Path(f'/proc/{p.pid}/limits').read_text()
        check('renderer preserves stricter inherited limits',limits_for('Max cpu time')==['5','5'] and limits_for('Max address space')==['268435456','268435456'])
        out,err=p.communicate(data,timeout=10)
        check('renderer works with stricter inherited quotas',p.returncode==0 and b'sandbox works' in out)
    print('all sandbox integration checks passed')

if __name__=='__main__': main()
