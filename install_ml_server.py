#!/usr/bin/env python3
import os, sys
import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', '')
APP_DIR = '/opt/ner'
PIP = f'{APP_DIR}/venv/bin/pip'
PYPI = 'https://pypi.org/simple'

def run(ssh, cmd, check=True, timeout=1200):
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
sftp = ssh.open_sftp()
try:
    sftp.put(os.path.join(os.path.dirname(__file__), 'app.py'), f'{APP_DIR}/app.py')
    run(ssh, 'cat /etc/pip.conf 2>/dev/null || true; cat /root/.pip/pip.conf 2>/dev/null || true', check=False)
    run(ssh, 'DEBIAN_FRONTEND=noninteractive apt-get install -y ffmpeg', check=False, timeout=600)
    run(ssh, f'{PIP} install --index-url {PYPI} rembg onnxruntime pydub', timeout=1200)
    run(ssh, f'{PIP} install --index-url {PYPI} faster-whisper', timeout=1200)
    run(ssh, f'{APP_DIR}/venv/bin/python -c "import rembg, onnxruntime, faster_whisper, pydub; print(\'all-ok\')"', check=False)
    run(ssh, 'pm2 restart ner-python')
    run(ssh, 'sleep 3 && curl -sS http://127.0.0.1:5002/api/transcribe/model')
    run(ssh, 'df -h /', check=False)
finally:
    sftp.close(); ssh.close()
