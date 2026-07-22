/**
 * PM2 — auto-restart on crash + server reboot.
 * Python (gunicorn) serves API + built React from dist/
 */
module.exports = {
  apps: [
    {
      name: 'ner-python',
      cwd: '/opt/ner',
      script: '/opt/ner/venv/bin/gunicorn',
      args: '-w 2 -b 127.0.0.1:5002 --timeout 300 app:app',
      interpreter: 'none',
      autorestart: true,
      watch: false,
      max_restarts: 20,
      min_uptime: '5s',
      max_memory_restart: '600M',
      env: {
        NODE_ENV: 'production',
        WHISPER_MODEL_SIZE: 'medium',
      },
    },
  ],
}
