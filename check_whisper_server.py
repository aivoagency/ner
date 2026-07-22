#!/usr/bin/env python3
import paramiko, sys

HOST = '92.114.51.21'
USER = 'root'
PASSWORD = 'lrui=XH4oj'

CMDS = [
    'df -h /',
    'du -sh /root/.cache/huggingface 2>/dev/null',
    'find /root/.cache/huggingface -name "*.incomplete" 2>/dev/null | head -20',
    'find /root/.cache/huggingface -name "model.bin" -exec ls -lh {} \\; 2>/dev/null',
    'du -sh /root/.cache/huggingface/hub/models--Systran--faster-whisper-large-v3 2>/dev/null',
    'ls -laR /root/.cache/huggingface/hub/models--Systran--faster-whisper-large-v3 2>/dev/null | head -60',
    'curl -sS http://127.0.0.1:5002/api/transcribe/model | python3 -m json.tool 2>/dev/null',
    'ps aux | grep -i whisper | grep -v grep',
]

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
for cmd in CMDS:
    print('===', cmd, '===')
    _, stdout, _ = ssh.exec_command(cmd, timeout=120)
    sys.stdout.buffer.write(stdout.read())
ssh.close()
