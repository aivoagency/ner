#!/usr/bin/env python3
import paramiko, sys

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'

FILES = [
    '/root/face/face_recognition_demo/docker-compose.yml',
    '/root/face/face_recognition_demo/Dockerfile',
    '/root/face/face_recognition_demo/.dockerignore',
    '/root/face/face_recognition_demo/main.py',
]

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
for f in FILES:
    print('===== ', f, ' =====')
    _, stdout, _ = ssh.exec_command(f'cat {f} 2>/dev/null || echo MISSING')
    sys.stdout.buffer.write(stdout.read())
    print()
_, stdout, _ = ssh.exec_command('ls -la /root/face/face_recognition_demo/')
sys.stdout.buffer.write(stdout.read())
ssh.close()
