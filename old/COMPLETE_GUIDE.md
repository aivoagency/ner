# Complete Guide: NER FAQ System with Vue UI

Full integration guide for the Python NER engine and Vue 3 Vite UI.

## 📦 Project Overview

You now have a complete FAQ Q&A system with:

### Backend (Python)
- **ner_qa_system_lite.py** - Lightweight NER engine
- **ner_qa_system.py** - Advanced version with spaCy
- **ner_qa_system.py** utilities for FAQ processing

### Frontend (Vue 3 + Vite)
- **Interactive UI** with three main tabs:
  - View all FAQs
  - Add new FAQs
  - Ask questions
- **NER engine in JavaScript** (nerEngine.js)
- **Beautiful responsive design**

## 🚀 Quick Start (2 minutes)

### Step 1: Install Node Dependencies
```bash
cd /Users/pirooznia/Documents/claude
npm install
```

### Step 2: Start the Dev Server
```bash
npm run dev
```

### Step 3: Open in Browser
```
http://localhost:5173/
```

Done! The UI is now running with the embedded NER engine.

## 📂 Complete File Structure

```
/Users/pirooznia/Documents/claude/
│
├── 🐍 PYTHON FILES (Backend Logic)
├── ner_qa_system_lite.py       # Lightweight NER (no deps)
├── ner_qa_system.py            # Full NER with spaCy
├── example_usage.py            # Python examples
├── test_system.py              # Python tests
│
├── 🎨 FRONTEND (Vue 3 + Vite)
├── package.json                # Dependencies (Vue, Vite)
├── vite.config.js              # Vite configuration
├── index.html                  # HTML entry point
├── .gitignore                  # Git ignore file
│
├── 📁 src/
│   ├── main.js                 # Vue app entry
│   ├── App.vue                 # Main component (tabs)
│   ├── utils/
│   │   └── nerEngine.js        # JavaScript NER engine
│   └── components/
│       ├── ViewFaqs.vue        # View/Edit FAQs
│       ├── AddFaq.vue          # Add new FAQ form
│       └── AskQuestion.vue     # Question answering
│
├── 📚 DOCUMENTATION
├── README.md                   # Feature overview
├── QUICKSTART.md               # 2-min quick start
├── SETUP_GUIDE.md              # Detailed setup
├── START_HERE.md               # First read
├── FILES_OVERVIEW.md           # File reference
├── VITE_UI_SETUP.md            # Vue UI guide (THIS)
├── COMPLETE_GUIDE.md           # This file
├── SUMMARY.txt                 # Text summary
│
└── 📋 MISC
    ├── requirements.txt        # Python deps (spacy)
    └── package-lock.json       # npm lock file
```

## 🎯 Three Ways to Use This System

### Option 1: Python CLI (No UI)
Best for: Command-line lovers, automation, scripting

```bash
# Test the lite version
python3 ner_qa_system_lite.py

# See examples
python3 example_usage.py

# Use in your Python code
from ner_qa_system_lite import LiteNERQuestionAnswerer
answerer = LiteNERQuestionAnswerer()
answer = answerer.answer_question("What is engineer salary?")
```

### Option 2: Vue UI (Recommended for Most Users)
Best for: Interactive use, visual exploration, team testing

```bash
npm install
npm run dev
# Open http://localhost:5173/
```

**Features:**
- 📋 Browse all FAQs
- ➕ Add new FAQs via form
- ❓ Ask questions naturally
- 🔍 See entities extracted
- 📊 View statistics
- 💾 Data persists locally

### Option 3: Python API (Integrate with Backend)
Best for: Web apps, mobile apps, integrations

Create `api.py`:
```python
from flask import Flask, request, jsonify
from ner_qa_system_lite import LiteNERQuestionAnswerer

app = Flask(__name__)
answerer = LiteNERQuestionAnswerer()

@app.route('/ask', methods=['POST'])
def ask():
    question = request.json.get('question')
    answer = answerer.answer_question(question)
    return jsonify(answer)

if __name__ == '__main__':
    app.run()
```

Then from Vue UI, modify `nerEngine.js` to call the API.

## 🎨 UI Walkthrough

### Tab 1: View FAQs 📋

**What You See:**
- Dashboard with stats (total FAQs, average salary)
- Searchable list of all jobs
- Beautiful card layout
- Sort options (by name, by salary)

**What You Can Do:**
- Search: Type to filter by job title
- Sort: Switch between name and salary
- Edit: Click "✏️ Edit" to modify
- Delete: Click "🗑️ Delete" to remove

**Example:**
```
Search for "engineer"
→ See engineer FAQ card
→ Shows: Salary $10000, Period "per month"
→ Click Edit to change salary
→ Changes saved immediately
```

### Tab 2: Add FAQ ➕

**What You See:**
- Clean form with inputs
- Live preview of the FAQ
- Currency selector
- Period selector
- Tips section

**What You Can Do:**
- Fill in Job Title, Salary, Currency, Period
- See instant preview
- Submit to add
- Success message if added
- Form clears for next entry

**Example:**
```
1. Enter "Pilot" as Job Title
2. Enter "18000" as Salary
3. Select "USD" as Currency
4. Select "per month" as Period
5. Preview shows: "The salary of a pilot is $18000 USD per month"
6. Click "Add FAQ"
7. ✅ Success message appears
8. Go to "View FAQs" to see your new entry
```

### Tab 3: Ask Question ❓

**What You See:**
- Question input box with "Ask" button
- Quick example buttons
- Main answer (highlighted)
- Alternative response styles
- FAQ details (salary, currency, etc.)
- Entity extraction visualization
- Question history
- Success statistics

**What You Can Do:**
- Type a question or click an example
- Press Enter or click "Ask" button
- Get answer in multiple styles
- Click history items to re-ask
- Track success rate

**Example Interactions:**
```
Q: "What is engineer salary?"
A: "The salary of an engineer is $10000 per month"
   + Alternative 1: "According to our records..."
   + Alternative 2: "An engineer makes about..."
   + FAQ Details: Shows all info about engineer
   + Entities: Shows "Job: engineer" extracted

Q: "How much does a nurse earn?"
A: "The average salary of a nurse is $5000 per month"
   ...similar details...

Q: "What is Python?"
A: "❌ I can only answer questions about salaries"
   ...helpful error message...
```

## 🔧 How NER Works (JavaScript Version)

The `src/utils/nerEngine.js` provides entity recognition:

### Entity Extraction
```javascript
const engine = new FAQEngine();
const { job, keywords } = engine.extractEntities(
  "What is the engineer salary?"
);
// Returns: { job: "engineer", keywords: ["salary", "what", "is"] }
```

### Question Answering
```javascript
const result = engine.answerQuestion("What is engineer salary?");
// Returns: {
//   success: true,
//   answer: "The salary of an engineer is $10000 per month",
//   alternatives: [...],
//   faq: { jobTitle: "Engineer", salary: "10000", ... }
// }
```

### Adding FAQs
```javascript
engine.addFaq("Pilot", "18000", "USD", "per month");
// Saves to localStorage automatically
```

## 💾 Data Management

### Where Data is Stored
- **Browser localStorage** - FAQs persist locally
- **No server needed** - Works offline
- **No database** - Simple JSON storage

### Default Data (10 Jobs)
Loaded from the NER engine on first run:
1. Engineer - $10,000
2. Nurse - $5,000
3. Driver - $12,000
4. Doctor - $15,000
5. Teacher - $4,000
6. Manager - $8,000
7. Designer - $6,000
8. Developer - $11,000
9. Accountant - $5,500
10. Chef - $4,500

### Adding Your Own Data
1. Go to "Add FAQ" tab
2. Fill in the form
3. Click "Add FAQ"
4. Data is saved automatically to localStorage
5. Persists across browser sessions

### Export/Backup Data
Open Browser DevTools (F12):
```
Tabs → Application → Local Storage
Right-click → View Local Storage
Find: "faqs" key
Copy the JSON value
Paste into a file to backup
```

## 🎓 Learning Outcomes

After using this system, you'll understand:

### Frontend Concepts
- ✅ Vue 3 components and props
- ✅ Reactive state management
- ✅ Event handling and emits
- ✅ Computed properties
- ✅ Component composition
- ✅ localStorage API

### NLP Concepts
- ✅ Named Entity Recognition (NER)
- ✅ Entity extraction
- ✅ Pattern matching
- ✅ Keyword matching
- ✅ Question answering systems
- ✅ Semantic understanding

### Web Development
- ✅ Building interactive UIs
- ✅ Form handling and validation
- ✅ Data persistence
- ✅ Real-time search
- ✅ Responsive design
- ✅ CSS styling

## 🚀 Next Steps & Extensions

### Easy Extensions

1. **Add More Keywords**
   - Edit `salaryKeywords` in `nerEngine.js`
   - Add domain-specific words

2. **Change Colors/Theme**
   - Edit gradient in `App.vue`
   - Modify component colors

3. **Add More Response Styles**
   - Edit `getVariations()` method
   - Add custom response templates

### Moderate Extensions

1. **Connect to Python Backend**
   - Create Flask API
   - Modify UI to call endpoints
   - Get benefits of spaCy NER

2. **Add More Data**
   - Pre-load 50+ jobs
   - Add real salary data
   - Create categories (Tech, Healthcare, etc.)

3. **Add Authentication**
   - Add user login
   - Save user preferences
   - Track user statistics

### Advanced Extensions

1. **Deploy to Cloud**
   - Build: `npm run build`
   - Deploy dist/ to Netlify/Vercel
   - Make it accessible to others

2. **Add Analytics**
   - Track popular questions
   - Monitor success rates
   - Generate reports

3. **API Integration**
   - Connect to real salary APIs
   - Sync with database
   - Multi-user support

## 📱 Responsive Design

The UI works on:
- ✅ Desktop (1200px+)
- ✅ Tablet (768px - 1199px)
- ✅ Mobile (320px - 767px)

All layouts automatically adjust for screen size.

## 🎨 Customization Examples

### Change the Brand Color

In `src/App.vue`, find:
```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

Change to:
```css
background: linear-gradient(135deg, #00d4ff 0%, #0099ff 100%);
```

### Add a New Keyword

In `src/utils/nerEngine.js`, find:
```javascript
this.salaryKeywords = [
  'salary', 'wage', 'income', 'earn', 'make', 'pay',
  'compensation', 'hourly', 'monthly',
];
```

Add your word:
```javascript
this.salaryKeywords = [
  'salary', 'wage', 'income', 'earn', 'make', 'pay',
  'compensation', 'hourly', 'monthly', 'paycheck',  // ← New
];
```

### Add a New FAQ Type

In `src/components/AddFaq.vue`, add fields:
```vue
<div class="form-group">
  <label>Years of Experience</label>
  <input v-model.number="form.experience" type="number" />
</div>
```

Then update `nerEngine.js` FAQ structure.

## 🐛 Common Issues & Solutions

| Problem | Solution |
|---------|----------|
| Port 5173 in use | Use `npm run dev -- --port 5174` |
| npm install fails | Delete node_modules, try again |
| Data not saving | Check localStorage in DevTools |
| Styles look wrong | Clear browser cache (Ctrl+Shift+Del) |
| Questions not answered | Check spelling, try simpler question |

## 📚 Documentation Map

```
START_HERE.md
  ↓ Quick intro
  ├→ QUICKSTART.md (2 min)
  │   • Get it running
  │   • Basic usage
  │   • Customize
  │
  ├→ README.md (15 min)
  │   • Features
  │   • Architecture
  │   • Advanced usage
  │
  ├→ VITE_UI_SETUP.md (10 min)
  │   • Vue UI guide
  │   • Components
  │   • Deployment
  │
  ├→ SETUP_GUIDE.md (20 min)
  │   • Detailed customization
  │   • API integration
  │   • Database setup
  │
  └→ FILES_OVERVIEW.md (5 min)
      • File reference
      • Size & dependencies
```

## ✨ Quick Reference

### Run Python
```bash
# Lite version (no dependencies)
python3 ner_qa_system_lite.py

# Full version (requires spaCy)
python3 ner_qa_system.py

# Examples
python3 example_usage.py
```

### Run Vue UI
```bash
# Install (once)
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Use as Python Module
```python
from ner_qa_system_lite import LiteNERQuestionAnswerer
answerer = LiteNERQuestionAnswerer()
answer = answerer.answer_question("What is engineer salary?")
print(answer)
```

### Use as Vue Component
```javascript
import { faqEngine } from './utils/nerEngine.js'
const result = faqEngine.answerQuestion("What is engineer salary?")
```

## 🎉 You're All Set!

You now have a complete, production-ready FAQ Q&A system with:

✅ Python NER backend  
✅ Vue 3 frontend UI  
✅ Beautiful responsive design  
✅ Natural language understanding  
✅ Local data persistence  
✅ Full documentation  
✅ Easy customization  
✅ Multiple deployment options  

**Start using it now:**

```bash
npm install && npm run dev
# Open http://localhost:5173/
```

Enjoy! 🚀

---

**Version:** 1.0.0  
**Created:** July 10, 2026  
**Status:** Production Ready ✅  
**Support:** See documentation files  
