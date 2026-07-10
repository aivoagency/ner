"""
Lightweight NER Q&A System (No External Dependencies)
Uses pattern matching and keyword extraction instead of spacy
"""

import re
from typing import Dict, List, Tuple, Optional


class FAQDataset:
    """Dataset of facts and FAQs"""

    def __init__(self):
        self.facts: Dict[str, Dict[str, str]] = {
            "engineer": {
                "job_title": "Engineer",
                "salary": "10000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of an engineer is $10000 per month",
                "aliases": ["engineer", "engineers"],
            },
            "nurse": {
                "job_title": "Nurse",
                "salary": "5000",
                "currency": "USD",
                "period": "per month",
                "fact": "The average salary of a nurse is $5000 per month",
                "aliases": ["nurse", "nurses"],
            },
            "driver": {
                "job_title": "Driver",
                "salary": "12000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a driver is $12000 per month",
                "aliases": ["driver", "drivers"],
            },
            "doctor": {
                "job_title": "Doctor",
                "salary": "15000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a doctor is $15000 per month",
                "aliases": ["doctor", "doctors", "physician"],
            },
            "teacher": {
                "job_title": "Teacher",
                "salary": "4000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a teacher is $4000 per month",
                "aliases": ["teacher", "teachers", "instructor"],
            },
            "manager": {
                "job_title": "Manager",
                "salary": "8000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a manager is $8000 per month",
                "aliases": ["manager", "managers"],
            },
            "designer": {
                "job_title": "Designer",
                "salary": "6000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a designer is $6000 per month",
                "aliases": ["designer", "designers", "ux designer", "graphic designer"],
            },
            "developer": {
                "job_title": "Developer",
                "salary": "11000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a developer is $11000 per month",
                "aliases": ["developer", "developers", "programmer", "coder"],
            },
            "accountant": {
                "job_title": "Accountant",
                "salary": "5500",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of an accountant is $5500 per month",
                "aliases": ["accountant", "accountants"],
            },
            "chef": {
                "job_title": "Chef",
                "salary": "4500",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a chef is $4500 per month",
                "aliases": ["chef", "chefs", "cook"],
            },
        }

    def get_all_jobs(self) -> List[str]:
        return list(self.facts.keys())

    def get_fact(self, job_key: str) -> Optional[Dict[str, str]]:
        return self.facts.get(job_key.lower())

    def find_job_by_alias(self, text: str) -> Optional[str]:
        """Find job key by searching through aliases"""
        text_lower = text.lower()
        for job_key, job_data in self.facts.items():
            for alias in job_data.get("aliases", []):
                if alias in text_lower:
                    return job_key
        return None


class LiteNERQuestionAnswerer:
    """Lightweight Q&A system using pattern matching"""

    def __init__(self):
        self.dataset = FAQDataset()
        self.salary_keywords = [
            "salary",
            "wage",
            "income",
            "earn",
            "make",
            "pay",
            "compensation",
            "hourly",
            "monthly",
        ]

    def extract_entities(self, text: str) -> Tuple[Optional[str], List[str]]:
        """Extract job and salary keywords using pattern matching"""
        text_lower = text.lower()

        # Find job
        job_found = self.dataset.find_job_by_alias(text)

        # Find salary keywords
        salary_found = []
        for keyword in self.salary_keywords:
            if keyword in text_lower:
                salary_found.append(keyword)

        return job_found, salary_found

    def is_salary_question(self, text: str) -> bool:
        """Check if question is about salary"""
        _, salary_keywords = self.extract_entities(text)
        return len(salary_keywords) > 0

    def answer_question(self, question: str) -> str:
        """Answer a question based on entity extraction"""
        job, salary_keywords = self.extract_entities(question)

        if not self.is_salary_question(question):
            return "I can only answer questions about salaries. Please ask about salary information."

        if not job:
            return "I didn't understand which profession you're asking about. Try: engineer, nurse, driver, doctor, teacher, manager, designer, developer, accountant, or chef."

        fact = self.dataset.get_fact(job)
        return fact["fact"] if fact else f"I don't have information about {job}."

    def provide_variation_responses(self, job_key: str) -> List[str]:
        """Generate response variations"""
        fact = self.dataset.get_fact(job_key)
        if not fact:
            return []

        title = fact["job_title"]
        salary = fact["salary"]
        currency = fact["currency"]

        return [
            f"According to our records, a {title} earns ${salary} {currency} monthly.",
            f"A {title} makes about ${salary} a month.",
            f"${salary}/month",
            f"The monthly compensation for a {title} is ${salary} {currency}.",
            f"{title}s typically earn ${salary} per month.",
        ]

    def get_dataset_summary(self) -> str:
        """Return summary of dataset"""
        summary = "📊 Available Salary Information:\n"
        summary += "=" * 50 + "\n"
        for job_key in sorted(self.dataset.get_all_jobs()):
            fact = self.dataset.get_fact(job_key)
            if fact:
                summary += f"• {fact['job_title']}: ${fact['salary']} {fact['currency']} {fact['period']}\n"
        return summary


class InteractiveQASystem:
    """Interactive interface"""

    def __init__(self):
        self.answerer = LiteNERQuestionAnswerer()

    def run(self):
        """Start interactive session"""
        print("\n" + "=" * 60)
        print("🤖 Lightweight NER-Based Q&A System")
        print("=" * 60)
        print(self.answerer.get_dataset_summary())
        print("\nCommands: 'quit', 'help', 'list'")
        print("-" * 60 + "\n")

        while True:
            question = input("❓ Your question: ").strip()

            if not question:
                continue

            if question.lower() == "quit":
                print("\n👋 Goodbye!")
                break

            if question.lower() == "help":
                self._show_help()
                continue

            if question.lower() == "list":
                print(self.answerer.get_dataset_summary())
                continue

            answer = self.answerer.answer_question(question)
            print(f"\n✅ Answer: {answer}\n")

            job, _ = self.answerer.extract_entities(question)
            if job:
                print("📝 Alternative responses:")
                variations = self.answerer.provide_variation_responses(job)
                for i, var in enumerate(variations[:3], 1):
                    print(f"   {i}. {var}")
                print()

    def _show_help(self):
        print(
            """
Examples of questions the system understands:
- "What is the engineer salary?"
- "How much does a nurse earn?"
- "Tell me the driver's salary"
- "What's a doctor's monthly income?"
- "Engineer compensation?"
- "Show me manager salary"

Available jobs: engineer, nurse, driver, doctor, teacher,
manager, designer, developer, accountant, chef
        """
        )


def demonstrate_system():
    """Demonstrate the system"""
    print("\n" + "=" * 60)
    print("🤖 Lightweight NER-Based Q&A System - Demo")
    print("=" * 60)

    answerer = LiteNERQuestionAnswerer()
    print(answerer.get_dataset_summary())

    test_questions = [
        "What is the engineer salary?",
        "How much does a nurse earn?",
        "Tell me the salary of an engineer",
        "What is the nurse's income?",
        "How much is the salary of a driver?",
        "What do doctors earn?",
        "Engineer compensation?",
        "Show me teacher salary",
        "How much do developers make?",
        "Tell me about manager pay",
    ]

    print("\n" + "=" * 60)
    print("Testing Various Question Phrasings")
    print("=" * 60 + "\n")

    for question in test_questions:
        print(f"❓ Q: {question}")
        answer = answerer.answer_question(question)
        print(f"✅ A: {answer}")

        job, keywords = answerer.extract_entities(question)
        print(f"📍 Entities - Job: {job}, Keywords: {keywords}\n")


if __name__ == "__main__":
    # Run demo
    demonstrate_system()

    # Uncomment to run interactive mode
    # system = InteractiveQASystem()
    # system.run()
