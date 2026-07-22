#!/usr/bin/env python3
import os
import sys
import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', '')


def run(ssh, cmd):
    print(f'$ {cmd}')
    _, stdout, stderr = ssh.exec_command(cmd, timeout=300)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out.strip():
        sys.stdout.buffer.write((out.rstrip() + '\n').encode('utf-8', errors='replace'))
    if err.strip():
        sys.stderr.buffer.write((err.rstrip() + '\n').encode('utf-8', errors='replace'))
    if code != 0:
        raise RuntimeError(f'failed ({code}): {cmd}')
    return out


def main():
    if not PASSWORD:
        raise SystemExit('Set DEPLOY_PASSWORD')
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
    try:
        run(ssh, "mkdir -p /root/.pip")
        run(ssh, "printf '[global]\\nindex-url = https://pypi.org/simple\\n' > /root/.pip/pip.conf")
        run(ssh, '/opt/ner/venv/bin/pip install --index-url https://pypi.org/simple "statsmodels>=0.14.0"')
        run(ssh, 'cd /opt/ner && pm2 restart ner-python')
        run(ssh, 'curl -sS http://127.0.0.1:5002/api/health')
    finally:
        ssh.close()


if __name__ == '__main__':
    main()
