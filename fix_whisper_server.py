#!/usr/bin/env python3
"""Fix Whisper download: free disk, cleanup duplicates, deploy fix, restart."""
import os
import sys
import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', 'lrui=XH4oj')
APP_DIR = '/opt/ner'
ROOT = os.path.dirname(os.path.abspath(__file__))


def run(ssh, cmd, check=False, timeout=300):
    print('$', cmd)
    _, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out:
        sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))
    if err:
        sys.stderr.buffer.write(err.encode('utf-8', errors='replace'))
    if check and code != 0:
        raise SystemExit(code)
    return code, out


ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
sftp = ssh.open_sftp()

try:
    print('=== BEFORE ===')
    run(ssh, 'df -h /')
    run(ssh, 'du -sh /root/.cache/huggingface 2>/dev/null')

    print('\n=== STOP DOWNLOAD ===')
    run(ssh, 'pkill -f "_subprocess_download" 2>/dev/null || true')
    run(ssh, 'rm -f /tmp/ner_whisper_dl_*.json 2>/dev/null || true')
    run(ssh, 'sleep 2')

    print('\n=== CLEAN DUPLICATE INCOMPLETE (keep largest) ===')
    run(ssh, r'''
python3 << 'PY'
from pathlib import Path
root = Path.home() / '.cache/huggingface/hub/models--Systran--faster-whisper-large-v3'
groups = {}
freed = 0
for p in root.rglob('*.incomplete'):
    if not p.is_file():
        continue
    base = p.name.rsplit('.', 2)[0]
    groups.setdefault(base, []).append(p)
for paths in groups.values():
    if len(paths) < 2:
        continue
    paths.sort(key=lambda x: x.stat().st_size, reverse=True)
    for stale in paths[1:]:
        freed += stale.stat().st_size
        stale.unlink()
        print('removed', stale.name, stale.stat().st_size if stale.exists() else 0)
print('freed_bytes', freed)
PY
''')

    print('\n=== FREE DISK (safe) ===')
    run(ssh, 'truncate -s 0 /root/.pm2/pm2.log 2>/dev/null || true')
    run(ssh, 'pm2 flush 2>/dev/null || true')
    run(ssh, '/opt/ner/venv/bin/pip cache purge 2>/dev/null || rm -rf /root/.cache/pip 2>/dev/null || true')
    run(ssh, 'journalctl --vacuum-size=40M 2>/dev/null || true')
    run(ssh, 'apt-get clean -y 2>/dev/null || true')

    print('\n=== DEPLOY audio_transcribe.py ===')
    sftp.put(os.path.join(ROOT, 'audio_transcribe.py'), f'{APP_DIR}/audio_transcribe.py')

    print('\n=== RESTART ===')
    run(ssh, 'pm2 restart ner-python')
    run(ssh, 'sleep 3')

    print('\n=== STATUS ===')
    run(ssh, 'df -h /')
    run(ssh, 'du -sh /root/.cache/huggingface 2>/dev/null')
    run(ssh, 'find /root/.cache/huggingface -name "*.incomplete" -exec ls -lh {} \\; 2>/dev/null')
    run(ssh, 'curl -sS http://127.0.0.1:5002/api/transcribe/model | python3 -m json.tool 2>/dev/null')
finally:
    sftp.close()
    ssh.close()

print('\nDONE')
