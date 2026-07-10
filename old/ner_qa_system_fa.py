"""
سیستم تشخیص موجودیت نام (NER) برای FAQ با پایگاه داده فارسی
Persian NER Q&A System with SQLite Database
"""

from database_fa import FAQDatabaseFA
from typing import Tuple, List, Optional


class NERSystemFA:
    """سیستم NER فارسی که از پایگاه داده SQLite استفاده می‌کند"""

    def __init__(self, db_path: str = 'faq_system_fa.db'):
        self.db = FAQDatabaseFA(db_path)
        self.salary_keywords = [
            'حقوق', 'دستمزد', 'درآمد', 'کسب', 'پول', 'پرداخت',
            'مزایا', 'ماهانه', 'چقدر', 'کتاب', 'دریافت'
        ]

    def extract_entities(self, text: str) -> Tuple[Optional[str], List[str]]:
        """استخراج حرفه و کلیدواژه‌های حقوق"""
        text_lower = text.lower()
        found_job = None
        found_keywords = []

        # جستجو برای حرفه در پایگاه داده
        faqs = self.db.get_all_faqs()
        for faq in faqs:
            for alias in faq.get('aliases', []):
                if alias in text_lower:
                    found_job = faq['job_key']
                    break
            if found_job:
                break

        # جستجو برای کلیدواژه‌های حقوق
        for keyword in self.salary_keywords:
            if keyword in text_lower:
                found_keywords.append(keyword)

        return found_job, found_keywords

    def is_salary_question(self, text: str) -> bool:
        """بررسی اینکه سؤال درباره‌ی حقوق است"""
        _, keywords = self.extract_entities(text)
        return len(keywords) > 0

    def answer_question(self, question: str) -> str:
        """پاسخ به سؤال بر اساس پایگاه داده"""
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
        """افزودن FAQ به پایگاه داده"""
        job_key = job_title.lower().replace(' ', '_')
        return self.db.add_faq(job_key, job_title, salary, currency, period)

    def delete_faq(self, faq_id: int):
        """حذف FAQ از پایگاه داده"""
        return self.db.delete_faq(faq_id)

    def update_faq(self, faq_id: int, job_title: str, salary: int,
                   currency: str, period: str):
        """بروزرسانی FAQ"""
        return self.db.update_faq(faq_id, job_title, salary, currency, period)

    def get_all_faqs(self) -> List[dict]:
        """دریافت تمام FAQ ها"""
        return self.db.get_all_faqs()

    def get_stats(self) -> dict:
        """دریافت آمار پایگاه داده"""
        return self.db.get_stats()

    def provide_variation_responses(self, job_key: str) -> List[str]:
        """تولید پاسخ‌های جایگزین"""
        faq = self.db.get_faq(job_key)
        if not faq:
            return []

        title = faq['jobTitle']
        salary = faq['salary']
        currency = faq['currency']
        period = faq['period']

        return [
            f'بر اساس اطلاعات ما، {title} ماهیانه {salary} {currency} درآمد دارد.',
            f'{title} تقریباً {salary} {currency} در ماه درآمد دارد.',
            f'{salary} {currency}/{period.split()[-1]}',
            f'جبران خدمات ماهانه برای {title} {salary} {currency} است.',
            f'معمولاً {title}ها {salary} {currency} در ماه درآمد دارند.',
        ]


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🗄️ سیستم NER فارسی با پایگاه داده SQLite")
    print("="*60)

    # راه‌اندازی سیستم
    ner = NERSystemFA()

    # نمایش آمار
    print("\n📊 آمار پایگاه داده:")
    stats = ner.get_stats()
    print(f"   کل FAQ‌ها: {stats['total_faqs']}")
    print(f"   کل حقوق: {stats['total_salary']:,} تومان")
    print(f"   میانگین حقوق: {stats['average_salary']:,} تومان")
    print(f"   کل سؤالات: {stats['total_questions']}")
    print(f"   نرخ موفقیت: {stats['success_rate']}%")

    # آزمایش سؤالات
    print("\n❓ آزمایش سؤالات:")
    test_questions = [
        'حقوق مهندس چقدر است؟',
        'پرستار چند تومان درآمد دارد؟',
        'برنامه‌نویس ماهانه چقدر کسب می‌کند؟',
        'حقوق پزشک؟',
    ]

    for question in test_questions:
        answer = ner.answer_question(question)
        print(f"\nس: {question}")
        print(f"ج: {answer}")

    # نمایش آمار نهایی
    print("\n📊 آمار نهایی:")
    stats = ner.get_stats()
    print(f"   کل سؤالات در تاریخچه: {stats['total_questions']}")
    print(f"   سؤالات موفق: {stats['successful_answers']}")
    print(f"   نرخ موفقیت: {stats['success_rate']}%")

    # نمایش تمام FAQ ها
    print("\n📋 تمام FAQ های در پایگاه داده:")
    faqs = ner.get_all_faqs()
    for faq in faqs:
        print(f"   {faq['jobTitle']}: {faq['salary']} {faq['currency']}")

    print("\n✅ سیستم NER فارسی آماده است!")
    print("="*60 + "\n")
