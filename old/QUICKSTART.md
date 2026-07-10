# Quick Start Guide

Get up and running with the NER-Based Q&A System in under 2 minutes.

## ⚡ Fastest Start (30 seconds)

```bash
# No installation needed!
cd /Users/pirooznia/Documents/claude
python3 ner_qa_system_lite.py
```

Done! You'll see the system answering 10 different salary questions.

---

## 📋 What You Just Did

The system demonstrated how to:
- ✅ Extract job titles from questions
- ✅ Identify salary-related keywords
- ✅ Match questions to a dataset
- ✅ Generate answers in multiple styles
- ✅ Handle different question phrasings

---

## 🎯 Try It Yourself

### Modify the Demo to Answer Your Questions

Edit `ner_qa_system_lite.py` and change the `test_questions` list:

```python
test_questions = [
    "What is the engineer salary?",      # ← Keep this
    "What is a doctor's monthly pay?",   # ← Or add your own
    # Add more questions here...
]
```

Then run:
```bash
python3 ner_qa_system_lite.py
```

### Interactive Mode

Uncomment these lines at the bottom of `ner_qa_system_lite.py`:

```python
# system = InteractiveQASystem()
# system.run()
```

Change to:

```python
system = InteractiveQASystem()
system.run()
```

Then run:
```bash
python3 ner_qa_system_lite.py
```

Now you can ask questions interactively!

---

## 📊 Customize Your Data

### Add a New Job

Open `ner_qa_system_lite.py`, find the `FAQDataset` class and add:

```python
"pilot": {
    "job_title": "Pilot",
    "salary": "18000",
    "currency": "USD",
    "period": "per month",
    "fact": "The salary of a pilot is $18000 per month",
    "aliases": ["pilot", "pilots", "airplane pilot"],
},
```

Run the demo - now it will answer questions about pilots!

### Add New Salary Keywords

Find this line:
```python
self.salary_keywords = [
    "salary", "wage", "income", "earn", "make", "pay", "compensation", "hourly", "monthly",
]
```

Add your keyword:
```python
self.salary_keywords = [
    "salary", "wage", "income", "earn", "make", "pay", "compensation", "hourly", "monthly", "paycheck",  # ← Added
]
```

---

## 🔧 Common Tasks

### See All Available Jobs
```python
from ner_qa_system_lite import LiteNERQuestionAnswerer

answerer = LiteNERQuestionAnswerer()
print(answerer.get_dataset_summary())
```

Output:
```
📊 Available Salary Information:
==================================================
• Engineer: $10000 USD per month
• Nurse: $5000 USD per month
...
```

### Answer One Question
```python
from ner_qa_system_lite import LiteNERQuestionAnswerer

answerer = LiteNERQuestionAnswerer()
answer = answerer.answer_question("What is engineer salary?")
print(answer)
```

Output:
```
The salary of an engineer is $10000 per month
```

### Get Alternative Answers
```python
from ner_qa_system_lite import LiteNERQuestionAnswerer

answerer = LiteNERQuestionAnswerer()
variations = answerer.provide_variation_responses("engineer")
for var in variations:
    print(f"- {var}")
```

Output:
```
- According to our records, a Engineer earns $10000 USD monthly.
- A Engineer makes about $10000 a month.
- $10000/month
- The monthly compensation for a Engineer is $10000 USD.
- Engineers typically earn $10000 per month.
```

### See What Was Extracted from a Question
```python
from ner_qa_system_lite import LiteNERQuestionAnswerer

answerer = LiteNERQuestionAnswerer()
job, keywords = answerer.extract_entities("How much is engineer salary?")
print(f"Job: {job}")
print(f"Keywords: {keywords}")
```

Output:
```
Job: engineer
Keywords: ['salary']
```

---

## 🚀 Next Steps

1. **Run Examples**
   ```bash
   python3 example_usage.py
   ```

2. **Read Full Documentation**
   - [README.md](README.md) - Features and architecture
   - [SETUP_GUIDE.md](SETUP_GUIDE.md) - Detailed customization

3. **Deploy as API**
   See Flask example in SETUP_GUIDE.md

4. **Integrate with Your Project**
   ```python
   from ner_qa_system_lite import LiteNERQuestionAnswerer
   
   answerer = LiteNERQuestionAnswerer()
   # Use it in your app!
   ```

---

## 💡 What Questions Does It Understand?

The system handles variations like:

```
All these questions are answered the same way:

"What is the engineer salary?"
"How much does an engineer earn?"
"Tell me the salary of an engineer"
"Engineer salary?"
"What do engineers make per month?"
"Engineer compensation?"
"How much is engineer's salary?"
```

---

## 🐛 Troubleshooting

### "I didn't understand which profession..."
You probably forgot to include the job name. Try:
```bash
python3
from ner_qa_system_lite import LiteNERQuestionAnswerer
answerer = LiteNERQuestionAnswerer()
answerer.answer_question("What is nurse salary?")  # Include job name!
```

### "I can only answer questions about salaries..."
You forgot to include a salary keyword. Use words like: salary, wage, income, earn, pay, compensation

Try: "What is engineer salary?" instead of "Tell me about engineer"

### "I don't have information about..."
The job isn't in the dataset. Add it! See "Customize Your Data" section above.

---

## 📝 Summary

You now know how to:

✅ Run the system
✅ Ask questions
✅ Get answers in multiple styles
✅ Add new jobs to the dataset
✅ Add new keywords
✅ Use it as a module in your code
✅ Troubleshoot issues

**Want to dive deeper?** Check out [README.md](README.md) and [SETUP_GUIDE.md](SETUP_GUIDE.md)

Happy coding! 🎉
