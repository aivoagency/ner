<template>
  <div class="app">
    <header class="header">
      <div class="container">
        <h1>🤖 NER-Based FAQ Q&A System</h1>
        <p>Named Entity Recognition for Salary Information</p>
      </div>
    </header>

    <main class="container main">
      <div class="tabs">
        <button
          v-for="tab in tabs"
          :key="tab"
          :class="['tab-btn', { active: activeTab === tab }]"
          @click="activeTab = tab"
        >
          {{ tab === 'view' ? '📋 View FAQs' : tab === 'add' ? '➕ Add FAQ' : '❓ Ask Question' }}
        </button>
      </div>

      <div class="tab-content">
        <ViewFaqs v-if="activeTab === 'view'" :faqs="faqs" @delete="deleteFaq" @update="updateFaq" />
        <AddFaq v-if="activeTab === 'add'" @add="addFaq" />
        <AskQuestion v-if="activeTab === 'ask'" :faqs="faqs" />
      </div>
    </main>

    <footer class="footer">
      <p>✨ Built with Vue 3 + Vite | FAQ System with NER</p>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { faqEngine } from './utils/nerEngine.js'
import ViewFaqs from './components/ViewFaqs.vue'
import AddFaq from './components/AddFaq.vue'
import AskQuestion from './components/AskQuestion.vue'

const activeTab = ref('view')
const faqs = computed(() => faqEngine.getAllFaqs())

const tabs = ['view', 'add', 'ask']

const addFaq = (data) => {
  faqEngine.addFaq(data.jobTitle, data.salary, data.currency, data.period)
}

const deleteFaq = (id) => {
  if (confirm('Are you sure you want to delete this FAQ?')) {
    faqEngine.deleteFaq(id)
  }
}

const updateFaq = (id, data) => {
  faqEngine.updateFaq(id, data.jobTitle, data.salary, data.currency, data.period)
}
</script>

<style scoped>
.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.header {
  background: rgba(0, 0, 0, 0.2);
  color: white;
  padding: 3rem 2rem;
  text-align: center;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}

.header h1 {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
}

.header p {
  font-size: 1.1rem;
  opacity: 0.9;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  width: 100%;
  padding: 0 1rem;
}

.main {
  flex: 1;
  padding: 2rem 1rem;
}

.tabs {
  display: flex;
  gap: 1rem;
  margin-bottom: 2rem;
  flex-wrap: wrap;
}

.tab-btn {
  padding: 0.75rem 1.5rem;
  background: rgba(255, 255, 255, 0.9);
  border: 2px solid white;
  border-radius: 8px;
  font-size: 1rem;
  cursor: pointer;
  transition: all 0.3s ease;
  font-weight: 500;
}

.tab-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.tab-btn.active {
  background: white;
  color: #667eea;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.2);
}

.tab-content {
  background: white;
  border-radius: 12px;
  padding: 2rem;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  min-height: 400px;
}

.footer {
  text-align: center;
  padding: 2rem;
  color: white;
  opacity: 0.8;
}

@media (max-width: 768px) {
  .header h1 {
    font-size: 1.8rem;
  }

  .header p {
    font-size: 1rem;
  }

  .tab-btn {
    padding: 0.6rem 1rem;
    font-size: 0.9rem;
  }

  .tab-content {
    padding: 1.5rem;
  }
}
</style>
