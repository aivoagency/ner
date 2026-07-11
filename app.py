"""
Flask API — FAQ: title, value, category
Chat can filter NER by category.
"""

from datetime import datetime

from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from ner_qa_system_fa import NERSystemFA

app = Flask(__name__)
CORS(app)

ner = NERSystemFA()
db = ner.db


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'message': 'Python NER API is running'})


@app.route('/api/faqs', methods=['GET'])
def get_faqs():
    category = request.args.get('category', '').strip() or None
    return jsonify(ner.get_all_faqs(category=category))


@app.route('/api/categories', methods=['GET'])
def get_categories():
    return jsonify({'categories': ner.get_categories()})


@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json or {}
    message = (data.get('message') or '').strip()
    conversation_id = (data.get('conversationId') or '').strip() or None
    category = (data.get('category') or '').strip() or None

    if not message:
        return jsonify({'error': 'پیام خالی است'}), 400

    if conversation_id:
        if not db.get_conversation(conversation_id):
            return jsonify({'error': 'گفتگو پیدا نشد'}), 404
    else:
        conv = db.create_conversation(title=message[:60])
        conversation_id = conv['id']

    result = ner.answer_question(message, category=category)

    user_msg = db.add_message(conversation_id, 'user', message)
    assistant_msg = db.add_message(
        conversation_id,
        'assistant',
        result['answer'],
        faq_key=result.get('faq_key'),
    )

    return jsonify({
        'conversationId': conversation_id,
        'userMessage': user_msg,
        'assistantMessage': assistant_msg,
        'success': result['success'],
        'faq_key': result.get('faq_key'),
        'category': category,
    })


@app.route('/api/conversations', methods=['GET'])
def list_conversations():
    return jsonify({'conversations': db.list_conversations()})


@app.route('/api/conversations', methods=['POST'])
def create_conversation():
    data = request.json or {}
    title = (data.get('title') or 'گفتگوی جدید').strip()[:120]
    conv = db.create_conversation(title=title)
    return jsonify({'conversation': conv}), 201


@app.route('/api/conversations/<conversation_id>', methods=['GET'])
def get_conversation(conversation_id):
    conv = db.get_conversation(conversation_id)
    if not conv:
        return jsonify({'error': 'گفتگو پیدا نشد'}), 404
    return jsonify({'conversation': conv, 'messages': db.get_messages(conversation_id)})


@app.route('/api/conversations/<conversation_id>', methods=['DELETE'])
def delete_conversation(conversation_id):
    if not db.get_conversation(conversation_id):
        return jsonify({'error': 'گفتگو پیدا نشد'}), 404
    db.delete_conversation(conversation_id)
    return jsonify({'ok': True})


@app.route('/api/history', methods=['GET'])
def question_history():
    limit = request.args.get('limit', 50, type=int)
    return jsonify({'history': db.get_question_history(limit)})


@app.route('/api/stats', methods=['GET'])
def get_stats():
    return jsonify(ner.get_stats())


@app.route('/api/add-faq', methods=['POST'])
def add_faq():
    data = request.json or {}
    title = (data.get('title') or '').strip()
    value = (data.get('value') or '').strip()
    category = (data.get('category') or 'عمومی').strip() or 'عمومی'

    if not title or not value:
        return jsonify({'success': False, 'message': 'عنوان و مقدار الزامی است'}), 400

    out = ner.add_faq(title, value, category)
    return jsonify(out), (200 if out.get('success') else 400)


@app.route('/api/faqs/<int:faq_id>', methods=['PUT'])
def update_faq(faq_id):
    data = request.json or {}
    title = (data.get('title') or '').strip()
    value = (data.get('value') or '').strip()
    category = (data.get('category') or 'عمومی').strip() or 'عمومی'

    if not title or not value:
        return jsonify({'success': False, 'message': 'عنوان و مقدار الزامی است'}), 400

    out = ner.update_faq(faq_id, title, value, category)
    status = 200 if out.get('success') else 404
    return jsonify(out), status


@app.route('/api/faqs/<int:faq_id>', methods=['DELETE'])
def delete_faq(faq_id):
    return jsonify(ner.delete_faq(faq_id))


@app.route('/api/backup/export', methods=['GET'])
def backup_export():
    """Download full DB backup as Excel (.xlsx)."""
    from excel_io import export_all_to_excel
    from flask import Response

    try:
        payload = export_all_to_excel(db)
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در ساخت بکاپ: {e}'}), 500

    filename = f"ner_backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return Response(
        payload,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
        },
    )


@app.route('/api/backup/faq-template', methods=['GET'])
def faq_template():
    from excel_io import make_faq_template
    from flask import Response

    payload = make_faq_template()
    return Response(
        payload,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={
            'Content-Disposition': 'attachment; filename="faq_import_template.xlsx"',
        },
    )


@app.route('/api/backup/import-faqs', methods=['POST'])
def import_faqs():
    """
    Import FAQs from Excel.
    multipart: file (.xlsx), mode=append|replace
    """
    from excel_io import import_faqs_from_excel

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'فایل Excel ارسال نشده'}), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'نام فایل نامعتبر است'}), 400

    name = f.filename.lower()
    if not (name.endswith('.xlsx') or name.endswith('.xlsm')):
        return jsonify({'success': False, 'message': 'فقط فایل .xlsx مجاز است'}), 400

    mode = (request.form.get('mode') or 'append').strip().lower()
    if mode not in ('append', 'replace'):
        mode = 'append'

    data = f.read()
    if not data:
        return jsonify({'success': False, 'message': 'فایل خالی است'}), 400

    try:
        result = import_faqs_from_excel(data, db, mode=mode)
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در خواندن Excel: {e}'}), 400

    status = 200 if result.get('success') else 400
    return jsonify(result), status


@app.route('/api/upload-pdf', methods=['POST'])
def upload_pdf():
    """
    Upload a PDF, extract UTF-8 text (Persian-safe), optionally save as FAQ value.
    """
    from pdf_extract import extract_text_from_pdf

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'فایل PDF ارسال نشده'}), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'نام فایل نامعتبر است'}), 400

    filename = f.filename
    if not filename.lower().endswith('.pdf'):
        return jsonify({'success': False, 'message': 'فقط فایل PDF مجاز است'}), 400

    data = f.read()
    if not data:
        return jsonify({'success': False, 'message': 'فایل خالی است'}), 400

    if len(data) > 15 * 1024 * 1024:
        return jsonify({'success': False, 'message': 'حجم فایل بیش از ۱۵ مگابایت است'}), 400

    try:
        text, pages = extract_text_from_pdf(data)
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در خواندن PDF: {e}'}), 400

    if not text:
        return jsonify({
            'success': False,
            'message': 'متنی از PDF استخراج نشد (ممکن است اسکن‌شده یا تصویری باشد)',
            'pages': pages,
            'text': '',
        }), 400

    title = (request.form.get('title') or '').strip()
    category = (request.form.get('category') or 'عمومی').strip() or 'عمومی'
    save_flag = (request.form.get('save') or '').strip().lower() in ('1', 'true', 'yes')

    saved = None
    if save_flag:
        if not title:
            title = filename.rsplit('.', 1)[0].strip() or 'PDF'
        saved = ner.add_faq(title, text, category)
        if not saved.get('success'):
            return jsonify({
                'success': False,
                'message': saved.get('message') or 'ذخیره FAQ ناموفق بود',
                'text': text,
                'pages': pages,
            }), 400

    return jsonify({
        'success': True,
        'text': text,
        'pages': pages,
        'filename': filename,
        'saved': bool(saved and saved.get('success')),
        'faq': saved if saved and saved.get('success') else None,
    })


@app.route('/api/upload-word', methods=['POST'])
def upload_word():
    """
    Upload a Word .docx, extract UTF-8 text (Persian-safe), optionally save as FAQ value.
    """
    from word_extract import extract_text_from_docx

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'فایل Word ارسال نشده'}), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'نام فایل نامعتبر است'}), 400

    filename = f.filename
    if not filename.lower().endswith('.docx'):
        return jsonify({
            'success': False,
            'message': 'فقط فایل .docx مجاز است (فرمت قدیمی .doc پشتیبانی نمی‌شود)',
        }), 400

    data = f.read()
    if not data:
        return jsonify({'success': False, 'message': 'فایل خالی است'}), 400

    if len(data) > 15 * 1024 * 1024:
        return jsonify({'success': False, 'message': 'حجم فایل بیش از ۱۵ مگابایت است'}), 400

    try:
        text, blocks = extract_text_from_docx(data)
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در خواندن Word: {e}'}), 400

    if not text:
        return jsonify({
            'success': False,
            'message': 'متنی از فایل Word استخراج نشد',
            'blocks': blocks,
            'text': '',
        }), 400

    title = (request.form.get('title') or '').strip()
    category = (request.form.get('category') or 'عمومی').strip() or 'عمومی'
    save_flag = (request.form.get('save') or '').strip().lower() in ('1', 'true', 'yes')

    saved = None
    if save_flag:
        if not title:
            title = filename.rsplit('.', 1)[0].strip() or 'Word'
        saved = ner.add_faq(title, text, category)
        if not saved.get('success'):
            return jsonify({
                'success': False,
                'message': saved.get('message') or 'ذخیره FAQ ناموفق بود',
                'text': text,
                'blocks': blocks,
            }), 400

    return jsonify({
        'success': True,
        'text': text,
        'blocks': blocks,
        'filename': filename,
        'saved': bool(saved and saved.get('success')),
        'faq': saved if saved and saved.get('success') else None,
    })


@app.route('/api/upload-image', methods=['POST'])
def upload_image():
    """
    Upload an image, OCR to UTF-8 text (Persian via Tesseract fas+eng), optionally save as FAQ.
    """
    from image_extract import extract_text_from_image

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'فایل تصویر ارسال نشده'}), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'نام فایل نامعتبر است'}), 400

    filename = f.filename
    lower = filename.lower()
    allowed = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.tif', '.tiff')
    if not lower.endswith(allowed):
        return jsonify({
            'success': False,
            'message': 'فرمت تصویر مجاز: png, jpg, jpeg, webp, gif, bmp, tiff',
        }), 400

    data = f.read()
    if not data:
        return jsonify({'success': False, 'message': 'فایل خالی است'}), 400

    if len(data) > 15 * 1024 * 1024:
        return jsonify({'success': False, 'message': 'حجم فایل بیش از ۱۵ مگابایت است'}), 400

    try:
        text, lang = extract_text_from_image(data)
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در OCR: {e}'}), 400

    if not text:
        return jsonify({
            'success': False,
            'message': 'متنی از تصویر استخراج نشد',
            'lang': lang,
            'text': '',
        }), 400

    title = (request.form.get('title') or '').strip()
    category = (request.form.get('category') or 'عمومی').strip() or 'عمومی'
    save_flag = (request.form.get('save') or '').strip().lower() in ('1', 'true', 'yes')

    saved = None
    if save_flag:
        if not title:
            title = filename.rsplit('.', 1)[0].strip() or 'Image'
        saved = ner.add_faq(title, text, category)
        if not saved.get('success'):
            return jsonify({
                'success': False,
                'message': saved.get('message') or 'ذخیره FAQ ناموفق بود',
                'text': text,
                'lang': lang,
            }), 400

    return jsonify({
        'success': True,
        'text': text,
        'lang': lang,
        'filename': filename,
        'saved': bool(saved and saved.get('success')),
        'faq': saved if saved and saved.get('success') else None,
    })


@app.route('/api/remove-background', methods=['POST'])
def remove_background_route():
    """Upload an image, remove background, compress, and return PNG and/or WebP."""
    import base64

    from background_remove import DEFAULT_WEBP_QUALITY, process_image, remove_background

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'فایل تصویر ارسال نشده'}), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'نام فایل نامعتبر است'}), 400

    filename = f.filename
    lower = filename.lower()
    allowed = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.tif', '.tiff')
    if not lower.endswith(allowed):
        return jsonify({
            'success': False,
            'message': 'فرمت تصویر مجاز: png, jpg, jpeg, webp, gif, bmp, tiff',
        }), 400

    data = f.read()
    if not data:
        return jsonify({'success': False, 'message': 'فایل خالی است'}), 400

    if len(data) > 15 * 1024 * 1024:
        return jsonify({'success': False, 'message': 'حجم فایل بیش از ۱۵ مگابایت است'}), 400

    output_format = (request.form.get('format') or 'both').strip().lower()
    if output_format not in ('png', 'webp', 'both'):
        return jsonify({
            'success': False,
            'message': 'فرمت خروجی مجاز: png، webp، both',
        }), 400

    try:
        quality = int(request.form.get('quality') or DEFAULT_WEBP_QUALITY)
    except ValueError:
        return jsonify({'success': False, 'message': 'کیفیت WebP باید عدد باشد'}), 400
    quality = max(1, min(100, quality))

    stem = filename.rsplit('.', 1)[0] or 'image'

    try:
        if output_format == 'png':
            png_bytes = remove_background(data)
            return Response(
                png_bytes,
                mimetype='image/png',
                headers={'Content-Disposition': f'attachment; filename="{stem}_nobg.png"'},
            )

        png_bytes, webp_bytes = process_image(data, quality=quality)

        if output_format == 'webp':
            return Response(
                webp_bytes,
                mimetype='image/webp',
                headers={'Content-Disposition': f'attachment; filename="{stem}_nobg.webp"'},
            )

        return jsonify({
            'success': True,
            'filename': filename,
            'quality': quality,
            'png': {
                'filename': f'{stem}_nobg.png',
                'size': len(png_bytes),
                'data': base64.b64encode(png_bytes).decode('ascii'),
            },
            'webp': {
                'filename': f'{stem}_nobg.webp',
                'size': len(webp_bytes),
                'data': base64.b64encode(webp_bytes).decode('ascii'),
            },
        })
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در پردازش تصویر: {e}'}), 400


@app.route('/api/cv/rate', methods=['POST'])
def cv_rate():
    """Compare a CV JSON payload against job KPI criteria and return 0-100 rank."""
    from cv_rate import rate_cv

    body = request.get_json(silent=True) or {}
    cv_payload = body.get('cv')
    job_kpi = body.get('job_kpi') or body.get('kpi')

    if cv_payload is None:
        return jsonify({'success': False, 'message': 'داده رزومه (cv) ارسال نشده'}), 400
    if not job_kpi:
        return jsonify({'success': False, 'message': 'معیارهای شغلی (job_kpi) ارسال نشده'}), 400

    try:
        result = rate_cv(cv_payload, job_kpi)
        return jsonify(result)
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در ارزیابی رزومه: {e}'}), 400


@app.route('/api/sales/predict', methods=['POST'])
def sales_predict_route():
    """Analyse sales JSON and forecast revenue/orders by month, staff, product."""
    from sales_predict import predict_sales

    body = request.get_json(silent=True) or {}
    sales_payload = body.get('sales') or body.get('data') or body
    horizon = (body.get('horizon') or '3months').strip().lower()
    if horizon not in ('1month', '3months', '1year', 'auto'):
        horizon = '3months'

    if not sales_payload:
        return jsonify({'success': False, 'message': 'داده فروش (sales) ارسال نشده'}), 400

    try:
        result = predict_sales(sales_payload, horizon=horizon)
        return jsonify(result)
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در پیش‌بینی فروش: {e}'}), 400


@app.route('/api/transcribe/progress', methods=['GET'])
def transcribe_progress():
    """Live Whisper model download / transcription progress for the voice page."""
    try:
        from audio_transcribe import get_download_progress, get_model_status, _progress_percent
    except ImportError:
        return jsonify({
            'success': False,
            'phase': 'error',
            'message': 'کتابخانه faster-whisper نصب نیست. اجرا کنید: pip install faster-whisper pydub',
            'model': {'ready': False, 'phase': 'error'},
        }), 500

    try:
        p = get_download_progress()
        status = get_model_status()
    except Exception as e:
        return jsonify({
            'success': False,
            'phase': 'error',
            'message': str(e),
            'model': {'ready': False, 'phase': 'error'},
        }), 500

    downloaded = int(status.get('downloaded') or p.get('downloaded') or 0)
    total = int(status.get('total') or p.get('total') or status.get('expected_bytes') or 0)

    return jsonify({
        'success': True,
        'phase': status.get('phase') or p.get('phase') or 'idle',
        'downloaded': downloaded,
        'total': total,
        'percent': _progress_percent(downloaded, total),
        'message': status.get('message') or p.get('message') or '',
        'model': status,
    })


@app.route('/api/transcribe/model', methods=['GET'])
def transcribe_model_status():
    """Whisper model name, size, and download readiness."""
    try:
        from audio_transcribe import get_model_status
        return jsonify({'success': True, **get_model_status()})
    except ImportError:
        return jsonify({
            'success': False,
            'ready': False,
            'phase': 'error',
            'message': 'کتابخانه faster-whisper نصب نیست. اجرا کنید: pip install faster-whisper pydub',
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'ready': False,
            'phase': 'error',
            'message': str(e),
        }), 500


@app.route('/api/transcribe/model/download', methods=['POST'])
def transcribe_model_download():
    try:
        from audio_transcribe import start_model_download
        status = start_model_download()
        return jsonify({'success': True, **status})
    except ImportError:
        return jsonify({
            'success': False,
            'message': 'کتابخانه faster-whisper نصب نیست. اجرا کنید: pip install faster-whisper pydub',
        }), 500
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/transcribe/model/pause', methods=['POST'])
def transcribe_model_pause():
    try:
        from audio_transcribe import pause_model_download
        status = pause_model_download()
        return jsonify({'success': True, **status})
    except ImportError:
        return jsonify({'success': False, 'message': 'کتابخانه faster-whisper نصب نیست'}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/transcribe/model/resume', methods=['POST'])
def transcribe_model_resume():
    try:
        from audio_transcribe import resume_model_download
        status = resume_model_download()
        return jsonify({'success': True, **status})
    except ImportError:
        return jsonify({'success': False, 'message': 'کتابخانه faster-whisper نصب نیست'}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/transcribe', methods=['POST'])
def transcribe_audio():
    """
    Upload an audio file and convert speech to Persian text (UTF-8).
    Optional save=1 stores the transcript as an FAQ value.
    """
    from audio_transcribe import transcribe_audio as do_transcribe

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'فایل صوتی ارسال نشده'}), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'نام فایل نامعتبر است'}), 400

    filename = f.filename
    lower = filename.lower()
    allowed = ('.wav', '.wave', '.mp3', '.m4a', '.ogg', '.flac', '.webm', '.mp4', '.aac', '.wma')
    if not lower.endswith(allowed):
        return jsonify({
            'success': False,
            'message': 'فرمت صوتی مجاز: wav, mp3, m4a, ogg, flac, webm',
        }), 400

    data = f.read()
    if not data:
        return jsonify({'success': False, 'message': 'فایل خالی است'}), 400

    if len(data) > 40 * 1024 * 1024:
        return jsonify({'success': False, 'message': 'حجم فایل بیش از ۴۰ مگابایت است'}), 400

    try:
        from audio_transcribe import DEFAULT_MODEL_SIZE, DEFAULT_TRANSCRIBE_MODE, _normalize_transcribe_mode
        quality_mode = _normalize_transcribe_mode(
            request.form.get('quality') or request.form.get('quality_mode') or DEFAULT_TRANSCRIBE_MODE
        )
        result = do_transcribe(
            data,
            filename=filename,
            model_size=DEFAULT_MODEL_SIZE,
            quality_mode=quality_mode,
        )
    except RuntimeError as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطا در تبدیل صوت به متن: {e}'}), 400

    text = (result.get('text') or '').strip()
    if not text:
        return jsonify({
            'success': False,
            'message': 'متنی از فایل صوتی استخراج نشد',
            'text': '',
            'duration': result.get('duration'),
        }), 400

    title = (request.form.get('title') or '').strip()
    category = (request.form.get('category') or 'عمومی').strip() or 'عمومی'
    save_flag = (request.form.get('save') or '').strip().lower() in ('1', 'true', 'yes')

    saved = None
    if save_flag:
        if not title:
            title = filename.rsplit('.', 1)[0].strip() or 'صوت'
        saved = ner.add_faq(title, text, category)
        if not saved.get('success'):
            return jsonify({
                'success': False,
                'message': saved.get('message') or 'ذخیره FAQ ناموفق بود',
                'text': text,
                'duration': result.get('duration'),
            }), 400

    return jsonify({
        'success': True,
        'text': text,
        'language': result.get('language') or 'fa',
        'duration': result.get('duration'),
        'segments': result.get('segments') or [],
        'quality_mode': result.get('quality_mode') or quality_mode,
        'filename': filename,
        'saved': bool(saved and saved.get('success')),
        'faq': saved if saved and saved.get('success') else None,
    })


# --- Production: serve Vite build (npm run build → dist/) ---
from pathlib import Path
from flask import send_from_directory

_DIST = Path(__file__).resolve().parent / 'dist'


@app.route('/', defaults={'spa_path': ''})
@app.route('/<path:spa_path>')
def serve_spa(spa_path):
    """Serve React SPA in production; API routes under /api/ take precedence."""
    if spa_path.startswith('api/') or spa_path.startswith('api'):
        return jsonify({'success': False, 'message': 'Not found'}), 404
    if not _DIST.is_dir():
        return jsonify({
            'status': 'ok',
            'message': 'Python NER API is running. Run npm run build to serve the UI.',
        })
    if spa_path:
        target = _DIST / spa_path
        if target.is_file():
            return send_from_directory(_DIST, spa_path)
    return send_from_directory(_DIST, 'index.html')


if __name__ == '__main__':
    print("\nPython NER API — PDF + Word + Image OCR + Voice + Excel backup")
    print("http://localhost:5002/\n")
    # threaded=True so /api/transcribe/progress can be polled during download
    app.run(debug=True, port=5002, use_reloader=False, threaded=True)
