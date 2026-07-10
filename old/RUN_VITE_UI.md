# 🚀 RUN VITE UI - Quick Start

Get the beautiful Vue UI running in 3 commands.

## ⚡ Super Quick Start (3 commands)

```bash
cd /Users/pirooznia/Documents/claude
npm install
npm run dev
```

Then open: **http://localhost:5173/**

Done! 🎉

---

## 📖 What's in the UI?

### 📋 Tab 1: View FAQs
- See all 10 jobs with salary data
- Search by job title
- Sort by name or salary  
- Edit FAQs inline
- Delete FAQs
- View statistics

### ➕ Tab 2: Add FAQ
- Add new jobs to database
- Fill in: Title, Salary, Currency, Period
- Live preview
- Automatic saving

### ❓ Tab 3: Ask Question
- Ask questions naturally
- Get multiple answer styles
- See extracted entities
- View question history
- Track success rate

---

## 🔧 Prerequisites

- **Node.js 16+** (https://nodejs.org/)
  - Check: `node --version`
  - Check: `npm --version`

That's all you need!

---

## 📦 What Gets Installed

```bash
npm install
```

Installs:
- **Vue 3** - UI framework
- **Vite** - Build tool  
- **@vitejs/plugin-vue** - Vue support

Takes: ~2-3 minutes

---

## 🌐 Run Commands

### Start Development
```bash
npm run dev
```

Opens on: http://localhost:5173/

**Tip:** Ctrl+C to stop

### Build for Production
```bash
npm run build
```

Creates: `dist/` folder with production files

### Preview Production
```bash
npm run preview
```

Test the production build locally

---

## ❓ FAQ

**Q: Where is my data stored?**  
A: Browser localStorage. Persists between sessions. Cleared if you clear browser cache.

**Q: Can I use Python backend?**  
A: Yes! The Python scripts are separate. The Vue UI has JavaScript NER built-in. See COMPLETE_GUIDE.md for integration.

**Q: Port 5173 is already in use?**  
A: Run: `npm run dev -- --port 5174`

**Q: Data not saving?**  
A: Check if localStorage is enabled in browser settings.

**Q: How do I deploy this?**  
A: Run `npm run build`, then deploy the `dist/` folder to Netlify, Vercel, or any static host.

**Q: Can I customize colors/text?**  
A: Yes! Edit `.vue` files in `src/`. Changes hot-reload automatically.

---

## 📁 Files Created

### Vue Project Files
```
package.json              ← Dependencies
vite.config.js           ← Vite config
index.html               ← Entry point
.gitignore               ← Git ignore
```

### Vue Components
```
src/
├── main.js              ← App entry
├── App.vue              ← Main tabs
├── utils/
│   └── nerEngine.js     ← NER logic
└── components/
    ├── ViewFaqs.vue
    ├── AddFaq.vue
    └── AskQuestion.vue
```

### Documentation
```
VITE_UI_SETUP.md         ← Detailed guide
COMPLETE_GUIDE.md        ← Full integration guide
RUN_VITE_UI.md          ← This file
```

---

## 🎯 Example Workflow

### 1. View Existing FAQs
- Go to "View FAQs"
- See 10 jobs with salaries
- Search for "engineer"
- Edit engineer's salary
- Delete a job

### 2. Add New FAQ
- Go to "Add FAQ"
- Enter: "Pilot", "18000", "USD", "per month"
- See preview
- Click "Add FAQ"
- ✅ Success!

### 3. Ask Questions
- Go to "Ask Question"
- Try: "What is pilot salary?"
- Get answer with alternatives
- Click history to re-ask
- Track your success rate

---

## 🛠️ Troubleshooting

### npm command not found
Install Node.js from https://nodejs.org/

### Port already in use
```bash
npm run dev -- --port 5174
```

### node_modules issues
```bash
rm -rf node_modules package-lock.json
npm install
```

### Styles not loading
```bash
# Clear browser cache
Ctrl+Shift+Delete (or Cmd+Shift+Delete on Mac)
```

### Data not persisting
Check if localStorage is disabled:
- DevTools (F12) → Application → Local Storage
- Should show 'faqs' entry

---

## 🚀 Next Steps

### Step 1: Get it running
```bash
npm install && npm run dev
```

### Step 2: Explore the UI
- Visit http://localhost:5173/
- Try all three tabs
- Add some FAQs
- Ask questions

### Step 3: Customize
- Edit colors in `src/App.vue`
- Add keywords in `src/utils/nerEngine.js`
- Modify components

### Step 4: Deploy (Optional)
```bash
npm run build
# Share dist/ folder
```

---

## 📞 Need Help?

Read these docs (in order):
1. **This file** - Quick start
2. **VITE_UI_SETUP.md** - Detailed guide
3. **COMPLETE_GUIDE.md** - Full integration

Or review the code:
- `src/App.vue` - Main app structure
- `src/components/*.vue` - Individual tabs
- `src/utils/nerEngine.js` - NER logic

---

## 🎉 Ready?

```bash
cd /Users/pirooznia/Documents/claude
npm install
npm run dev
```

Open http://localhost:5173/ in your browser!

Happy coding! 🚀

---

**Status:** ✅ Production Ready  
**Stack:** Vue 3 + Vite  
**Setup Time:** 3 commands, ~3 minutes  
**Browser Support:** All modern browsers  
