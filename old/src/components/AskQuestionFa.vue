<template>
  <div class="ask-question" style="direction: rtl; text-align: right;">
    <h2>❓ پرسش سؤال</h2>
    <p class="subtitle">سؤالی درباره‌ی حقوق بپرسید و با استفاده از NER پاسخ دریافت کنید</p>

    <div class="question-box">
      <div class="input-group">
        <button @click="askQuestion" class="btn-ask">پرسیدن 🔍</button>
        <input
          v-model="question"
          type="text"
          placeholder="مثال: حقوق مهندس چقدر است؟"
          class="input"
          @keyup.enter="askQuestion"
        />
      </div>
    </div>

    <div class="examples">
      <p class="examples-label">نمونه سؤالات:</p>
      <div class="example-buttons">
        <button
          v-for="(example, index) in exampleQuestions"
          :key="index"
          @click="question = example; askQuestion()"
          class="example-btn"
        >
          {{ example }}
        </button>
      </div>
    </div>

    <div v-if="lastAnswer" class="answer-section">
      <div :class="['answer-card', { 'answer-success': lastAnswer.success, 'answer-error': !lastAnswer.success }]">
        <div class="answer-header">
          <h3>{{ lastAnswer.success ? '✅ پاسخ' : '❌ خطا' }}</h3>
          <span class="question-echo">س: {{ lastQuestion }}</span>
        </div>

        <div class="answer-content">
          <p class="main-answer">{{ lastAnswer.answer }}</p>

          <div v-if="lastAnswer.success && lastAnswer.alternatives" class="alternatives">
            <h4>📝 پاسخ‌های جایگزین:</h4>
            <div class="alt-list">
              <div v-for="(alt, index) in lastAnswer.alternatives.slice(0, 3)" :key="index" class="alt-item">
                <span class="alt-number">{{ index + 1 }}.</span>
                <span class="alt-text">{{ alt }}</span>
              </div>
            </div>
          </div>

          <div v-if="lastAnswer.success && lastAnswer.faq" class="faq-details">
            <h4>📊 جزئیات FAQ:</h4>
            <div class="details-grid">
              <div class="detail-item">
                <span class="detail-label">حرفه:</span>
                <span class="detail-value">{{ lastAnswer.faq.jobTitle }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">حقوق:</span>
                <span class="detail-value">{{ lastAnswer.faq.salary }} {{ lastAnswer.faq.currency }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">واحد:</span>
                <span class="detail-value">{{ lastAnswer.faq.period }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="history.length > 0" class="history-section">
      <h3>📜 تاریخچه سؤالات</h3>
      <div class="history-list">
        <div
          v-for="(item, index) in history.slice().reverse()"
          :key="index"
          class="history-item"
          @click="question = item.question; askQuestion()"
        >
          <span class="history-question">{{ item.question }}</span>
          <span class="history-arrow">→</span>
          <span :class="['history-result', { success: item.success }]">
            {{ item.success ? '✅' : '❌' }}
          </span>
        </div>
      </div>
    </div>

    <div class="stats-section">
      <div class="stat-box">
        <div class="stat-value">{{ stats.totalQuestions }}</div>
        <div class="stat-label">سؤالات پرسیده شده</div>
      </div>
      <div class="stat-box">
        <div class="stat-value">{{ stats.successRate }}%</div>
        <div class="stat-label">نرخ موفقیت</div>
      </div>
      <div class="stat-box">
        <div class="stat-value">{{ faqs.length }}</div>
        <div class="stat-label">FAQ‌های موجود</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { faqEngine } from '../utils/nerEngine_FA.js'

const props = defineProps({
  faqs: Array,
})

const question = ref('')
const lastQuestion = ref('')
const lastAnswer = ref(null)
const history = ref([])

const exampleQuestions = [
  'حقوق مهندس چقدر است؟',
  'پرستار چند تومان درآمد دارد؟',
  'حقوق راننده؟',
  'پزشکان چقدر درآمد دارند؟',
  'معلم ماهانه چقدر کسب می‌کند؟',
]

const stats = computed(() => {
  const total = history.value.length
  const successful = history.value.filter(h => h.success).length
  const rate = total === 0 ? 0 : Math.round((successful / total) * 100)
  return {
    totalQuestions: total,
    successRate: rate,
  }
})

const askQuestion = () => {
  const q = question.value.trim()
  if (!q) return

  lastQuestion.value = q
  const answer = faqEngine.answerQuestion(q)
  lastAnswer.value = answer

  history.value.push({
    question: q,
    success: answer.success,
  })

  question.value = ''
}
</script>

<style scoped>
.ask-question {
  width: 100%;
}

h2 {
  color: #333;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.subtitle {
  color: #999;
  margin-bottom: 2rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.question-box {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
  border-radius: 12px;
  margin-bottom: 2rem;
}

.input-group {
  display: flex;
  gap: 1rem;
  direction: rtl;
}

.input {
  flex: 1;
  padding: 1rem;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.input:focus {
  outline: none;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2);
}

.btn-ask {
  padding: 1rem 2rem;
  background: white;
  color: #667eea;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.examples {
  margin-bottom: 2rem;
}

.examples-label {
  color: #999;
  font-size: 0.9rem;
  margin-bottom: 0.75rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.example-buttons {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.example-btn {
  padding: 0.5rem 1rem;
  background: #f0f0f0;
  color: #333;
  border: 2px solid #e0e0e0;
  border-radius: 6px;
  font-size: 0.9rem;
  cursor: pointer;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.example-btn:hover {
  background: #667eea;
  color: white;
}

.answer-section {
  margin-bottom: 2rem;
}

.answer-card {
  background: white;
  border-radius: 12px;
  padding: 2rem;
  border-right: 5px solid;
}

.answer-card.answer-success {
  border-right-color: #10b981;
  background: #f0fdf4;
}

.answer-card.answer-error {
  border-right-color: #ef4444;
  background: #fef2f2;
}

.answer-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 1.5rem;
}

.answer-header h3 {
  margin: 0;
  color: #333;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.question-echo {
  color: #999;
  font-size: 0.9rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.main-answer {
  font-size: 1.1rem;
  color: #333;
  padding: 1rem;
  background: white;
  border-radius: 6px;
  border-right: 4px solid #667eea;
  margin-bottom: 1rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.alternatives {
  background: white;
  padding: 1rem;
  border-radius: 6px;
  margin-bottom: 1rem;
}

.alternatives h4 {
  color: #667eea;
  margin-bottom: 0.75rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.alt-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.alt-item {
  display: flex;
  gap: 0.75rem;
}

.alt-number {
  color: #667eea;
  font-weight: 600;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.alt-text {
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.faq-details {
  background: white;
  padding: 1rem;
  border-radius: 6px;
}

.faq-details h4 {
  color: #667eea;
  margin-bottom: 0.75rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.details-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  direction: rtl;
}

.detail-label {
  font-weight: 600;
  color: #667eea;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.detail-value {
  color: #333;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.history-section {
  margin-bottom: 2rem;
}

.history-section h3 {
  color: #333;
  margin-bottom: 1rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 300px;
  overflow-y: auto;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.75rem;
  background: #f9f9f9;
  border-radius: 6px;
  cursor: pointer;
  border: 1px solid #e0e0e0;
}

.history-item:hover {
  background: #f0f0f0;
  border-color: #667eea;
}

.history-question {
  flex: 1;
  color: #333;
  font-size: 0.9rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.history-arrow {
  color: #999;
}

.stats-section {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 1rem;
}

.stat-box {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 1.5rem;
  border-radius: 8px;
  text-align: center;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.stat-value {
  font-size: 2rem;
  font-weight: bold;
  margin-bottom: 0.5rem;
}

.stat-label {
  font-size: 0.9rem;
  opacity: 0.9;
}
</style>
