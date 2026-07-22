#!/usr/bin/env python3
import paramiko, sys, time, json

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)

for i in range(18):
    _, o, _ = ssh.exec_command('curl -sS http://127.0.0.1:5002/api/transcribe/progress')
    d = json.loads(o.read())
    m = d.get('model', {})
    dl_mb = (m.get('downloaded') or 0) // 1024 // 1024
    total_mb = (m.get('total') or 0) // 1024 // 1024
    msg = (m.get('message') or '')[:80]
    print(f'[{i*10}s] phase={m.get("phase")} pct={m.get("percent")}% {dl_mb}/{total_mb}MB ready={m.get("ready")} | {msg}')
    if m.get('ready') or m.get('phase') in ('ready', 'error'):
        break
    time.sleep(10)

_, o, _ = ssh.exec_command('df -h /')
sys.stdout.buffer.write(o.read())
ssh.close()
