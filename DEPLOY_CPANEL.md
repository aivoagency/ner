# Deploy NER FAQ app on cPanel (Python + Passenger)

Your app has two parts:

| Part | Technology | On cPanel |
|------|------------|-----------|
| Backend | Flask (`app.py`) | Python App (Passenger) |
| Frontend | React + Vite | Build locally → upload `dist/` |

---

## What works on typical shared cPanel

| Feature | Works? | Notes |
|---------|--------|-------|
| Chat / FAQ | Yes | SQLite DB in project folder |
| CV Rate | Yes | Pure Python (`jdatetime`, `rapidfuzz`) |
| PDF / Word / Excel upload | Usually yes | `pip install` only |
| Image OCR | Rarely | Needs **Tesseract** binary on server |
| Voice (Whisper) | Unlikely | Large model, high RAM, long requests |
| Background remove | Unlikely | Large model (`rembg` + `onnxruntime`) |

Use `requirements-cpanel.txt` (lite) on shared hosting. Enable heavy packages only on VPS/cloud with SSH.

---

## Step 1 — Build the frontend on your PC

```bash
cd f:\backup\ner
npm install
npm run build
```

This creates a `dist/` folder. Flask will serve it automatically in production.

**Subfolder deploy** (e.g. `https://yourdomain.com/ner/`):

```bash
set VITE_BASE=/ner/
npm run build
```

On Linux/Mac: `VITE_BASE=/ner/ npm run build`

---

## Step 2 — Files to upload

Upload via **File Manager** or **FTP** to e.g. `~/ner/`:

```
ner/
├── app.py
├── passenger_wsgi.py
├── requirements-cpanel.txt
├── ner_qa_system_fa.py
├── database_fa.py
├── cv_rate.py
├── pdf_extract.py
├── word_extract.py
├── image_extract.py
├── excel_io.py
├── dist/                 ← from npm run build
└── ...
```

**Do not upload:** `node_modules/`, `.venv/`, `old/`, `__pycache__/`

---

## Step 3 — Create Python App in cPanel

1. cPanel → **Setup Python App** → **Create Application**
2. Set:

| Field | Value |
|-------|--------|
| Python version | 3.9+ |
| Application root | `ner` |
| Application URL | `/` or `/ner` |
| Application startup file | `passenger_wsgi.py` |
| Application entry point | `application` |

3. Click **Create**

---

## Step 4 — Install packages

Use the virtualenv path shown in cPanel (Terminal or SSH):

```bash
source ~/virtualenv/ner/3.9/bin/activate
cd ~/ner
pip install --upgrade pip
pip install -r requirements-cpanel.txt
```

Then **Restart** the Python App.

---

## Step 5 — Permissions

The app folder must be writable for SQLite (`faq_system_fa.db`).

---

## Step 6 — Test

- `https://yourdomain.com/api/health` → JSON ok
- `https://yourdomain.com/` → React UI

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| 500 error | Check passenger log; reinstall requirements in venv |
| API 404 | Restart Python App; check `passenger_wsgi.py` |
| UI missing | Upload `dist/` after `npm run build` |
| OCR / voice / bg remove fail | Expected on shared hosting — use VPS for ML features |

---

## Checklist

- [ ] `npm run build` and upload `dist/`
- [ ] Upload Python files + `passenger_wsgi.py`
- [ ] Create Python App in cPanel
- [ ] `pip install -r requirements-cpanel.txt`
- [ ] Restart app
- [ ] Test `/api/health`
