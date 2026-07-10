"""
SQLite Database Layer for NER FAQ System
Handles all database operations for FAQs
"""

import sqlite3
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path

DB_PATH = Path(__file__).parent / 'faq_system.db'


class FAQDatabase:
    """SQLite database manager for FAQs"""

    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self.init_database()

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        """Initialize database schema"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Create FAQs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_key TEXT UNIQUE NOT NULL,
                job_title TEXT NOT NULL,
                salary INTEGER NOT NULL,
                currency TEXT NOT NULL DEFAULT 'USD',
                period TEXT NOT NULL DEFAULT 'per month',
                fact TEXT NOT NULL,
                aliases TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create questions table (for analytics)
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

        # Create index for faster queries
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_key ON faqs(job_key)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_title ON faqs(job_title)')

        conn.commit()
        conn.close()

        # Load default FAQs if empty
        if self.count_faqs() == 0:
            self.load_default_faqs()

    def load_default_faqs(self):
        """Load default FAQs into database"""
        default_faqs = [
            ('engineer', 'Engineer', 10000, 'USD', 'per month',
             'The salary of an engineer is $10000 per month',
             json.dumps(['engineer', 'engineers'])),
            ('nurse', 'Nurse', 5000, 'USD', 'per month',
             'The average salary of a nurse is $5000 per month',
             json.dumps(['nurse', 'nurses'])),
            ('driver', 'Driver', 12000, 'USD', 'per month',
             'The salary of a driver is $12000 per month',
             json.dumps(['driver', 'drivers'])),
            ('doctor', 'Doctor', 15000, 'USD', 'per month',
             'The salary of a doctor is $15000 per month',
             json.dumps(['doctor', 'doctors', 'physician'])),
            ('teacher', 'Teacher', 4000, 'USD', 'per month',
             'The salary of a teacher is $4000 per month',
             json.dumps(['teacher', 'teachers', 'instructor'])),
            ('manager', 'Manager', 8000, 'USD', 'per month',
             'The salary of a manager is $8000 per month',
             json.dumps(['manager', 'managers'])),
            ('designer', 'Designer', 6000, 'USD', 'per month',
             'The salary of a designer is $6000 per month',
             json.dumps(['designer', 'designers', 'ux designer'])),
            ('developer', 'Developer', 11000, 'USD', 'per month',
             'The salary of a developer is $11000 per month',
             json.dumps(['developer', 'developers', 'programmer', 'coder'])),
            ('accountant', 'Accountant', 5500, 'USD', 'per month',
             'The salary of an accountant is $5500 per month',
             json.dumps(['accountant', 'accountants'])),
            ('chef', 'Chef', 4500, 'USD', 'per month',
             'The salary of a chef is $4500 per month',
             json.dumps(['chef', 'chefs', 'cook'])),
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

        print(f"✅ Loaded {len(default_faqs)} default FAQs into database")

    def add_faq(self, job_key: str, job_title: str, salary: int,
                currency: str = 'USD', period: str = 'per month',
                aliases: Optional[List[str]] = None) -> Dict:
        """Add a new FAQ to database"""
        if aliases is None:
            aliases = [job_key, job_key + 's']

        fact = f'The salary of a {job_key.replace("_", " ")} is ${salary} {currency} {period}'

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
                'message': f'FAQ for {job_key} already exists'
            }
        finally:
            conn.close()

    def get_faq(self, job_key: str) -> Optional[Dict]:
        """Get a single FAQ by job key"""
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
        """Get all FAQs from database"""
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
                   currency: str = 'USD', period: str = 'per month') -> Dict:
        """Update an existing FAQ"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Get the job_key first
        cursor.execute('SELECT job_key FROM faqs WHERE id = ?', (faq_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return {'success': False, 'message': 'FAQ not found'}

        job_key = row['job_key']
        fact = f'The salary of a {job_key.replace("_", " ")} is ${salary} {currency} {period}'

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
        """Delete an FAQ from database"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM faqs WHERE id = ?', (faq_id,))
        conn.commit()
        conn.close()

        return {'success': True, 'message': f'FAQ {faq_id} deleted'}

    def count_faqs(self) -> int:
        """Count total FAQs in database"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) as count FROM faqs')
        count = cursor.fetchone()['count']
        conn.close()

        return count

    def get_stats(self) -> Dict:
        """Get FAQ statistics"""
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
        """Log a asked question for analytics"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO questions (question, answer, job_key, success)
            VALUES (?, ?, ?, ?)
        ''', (question, answer, job_key, success))

        conn.commit()
        conn.close()

    def get_question_history(self, limit: int = 50) -> List[Dict]:
        """Get recent question history"""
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
        """Clear all data from database (for testing)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM questions')
        cursor.execute('DELETE FROM faqs')

        conn.commit()
        conn.close()

        print("✅ All data cleared from database")


# Initialize global database instance
db = FAQDatabase()


if __name__ == '__main__':
    # Test the database
    print("\n" + "="*60)
    print("SQLite FAQ Database Test")
    print("="*60)

    db_test = FAQDatabase()

    # Show stats
    stats = db_test.get_stats()
    print("\n📊 Database Statistics:")
    print(f"   Total FAQs: {stats['total_faqs']}")
    print(f"   Total Salary: ${stats['total_salary']:,}")
    print(f"   Average Salary: ${stats['average_salary']:,}")

    # Show sample FAQs
    print("\n📋 Sample FAQs from Database:")
    faqs = db_test.get_all_faqs()[:3]
    for faq in faqs:
        print(f"   {faq['jobTitle']}: ${faq['salary']}/{faq['period'].split()[-1]}")

    print("\n✅ Database initialized and ready!")
    print(f"📁 Database file: {DB_PATH}")
    print("="*60 + "\n")
