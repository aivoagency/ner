<template>
  <div class="view-faqs">
    <div class="stats">
      <div class="stat-card">
        <div class="stat-number">{{ faqs.length }}</div>
        <div class="stat-label">Total FAQs</div>
      </div>
      <div class="stat-card">
        <div class="stat-number">{{ salarySum }}</div>
        <div class="stat-label">Total Salary</div>
      </div>
      <div class="stat-card">
        <div class="stat-number">${{ averageSalary }}</div>
        <div class="stat-label">Average Salary</div>
      </div>
    </div>

    <div class="search-bar">
      <input
        v-model="searchQuery"
        type="text"
        placeholder="🔍 Search FAQs..."
        class="search-input"
      />
      <select v-model="sortBy" class="sort-select">
        <option value="name">Sort by Name</option>
        <option value="salary">Sort by Salary</option>
      </select>
    </div>

    <div v-if="filteredFaqs.length === 0" class="empty-state">
      <p>📭 No FAQs found. Try adding one!</p>
    </div>

    <div v-else class="faqs-grid">
      <div
        v-for="faq in filteredFaqs"
        :key="faq.id"
        class="faq-card"
      >
        <div class="faq-header">
          <h3>{{ faq.jobTitle }}</h3>
          <span class="badge">ID: {{ faq.id }}</span>
        </div>

        <div class="faq-content">
          <div class="info-row">
            <span class="label">Salary:</span>
            <span class="value">${{ faq.salary }}/{{ faq.period.split(' ')[1] }}</span>
          </div>
          <div class="info-row">
            <span class="label">Currency:</span>
            <span class="value">{{ faq.currency }}</span>
          </div>
          <div class="info-row">
            <span class="label">Fact:</span>
            <span class="value">{{ faq.fact }}</span>
          </div>
          <div class="info-row">
            <span class="label">Aliases:</span>
            <div class="aliases">
              <span v-for="alias in faq.aliases" :key="alias" class="alias-tag">
                {{ alias }}
              </span>
            </div>
          </div>
        </div>

        <div class="faq-actions">
          <button class="btn-edit" @click="openEditModal(faq)">✏️ Edit</button>
          <button class="btn-delete" @click="$emit('delete', faq.id)">🗑️ Delete</button>
        </div>
      </div>
    </div>

    <!-- Edit Modal -->
    <div v-if="editingFaq" class="modal-overlay" @click="closeEditModal">
      <div class="modal" @click.stop>
        <div class="modal-header">
          <h2>Edit FAQ</h2>
          <button class="close-btn" @click="closeEditModal">✕</button>
        </div>

        <div class="modal-body">
          <div class="form-group">
            <label>Job Title:</label>
            <input v-model="editForm.jobTitle" type="text" class="input" />
          </div>
          <div class="form-group">
            <label>Salary:</label>
            <input v-model.number="editForm.salary" type="number" class="input" />
          </div>
          <div class="form-group">
            <label>Currency:</label>
            <input v-model="editForm.currency" type="text" class="input" />
          </div>
          <div class="form-group">
            <label>Period:</label>
            <input v-model="editForm.period" type="text" class="input" />
          </div>
        </div>

        <div class="modal-actions">
          <button class="btn-cancel" @click="closeEditModal">Cancel</button>
          <button class="btn-save" @click="saveEdit">Save Changes</button>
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
const sortBy = ref('name')
const editingFaq = ref(null)
const editForm = ref(null)

const filteredFaqs = computed(() => {
  let result = props.faqs.filter(faq =>
    faq.jobTitle.toLowerCase().includes(searchQuery.value.toLowerCase())
  )

  if (sortBy.value === 'name') {
    result.sort((a, b) => a.jobTitle.localeCompare(b.jobTitle))
  } else if (sortBy.value === 'salary') {
    result.sort((a, b) => parseInt(b.salary) - parseInt(a.salary))
  }

  return result
})

const salarySum = computed(() => {
  const sum = props.faqs.reduce((total, faq) => total + parseInt(faq.salary), 0)
  return `$${sum.toLocaleString()}`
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
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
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
  flex-wrap: wrap;
}

.search-input {
  flex: 1;
  min-width: 250px;
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.3s;
}

.search-input:focus {
  outline: none;
  border-color: #667eea;
}

.sort-select {
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  cursor: pointer;
  transition: border-color 0.3s;
}

.sort-select:focus {
  outline: none;
  border-color: #667eea;
}

.empty-state {
  text-align: center;
  padding: 3rem;
  color: #999;
  font-size: 1.1rem;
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
  transition: all 0.3s ease;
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
}

.faq-header h3 {
  font-size: 1.3rem;
  color: #333;
  margin: 0;
}

.badge {
  background: #667eea;
  color: white;
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.8rem;
  font-weight: 600;
}

.faq-content {
  margin-bottom: 1.5rem;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 0.75rem;
  gap: 1rem;
}

.label {
  font-weight: 600;
  color: #667eea;
  min-width: 80px;
}

.value {
  color: #555;
  flex: 1;
}

.aliases {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.alias-tag {
  background: #f0f0f0;
  color: #333;
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.85rem;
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
  transition: all 0.3s;
  font-weight: 600;
}

.btn-edit {
  background: #667eea;
  color: white;
}

.btn-edit:hover {
  background: #5568d3;
}

.btn-delete {
  background: #ff6b6b;
  color: white;
}

.btn-delete:hover {
  background: #ee5a52;
}

/* Modal Styles */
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
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #999;
  transition: color 0.3s;
}

.close-btn:hover {
  color: #333;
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
  transition: all 0.3s;
}

.btn-cancel {
  background: #f0f0f0;
  color: #333;
}

.btn-cancel:hover {
  background: #e0e0e0;
}

.btn-save {
  background: #667eea;
  color: white;
}

.btn-save:hover {
  background: #5568d3;
}

@media (max-width: 768px) {
  .stats {
    grid-template-columns: 1fr;
  }

  .faqs-grid {
    grid-template-columns: 1fr;
  }

  .search-bar {
    flex-direction: column;
  }

  .search-input {
    min-width: 100%;
  }
}
</style>
