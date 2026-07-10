"""
سیستم پایگاه داده SQLite برای سیستم Q&A مبتنی بر NER
Persian FAQ System Database
"""

import sqlite3
import json
from typing import List, Dict, Optional
from pathlib import Path

DB_PATH = Path(__file__).parent / 'faq_system_fa.db'


class FAQDatabaseFA:
    """مدیریت پایگاه داده SQLite برای FAQ"""

    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self.init_database()

    def get_connection(self):
        """دریافت اتصال به پایگاه داده"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        """راه‌اندازی طرح پایگاه داده"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # جدول FAQ
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_key TEXT UNIQUE NOT NULL,
                job_title TEXT NOT NULL,
                salary INTEGER NOT NULL,
                currency TEXT NOT NULL DEFAULT 'تومان',
                period TEXT NOT NULL DEFAULT 'در ماه',
                fact TEXT NOT NULL,
                aliases TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # جدول سؤالات
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT,
                job_key TEXT,
                success BOOLEAN DEFAULT TRUE,
                asked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ایجاد ایندکس
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_key ON faqs(job_key)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_title ON faqs(job_title)')

        conn.commit()
        conn.close()

        # بارگذاری FAQ های پیش‌فرض
        if self.count_faqs() == 0:
            self.load_default_faqs()

    def load_default_faqs(self):
        """بارگذاری FAQ های پیش‌فرض (فارسی)"""
        default_faqs = [
            ('مهندس', 'مهندس', 10000, 'تومان', 'در ماه',
             'حقوق مهندس ۱۰۰۰۰ تومان در ماه است',
             json.dumps(['مهندس', 'مهندسان'])),
            ('پرستار', 'پرستار', 5000, 'تومان', 'در ماه',
             'میانگین حقوق پرستار ۵۰۰۰ تومان در ماه است',
             json.dumps(['پرستار', 'پرستاران'])),
            ('راننده', 'راننده', 12000, 'تومان', 'در ماه',
             'حقوق راننده ۱۲۰۰۰ تومان در ماه است',
             json.dumps(['راننده', 'رانندگان'])),
            ('پزشک', 'پزشک', 15000, 'تومان', 'در ماه',
             'حقوق پزشک ۱۵۰۰۰ تومان در ماه است',
             json.dumps(['پزشک', 'پزشکان', 'دکتر'])),
            ('معلم', 'معلم', 4000, 'تومان', 'در ماه',
             'حقوق معلم ۴۰۰۰ تومان در ماه است',
             json.dumps(['معلم', 'معلمان', 'استاد'])),
            ('مدیر', 'مدیر', 8000, 'تومان', 'در ماه',
             'حقوق مدیر ۸۰۰۰ تومان در ماه است',
             json.dumps(['مدیر', 'مدیران'])),
            ('طراح', 'طراح', 6000, 'تومان', 'در ماه',
             'حقوق طراح ۶۰۰۰ تومان در ماه است',
             json.dumps(['طراح', 'طراحان', 'طراح گرافیک'])),
            ('برنامه_نویس', 'برنامه‌نویس', 11000, 'تومان', 'در ماه',
             'حقوق برنامه‌نویس ۱۱۰۰۰ تومان در ماه است',
             json.dumps(['برنامه_نویس', 'برنامه‌نویسان', 'کدنویس'])),
            ('حسابدار', 'حسابدار', 5500, 'تومان', 'در ماه',
             'حقوق حسابدار ۵۵۰۰ تومان در ماه است',
             json.dumps(['حسابدار', 'حسابداران'])),
            ('سرآشپز', 'سرآشپز', 4500, 'تومان', 'در ماه',
             'حقوق سرآشپز ۴۵۰۰ تومان در ماه است',
             json.dumps(['سرآشپز', 'آشپز'])),
        ]

        conn = self.get_connection()
        cursor = conn.cursor()

        for faq in default_faqs:
            cursor.execute('''
                INSERT INTO faqs (job_key, job_title, salary, currency, period, fact, aliases)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', faq)

        conn.commit()
        conn.close()

        print(f"✅ بارگذاری {len(default_faqs)} FAQ به پایگاه داده")

    def add_faq(self, job_key: str, job_title: str, salary: int,
                currency: str = 'تومان', period: str = 'در ماه',
                aliases: Optional[List[str]] = None) -> Dict:
        """افزودن FAQ جدید"""
        if aliases is None:
            aliases = [job_key, job_key + 's']

        fact = f'حقوق {job_key.replace("_", " ")} {salary} {currency} {period} است'

        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO faqs (job_key, job_title, salary, currency, period, fact, aliases)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (job_key, job_title, salary, currency, period, fact, json.dumps(aliases)))

            conn.commit()
            faq_id = cursor.lastrowid

            return {
                'id': faq_id,
                'job_key': job_key,
                'job_title': job_title,
                'salary': salary,
                'currency': currency,
                'period': period,
                'fact': fact,
                'aliases': aliases,
                'success': True
            }
        except sqlite3.IntegrityError:
            return {
                'success': False,
                'message': f'{job_key} از قبل موجود است'
            }
        finally:
            conn.close()

    def get_faq(self, job_key: str) -> Optional[Dict]:
        """دریافت یک FAQ"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM faqs WHERE job_key = ?', (job_key.lower(),))
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row['id'],
                'job_key': row['job_key'],
                'jobTitle': row['job_title'],
                'job_title': row['job_title'],
                'salary': str(row['salary']),
                'currency': row['currency'],
                'period': row['period'],
                'fact': row['fact'],
                'aliases': json.loads(row['aliases'])
            }
        return None

    def get_all_faqs(self) -> List[Dict]:
        """دریافت تمام FAQ ها"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM faqs ORDER BY job_title')
        rows = cursor.fetchall()
        conn.close()

        faqs = []
        for i, row in enumerate(rows, 1):
            faqs.append({
                'id': row['id'],
                'job': row['job_key'],
                'job_key': row['job_key'],
                'jobTitle': row['job_title'],
                'job_title': row['job_title'],
                'salary': str(row['salary']),
                'currency': row['currency'],
                'period': row['period'],
                'fact': row['fact'],
                'aliases': json.loads(row['aliases'])
            })

        return faqs

    def update_faq(self, faq_id: int, job_title: str, salary: int,
                   currency: str = 'تومان', period: str = 'در ماه') -> Dict:
        """بروزرسانی FAQ"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT job_key FROM faqs WHERE id = ?', (faq_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return {'success': False, 'message': 'FAQ یافت نشد'}

        job_key = row['job_key']
        fact = f'حقوق {job_key.replace("_", " ")} {salary} {currency} {period} است'

        cursor.execute('''
            UPDATE faqs
            SET job_title = ?, salary = ?, currency = ?, period = ?, fact = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (job_title, salary, currency, period, fact, faq_id))

        conn.commit()
        conn.close()

        return {
            'success': True,
            'id': faq_id,
            'job_title': job_title,
            'salary': salary,
            'currency': currency,
            'period': period
        }

    def delete_faq(self, faq_id: int) -> Dict:
        """حذف FAQ"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM faqs WHERE id = ?', (faq_id,))
        conn.commit()
        conn.close()

        return {'success': True, 'message': f'FAQ {faq_id} حذف شد'}

    def count_faqs(self) -> int:
        """تعداد کل FAQ ها"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) as count FROM faqs')
        count = cursor.fetchone()['count']
        conn.close()

        return count

    def get_stats(self) -> Dict:
        """دریافت آمار"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) as total FROM faqs')
        total = cursor.fetchone()['total']

        cursor.execute('SELECT SUM(salary) as total_salary FROM faqs')
        total_salary = cursor.fetchone()['total_salary'] or 0

        avg_salary = total_salary // total if total > 0 else 0

        cursor.execute('SELECT COUNT(*) as total_questions FROM questions')
        total_questions = cursor.fetchone()['total_questions']

        cursor.execute('SELECT SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful FROM questions')
        successful = cursor.fetchone()['successful'] or 0

        success_rate = (successful / total_questions * 100) if total_questions > 0 else 0

        conn.close()

        return {
            'total_faqs': total,
            'total_salary': total_salary,
            'average_salary': avg_salary,
            'total_questions': total_questions,
            'successful_answers': successful,
            'success_rate': round(success_rate, 2)
        }

    def log_question(self, question: str, answer: str, job_key: Optional[str] = None, success: bool = True):
        """ثبت سؤال برای تجزیه و تحلیل"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO questions (question, answer, job_key, success)
            VALUES (?, ?, ?, ?)
        ''', (question, answer, job_key, success))

        conn.commit()
        conn.close()

    def get_question_history(self, limit: int = 50) -> List[Dict]:
        """دریافت تاریخچه سؤالات"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM questions
            ORDER BY asked_at DESC
            LIMIT ?
        ''', (limit,))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def clear_all_data(self):
        """پاک کردن تمام داده ها"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM questions')
        cursor.execute('DELETE FROM faqs')

        conn.commit()
        conn.close()

        print("✅ تمام داده ها پاک شدند")


# نمونه استفاده
if __name__ == '__main__':
    print("\n" + "="*60)
    print("🗄️ سیستم FAQ با پایگاه داده SQLite (فارسی)")
    print("="*60)

    db = FAQDatabaseFA()

    # نمایش آمار
    stats = db.get_stats()
    print("\n📊 آمار پایگاه داده:")
    print(f"   کل FAQ‌ها: {stats['total_faqs']}")
    print(f"   کل حقوق: {stats['total_salary']:,}")
    print(f"   میانگین حقوق: {stats['average_salary']:,}")

    # نمایش نمونه FAQ ها
    print("\n📋 نمونه FAQ ها:")
    faqs = db.get_all_faqs()[:3]
    for faq in faqs:
        print(f"   {faq['jobTitle']}: {faq['salary']} {faq['currency']}")

    print("\n✅ پایگاه داده فارسی آماده است!")
    print("="*60 + "\n")
