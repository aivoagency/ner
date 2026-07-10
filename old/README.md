# NER-Based Salary Q&A System

A Named Entity Recognition (NER) based Python application that answers questions about job salaries in different ways. The system understands various phrasings of the same question and responds with accurate information from a pre-built dataset.

## Features

✅ **NER-based Entity Extraction** - Identifies jobs and salary-related keywords  
✅ **Multiple Question Phrasings** - Understands different ways of asking the same question  
✅ **Dataset-driven** - Easy to customize with your own data  
✅ **Multiple Response Styles** - Formal, casual, and brief answers  
✅ **Interactive & Demo Modes** - Use interactively or run automated tests  
✅ **Lightweight Option** - Full-featured version with minimal dependencies

---

## Quick Start

### Option 1: Lightweight Version (No External Dependencies)

Perfect for quick setup and testing:

```bash
# No installation needed!
python ner_qa_system_lite.py
```

This version uses pattern matching and requires no external libraries.

### Option 2: Full NER Version (spaCy)

For advanced NLP features:

```bash
# Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Run
python ner_qa_system.py
```

---

## How It Works

### 1. User Asks a Question
```
"What is the engineer salary?"
```

### 2. System Extracts Entities
- **Job Entity**: "engineer"
- **Salary Keywords**: ["salary"]

### 3. Dataset Lookup
System finds matching job in dataset:
```
engineer: {
  salary: $10000,
  period: per month,
  fact: "The salary of an engineer is $10000 per month"
}
```

### 4. Response Generation
Returns answer in multiple styles:
- Formal: "According to our records, an Engineer earns $10000 USD monthly."
- Casual: "An Engineer makes about $10000 a month."
- Brief: "$10000/month"

---

## Dataset (10 FAQs)

| Job | Salary | Period |
|---|---|---|
| Engineer | $10,000 | per month |
| Nurse | $5,000 | per month |
| Driver | $12,000 | per month |
| Doctor | $15,000 | per month |
| Teacher | $4,000 | per month |
| Manager | $8,000 | per month |
| Designer | $6,000 | per month |
| Developer | $11,000 | per month |
| Accountant | $5,500 | per month |
| Chef | $4,500 | per month |

---

## Usage

### Demo Mode (Automatic)
```bash
python ner_qa_system_lite.py
```

Output:
```
❓ Q: What is the engineer salary?
✅ A: The salary of an engineer is $10000 per month
📍 Entities - Job: engineer, Keywords: ['salary']

📝 Alternative responses:
   1. According to our records, an Engineer earns $10000 USD monthly.
   2. An Engineer makes about $10000 a month.
   3. $10000/month
```

### Interactive Mode

Uncomment the last 2 lines in either script:

```python
system = InteractiveQASystem()
system.run()
```

Then run:
```bash
python ner_qa_system_lite.py
```

Example interaction:
```
❓ Your question: How much does a nurse earn?
✅ Answer: The average salary of a nurse is $5000 per month

📝 Alternative responses:
   1. According to our records, a Nurse earns $5000 USD monthly.
   2. A Nurse makes about $5000 a month.
   3. $5000/month
```

---

## Example Questions Handled

The system understands variations in:

### Same Question, Different Phrasings
```
"What is the engineer salary?"
"How much does an engineer earn?"
"Tell me the salary of an engineer"
"Engineer compensation?"
"What do engineers make per month?"
"Engineer salary?"
```

All map to the same answer:
```
✅ The salary of an engineer is $10000 per month
```

---

## File Structure

```
📦 Project
├── ner_qa_system.py          # Full version with spaCy NER
├── ner_qa_system_lite.py     # Lightweight version (no dependencies)
├── requirements.txt          # Python dependencies
├── README.md                 # This file
└── SETUP_GUIDE.md           # Detailed setup and customization
```

---

## Comparison: Full vs Lite

| Feature | Full (spaCy) | Lite |
|---|---|---|
| Dependencies | spaCy | None |
| Setup Time | 2-3 min | <1 min |
| NER Accuracy | High (ML-based) | Good (pattern-based) |
| Speed | Standard | Very fast |
| Learning | Better for learning NLP | Better for quick prototyping |
| Customization | Advanced | Easy |
| Alias Support | Yes | Yes |

**Recommendation:**
- **Use Lite** if you want to get started immediately
- **Use Full** if you want to extend with advanced NLP features

---

## Customization

### Add New Jobs

Edit `FAQDataset` in the script:

```python
"electrician": {
    "job_title": "Electrician",
    "salary": "8500",
    "currency": "USD",
    "period": "per month",
    "fact": "The salary of an electrician is $8500 per month",
    "aliases": ["electrician", "electricians"],  # (lite version only)
},
```

### Add New Salary Keywords

In the `__init__` method:

```python
self.salary_keywords = [
    "salary", "wage", "income", "earn", "make",
    "pay", "compensation", "payment",  # Add new words
]
```

### Add Response Styles

Edit `provide_variation_responses()`:

```python
variations = [
    # Formal
    f"According to our records, a {title} earns ${salary} USD monthly.",
    # Casual
    f"A {title} makes about ${salary} a month.",
    # Funny
    f"A {title} gets ${salary} if they're lucky! 💸",
]
```

---

## Advanced Usage

### Use as a Module

```python
from ner_qa_system_lite import LiteNERQuestionAnswerer

answerer = LiteNERQuestionAnswerer()

# Answer a question
answer = answerer.answer_question("What is engineer salary?")
print(answer)  # "The salary of an engineer is $10000 per month"

# Get all variations
variations = answerer.provide_variation_responses("engineer")
print(variations)

# Get dataset summary
print(answerer.get_dataset_summary())
```

### Integrate with Web Framework

**Flask Example:**
```python
from flask import Flask, request, jsonify
from ner_qa_system_lite import LiteNERQuestionAnswerer

app = Flask(__name__)
answerer = LiteNERQuestionAnswerer()

@app.route('/ask', methods=['POST'])
def ask():
    question = request.json.get('question')
    answer = answerer.answer_question(question)
    return jsonify({'answer': answer})

if __name__ == '__main__':
    app.run()
```

**Test it:**
```bash
curl -X POST http://localhost:5000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the engineer salary?"}'
```

---

## System Architecture

```
┌─────────────────────────────────────────┐
│         User Question                    │
│  "What is the engineer salary?"         │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│    Entity Extraction                     │
│  - Find job: "engineer"                 │
│  - Find keywords: ["salary"]            │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│    Validation                            │
│  - Is salary question? YES              │
│  - Job in dataset? YES                  │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│    Dataset Lookup                        │
│  - Retrieve engineer record             │
│  - Get salary: $10000                   │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│    Response Generation                   │
│  - Primary: Fact statement              │
│  - Variations: Formal, casual, brief    │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│         Answer                           │
│  "The salary of an engineer is          │
│   $10000 per month"                     │
└─────────────────────────────────────────┘
```

---

## Example Output

### Demo Run
```
$ python ner_qa_system_lite.py

========== NER-Based Q&A System - Demo ==========

📊 Available Salary Information:
==================================================
• Accountant: $5500 USD per month
• Chef: $4500 USD per month
• Designer: $6000 USD per month
• Developer: $11000 USD per month
• Doctor: $15000 USD per month
• Driver: $12000 USD per month
• Engineer: $10000 USD per month
• Manager: $8000 USD per month
• Nurse: $5000 USD per month
• Teacher: $4000 USD per month

========== Testing Various Question Phrasings ==========

❓ Q: What is the engineer salary?
✅ A: The salary of an engineer is $10000 per month
📍 Entities - Job: engineer, Keywords: ['salary']

❓ Q: How much does a nurse earn?
✅ A: The average salary of a nurse is $5000 per month
📍 Entities - Job: nurse, Keywords: ['earn']

❓ Q: Tell me the salary of an engineer
✅ A: The salary of an engineer is $10000 per month
📍 Entities - Job: engineer, Keywords: ['salary']
```

---

## Troubleshooting

### "I didn't understand which profession..."
**Cause**: Job not found in question  
**Solution**: Ensure job name is in the question or add aliases

### "I can only answer questions about salaries..."
**Cause**: No salary keywords detected  
**Solution**: Include salary-related words (salary, wage, income, etc.)

### "I don't have information about..."
**Cause**: Job not in dataset  
**Solution**: Add the job to `FAQDataset`

---

## FAQ

**Q: How do I add more jobs?**  
A: Edit the `facts` dictionary in `FAQDataset.__init__()` and add new entries.

**Q: Can I use this with a database?**  
A: Yes! Replace `FAQDataset` with database queries.

**Q: How do I deploy this as an API?**  
A: Wrap it with Flask/FastAPI (example in Advanced Usage section).

**Q: Does it work with other languages?**  
A: The lite version can. Add translations to the dataset and modify keywords.

**Q: Can I improve the accuracy?**  
A: The full spaCy version has better entity recognition. Use that for complex data.

---

## Learning Resources

- [spaCy Documentation](https://spacy.io/)
- [Named Entity Recognition](https://en.wikipedia.org/wiki/Named-entity_recognition)
- [Python Pattern Matching](https://docs.python.org/3/whatsnew/3.10.html#structural-pattern-matching)

---

## License

This project is open source and available for educational use.

---

## Support

For issues or questions:
1. Check the SETUP_GUIDE.md for detailed information
2. Review the example code in the scripts
3. Test with the demo mode first
4. Check the Troubleshooting section

---

## Next Steps

1. **Run the demo**: `python ner_qa_system_lite.py`
2. **Try interactive mode**: Uncomment the last 2 lines
3. **Customize the dataset**: Add your own jobs and salaries
4. **Integrate with your app**: Use as a module or API

Happy querying! 🚀
