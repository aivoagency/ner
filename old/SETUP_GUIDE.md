# NER-Based Q&A System - Setup Guide

## Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Download Spacy Model
```bash
python -m spacy download en_core_web_sm
```

### 3. Verify Installation
```bash
python ner_qa_system.py
```

You should see the demo output with test questions and answers.

---

## How It Works

### Key Components

#### 1. **FAQDataset Class**
Stores the knowledge base with job salary information. Each entry contains:
- Job title
- Salary amount
- Currency
- Time period
- Full fact statement

#### 2. **NERQuestionAnswerer Class**
Core logic that:
- Extracts entities (job titles and salary keywords) from questions
- Matches extracted entities with the dataset
- Generates answers in multiple styles

#### 3. **InteractiveQASystem Class**
Provides an interactive interface for asking questions

---

## Usage

### Mode 1: Run Demo (Automatic Testing)
```bash
python ner_qa_system.py
```
Tests predefined questions and shows how the system responds.

### Mode 2: Interactive Mode
Uncomment the last 2 lines in the script:
```python
# system = InteractiveQASystem()
# system.run()
```

Then run:
```bash
python ner_qa_system.py
```

---

## Example Questions the System Handles

The system understands different phrasings of the same question:

| Question Variations | Extracted Entities |
|---|---|
| "What is the engineer salary?" | Job: engineer, Keyword: salary |
| "How much does an engineer earn?" | Job: engineer, Keyword: earn |
| "Tell me the salary of an engineer" | Job: engineer, Keyword: salary |
| "Engineer compensation?" | Job: engineer, Keyword: compensation |

---

## Dataset Information

### Current Jobs in Database (10 FAQs)
1. **Engineer** - $10,000/month
2. **Nurse** - $5,000/month
3. **Driver** - $12,000/month
4. **Doctor** - $15,000/month
5. **Teacher** - $4,000/month
6. **Manager** - $8,000/month
7. **Designer** - $6,000/month
8. **Developer** - $11,000/month
9. **Accountant** - $5,500/month
10. **Chef** - $4,500/month

---

## Customizing the System

### Add New Job Entries

Edit the `FAQDataset.__init__()` method:

```python
"your_job": {
    "job_title": "Your Job Title",
    "salary": "5000",
    "currency": "USD",
    "period": "per month",
    "fact": "The salary of a your_job is $5000 per month",
},
```

### Add New Keywords

Modify the keyword lists in `NERQuestionAnswerer.__init__()`:

```python
# For salary-related words
self.salary_keywords = [
    "salary", "wage", "income", "your_keyword", ...
]

# For question markers
self.question_keywords = [
    "what", "how much", "your_keyword", ...
]
```

### Customize Response Styles

Edit the `provide_variation_responses()` method to add more response styles:

```python
variations = {
    "formal": [...],
    "casual": [...],
    "brief": [...],
    "technical": [  # Add new style
        f"Position: {job_title} | Monthly: ${salary}",
    ],
}
```

---

## How NER Extraction Works

### Step 1: Entity Recognition
The system searches for:
- **Job entities**: Keywords matching keys in the dataset
- **Salary entities**: Keywords indicating a salary question

### Step 2: Matching
Once entities are extracted, the system:
- Matches the job to the dataset
- Verifies it's a salary-related question
- Retrieves the appropriate answer

### Step 3: Response Generation
Multiple response formats are generated:
- Formal (structured response)
- Casual (conversational)
- Brief (quick answer)

---

## Response Examples

For the question: **"What is the engineer salary?"**

**Formal:**
- "According to our records, an Engineer earns $10000 USD monthly."

**Casual:**
- "An Engineer makes about $10000 a month."

**Brief:**
- "$10000/month"

---

## System Output Example

```
❓ Q: What is the engineer salary?
✅ A: The salary of an engineer is $10000 per month
📍 Entities - Jobs: ['engineer'], Keywords: ['salary']

📝 Other ways to answer:
   1. According to our records, an Engineer earns $10000 USD monthly.
   2. An Engineer makes about $10000 a month.
   3. $10000/month
```

---

## Extending Functionality

### Add Language Support
Modify entity extraction to support multiple languages by adding translations.

### Add More Question Types
Extend `is_salary_question()` to handle:
- Benefits questions
- Experience requirements
- Job descriptions

### Database Integration
Replace `FAQDataset` with a database query system (SQLite, PostgreSQL, etc.)

### API Integration
Wrap the system in a Flask/FastAPI web service for remote queries.

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'spacy'"
```bash
pip install spacy
python -m spacy download en_core_web_sm
```

### System not recognizing job title
- Check spelling in the dataset
- Add the job key to `FAQDataset.facts`
- Ensure the question contains the exact job key (case-insensitive)

### Getting "I don't have information" response
- Verify the job is in the dataset
- Check if the job key matches exactly
- Add the job to the dataset if missing

---

## License & Notes

This is a demonstration system for NER-based Q&A. For production use:
- Add proper error handling
- Implement logging
- Add authentication if serving via API
- Use a proper database backend
