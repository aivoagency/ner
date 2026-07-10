"""
FAQ database — title (label only) + value (NER match + answer)
"""

import sqlite3
import json
import re
import uuid
from typing import List, Dict, Optional
from pathlib import Path

DB_PATH = Path(__file__).parent / 'faq_system_fa.db'


def slugify(text: str) -> str:
    text = text.strip().lower().replace('ي', 'ی').replace('ك', 'ک')
    text = re.sub(r'\s+', '_', text)
    text = re.sub(r'[^\w\u0600-\u06FF_]+', '', text, flags=re.UNICODE)
    return text[:80] or str(uuid.uuid4())[:8]


class FAQDatabaseFA:
    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self.init_database()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='faqs'")
        if cursor.fetchone():
            cursor.execute('PRAGMA table_info(faqs)')
            cols = {row[1] for row in cursor.fetchall()}
            # Migrate any previous schema to title+value
            if 'value' not in cols:
                cursor.execute('ALTER TABLE faqs RENAME TO faqs_legacy_prev')
                print('⚠️  Previous FAQ table renamed to faqs_legacy_prev')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                faq_key TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                value TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'عمومی',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('PRAGMA table_info(faqs)')
        faq_cols = {row[1] for row in cursor.fetchall()}
        if 'category' not in faq_cols:
            cursor.execute(
                "ALTER TABLE faqs ADD COLUMN category TEXT NOT NULL DEFAULT 'عمومی'"
            )
            print('✅ Added category column to faqs')

        # Backfill sample categories for known titles (idempotent)
        backfill = [
            ('ساعات کاری', 'منابع انسانی'),
            ('مرخصی', 'منابع انسانی'),
            ('دورکاری', 'منابع انسانی'),
            ('پشتیبانی فنی', 'فنی'),
            ('فراموشی رمز', 'فنی'),
        ]
        for title, cat in backfill:
            cursor.execute(
                "UPDATE faqs SET category = ? WHERE title = ? AND (category IS NULL OR category = '' OR category = 'عمومی')",
                (cat, title),
            )

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT,
                faq_key TEXT,
                success BOOLEAN DEFAULT TRUE,
                asked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('PRAGMA table_info(questions)')
        qcols = {row[1] for row in cursor.fetchall()}
        if 'job_key' in qcols and 'faq_key' not in qcols:
            try:
                cursor.execute('ALTER TABLE questions ADD COLUMN faq_key TEXT')
            except sqlite3.OperationalError:
                pass

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                faq_key TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_faq_key ON faqs(faq_key)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_faq_category ON faqs(category)')
        cursor.execute(
            'CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, created_at)'
        )

        conn.commit()
        conn.close()

        if self.count_faqs() == 0:
            self.load_default_faqs()

    def _row_to_faq(self, row) -> Dict:
        keys = row.keys()
        return {
            'id': row['id'],
            'faq_key': row['faq_key'],
            'title': row['title'],
            'value': row['value'],
            'category': row['category'] if 'category' in keys else 'عمومی',
        }

    def load_default_faqs(self):
        defaults = [
            {
                'title': 'ساعات کاری',
                'value': 'ساعات کاری معمولاً شنبه تا چهارشنبه از ۹ صبح تا ۵ عصر است.',
                'category': 'منابع انسانی',
            },
            {
                'title': 'مرخصی',
                'value': 'از پنل درخواست‌ها نوع مرخصی و تاریخ را ثبت کنید. پس از تأیید مدیر، وضعیت تأیید می‌شود.',
                'category': 'منابع انسانی',
            },
            {
                'title': 'پشتیبانی فنی',
                'value': 'تیکت در سامانه پشتیبانی ثبت کنید یا به support@example.com ایمیل بزنید.',
                'category': 'فنی',
            },
            {
                'title': 'فراموشی رمز',
                'value': 'در صفحه ورود روی فراموشی رمز کلیک کنید؛ لینک بازیابی به ایمیل سازمانی ارسال می‌شود.',
                'category': 'فنی',
            },
            {
                'title': 'دورکاری',
                'value': 'دورکاری با هماهنگی مدیر مستقیم و طبق آیین‌نامه سازمان انجام می‌شود.',
                'category': 'منابع انسانی',
            },
        ]
        for item in defaults:
            self.add_faq(title=item['title'], value=item['value'], category=item['category'])
        print(f'✅ Loaded {len(defaults)} FAQs (title + value + category)')

    def add_faq(
        self,
        title: str,
        value: str,
        category: str = 'عمومی',
        faq_key: Optional[str] = None,
    ) -> Dict:
        title = title.strip()
        value = value.strip()
        category = (category or 'عمومی').strip() or 'عمومی'
        if not title or not value:
            return {'success': False, 'message': 'عنوان و مقدار الزامی است'}

        key = faq_key or slugify(title)
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO faqs (faq_key, title, value, category) VALUES (?, ?, ?, ?)',
                (key, title, value, category),
            )
            conn.commit()
            return {
                'success': True,
                'id': cursor.lastrowid,
                'faq_key': key,
                'title': title,
                'value': value,
                'category': category,
            }
        except sqlite3.IntegrityError:
            return {'success': False, 'message': f'FAQ با کلید «{key}» از قبل وجود دارد'}
        finally:
            conn.close()

    def get_faq(self, faq_key: str) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM faqs WHERE faq_key = ?', (faq_key,))
        row = cursor.fetchone()
        conn.close()
        return self._row_to_faq(row) if row else None

    def get_all_faqs(self, category: Optional[str] = None) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        if category and category.strip():
            cursor.execute(
                'SELECT * FROM faqs WHERE category = ? ORDER BY id DESC',
                (category.strip(),),
            )
        else:
            cursor.execute('SELECT * FROM faqs ORDER BY id DESC')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_faq(row) for row in rows]

    def get_categories(self) -> List[str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''
            SELECT DISTINCT category FROM faqs
            WHERE category IS NOT NULL AND TRIM(category) != ''
            ORDER BY category
            '''
        )
        rows = cursor.fetchall()
        conn.close()
        return [row['category'] for row in rows]

    def update_faq(
        self,
        faq_id: int,
        title: str,
        value: str,
        category: str = 'عمومی',
    ) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM faqs WHERE id = ?', (faq_id,))
        if not cursor.fetchone():
            conn.close()
            return {'success': False, 'message': 'FAQ یافت نشد'}
        cursor.execute(
            '''
            UPDATE faqs
            SET title = ?, value = ?, category = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            ''',
            (title.strip(), value.strip(), (category or 'عمومی').strip() or 'عمومی', faq_id),
        )
        conn.commit()
        conn.close()
        return {'success': True, 'id': faq_id}

    def delete_faq(self, faq_id: int) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM faqs WHERE id = ?', (faq_id,))
        conn.commit()
        conn.close()
        return {'success': True, 'message': f'FAQ {faq_id} حذف شد'}

    def count_faqs(self) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM faqs')
        count = cursor.fetchone()['count']
        conn.close()
        return count

    def get_stats(self) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as total FROM faqs')
        total = cursor.fetchone()['total']
        cursor.execute('SELECT COUNT(*) as total_questions FROM questions')
        total_questions = cursor.fetchone()['total_questions']
        cursor.execute(
            'SELECT SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful FROM questions'
        )
        successful = cursor.fetchone()['successful'] or 0
        success_rate = (successful / total_questions * 100) if total_questions else 0
        conn.close()
        return {
            'total_faqs': total,
            'total_questions': total_questions,
            'successful_answers': successful,
            'success_rate': round(success_rate, 2),
        }

    def log_question(
        self,
        question: str,
        answer: str,
        faq_key: Optional[str] = None,
        success: bool = True,
    ):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('PRAGMA table_info(questions)')
        cols = {row[1] for row in cursor.fetchall()}
        if 'faq_key' in cols:
            cursor.execute(
                'INSERT INTO questions (question, answer, faq_key, success) VALUES (?, ?, ?, ?)',
                (question, answer, faq_key, success),
            )
        else:
            cursor.execute(
                'INSERT INTO questions (question, answer, job_key, success) VALUES (?, ?, ?, ?)',
                (question, answer, faq_key, success),
            )
        conn.commit()
        conn.close()

    def get_question_history(self, limit: int = 50) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM questions ORDER BY asked_at DESC LIMIT ?',
            (limit,),
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def create_conversation(self, title: str = 'گفتگوی جدید') -> Dict:
        conv_id = str(uuid.uuid4())
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO conversations (id, title) VALUES (?, ?)',
            (conv_id, title[:120]),
        )
        conn.commit()
        cursor.execute('SELECT * FROM conversations WHERE id = ?', (conv_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row)

    def list_conversations(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM conversations ORDER BY updated_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_conversation(self, conversation_id: str) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM conversations WHERE id = ?', (conversation_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def delete_conversation(self, conversation_id: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))
        cursor.execute('DELETE FROM conversations WHERE id = ?', (conversation_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    def get_messages(self, conversation_id: str) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC
            ''',
            (conversation_id,),
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        faq_key: Optional[str] = None,
    ) -> Dict:
        msg_id = str(uuid.uuid4())
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''
            INSERT INTO messages (id, conversation_id, role, content, faq_key)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (msg_id, conversation_id, role, content, faq_key),
        )
        cursor.execute(
            'UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?',
            (conversation_id,),
        )
        cursor.execute('SELECT title FROM conversations WHERE id = ?', (conversation_id,))
        row = cursor.fetchone()
        if row and row['title'] == 'گفتگوی جدید' and role == 'user':
            cursor.execute(
                'UPDATE conversations SET title = ? WHERE id = ?',
                (content[:60], conversation_id),
            )
        conn.commit()
        cursor.execute('SELECT * FROM messages WHERE id = ?', (msg_id,))
        msg = dict(cursor.fetchone())
        conn.close()
        return msg
