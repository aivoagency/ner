"""
Named Entity Recognition based Q&A System
Answers questions based on a dataset using NER to recognize entities
"""

import spacy
import re
from typing import Dict, List, Tuple, Optional

# Load spacy model (download: python -m spacy download en_core_web_sm)
nlp = spacy.load("en_core_web_sm")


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
            },
            "nurse": {
                "job_title": "Nurse",
                "salary": "5000",
                "currency": "USD",
                "period": "per month",
                "fact": "The average salary of a nurse is $5000 per month",
            },
            "driver": {
                "job_title": "Driver",
                "salary": "12000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a driver is $12000 per month",
            },
            "doctor": {
                "job_title": "Doctor",
                "salary": "15000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a doctor is $15000 per month",
            },
            "teacher": {
                "job_title": "Teacher",
                "salary": "4000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a teacher is $4000 per month",
            },
            "manager": {
                "job_title": "Manager",
                "salary": "8000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a manager is $8000 per month",
            },
            "designer": {
                "job_title": "Designer",
                "salary": "6000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a designer is $6000 per month",
            },
            "developer": {
                "job_title": "Developer",
                "salary": "11000",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a developer is $11000 per month",
            },
            "accountant": {
                "job_title": "Accountant",
                "salary": "5500",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of an accountant is $5500 per month",
            },
            "chef": {
                "job_title": "Chef",
                "salary": "4500",
                "currency": "USD",
                "period": "per month",
                "fact": "The salary of a chef is $4500 per month",
            },
        }

    def get_all_jobs(self) -> List[str]:
        """Return list of all job titles in dataset"""
        return list(self.facts.keys())

    def get_fact(self, job_key: str) -> Optional[Dict[str, str]]:
        """Get fact for a specific job"""
        return self.facts.get(job_key.lower())


class NERQuestionAnswerer:
    """Q&A system using Named Entity Recognition"""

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
        ]
        self.question_keywords = [
            "what",
            "how much",
            "how many",
            "what is",
            "what are",
            "tell me",
            "give me",
            "show me",
        ]

    def extract_entities(self, text: str) -> Tuple[List[str], List[str]]:
        """Extract job titles and salary keywords using NER"""
        doc = nlp(text.lower())

        # Extract mentioned job titles
        jobs_mentioned = []
        for job in self.dataset.get_all_jobs():
            if job in text.lower():
                jobs_mentioned.append(job)

        # Extract salary-related keywords
        salary_mentioned = []
        for keyword in self.salary_keywords:
            if keyword in text.lower():
                salary_mentioned.append(keyword)

        return jobs_mentioned, salary_mentioned

    def is_salary_question(self, text: str) -> bool:
        """Check if the question is about salary"""
        _, salary_keywords_found = self.extract_entities(text)
        return len(salary_keywords_found) > 0

    def answer_question(self, question: str) -> str:
        """
        Answer a question based on the dataset and NER extraction

        Args:
            question: User's question in natural language

        Returns:
            Answer from the dataset or a default response
        """
        jobs, salary_keywords = self.extract_entities(question)

        # Check if it's a salary question
        if not self.is_salary_question(question):
            return "I can only answer questions about salaries. Please ask about salary information."

        # If no job mentioned, ask for clarification
        if not jobs:
            return "I didn't understand which profession you're asking about. Please specify a job title (e.g., engineer, nurse, driver, doctor, teacher, etc.)"

        # Get the first mentioned job
        job_key = jobs[0]
        fact = self.dataset.get_fact(job_key)

        if fact:
            return f"{fact['fact']}"
        else:
            return f"I don't have information about {job_key} salary in my dataset."

    def provide_variation_responses(self, job_key: str, variation_type: str = "all") -> List[str]:
        """
        Generate different response variations for the same answer

        Args:
            job_key: Job title key from dataset
            variation_type: 'formal', 'casual', 'brief', or 'all'

        Returns:
            List of response variations
        """
        fact = self.dataset.get_fact(job_key)
        if not fact:
            return []

        job_title = fact["job_title"]
        salary = fact["salary"]
        currency = fact["currency"]

        variations = {
            "formal": [
                f"According to our records, a {job_title} earns ${salary} USD monthly.",
                f"The professional salary for a {job_title} position is ${salary} per month.",
                f"A {job_title}'s monthly compensation is ${salary} {currency}.",
            ],
            "casual": [
                f"A {job_title} makes about ${salary} a month.",
                f"So, a {job_title} gets around ${salary} per month.",
                f"{job_title}s typically earn ${salary} monthly.",
            ],
            "brief": [
                f"${salary}/month",
                f"{job_title}: ${salary}/month",
                f"${salary} {currency} per month",
            ],
        }

        if variation_type == "all":
            return (
                variations["formal"]
                + variations["casual"]
                + variations["brief"]
            )
        return variations.get(variation_type, variations["formal"])

    def get_dataset_summary(self) -> str:
        """Return summary of all data in dataset"""
        summary = "📊 Available Salary Information:\n"
        summary += "=" * 50 + "\n"
        for job_key in sorted(self.dataset.get_all_jobs()):
            fact = self.dataset.get_fact(job_key)
            if fact:
                summary += f"• {fact['job_title']}: ${fact['salary']} {fact['currency']} {fact['period']}\n"
        return summary


class InteractiveQASystem:
    """Interactive Q&A interface"""

    def __init__(self):
        self.answerer = NERQuestionAnswerer()

    def run(self):
        """Start interactive Q&A session"""
        print("\n" + "=" * 60)
        print("🤖 NER-Based Salary Q&A System")
        print("=" * 60)
        print(self.answerer.get_dataset_summary())
        print("\nType 'quit' to exit, 'help' for commands, 'list' to see all data")
        print("-" * 60 + "\n")

        while True:
            question = input("❓ Your question: ").strip()

            if not question:
                continue

            if question.lower() == "quit":
                print("\n👋 Goodbye!")
                break

            if question.lower() == "help":
                self.show_help()
                continue

            if question.lower() == "list":
                print(self.answerer.get_dataset_summary())
                continue

            # Answer the question
            answer = self.answerer.answer_question(question)
            print(f"\n✅ Answer: {answer}\n")

            # Show variations
            jobs, _ = self.answerer.extract_entities(question)
            if jobs:
                print("📝 Other ways to answer:")
                variations = self.answerer.provide_variation_responses(
                    jobs[0], "all"
                )
                for i, var in enumerate(variations[:3], 1):
                    print(f"   {i}. {var}")
                print()

    def show_help(self):
        """Show help information"""
        print(
            """
Help Commands:
- Type a question about salary (e.g., "What is engineer salary?")
- 'list' - Show all available salary information
- 'help' - Show this help message
- 'quit' - Exit the program

Example Questions:
- "What is the salary of an engineer?"
- "How much does a nurse earn?"
- "Tell me the driver's salary"
- "What's a doctor's monthly income?"
        """
        )


def demonstrate_system():
    """Demonstrate the system with example questions"""
    print("\n" + "=" * 60)
    print("🤖 NER-Based Salary Q&A System - Demo")
    print("=" * 60)

    answerer = NERQuestionAnswerer()

    print(answerer.get_dataset_summary())

    # Example questions with different phrasings
    test_questions = [
        "What is the engineer salary?",
        "How much does an engineer earn?",
        "Tell me the salary of an engineer",
        "What is the nurse's income?",
        "How much is the salary of a driver?",
        "What do drivers earn per month?",
        "Engineer salary?",
        "Doctor compensation?",
        "How much do teachers make?",
        "Is there information about managers?",
    ]

    print("\n" + "=" * 60)
    print("Testing Various Question Phrasings")
    print("=" * 60 + "\n")

    for question in test_questions:
        print(f"❓ Q: {question}")
        answer = answerer.answer_question(question)
        print(f"✅ A: {answer}")

        # Show entities extracted
        jobs, keywords = answerer.extract_entities(question)
        print(f"📍 Entities - Jobs: {jobs}, Keywords: {keywords}\n")


if __name__ == "__main__":
    # Run demo
    demonstrate_system()

    # Uncomment below to run interactive mode
    # system = InteractiveQASystem()
    # system.run()
