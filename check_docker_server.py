#!/usr/bin/env python3
import paramiko, sys

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'

CMDS = [
    'find /root/face -iname "*docker*" 2>/dev/null',
    'find /root -maxdepth 3 -iname "*.rar" -o -iname "docker-compose*" -o -iname "Dockerfile*" 2>/dev/null | head -30',
    'ls -lah /root/face/ 2>/dev/null',
    'du -sh /root/face/* 2>/dev/null',
]

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
for cmd in CMDS:
    print('===', cmd, '===')
    _, stdout, _ = ssh.exec_command(cmd, timeout=60)
    sys.stdout.buffer.write(stdout.read())
ssh.close()
