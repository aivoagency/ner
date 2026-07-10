<template>
  <div class="view-faqs" style="direction: rtl; text-align: right;">
    <div class="stats">
      <div class="stat-card">
        <div class="stat-number">{{ faqs.length }}</div>
        <div class="stat-label">مجموع FAQ</div>
      </div>
      <div class="stat-card">
        <div class="stat-number">{{ salarySum }}</div>
        <div class="stat-label">کل حقوق</div>
      </div>
      <div class="stat-card">
        <div class="stat-number">{{ averageSalary }}</div>
        <div class="stat-label">میانگین حقوق</div>
      </div>
    </div>

    <div class="search-bar">
      <input
        v-model="searchQuery"
        type="text"
        placeholder="🔍 جستجو FAQ..."
        class="search-input"
      />
    </div>

    <div v-if="filteredFaqs.length === 0" class="empty-state">
      <p>📭 FAQ‌ای یافت نشد</p>
    </div>

    <div v-else class="faqs-grid">
      <div v-for="faq in filteredFaqs" :key="faq.id" class="faq-card">
        <div class="faq-header">
          <h3>{{ faq.jobTitle }}</h3>
          <span class="badge">ID: {{ faq.id }}</span>
        </div>

        <div class="faq-content">
          <div class="info-row">
            <span class="label">حقوق:</span>
            <span class="value">{{ faq.salary }} {{ faq.currency }}</span>
          </div>
          <div class="info-row">
            <span class="label">واحد:</span>
            <span class="value">{{ faq.period }}</span>
          </div>
          <div class="info-row">
            <span class="label">توضیح:</span>
            <span class="value">{{ faq.fact }}</span>
          </div>
        </div>

        <div class="faq-actions">
          <button class="btn-edit" @click="openEditModal(faq)">✏️ ویرایش</button>
          <button class="btn-delete" @click="$emit('delete', faq.id)">🗑️ حذف</button>
        </div>
      </div>
    </div>

    <div v-if="editingFaq" class="modal-overlay" @click="closeEditModal">
      <div class="modal" @click.stop style="direction: rtl;">
        <div class="modal-header">
          <h2>ویرایش FAQ</h2>
          <button class="close-btn" @click="closeEditModal">✕</button>
        </div>

        <div class="modal-body">
          <div class="form-group">
            <label>عنوان حرفه:</label>
            <input v-model="editForm.jobTitle" type="text" class="input" />
          </div>
          <div class="form-group">
            <label>حقوق:</label>
            <input v-model.number="editForm.salary" type="number" class="input" />
          </div>
        </div>

        <div class="modal-actions">
          <button class="btn-cancel" @click="closeEditModal">انصراف</button>
          <button class="btn-save" @click="saveEdit">ذخیره</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  faqs: Array,
})

const emit = defineEmits(['delete', 'update'])

const searchQuery = ref('')
const editingFaq = ref(null)
const editForm = ref(null)

const filteredFaqs = computed(() => {
  return props.faqs.filter(faq =>
    faq.jobTitle.includes(searchQuery.value)
  )
})

const salarySum = computed(() => {
  const sum = props.faqs.reduce((total, faq) => total + parseInt(faq.salary), 0)
  return `${sum.toLocaleString()}`
})

const averageSalary = computed(() => {
  if (props.faqs.length === 0) return '0'
  const sum = props.faqs.reduce((total, faq) => total + parseInt(faq.salary), 0)
  const average = Math.round(sum / props.faqs.length)
  return average.toLocaleString()
})

const openEditModal = (faq) => {
  editingFaq.value = faq
  editForm.value = {
    jobTitle: faq.jobTitle,
    salary: faq.salary,
    currency: faq.currency,
    period: faq.period,
  }
}

const closeEditModal = () => {
  editingFaq.value = null
  editForm.value = null
}

const saveEdit = () => {
  if (editingFaq.value && editForm.value) {
    emit('update', editingFaq.value.id, editForm.value)
    closeEditModal()
  }
}
</script>

<style scoped>
.view-faqs {
  width: 100%;
}

.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 1.5rem;
  border-radius: 8px;
  text-align: center;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.stat-number {
  font-size: 2rem;
  font-weight: bold;
  margin-bottom: 0.5rem;
}

.stat-label {
  font-size: 0.9rem;
  opacity: 0.9;
}

.search-bar {
  display: flex;
  gap: 1rem;
  margin-bottom: 2rem;
  direction: rtl;
}

.search-input {
  flex: 1;
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.search-input:focus {
  outline: none;
  border-color: #667eea;
}

.empty-state {
  text-align: center;
  padding: 3rem;
  color: #999;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.faqs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 1.5rem;
}

.faq-card {
  background: white;
  border: 2px solid #f0f0f0;
  border-radius: 8px;
  padding: 1.5rem;
}

.faq-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.1);
  border-color: #667eea;
}

.faq-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid #f0f0f0;
  direction: rtl;
}

.faq-header h3 {
  margin: 0;
  color: #333;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.badge {
  background: #667eea;
  color: white;
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.8rem;
}

.faq-content {
  margin-bottom: 1.5rem;
  text-align: right;
  direction: rtl;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 0.75rem;
  gap: 1rem;
  direction: rtl;
}

.label {
  font-weight: 600;
  color: #667eea;
  min-width: 80px;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.value {
  color: #555;
  flex: 1;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.faq-actions {
  display: flex;
  gap: 0.5rem;
}

.btn-edit,
.btn-delete {
  flex: 1;
  padding: 0.6rem 1rem;
  border: none;
  border-radius: 6px;
  font-size: 0.9rem;
  cursor: pointer;
  font-weight: 600;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.btn-edit {
  background: #667eea;
  color: white;
}

.btn-delete {
  background: #ff6b6b;
  color: white;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal {
  background: white;
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  width: 90%;
  max-width: 500px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 2px solid #f0f0f0;
}

.modal-header h2 {
  margin: 0;
  color: #333;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #999;
}

.modal-body {
  padding: 1.5rem;
}

.form-group {
  margin-bottom: 1.5rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.5rem;
  font-weight: 600;
  color: #333;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.input {
  width: 100%;
  padding: 0.75rem;
  border: 2px solid #e0e0e0;
  border-radius: 6px;
  font-size: 1rem;
}

.input:focus {
  outline: none;
  border-color: #667eea;
}

.modal-actions {
  display: flex;
  gap: 1rem;
  padding: 1.5rem;
  border-top: 2px solid #f0f0f0;
}

.btn-cancel,
.btn-save {
  flex: 1;
  padding: 0.75rem;
  border: none;
  border-radius: 6px;
  font-size: 1rem;
  cursor: pointer;
  font-weight: 600;
  font-family: 'Vazirmatn', 'Tahoma', sans-serif;
}

.btn-cancel {
  background: #f0f0f0;
  color: #333;
}

.btn-save {
  background: #667eea;
  color: white;
}
</style>
