# NER FAQ System - Complete Project

## 📁 Project Location
```
/Users/pirooznia/Documents/ner/
```

## 🚀 Quick Start

### 1. Install Dependencies (first time only)
```bash
cd /Users/pirooznia/Documents/ner
npm install
```

### 2. Start Server
```bash
npm run dev
```

### 3. Open Browser
```
http://localhost:5173/
```

---

## 📊 Project Structure

```
/Users/pirooznia/Documents/ner/
├── Python Backend
│   ├── ner_qa_system_fa.py       # Persian NER system with SQLite
│   ├── ner_qa_system_lite.py     # Lightweight version
│   ├── ner_qa_system_db.py       # Database version
│   ├── database_fa.py            # Persian database layer
│   ├── database.py               # English database layer
│   ├── app.py                    # Flask API
│   └── faq_system_fa.db          # Persian SQLite database
│
├── Vue Frontend
│   ├── src/
│   │   ├── App_FA.vue            # Main Persian app
│   │   ├── main.js               # Entry point
│   │   ├── utils/
│   │   │   └── nerEngine_FA.js   # Persian NER engine
│   │   └── components/
│   │       ├── ViewFaqsFa.vue
│   │       ├── AddFaqFa.vue
│   │       └── AskQuestionFa.vue
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
└── Documentation
    ├── README.md
    ├── QUICKSTART.md
    ├── START_HERE.md
    └── SETUP_GUIDE.md
```

---

## 💻 Commands

```bash
# Navigate to project
cd /Users/pirooznia/Documents/ner

# Install dependencies (first time)
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Test Python backend
python3 ner_qa_system_fa.py
```

---

## 🇮🇷 Persian System Features

✅ **10 Persian FAQs** in database  
✅ **SQLite persistence** - data survives restarts  
✅ **NER-based Q&A** - understands Persian questions  
✅ **Analytics tracking** - saves all questions/answers  
✅ **Vue 3 interface** - modern, responsive  

---

## 📊 Database

Database file: `faq_system_fa.db`

Tables:
- `faqs` - FAQ data (10 pre-loaded Persian jobs)
- `questions` - All asked questions and answers (for history)

---

## 🎯 Next Steps

1. Open http://localhost:5173/ after running `npm run dev`
2. Update the UI to ChatGPT-like interface (simple, conversational)
3. Add general title instead of just "salary"
4. Ensure all Q&A is saved to database

---

**Project is ready to use!** 🚀
