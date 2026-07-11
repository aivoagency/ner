#!/usr/bin/env python3
"""Deploy NER app to VPS without conflicting with existing services."""

from __future__ import annotations

import os
import sys
import tarfile
import tempfile
from pathlib import Path

import paramiko

HOST = os.environ.get('DEPLOY_HOST', '92.114.51.21')
USER = os.environ.get('DEPLOY_USER', 'root')
PASSWORD = os.environ.get('DEPLOY_PASSWORD', '')
APP_DIR = '/opt/ner'
SERVICE_NAME = 'ner-app'
GUNICORN_PORT = 5002
NGINX_SITE = 'ner.wijivox.com'
IP_PORT = 8090

ROOT = Path(__file__).resolve().parent

PY_FILES = [
    'app.py',
    'passenger_wsgi.py',
    'ner_qa_system_fa.py',
    'database_fa.py',
    'database.py',
    'cv_rate.py',
    'sales_predict.py',
    'pdf_extract.py',
    'word_extract.py',
    'image_extract.py',
    'excel_io.py',
    'background_remove.py',
    'audio_transcribe.py',
    'requirements-server.txt',
]

EXCLUDE_DIRS = {'node_modules', 'old', '.git', '__pycache__', '.venv', 'venv'}


def run(ssh: paramiko.SSHClient, cmd: str, check: bool = True) -> tuple[int, str, str]:
    print(f'$ {cmd}')
    _, stdout, stderr = ssh.exec_command(cmd)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')

    def safe_print(text: str, stream=None) -> None:
        if not text.strip():
            return
        try:
            (stream or sys.stdout).write(text.rstrip() + '\n')
        except UnicodeEncodeError:
            (stream or sys.stdout).buffer.write((text.rstrip() + '\n').encode('utf-8', errors='replace'))

    safe_print(out)
    safe_print(err, sys.stderr)
    if check and code != 0:
        raise RuntimeError(f'Command failed ({code}): {cmd}\n{err or out}')
    return code, out, err


def build_archive() -> Path:
    dist = ROOT / 'dist'
    if not dist.is_dir():
        raise RuntimeError('dist/ missing — run: npm run build')

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.tar.gz')
    tmp_path = Path(tmp.name)
    tmp.close()

    with tarfile.open(tmp_path, 'w:gz') as tar:
        for name in PY_FILES:
            path = ROOT / name
            if path.is_file():
                tar.add(path, arcname=name)

        for path in dist.rglob('*'):
            if path.is_file():
                tar.add(path, arcname=str(Path('dist') / path.relative_to(dist)))

    print(f'Archive: {tmp_path} ({tmp_path.stat().st_size / 1024 / 1024:.1f} MB)')
    return tmp_path


def upload_and_deploy(archive: Path) -> None:
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)

    sftp = ssh.open_sftp()

    try:
        print('\n=== Freeing disk space ===')
        run(ssh, 'journalctl --vacuum-size=150M 2>/dev/null || true', check=False)
        run(ssh, 'find /var/log -type f -name "*.log" -size +50M -exec truncate -s 0 {} \\; 2>/dev/null || true', check=False)
        run(ssh, 'apt-get clean -y 2>/dev/null || true', check=False)
        run(ssh, 'df -h /', check=False)

        print('\n=== Preparing app directory ===')
        run(ssh, f'mkdir -p {APP_DIR}')
        run(ssh, f'rm -rf {APP_DIR}/dist {APP_DIR}/venv', check=False)

        remote_tar = '/tmp/ner-deploy.tar.gz'
        print(f'\n=== Uploading {archive.name} ===')
        sftp.put(str(archive), remote_tar)

        print('\n=== Extracting ===')
        run(ssh, f'tar -xzf {remote_tar} -C {APP_DIR}')
        run(ssh, f'rm -f {remote_tar}', check=False)

        print('\n=== Python venv + dependencies ===')
        run(ssh, f'python3 -m venv {APP_DIR}/venv')
        run(ssh, f'{APP_DIR}/venv/bin/pip install --upgrade pip wheel')
        run(ssh, f'{APP_DIR}/venv/bin/pip install -r {APP_DIR}/requirements-server.txt')

        print('\n=== systemd service ===')
        service = f"""[Unit]
Description=NER FAQ and Sales Analytics
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={APP_DIR}
Environment=PATH={APP_DIR}/venv/bin
ExecStart={APP_DIR}/venv/bin/gunicorn -w 2 -b 127.0.0.1:{GUNICORN_PORT} --timeout 300 app:app
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
"""
        run(ssh, f"cat > /etc/systemd/system/{SERVICE_NAME}.service << 'EOF'\n{service}EOF")
        run(ssh, 'systemctl daemon-reload')
        run(ssh, f'systemctl enable {SERVICE_NAME}')
        run(ssh, f'systemctl restart {SERVICE_NAME}')

        print('\n=== nginx config ===')
        nginx_conf = f"""server {{
    listen 80;
    server_name {NGINX_SITE};

    client_max_body_size 50M;

    location / {{
        proxy_pass http://127.0.0.1:{GUNICORN_PORT};
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }}
}}

server {{
    listen {IP_PORT};
    server_name _;

    client_max_body_size 50M;

    location / {{
        proxy_pass http://127.0.0.1:{GUNICORN_PORT};
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }}
}}
"""
        run(ssh, f"cat > /etc/nginx/sites-available/{NGINX_SITE} << 'EOF'\n{nginx_conf}EOF")
        run(ssh, f'ln -sf /etc/nginx/sites-available/{NGINX_SITE} /etc/nginx/sites-enabled/{NGINX_SITE}')
        run(ssh, 'nginx -t')
        run(ssh, 'systemctl reload nginx')

        print('\n=== Health check ===')
        run(ssh, f'curl -sS http://127.0.0.1:{GUNICORN_PORT}/api/health')
        run(ssh, f'systemctl is-active {SERVICE_NAME}')
        run(ssh, f'ss -tlnp | grep -E "{GUNICORN_PORT}|{IP_PORT}|8000"')

        print('\n=== Deploy complete ===')
        print(f'  Direct IP:  http://{HOST}:{IP_PORT}/')
        print(f'  Domain:     http://{NGINX_SITE}/  (add DNS A record → {HOST})')
        print(f'  API health: http://{HOST}:{IP_PORT}/api/health')
        print(f'  Service:    {SERVICE_NAME} on 127.0.0.1:{GUNICORN_PORT}')
        print('  Existing face_rec (8000) and auth/face nginx — untouched')

    finally:
        sftp.close()
        ssh.close()


def main() -> None:
    if not PASSWORD:
        raise SystemExit('Set DEPLOY_PASSWORD env var before running deploy_to_vps.py')
    archive = build_archive()
    try:
        upload_and_deploy(archive)
    finally:
        try:
            os.unlink(archive)
        except OSError:
            pass


if __name__ == '__main__':
    main()
