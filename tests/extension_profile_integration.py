#!/usr/bin/env python3
"""Disposable synthetic broker profile: separate executable processes, no real profile."""
import json, os, pathlib, stat, subprocess, tempfile

binary = pathlib.Path(os.environ['PROFILE_LAB']).resolve()
def run(mode, path, ok=True):
    p = subprocess.run([str(binary), mode, str(path)], capture_output=True, timeout=10)
    assert p.returncode == (0 if ok else 4), (mode, p.returncode, p.stderr)
    return p

with tempfile.TemporaryDirectory(prefix='bloodium-profile-') as directory:
    root = pathlib.Path(directory)
    profile = root / 'profile.json'
    run('seed', profile)
    assert stat.S_IMODE(profile.stat().st_mode) == 0o600
    raw = profile.read_bytes()
    assert json.loads(raw)['schema'] == 1
    run('verify', profile)
    assert profile.read_bytes() == raw
    print('ok - separate process restores distinct settings and denies stale/default grants')
    run('wrong-profile', profile, False)
    run('verify', root / 'missing.json', False)
    print('ok - wrong or missing profile cannot recover settings')
    corrupt = root / 'corrupt.json'
    corrupt.write_bytes(raw[:-1])
    run('verify', corrupt, False)
    corrupt.write_bytes(b' ' * (8388608 + 1))
    run('verify', corrupt, False)
    link = root / 'link.json'
    link.symlink_to(profile)
    run('verify', link, False)
    assert profile.read_bytes() == raw
    print('ok - truncated, oversized and symlinked snapshots fail closed')
    # Canonical malicious variants are rejected before recovery; the trusted
    # private directory is still required because this is not authentication.
    cases = []
    altered = json.loads(raw)
    altered['schema'] = 2
    cases.append(altered)
    altered = json.loads(raw)
    altered['installations'][0]['serial'] = altered['installations'][1]['serial']
    cases.append(altered)
    altered = json.loads(raw)
    altered['installations'][0]['storage'][0]['json'] = '{'
    cases.append(altered)
    altered = json.loads(raw)
    altered['installations'][0]['storage_allowed'] = True
    cases.append(altered)
    for value in cases:
        corrupt.write_text(json.dumps(value, separators=(',', ':')))
        run('verify', corrupt, False)
    print('ok - schema, identity, JSON value and injected grant alterations rejected')
    run('remove', profile)
    run('verify-removed', profile)
    assert not list(root.glob('*.tmp*'))
    print('ok - durable replacement persists uninstall and other installation settings')
