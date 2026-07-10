"""
NER FAQ: match and answer ONLY from FAQ.value.
title is a UI label (ignored by NER).
Optional category filters which FAQs are searched.
"""

from database_fa import FAQDatabaseFA
from typing import Tuple, List, Optional, Dict


STOP = {
    'و', 'در', 'به', 'از', 'که', 'را', 'با', 'این', 'آن', 'برای', 'یک', 'هم', 'یا',
    'است', 'هست', 'می', 'من', 'ما', 'شما', 'چه', 'چطور', 'چگونه', 'آیا', 'های', 'ها',
}


def normalize(text: str) -> str:
    return text.lower().replace('ي', 'ی').replace('ك', 'ک').strip()


def tokens(text: str) -> List[str]:
    parts = []
    for raw in normalize(text).replace('،', ' ').replace(',', ' ').split():
        t = ''.join(ch for ch in raw if ch.isalnum() or '\u0600' <= ch <= '\u06FF')
        if len(t) > 1 and t not in STOP:
            parts.append(t)
    return parts


class NERSystemFA:
    def __init__(self, db_path: str = 'faq_system_fa.db'):
        self.db = FAQDatabaseFA(db_path)

    def extract_entities(
        self,
        text: str,
        category: Optional[str] = None,
    ) -> Tuple[Optional[str], float]:
        """Match question against FAQ.value only, optionally within a category."""
        q_tokens = set(tokens(text))
        q_norm = normalize(text)
        if not q_tokens and not q_norm:
            return None, 0.0

        best_key = None
        best_score = 0.0
        faqs = self.db.get_all_faqs(category=category)

        for faq in faqs:
            value = faq.get('value') or ''
            v_norm = normalize(value)
            v_tokens = set(tokens(value))
            if not v_norm:
                continue

            score = 0.0
            if q_tokens and v_tokens:
                overlap = q_tokens & v_tokens
                score += len(overlap) * 2.0
                score += len(overlap) / max(len(q_tokens), 1)

            for t in q_tokens:
                if len(t) > 2 and t in v_norm:
                    score += 1.5

            for phrase in v_tokens:
                if len(phrase) > 3 and phrase in q_norm:
                    score += 2.0

            if score > best_score:
                best_score = score
                best_key = faq['faq_key']

        if best_score < 2.0:
            return None, best_score
        return best_key, best_score

    def answer_question(self, question: str, category: Optional[str] = None) -> Dict:
        cat = (category or '').strip() or None
        faq_key, score = self.extract_entities(question, category=cat)

        if not faq_key:
            if cat:
                answer = (
                    f'در دسته «{cat}» پاسخ مرتبطی پیدا نشد. '
                    'سؤال را عوض کنید یا دسته دیگری انتخاب کنید.'
                )
            else:
                answer = 'پاسخ مرتبطی در پایگاه دانش پیدا نشد. سؤال را با کلمات دیگری امتحان کنید.'
            self.db.log_question(question, answer, None, False)
            return {
                'success': False,
                'answer': answer,
                'faq_key': None,
                'faq': None,
                'score': score,
                'category': cat,
            }

        faq = self.db.get_faq(faq_key)
        if not faq:
            answer = 'اطلاعات این مورد در پایگاه دانش نیست.'
            self.db.log_question(question, answer, faq_key, False)
            return {
                'success': False,
                'answer': answer,
                'faq_key': faq_key,
                'faq': None,
                'score': score,
                'category': cat,
            }

        answer = faq['value']
        self.db.log_question(question, answer, faq_key, True)
        return {
            'success': True,
            'answer': answer,
            'faq_key': faq_key,
            'faq': faq,
            'score': score,
            'category': cat,
        }

    def add_faq(self, title: str, value: str, category: str = 'عمومی') -> dict:
        return self.db.add_faq(title, value, category)

    def delete_faq(self, faq_id: int):
        return self.db.delete_faq(faq_id)

    def update_faq(self, faq_id: int, title: str, value: str, category: str = 'عمومی'):
        return self.db.update_faq(faq_id, title, value, category)

    def get_all_faqs(self, category: Optional[str] = None) -> List[dict]:
        return self.db.get_all_faqs(category=category)

    def get_categories(self) -> List[str]:
        return self.db.get_categories()

    def get_stats(self) -> dict:
        return self.db.get_stats()


if __name__ == '__main__':
    ner = NERSystemFA()
    print(ner.answer_question('مرخصی چطور ثبت کنم؟', category='منابع انسانی')['answer'])
