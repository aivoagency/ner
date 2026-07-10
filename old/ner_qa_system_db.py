"""
NER Question Answering System with SQLite Database
Uses database.py for persistent storage
"""

from database import FAQDatabase
from typing import Tuple, List, Optional


class NERSystemWithDB:
    """NER system that uses SQLite database"""

    def __init__(self, db_path: str = 'faq_system.db'):
        self.db = FAQDatabase(db_path)
        self.salary_keywords = [
            'حقوق', 'دستمزد', 'درآمد', 'کسب', 'پول', 'پرداخت',
            'salary', 'wage', 'income', 'earn', 'make', 'pay'
        ]

    def extract_entities(self, text: str) -> Tuple[Optional[str], List[str]]:
        """Extract job and keywords from text"""
        text_lower = text.lower()
        found_job = None
        found_keywords = []

        # Find job from database
        faqs = self.db.get_all_faqs()
        for faq in faqs:
            for alias in faq.get('aliases', []):
                if alias in text_lower:
                    found_job = faq['job_key']
                    break
            if found_job:
                break

        # Find salary keywords
        for keyword in self.salary_keywords:
            if keyword in text_lower:
                found_keywords.append(keyword)

        return found_job, found_keywords

    def is_salary_question(self, text: str) -> bool:
        """Check if question is about salary"""
        _, keywords = self.extract_entities(text)
        return len(keywords) > 0

    def answer_question(self, question: str) -> str:
        """Answer a question based on database"""
        job, keywords = self.extract_entities(question)

        if not self.is_salary_question(question):
            answer = '❌ من فقط می‌توانم به سؤالات مربوط به حقوق پاسخ دهم.'
            self.db.log_question(question, answer, None, False)
            return answer

        if not job:
            available = ', '.join([f['jobTitle'] for f in self.db.get_all_faqs()])
            answer = f'❌ متوجه نشدم کدام حرفه را می‌پرسید. گزینه‌های موجود: {available}'
            self.db.log_question(question, answer, None, False)
            return answer

        faq = self.db.get_faq(job)
        if not faq:
            answer = f'❌ اطلاعات {job} در پایگاه داده ندارم.'
            self.db.log_question(question, answer, job, False)
            return answer

        answer = faq['fact']
        self.db.log_question(question, answer, job, True)
        return answer

    def add_faq(self, job_title: str, salary: int, currency: str = 'تومان',
                period: str = 'در ماه') -> dict:
        """Add FAQ to database"""
        job_key = job_title.lower().replace(' ', '_')
        return self.db.add_faq(job_key, job_title, salary, currency, period)

    def delete_faq(self, faq_id: int):
        """Delete FAQ from database"""
        return self.db.delete_faq(faq_id)

    def update_faq(self, faq_id: int, job_title: str, salary: int,
                   currency: str, period: str):
        """Update FAQ in database"""
        return self.db.update_faq(faq_id, job_title, salary, currency, period)

    def get_all_faqs(self) -> List[dict]:
        """Get all FAQs from database"""
        return self.db.get_all_faqs()

    def get_stats(self) -> dict:
        """Get database statistics"""
        return self.db.get_stats()

    def provide_variation_responses(self, job_key: str) -> List[str]:
        """Get response variations"""
        faq = self.db.get_faq(job_key)
        if not faq:
            return []

        title = faq['jobTitle']
        salary = faq['salary']
        currency = faq['currency']

        return [
            f'بر اساس اطلاعات ما، {title} ماهیانه {salary} {currency} درآمد دارد.',
            f'{title} تقریباً {salary} {currency} در ماه درآمد دارد.',
            f'{salary} {currency}/{faq["period"].split()[-1]}',
            f'جبران خدمات ماهانه برای {title} {salary} {currency} است.',
            f'معمولاً {title}ها {salary} {currency} در ماه درآمد دارند.',
        ]


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🗄️ NER System with SQLite Database")
    print("="*60)

    # Initialize system
    ner = NERSystemWithDB()

    # Show stats
    print("\n📊 Database Statistics:")
    stats = ner.get_stats()
    print(f"   Total FAQs: {stats['total_faqs']}")
    print(f"   Total Salary: {stats['total_salary']:,}")
    print(f"   Average Salary: {stats['average_salary']:,}")
    print(f"   Total Questions Asked: {stats['total_questions']}")
    print(f"   Success Rate: {stats['success_rate']}%")

    # Test questions
    print("\n❓ Testing Questions:")
    test_questions = [
        'حقوق مهندس چقدر است؟',
        'پرستار چند تومان درآمد دارد؟',
        'What is engineer salary?',
        'برنامه‌نویس ماهانه چقدر کسب می‌کند؟',
    ]

    for question in test_questions:
        answer = ner.answer_question(question)
        print(f"\nQ: {question}")
        print(f"A: {answer}")

    # Show final stats
    print("\n📊 Final Statistics:")
    stats = ner.get_stats()
    print(f"   Total Questions in History: {stats['total_questions']}")
    print(f"   Success Rate: {stats['success_rate']}%")

    # Show all FAQs from database
    print("\n📋 All FAQs in Database:")
    faqs = ner.get_all_faqs()
    for faq in faqs[:5]:
        print(f"   {faq['jobTitle']}: {faq['salary']} {faq['currency']}")
    print(f"   ... and {len(faqs) - 5} more")

    print("\n✅ System working with SQLite database!")
    print("="*60 + "\n")
