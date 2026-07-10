<template>
  <div class="add-faq">
    <h2>➕ Add New FAQ</h2>
    <p class="subtitle">Add a new job and salary information to the database</p>

    <form @submit.prevent="handleSubmit" class="form">
      <div class="form-group">
        <label for="jobTitle">Job Title *</label>
        <input
          id="jobTitle"
          v-model="form.jobTitle"
          type="text"
          placeholder="e.g., Software Architect"
          required
          class="input"
        />
        <small>The professional title for this job</small>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label for="salary">Salary *</label>
          <input
            id="salary"
            v-model.number="form.salary"
            type="number"
            placeholder="e.g., 15000"
            min="0"
            required
            class="input"
          />
          <small>Monthly salary amount</small>
        </div>

        <div class="form-group">
          <label for="currency">Currency *</label>
          <select id="currency" v-model="form.currency" required class="input">
            <option>USD</option>
            <option>EUR</option>
            <option>GBP</option>
            <option>JPY</option>
            <option>CAD</option>
            <option>AUD</option>
          </select>
          <small>Currency type</small>
        </div>
      </div>

      <div class="form-group">
        <label for="period">Period *</label>
        <select id="period" v-model="form.period" required class="input">
          <option>per month</option>
          <option>per year</option>
          <option>per hour</option>
          <option>per day</option>
        </select>
        <small>Payment period</small>
      </div>

      <div class="preview">
        <h3>Preview:</h3>
        <div class="preview-box">
          <p>{{ previewText }}</p>
        </div>
      </div>

      <button type="submit" class="btn-submit">Add FAQ</button>

      <div v-if="message" :class="['message', messageType]">
        {{ message }}
      </div>
    </form>

    <div class="tips">
      <h3>💡 Tips:</h3>
      <ul>
        <li>Use clear, specific job titles</li>
        <li>Include accurate salary information</li>
        <li>Common periods: "per month" or "per year"</li>
        <li>The system will create aliases automatically</li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const emit = defineEmits(['add'])

const form = ref({
  jobTitle: '',
  salary: '',
  currency: 'USD',
  period: 'per month',
})

const message = ref('')
const messageType = ref('')

const previewText = computed(() => {
  if (!form.value.jobTitle || !form.value.salary) {
    return 'Your FAQ preview will appear here...'
  }
  return `The salary of a ${form.value.jobTitle.toLowerCase()} is $${form.value.salary} ${form.value.currency} ${form.value.period}.`
})

const handleSubmit = () => {
  if (!form.value.jobTitle.trim()) {
    message.value = '❌ Please enter a job title'
    messageType.value = 'error'
    return
  }

  if (!form.value.salary || form.value.salary <= 0) {
    message.value = '❌ Please enter a valid salary'
    messageType.value = 'error'
    return
  }

  try {
    emit('add', {
      jobTitle: form.value.jobTitle.trim(),
      salary: form.value.salary.toString(),
      currency: form.value.currency,
      period: form.value.period,
    })

    message.value = `✅ FAQ added successfully for ${form.value.jobTitle}!`
    messageType.value = 'success'

    // Reset form
    form.value = {
      jobTitle: '',
      salary: '',
      currency: 'USD',
      period: 'per month',
    }

    // Clear message after 3 seconds
    setTimeout(() => {
      message.value = ''
    }, 3000)
  } catch (error) {
    message.value = '❌ Error adding FAQ'
    messageType.value = 'error'
  }
}
</script>

<style scoped>
.add-faq {
  max-width: 600px;
}

h2 {
  color: #333;
  margin-bottom: 0.5rem;
}

.subtitle {
  color: #999;
  margin-bottom: 2rem;
}

.form {
  background: #f9f9f9;
  padding: 2rem;
  border-radius: 8px;
  margin-bottom: 2rem;
}

.form-group {
  margin-bottom: 1.5rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-group label {
  display: block;
  font-weight: 600;
  color: #333;
  margin-bottom: 0.5rem;
}

.input {
  width: 100%;
  padding: 0.75rem;
  border: 2px solid #e0e0e0;
  border-radius: 6px;
  font-size: 1rem;
  transition: border-color 0.3s;
}

.input:focus {
  outline: none;
  border-color: #667eea;
}

small {
  display: block;
  color: #999;
  font-size: 0.85rem;
  margin-top: 0.25rem;
}

.preview {
  background: white;
  padding: 1.5rem;
  border-radius: 6px;
  margin: 1.5rem 0;
  border: 2px solid #667eea;
}

.preview h3 {
  font-size: 0.9rem;
  color: #667eea;
  margin-bottom: 0.75rem;
}

.preview-box {
  background: #f0f5ff;
  padding: 1rem;
  border-radius: 6px;
  color: #333;
  font-style: italic;
}

.btn-submit {
  width: 100%;
  padding: 1rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-submit:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(102, 126, 234, 0.4);
}

.btn-submit:active {
  transform: translateY(0);
}

.message {
  margin-top: 1rem;
  padding: 1rem;
  border-radius: 6px;
  text-align: center;
  font-weight: 600;
}

.message.success {
  background: #d4edda;
  color: #155724;
  border: 1px solid #c3e6cb;
}

.message.error {
  background: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.tips {
  background: #fff9e6;
  padding: 1.5rem;
  border-radius: 8px;
  border-left: 4px solid #ffc107;
}

.tips h3 {
  color: #333;
  margin-bottom: 1rem;
}

.tips ul {
  list-style: none;
  padding: 0;
}

.tips li {
  padding: 0.5rem 0;
  color: #666;
  padding-left: 1.5rem;
  position: relative;
}

.tips li:before {
  content: '→';
  position: absolute;
  left: 0;
  color: #ffc107;
  font-weight: bold;
}

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
