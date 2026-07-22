#!/usr/bin/env python3
"""Switch VPS to medium Whisper model and download it."""
import os, sys, time, json, paramiko

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'
APP_DIR = '/opt/ner'
ROOT = os.path.dirname(os.path.abspath(__file__))


def run(ssh, cmd, timeout=300):
    print('$', cmd)
    _, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    if out:
        sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))
    return code, out


ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
sftp = ssh.open_sftp()

try:
    run(ssh, 'pkill -f "_subprocess_download" 2>/dev/null || true')
    run(ssh, 'rm -rf /root/.cache/huggingface/hub/models--Systran--faster-whisper-large-v3')
    run(ssh, 'df -h /')

    sftp.put(os.path.join(ROOT, 'audio_transcribe.py'), f'{APP_DIR}/audio_transcribe.py')
    sftp.put(os.path.join(ROOT, 'ecosystem.config.cjs'), f'{APP_DIR}/ecosystem.config.cjs')

    run(ssh, f'cd {APP_DIR} && pm2 delete ner-python 2>/dev/null; pm2 start ecosystem.config.cjs')
    run(ssh, 'pm2 save')
    run(ssh, 'sleep 3')
    run(ssh, 'curl -sS http://127.0.0.1:5002/api/transcribe/model | python3 -m json.tool')

    run(ssh, 'curl -sS -X POST http://127.0.0.1:5002/api/transcribe/model/download')

    for i in range(24):
        time.sleep(10)
        _, o, _ = ssh.exec_command('curl -sS http://127.0.0.1:5002/api/transcribe/progress')
        d = json.loads(o.read())
        m = d.get('model', {})
        print(f'[{i*10}s] phase={m.get("phase")} pct={m.get("percent")}% ready={m.get("ready")}')
        if m.get('ready'):
            print('MODEL READY')
            break
        if m.get('phase') == 'error':
            print('ERROR:', m.get('message'))
            break

    run(ssh, 'curl -sS http://127.0.0.1:5002/api/transcribe/model | python3 -m json.tool')
    run(ssh, 'df -h /')
finally:
    sftp.close()
    ssh.close()
