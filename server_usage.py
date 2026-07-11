#!/usr/bin/env python3
import os, sys
import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', 'lrui=XH4oj')

CMDS = [
    ('=== DISK OVERVIEW ===', 'df -h'),
    ('=== MEMORY OVERVIEW ===', 'free -h'),
    ('=== TOP DIRS (root /) ===', 'du -xh --max-depth=1 / 2>/dev/null | sort -hr | head -20'),
    ('=== /root ===', 'du -xh --max-depth=2 /root 2>/dev/null | sort -hr | head -20'),
    ('=== /opt ===', 'du -xh --max-depth=2 /opt 2>/dev/null | sort -hr | head -15'),
    ('=== /var ===', 'du -xh --max-depth=2 /var 2>/dev/null | sort -hr | head -20'),
    ('=== /usr ===', 'du -xh --max-depth=1 /usr 2>/dev/null | sort -hr | head -15'),
    ('=== LARGEST FILES (>50MB) ===', 'find / -xdev -type f -size +50M 2>/dev/null -exec ls -lh {} \\; | awk \'{print $5, $9}\' | sort -hr | head -25'),
    ('=== TOP RAM PROCESSES ===', 'ps aux --sort=-%mem | head -15'),
    ('=== TOP CPU PROCESSES ===', 'ps aux --sort=-%cpu | head -10'),
    ('=== PM2 ===', 'pm2 ls 2>/dev/null; pm2 jlist 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); [print(p[\'name\'], p[\'pm2_env\'].get(\'status\'), \'mem:\', p.get(\'monit\',{}).get(\'memory\',0)//1024//1024,\'MB\') for p in d]" 2>/dev/null || true'),
    ('=== SYSTEMD SERVICES (python/node) ===', 'systemctl list-units --type=service --state=running | grep -iE "face|ner|python|node|pm2|nginx|gunicorn" || true'),
    ('=== LISTENING PORTS ===', 'ss -tlnp'),
    ('=== PIP/VENV SIZES ===', 'du -sh /opt/ner/venv /root/face/*/venv /root/.cache 2>/dev/null | sort -hr'),
    ('=== HF/WHISPER CACHE ===', 'du -sh /root/.cache/huggingface 2>/dev/null || echo none'),
    ('=== SNAP ===', 'du -sh /var/lib/snapd 2>/dev/null; snap list 2>/dev/null'),
]

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
for title, cmd in CMDS:
    print(title)
    _, stdout, stderr = ssh.exec_command(cmd, timeout=120)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out: sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))
    if err and 'Permission denied' not in err: sys.stderr.buffer.write(err.encode('utf-8', errors='replace'))
    print()
ssh.close()
