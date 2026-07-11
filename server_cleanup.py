#!/usr/bin/env python3
"""Safe cleanup on VPS — logs, caches, archives only."""
import os, sys
import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', 'lrui=XH4oj')

SAFE_CMDS = [
    # PM2 logs (biggest win)
    'ls -lh /root/.pm2/logs/ 2>/dev/null | head -10',
    'truncate -s 0 /root/.pm2/logs/ui-error.log 2>/dev/null || true',
    'truncate -s 0 /root/.pm2/logs/ui-out.log 2>/dev/null || true',
    'truncate -s 0 /root/.pm2/pm2.log 2>/dev/null || true',
    'find /root/.pm2/logs -type f -name "*.log" -size +10M -exec truncate -s 0 {} \\; 2>/dev/null || true',
    'pm2 flush 2>/dev/null || true',

    # Package caches
    'pip cache purge 2>/dev/null || rm -rf /root/.cache/pip 2>/dev/null || true',
    '/opt/ner/venv/bin/pip cache purge 2>/dev/null || true',
    'npm cache clean --force 2>/dev/null || rm -rf /root/.npm/_cacache 2>/dev/null || true',

    # Archives / installers not needed at runtime
    'rm -f /root/face/docker.rar 2>/dev/null || true',

    # System caches & logs
    'journalctl --vacuum-size=50M 2>/dev/null || true',
    'apt-get clean -y 2>/dev/null || true',
    'rm -rf /var/cache/apt/archives/*.deb 2>/dev/null || true',

    # Old disabled snap revisions only (keep active ffmpeg/core)
    'snap list --all 2>/dev/null | awk \'/disabled/{print $1, $3}\' | while read name rev; do snap remove "$name" --revision="$rev" 2>/dev/null || true; done',

    # Old rotated logs
    'find /var/log -type f -name "*.gz" -delete 2>/dev/null || true',
    'find /var/log -type f -name "*.1" -size +20M -exec truncate -s 0 {} \\; 2>/dev/null || true',
]

REPORT_CMDS = [
    ('دیسک کلی', 'df -h /'),
    ('RAM', 'free -h'),
    ('پوشه‌های اصلی', 'du -xh --max-depth=1 / 2>/dev/null | sort -hr | head -12'),
    ('/root', 'du -xh --max-depth=2 /root 2>/dev/null | sort -hr | head -12'),
    ('/opt', 'du -xh --max-depth=2 /opt 2>/dev/null | sort -hr | head -8'),
    ('/var', 'du -xh --max-depth=2 /var 2>/dev/null | sort -hr | head -10'),
    ('PM2 logs', 'du -sh /root/.pm2 /root/.pm2/logs 2>/dev/null; ls -lh /root/.pm2/logs/ 2>/dev/null | head -8'),
    ('سرویس‌ها', 'pm2 ls 2>/dev/null; systemctl is-active ner-app face_rec nginx 2>/dev/null; curl -sS http://127.0.0.1:5002/api/health 2>/dev/null'),
    ('بزرگ‌ترین فایل‌ها', 'find / -xdev -type f -size +80M 2>/dev/null -exec ls -lh {} \\; | awk \'{print $5, $9}\' | sort -hr | head -15'),
]

def run(ssh, cmd):
    _, stdout, stderr = ssh.exec_command(cmd, timeout=300)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    return code, out, err

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)

print('=== BEFORE ===')
_, out, _ = run(ssh, 'df -h /')
sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))

print('\n=== CLEANUP ===')
for cmd in SAFE_CMDS:
    print('$', cmd)
    code, out, err = run(ssh, cmd)
    if out.strip():
        sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))
    if err.strip() and code != 0:
        sys.stderr.buffer.write(err.encode('utf-8', errors='replace'))

print('\n=== AFTER REPORT ===')
for title, cmd in REPORT_CMDS:
    print(f'\n--- {title} ---')
    _, out, _ = run(ssh, cmd)
    sys.stdout.buffer.write(out.encode('utf-8', errors='replace'))

ssh.close()
