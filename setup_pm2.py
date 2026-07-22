#!/usr/bin/env python3
"""Build, upload, and run app under PM2 with boot persistence."""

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
GUNICORN_PORT = 5002
PUBLIC_PORT = 8090
NGINX_SITE = 'ner.wijivox.com'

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
    'ecosystem.config.cjs',
]


def run(ssh: paramiko.SSHClient, cmd: str, check: bool = True) -> tuple[int, str, str]:
    print(f'$ {cmd}')
    _, stdout, stderr = ssh.exec_command(cmd, timeout=600)
    code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')

    def safe_print(text: str, stream=None) -> None:
        if not text.strip():
            return
        target = stream or sys.stdout
        try:
            target.write(text.rstrip() + '\n')
        except UnicodeEncodeError:
            target.buffer.write((text.rstrip() + '\n').encode('utf-8', errors='replace'))

    safe_print(out)
    safe_print(err, sys.stderr)
    if check and code != 0:
        raise RuntimeError(f'Command failed ({code}): {cmd}\n{err or out}')
    return code, out, err


def build_archive() -> Path:
    dist = ROOT / 'dist'
    if not dist.is_dir():
        raise RuntimeError('dist/ missing — run npm run build first')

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

    print(f'Archive: {tmp_path.stat().st_size / 1024 / 1024:.2f} MB')
    return tmp_path


def main() -> None:
    if not PASSWORD:
        raise SystemExit('Set DEPLOY_PASSWORD environment variable')

    archive = build_archive()
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD, timeout=60)
    sftp = ssh.open_sftp()

    try:
        print('\n=== Upload ===')
        remote_tar = '/tmp/ner-deploy.tar.gz'
        sftp.put(str(archive), remote_tar)
        run(ssh, f'mkdir -p {APP_DIR}')
        run(ssh, f'tar -xzf {remote_tar} -C {APP_DIR}')
        run(ssh, f'rm -f {remote_tar}', check=False)

        print('\n=== Python deps ===')
        run(ssh, f'test -x {APP_DIR}/venv/bin/pip || python3 -m venv {APP_DIR}/venv', check=False)
        run(ssh, f'{APP_DIR}/venv/bin/pip install --index-url https://pypi.org/simple -r {APP_DIR}/requirements-server.txt -q')

        print('\n=== PM2 install ===')
        run(ssh, 'npm install -g pm2@5 --silent', check=False)

        print('\n=== Stop old systemd service (avoid port conflict) ===')
        run(ssh, 'systemctl stop ner-app 2>/dev/null || true', check=False)
        run(ssh, 'systemctl disable ner-app 2>/dev/null || true', check=False)

        print('\n=== PM2 start ===')
        run(ssh, f'cd {APP_DIR} && pm2 delete ner-python 2>/dev/null || true', check=False)
        run(ssh, f'cd {APP_DIR} && pm2 delete ner-react 2>/dev/null || true', check=False)
        run(ssh, f'cd {APP_DIR} && pm2 start ecosystem.config.cjs')
        run(ssh, 'pm2 save')
        run(ssh, 'env PATH=$PATH:/usr/bin pm2 startup systemd -u root --hp /root | tail -1 | bash', check=False)

        print('\n=== nginx reload ===')
        run(ssh, 'nginx -t')
        run(ssh, 'systemctl reload nginx')

        print('\n=== Verify ===')
        run(ssh, 'pm2 ls')
        run(ssh, f'curl -sS http://127.0.0.1:{GUNICORN_PORT}/api/health')
        run(ssh, f'curl -sS -o /dev/null -w "%{{http_code}}" http://127.0.0.1:{PUBLIC_PORT}/')
        run(ssh, f'ss -tlnp | grep -E "{GUNICORN_PORT}|{PUBLIC_PORT}|8000"', check=False)

        print('\n=== READY ===')
        print(f'URL: http://{HOST}:{PUBLIC_PORT}/')
        print(f'API: http://{HOST}:{PUBLIC_PORT}/api/health')
        print(f'Domain (if DNS set): http://{NGINX_SITE}/')
    finally:
        sftp.close()
        ssh.close()
        try:
            os.unlink(archive)
        except OSError:
            pass


if __name__ == '__main__':
    main()
