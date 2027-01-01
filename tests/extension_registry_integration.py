#!/usr/bin/env python3
"""Real synthetic registry lab process. No Chrome profile or actual installation."""
import json, os, subprocess, time
from pathlib import Path
binary=Path(os.environ['REGISTRY_LAB']).resolve()
p=subprocess.Popen([str(binary)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    inherited=int(next(v.split(':')[1] for v in Path('/proc/self/status').read_text().splitlines() if v.startswith('Seccomp_filters:')))
    for _ in range(100):
        status=dict(line.split(':',1) for line in Path(f'/proc/{p.pid}/status').read_text().splitlines() if ':' in line)
        if int(status.get('Seccomp_filters','0'))>inherited and status['NoNewPrivs'].strip()=='1':break
        time.sleep(.01)
    assert int(status['Seccomp_filters'])>inherited and status['NoNewPrivs'].strip()=='1'
    assert set(os.listdir(f'/proc/{p.pid}/fd'))=={'0','1','2'}
    out,err=p.communicate(b'demo\n',timeout=8)
    assert p.returncode==0,(p.returncode,err)
    report=json.loads(out)
    assert report['separate_installations'] and report['default_denied'] and report['isolated_storage']
    print('ok - real isolated process demonstrates distinct installs and per-install storage')
    assert report['applied_content'] and 'Registered extension A' in report['rendered_dom']
    print('ok - browser-owned ticket selects registered content bundle')
    assert report['stale_ticket_denied'] and report['revoked_storage_denied'] and not report['runtime_enabled']
    print('ok - revocation invalidates document tickets and storage principals')
    assert report['native_api_isolated'] and report['api_callback_deferred'] and report['page_api_absent']
    print('ok - native callback API provides only the selected extension snapshot')
    assert report['api_denied_after_revoke'] and report['failed_api_rollback']
    print('ok - revoked storage API and unsupported methods fail closed with DOM rollback')
    assert report['transaction_roundtrip'] and report['transaction_isolated']
    print('ok - native set/remove/clear and snapshot recovery keep the correct installation settings')
    assert report['transaction_rollback']
    print('ok - failed native transaction preserves previous settings and DOM')
    assert report['message_fifo'] and report['message_isolated'] and report['message_sender_verified']
    print('ok - broker-owned FIFO routes to same installation with verified sender metadata')
    assert report['message_stale_denied'] and report['message_not_persisted'] and report['message_quota']
    print('ok - stale documents, permission changes, snapshots and mailbox quotas fail closed')
    assert report['worker_response'] and report['worker_isolated'] and report['worker_fresh']
    print('ok - declared classic worker executes onMessage and returns bounded synchronous JSON in a fresh realm')
    assert report['worker_rejected'] and report['worker_stale']
    print('ok - failed workers lose responses and stale navigation prevents dispatch')
    assert report['lifecycle_bounded'] and report['lifecycle_stale_response'] and report['lifecycle_revoked']
    print('ok - bounded worker lifetime retains state, invalidates old response handles and closes on revocation')
    assert report['routing_interleaved'] and report['routing_cancelled']
    print('ok - interleaved correlated worker replies reach only their original content realms, cancelled completions denied')
    assert report['task_resume'] and report['task_conflict']
    print('ok - resumable content tasks correlate callbacks automatically and reject conflicting storage commits')
    assert report['exchange_response'] and report['exchange_isolated'] and report['exchange_deferred']
    print('ok - native content sendMessage round trip reaches the correct worker and callback')
    assert report['exchange_rollback'] and report['exchange_pending_preserved']
    print('ok - failed round trip rolls back DOM/storage and preserves other queued work')
finally:
    if p.poll() is None:p.kill();p.wait()
