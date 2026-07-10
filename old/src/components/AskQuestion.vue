<template>
  <div class="ask-question">
    <h2>❓ Ask a Question</h2>
    <p class="subtitle">Ask about salary information and get intelligent answers using NER</p>

    <div class="question-box">
      <div class="input-group">
        <input
          v-model="question"
          type="text"
          placeholder="e.g., What is engineer salary? How much does a nurse earn?"
          class="input"
          @keyup.enter="askQuestion"
        />
        <button @click="askQuestion" class="btn-ask">Ask 🔍</button>
      </div>
    </div>

    <!-- Example Questions -->
    <div class="examples">
      <p class="examples-label">Try these:</p>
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

    <!-- Answer Display -->
    <div v-if="lastAnswer" class="answer-section">
      <div :class="['answer-card', { 'answer-success': lastAnswer.success, 'answer-error': !lastAnswer.success }]">
        <div class="answer-header">
          <h3>{{ lastAnswer.success ? '✅ Answer' : '❌ Error' }}</h3>
          <span class="question-echo">Q: {{ lastQuestion }}</span>
        </div>

        <div class="answer-content">
          <p class="main-answer">{{ lastAnswer.answer }}</p>

          <div v-if="lastAnswer.success && lastAnswer.alternatives" class="alternatives">
            <h4>📝 Alternative Responses:</h4>
            <div class="alt-list">
              <div v-for="(alt, index) in lastAnswer.alternatives.slice(0, 3)" :key="index" class="alt-item">
                <span class="alt-number">{{ index + 1 }}.</span>
                <span class="alt-text">{{ alt }}</span>
              </div>
            </div>
          </div>

          <div v-if="lastAnswer.success && lastAnswer.faq" class="faq-details">
            <h4>📊 FAQ Details:</h4>
            <div class="details-grid">
              <div class="detail-item">
                <span class="detail-label">Job:</span>
                <span class="detail-value">{{ lastAnswer.faq.jobTitle }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Salary:</span>
                <span class="detail-value">${{ lastAnswer.faq.salary }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Currency:</span>
                <span class="detail-value">{{ lastAnswer.faq.currency }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Period:</span>
                <span class="detail-value">{{ lastAnswer.faq.period }}</span>
              </div>
            </div>
          </div>

          <div v-if="lastAnswer.job" class="entity-info">
            <h4>🔍 Entities Extracted:</h4>
            <div class="entity-tags">
              <span class="entity-tag entity-job">Job: {{ lastAnswer.job }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- History -->
    <div v-if="history.length > 0" class="history-section">
      <h3>📜 Question History</h3>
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

    <!-- Stats -->
    <div class="stats-section">
      <div class="stat-box">
        <div class="stat-value">{{ stats.totalQuestions }}</div>
        <div class="stat-label">Questions Asked</div>
      </div>
      <div class="stat-box">
        <div class="stat-value">{{ stats.successRate }}%</div>
        <div class="stat-label">Success Rate</div>
      </div>
      <div class="stat-box">
        <div class="stat-value">{{ faqs.length }}</div>
        <div class="stat-label">FAQs Available</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { faqEngine } from '../utils/nerEngine.js'

const props = defineProps({
  faqs: Array,
})

const question = ref('')
const lastQuestion = ref('')
const lastAnswer = ref(null)
const history = ref([])

const exampleQuestions = [
  'What is engineer salary?',
  'How much does a nurse earn?',
  'Tell me the driver salary',
  'What do doctors make?',
  'Teacher income?',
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
  max-width: 900px;
}

h2 {
  color: #333;
  margin-bottom: 0.5rem;
}

.subtitle {
  color: #999;
  margin-bottom: 2rem;
}

.question-box {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
  border-radius: 12px;
  margin-bottom: 2rem;
  box-shadow: 0 8px 20px rgba(102, 126, 234, 0.2);
}

.input-group {
  display: flex;
  gap: 1rem;
}

.input {
  flex: 1;
  padding: 1rem;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  transition: all 0.3s;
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
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-ask:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.1);
}

.examples {
  margin-bottom: 2rem;
}

.examples-label {
  color: #999;
  font-size: 0.9rem;
  margin-bottom: 0.75rem;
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
  transition: all 0.3s;
}

.example-btn:hover {
  background: #667eea;
  color: white;
  border-color: #667eea;
}

.answer-section {
  margin-bottom: 2rem;
}

.answer-card {
  background: white;
  border-radius: 12px;
  padding: 2rem;
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.1);
  border-left: 5px solid;
}

.answer-card.answer-success {
  border-left-color: #10b981;
  background: #f0fdf4;
}

.answer-card.answer-error {
  border-left-color: #ef4444;
  background: #fef2f2;
}

.answer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid #e0e0e0;
}

.answer-header h3 {
  margin: 0;
  font-size: 1.2rem;
  color: #333;
}

.question-echo {
  color: #999;
  font-size: 0.9rem;
  max-width: 400px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.answer-content {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.main-answer {
  font-size: 1.1rem;
  color: #333;
  line-height: 1.6;
  padding: 1rem;
  background: white;
  border-radius: 6px;
  border-left: 4px solid #667eea;
}

.alternatives {
  background: white;
  padding: 1rem;
  border-radius: 6px;
}

.alternatives h4 {
  color: #667eea;
  margin-bottom: 0.75rem;
  font-size: 0.95rem;
}

.alt-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.alt-item {
  display: flex;
  gap: 0.75rem;
  padding: 0.5rem 0;
  color: #666;
  font-size: 0.95rem;
}

.alt-number {
  color: #667eea;
  font-weight: 600;
  min-width: 20px;
}

.faq-details {
  background: white;
  padding: 1rem;
  border-radius: 6px;
}

.faq-details h4 {
  color: #667eea;
  margin-bottom: 0.75rem;
  font-size: 0.95rem;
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
}

.detail-label {
  font-weight: 600;
  color: #667eea;
}

.detail-value {
  color: #333;
}

.entity-info {
  background: white;
  padding: 1rem;
  border-radius: 6px;
}

.entity-info h4 {
  color: #667eea;
  margin-bottom: 0.75rem;
  font-size: 0.95rem;
}

.entity-tags {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.entity-tag {
  padding: 0.5rem 1rem;
  background: #f0f0f0;
  border-radius: 6px;
  font-size: 0.9rem;
}

.entity-job {
  background: #dbeafe;
  color: #1e40af;
}

.history-section {
  margin-bottom: 2rem;
}

.history-section h3 {
  color: #333;
  margin-bottom: 1rem;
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
  transition: all 0.3s;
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
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-arrow {
  color: #999;
}

.history-result {
  min-width: 30px;
  text-align: right;
}

.history-result.success {
  color: #10b981;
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

@media (max-width: 768px) {
  .input-group {
    flex-direction: column;
  }

  .btn-ask {
    width: 100%;
  }

  .answer-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .question-echo {
    margin-top: 0.5rem;
  }

  .details-grid {
    grid-template-columns: 1fr;
  }
}
</style>
