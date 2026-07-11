#!/usr/bin/env python3
"""Download face_recognition_demo from VPS (exclude venv)."""
import os
import paramiko

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'
REMOTE = '/root/face/face_recognition_demo'
LOCAL = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'face-docker')
ARCHIVE = '/tmp/face-docker-export.tar.gz'

EXCLUDES = '--exclude=venv --exclude=__pycache__ --exclude=.git'

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)

_, stdout, _ = ssh.exec_command(
    f'tar -czf {ARCHIVE} {EXCLUDES} -C /root/face face_recognition_demo && ls -lh {ARCHIVE}'
)
print(stdout.read().decode())

sftp = ssh.open_sftp()
os.makedirs(LOCAL, exist_ok=True)
local_tar = os.path.join(LOCAL, 'face_recognition_demo.tar.gz')
print('Downloading...', local_tar)
sftp.get(ARCHIVE, local_tar)
sftp.close()
ssh.exec_command(f'rm -f {ARCHIVE}')
ssh.close()
print('Done:', local_tar, os.path.getsize(local_tar))
