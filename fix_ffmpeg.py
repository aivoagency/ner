#!/usr/bin/env python3
import os, sys
import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', '')

def run(ssh, cmd, check=False, timeout=300):
    print('$', cmd)
    _, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out: sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))
    if err: sys.stderr.buffer.write(err.encode('utf-8', errors='replace'))
    if check and code != 0: raise SystemExit(code)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
try:
    run(ssh, 'journalctl --vacuum-size=80M 2>/dev/null || true')
    run(ssh, 'apt-get clean -y 2>/dev/null || true')
    run(ssh, 'add-apt-repository -y universe 2>/dev/null || true')
    run(ssh, 'apt-get update -qq 2>/dev/null || true')
    run(ssh, 'DEBIAN_FRONTEND=noninteractive apt-get install -y ffmpeg 2>/dev/null || snap install ffmpeg 2>/dev/null || true')
    run(ssh, 'which ffmpeg; ffmpeg -version 2>/dev/null | head -1 || echo no-ffmpeg')
    run(ssh, 'curl -sS http://127.0.0.1:5002/api/transcribe/model | python3 -m json.tool 2>/dev/null | head -15')
    run(ssh, 'df -h /')
finally:
    ssh.close()
