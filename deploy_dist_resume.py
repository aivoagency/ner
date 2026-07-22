#!/usr/bin/env python3
import os, tarfile, tempfile, paramiko, sys

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'
APP_DIR = '/opt/ner'
DIST = os.path.join(os.path.dirname(__file__), 'dist')

tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.tar.gz')
with tarfile.open(tmp.name, 'w:gz') as tar:
    for f in os.listdir(DIST):
        tar.add(os.path.join(DIST, f), arcname=f'dist/{f}' if os.path.isfile(os.path.join(DIST, f)) else None)
    for root, dirs, files in os.walk(DIST):
        for f in files:
            path = os.path.join(root, f)
            arc = 'dist/' + os.path.relpath(path, DIST).replace('\\', '/')
            tar.add(path, arcname=arc)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
sftp = ssh.open_sftp()
sftp.put(tmp.name, '/tmp/dist.tar.gz')
sftp.close()
os.unlink(tmp.name)

_, stdout, _ = ssh.exec_command(f'tar -xzf /tmp/dist.tar.gz -C {APP_DIR} && rm /tmp/dist.tar.gz')
stdout.channel.recv_exit_status()
print('dist deployed')

_, stdout, _ = ssh.exec_command('curl -sS -X POST http://127.0.0.1:5002/api/transcribe/model/download')
sys.stdout.buffer.write(stdout.read())
ssh.close()
