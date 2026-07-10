<template>
  <div class="add-faq" style="direction: rtl; text-align: right;">
    <h2>➕ افزودن FAQ</h2>
    <p class="subtitle">یک حرفه و اطلاعات حقوق جدید به پایگاه داده اضافه کنید</p>

    <form @submit.prevent="handleSubmit" class="form">
      <div class="form-group">
        <label for="jobTitle">عنوان حرفه *</label>
        <input
          id="jobTitle"
          v-model="form.jobTitle"
          type="text"
          placeholder="مثال: خلبان"
          required
          class="input"
        />
        <small>عنوان حرفه‌ی پیشه‌ای</small>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label for="salary">حقوق *</label>
          <input
            id="salary"
            v-model.number="form.salary"
            type="number"
            placeholder="مثال: 15000"
            min="0"
            required
            class="input"
          />
          <small>مبلغ حقوق ماهانه</small>
        </div>

        <div class="form-group">
          <label for="currency">ارز *</label>
          <select id="currency" v-model="form.currency" required class="input">
            <option>تومان</option>
            <option>ریال</option>
            <option>دولار</option>
          </select>
          <small>نوع ارز</small>
        </div>
      </div>

      <div class="preview">
        <h3>پیش‌نمایش:</h3>
        <div class="preview-box">
          <p>{{ previewText }}</p>
        </div>
      </div>

      <button type="submit" class="btn-submit">افزودن FAQ</button>

      <div v-if="message" :class="['message', messageType]">
        {{ message }}
      </div>
    </form>

    <div class="tips">
      <h3>💡 نکات:</h3>
      <ul>
        <li>عنوان حرفه را به‌طور واضح وارد کنید</li>
        <li>مبلغ حقوق را دقیق وارد کنید</li>
        <li>سیستم خودکار نام‌های مرادف ایجاد می‌کند</li>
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
  currency: 'تومان',
  period: 'در ماه',
})

const message = ref('')
const messageType = ref('')

const previewText = computed(() => {
  if (!form.value.jobTitle || !form.value.salary) {
    return 'پیش‌نمایش FAQ اینجا ظاهر می‌شود...'
  }
  return `حقوق ${form.value.jobTitle} ${form.value.salary} ${form.value.currency} ${form.value.period} است.`
})

const handleSubmit = () => {
  if (!form.value.jobTitle.trim()) {
    message.value = '❌ لطفاً عنوان حرفه را وارد کنید'
    messageType.value = 'error'
    return
  }

  if (!form.value.salary || form.value.salary <= 0) {
    message.value = '❌ لطفاً حقوق معتبر وارد کنید'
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

    message.value = `✅ FAQ برای ${form.value.jobTitle} با موفقیت اضافه شد!`
    messageType.value = 'success'

    form.value = {
      jobTitle: '',
      salary: '',
      currency: 'تومان',
      period: 'در ماه',
    }

    setTimeout(() => {
      message.value = ''
    }, 3000)
  } catch (error) {
    message.value = '❌ خطا در اضافه کردن FAQ'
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.subtitle {
  color: #999;
  margin-bottom: 2rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.input {
  width: 100%;
  padding: 0.75rem;
  border: 2px solid #e0e0e0;
  border-radius: 6px;
  font-size: 1rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.preview-box {
  background: #f0f5ff;
  padding: 1rem;
  border-radius: 6px;
  color: #333;
  font-style: italic;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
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
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.btn-submit:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(102, 126, 234, 0.4);
}

.message {
  margin-top: 1rem;
  padding: 1rem;
  border-radius: 6px;
  text-align: center;
  font-weight: 600;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.message.success {
  background: #d4edda;
  color: #155724;
}

.message.error {
  background: #f8d7da;
  color: #721c24;
}

.tips {
  background: #fff9e6;
  padding: 1.5rem;
  border-radius: 8px;
  border-right: 4px solid #ffc107;
}

.tips h3 {
  color: #333;
  margin-bottom: 1rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.tips ul {
  list-style: none;
  padding: 0;
}

.tips li {
  padding: 0.5rem 0;
  color: #666;
  padding-right: 1.5rem;
  position: relative;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.tips li:before {
  content: '←';
  position: absolute;
  right: 0;
  color: #ffc107;
  font-weight: bold;
}

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
