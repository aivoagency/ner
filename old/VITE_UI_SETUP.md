# Vite UI Setup Guide

Complete guide to running the NER-Based FAQ Q&A System with the Vite UI.

## 📋 Prerequisites

- Node.js 16+ (download from https://nodejs.org/)
- npm or yarn package manager

## ⚡ Quick Start

### Step 1: Install Dependencies

```bash
cd /Users/pirooznia/Documents/claude
npm install
```

This will install:
- Vue 3 (UI framework)
- Vite (build tool)
- @vitejs/plugin-vue (Vue support for Vite)

### Step 2: Start Development Server

```bash
npm run dev
```

You'll see output like:
```
  ➜  Local:   http://localhost:5173/
  ➜  press h to show help
```

### Step 3: Open in Browser

Click the link or open: **http://localhost:5173/**

## 🎯 What You Can Do

### Tab 1: View FAQs 📋
- **See all jobs** with salary information
- **Search** by job title
- **Sort** by name or salary
- **View statistics** (total, average salary)
- **Edit** existing FAQs inline
- **Delete** FAQs

Features:
- Real-time search filtering
- Beautiful card layout
- Quick stats dashboard
- Edit modal for updates

### Tab 2: Add FAQ ➕
- **Add new jobs** to the database
- **Fill in details**:
  - Job Title (e.g., "Pilot")
  - Salary (e.g., "18000")
  - Currency (USD, EUR, GBP, etc.)
  - Period (per month, per year, etc.)
- **Preview** the FAQ before saving
- **Error validation** with helpful messages

Features:
- Live preview of the FAQ text
- Multiple currency options
- Form validation
- Success/error messages
- Automatic alias generation

### Tab 3: Ask Question ❓
- **Ask about salary** in natural language
- **Get intelligent answers** using NER
- **See variations** of the same answer
- **View extracted entities** (job, keywords)
- **Check history** of previous questions

Features:
- Example questions you can try
- Alternative response styles (formal, casual, brief)
- FAQ details display
- Entity extraction visualization
- Question history with success tracking
- Statistics on success rate

## 📁 Project Structure

```
/Users/pirooznia/Documents/claude/
├── index.html                  # Main HTML entry point
├── vite.config.js             # Vite configuration
├── package.json               # Dependencies
├── package-lock.json          # Lock file (auto-generated)
│
└── src/
    ├── main.js                # Vue app entry point
    ├── App.vue                # Main app component
    ├── utils/
    │   └── nerEngine.js       # NER logic and FAQ engine
    └── components/
        ├── ViewFaqs.vue       # View all FAQs
        ├── AddFaq.vue         # Add new FAQ
        └── AskQuestion.vue    # Ask questions
```

## 🛠️ Available Commands

### Development
```bash
npm run dev
```
Start development server on http://localhost:5173/

### Build for Production
```bash
npm run build
```
Creates optimized build in `dist/` folder

### Preview Production Build
```bash
npm run preview
```
Locally preview the production build

## 🔧 How the NER Engine Works

The JavaScript NER engine (`src/utils/nerEngine.js`) includes:

### FAQEngine Class

**Features:**
- Extract entities (jobs and salary keywords)
- Answer questions based on dataset
- Generate response variations
- Add/update/delete FAQs
- Persist data to localStorage

**Main Methods:**
```javascript
// Extract entities from text
const { job, keywords } = engine.extractEntities("What is engineer salary?")
// Returns: { job: "engineer", keywords: ["salary", "what", "is"] }

// Answer a question
const answer = engine.answerQuestion("What is engineer salary?")
// Returns: { success: true, answer: "...", alternatives: [...], faq: {...} }

// Add a new FAQ
engine.addFaq("Pilot", "18000", "USD", "per month")

// Get all FAQs
const allFaqs = engine.getAllFaqs()
```

### Data Persistence

- FAQs are saved to **localStorage**
- Persists across browser sessions
- No database required
- Data stored locally in your browser

## 💾 Data Storage

### Default Dataset (10 Jobs)
- Engineer: $10,000/month
- Nurse: $5,000/month
- Driver: $12,000/month
- Doctor: $15,000/month
- Teacher: $4,000/month
- Manager: $8,000/month
- Designer: $6,000/month
- Developer: $11,000/month
- Accountant: $5,500/month
- Chef: $4,500/month

### Adding Custom Data
FAQs are stored in browser localStorage, so:
- ✅ Your data persists between sessions
- ✅ No server needed
- ❌ Data is local to this browser only
- ❌ Clearing browser cache clears data

To backup/restore FAQs, use browser DevTools:
```
Open DevTools (F12) → Application → Local Storage → look for 'faqs'
```

## 🎨 Customization

### Change Colors

Edit `src/App.vue` and component styles:
```css
/* Change primary color from #667eea to your color */
background: linear-gradient(135deg, #YOUR_COLOR 0%, #YOUR_COLOR2 100%);
```

### Change Salary Keywords

Edit `src/utils/nerEngine.js`:
```javascript
this.salaryKeywords = [
  "salary", "wage", "income", "earn",
  "make", "pay", "compensation",
  "YOUR_KEYWORD",  // Add custom keyword
];
```

### Add Job Aliases

When adding a FAQ, the system auto-creates aliases. To manually edit:

In `nerEngine.js`, find the FAQ and edit its `aliases` array:
```javascript
{
  job: "pilot",
  aliases: ["pilot", "pilots", "airline pilot", "airplane pilot"],
}
```

### Modify Response Templates

Edit `getVariations()` method in `nerEngine.js`:
```javascript
getVariations(faq) {
  return [
    // Add your custom response formats here
    `${faq.jobTitle}s earn $${faq.salary} ${faq.currency}/${faq.period.split(' ')[1]}`,
  ];
}
```

## 🐛 Troubleshooting

### Port Already in Use
If port 5173 is already in use:
```bash
npm run dev -- --port 5174
```

### Dependencies Not Installing
```bash
rm -rf node_modules package-lock.json
npm install
```

### Module Not Found Error
Make sure all files are in correct locations:
```
src/
  ├── main.js ✓
  ├── App.vue ✓
  ├── utils/nerEngine.js ✓
  └── components/
      ├── ViewFaqs.vue ✓
      ├── AddFaq.vue ✓
      └── AskQuestion.vue ✓
```

### Data Not Persisting
localStorage might be disabled:
1. Check browser settings
2. Try private/incognito mode (won't persist)
3. Use DevTools to verify localStorage access

### Styles Not Loading
Clear browser cache (Ctrl+Shift+Delete) or:
- Chrome: DevTools → Network → disable cache while open

## 📊 Example Use Cases

### Use Case 1: View Company Salaries
1. Go to "View FAQs" tab
2. See all job salaries at a glance
3. Search for specific job
4. Sort by salary to compare

### Use Case 2: Add New Positions
1. Go to "Add FAQ" tab
2. Enter new position details
3. See preview
4. Click "Add FAQ"
5. Check "View FAQs" to confirm

### Use Case 3: Ask About Salaries
1. Go to "Ask Question" tab
2. Ask any variation:
   - "What is engineer salary?"
   - "How much does engineer make?"
   - "Engineer's monthly income?"
3. Get instant answer with alternatives
4. View extracted entities

## 🚀 Deployment

### Deploy to GitHub Pages

```bash
# Build
npm run build

# Your dist/ folder contains static files ready to deploy
```

### Deploy to Netlify

```bash
# Drag and drop dist/ folder to Netlify
# Or connect GitHub and auto-deploy
```

### Deploy to Vercel

```bash
npm install -g vercel
vercel
# Follow prompts
```

## 📚 Resources

- [Vue 3 Documentation](https://vuejs.org/)
- [Vite Documentation](https://vitejs.dev/)
- [JavaScript Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API)
- [localStorage API](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)

## 🎓 Learning

### Understand Vue Components

Each `.vue` file is a Vue component with:
- `<template>` - HTML structure
- `<script setup>` - JavaScript logic
- `<style scoped>` - Component styles

### Modify Components

To add a feature:
1. Edit the relevant `.vue` file
2. Save (hot reload applies changes automatically)
3. Test in browser

### Debug

Open browser DevTools (F12):
1. **Console** - See JavaScript errors
2. **Elements** - Inspect HTML/CSS
3. **Application** - View localStorage

## ✨ Features Recap

✅ View all FAQs with rich cards  
✅ Search and sort FAQs  
✅ Add new jobs and salaries  
✅ Edit existing FAQs  
✅ Delete FAQs  
✅ Ask questions in natural language  
✅ NER-based entity extraction  
✅ Multiple response styles  
✅ Question history tracking  
✅ Success rate statistics  
✅ Data persists in localStorage  
✅ Beautiful responsive UI  
✅ Live preview when adding FAQs  
✅ Real-time search filtering  
✅ Entity visualization  

## 🎉 You're Ready!

```bash
cd /Users/pirooznia/Documents/claude
npm install
npm run dev
```

Then open http://localhost:5173/ in your browser!

---

**Created:** July 10, 2026  
**Stack:** Vue 3 + Vite  
**Status:** Ready to Use ✅
