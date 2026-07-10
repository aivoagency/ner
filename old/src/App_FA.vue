<template>
  <div class="app">
    <header class="header">
      <div class="container">
        <h1>🤖 سیستم سؤال و جواب FAQ مبتنی بر NER</h1>
        <p>تشخیص موجودیت نام برای اطلاعات حقوق</p>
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
          {{ tabLabels[tab] }}
        </button>
      </div>

      <div class="tab-content">
        <ViewFaqsFa v-if="activeTab === 'view'" :faqs="faqs" @delete="deleteFaq" @update="updateFaq" />
        <AddFaqFa v-if="activeTab === 'add'" @add="addFaq" />
        <AskQuestionFa v-if="activeTab === 'ask'" :faqs="faqs" />
      </div>
    </main>

    <footer class="footer">
      <p>✨ ساخته شده با Vue 3 + Vite | سیستم FAQ با NER</p>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { faqEngine } from './utils/nerEngine_FA.js'
import ViewFaqsFa from './components/ViewFaqsFa.vue'
import AddFaqFa from './components/AddFaqFa.vue'
import AskQuestionFa from './components/AskQuestionFa.vue'

const activeTab = ref('view')
const faqs = computed(() => faqEngine.getAllFaqs())

const tabs = ['view', 'add', 'ask']

const tabLabels = {
  view: '📋 مشاهده FAQ',
  add: '➕ افزودن FAQ',
  ask: '❓ پرسش سؤال'
}

const addFaq = (data) => {
  faqEngine.addFaq(data.jobTitle, data.salary, data.currency, data.period)
}

const deleteFaq = (id) => {
  if (confirm('آیا مطمئن هستید که می‌خواهید این FAQ را حذف کنید؟')) {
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
  direction: rtl;
  text-align: right;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.header p {
  font-size: 1.1rem;
  opacity: 0.9;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
  justify-content: center;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
