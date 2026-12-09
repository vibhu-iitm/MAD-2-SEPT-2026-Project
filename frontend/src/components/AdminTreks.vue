<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import api from '../api'

const treks = ref([])
const query = ref('')
const error = ref('')
const loading = ref(true)
const filtered = computed(() => treks.value.filter((trek) =>
  `${trek.name} ${trek.location} ${trek.difficulty} ${trek.status}`.toLowerCase().includes(query.value.toLowerCase()),
))

async function load() {
  loading.value = true
  try {
    const result = await api.admin.treks()
    treks.value = result.treks
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}

async function remove(trek) {
  if (!window.confirm(`Delete ${trek.name}?`)) return
  error.value = ''
  try {
    await api.admin.deleteTrek(trek.id)
    treks.value = treks.value.filter((item) => item.id !== trek.id)
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(load)
</script>

<template>
  <section>
    <div class="d-flex justify-content-between align-items-center mb-3">
      <h2>Treks</h2>
      <RouterLink class="btn btn-custom btn-danger" to="/admin/treks/new">Add Trek</RouterLink>
    </div>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <div class="search-pill input-group mb-3">
      <input v-model="query" class="form-control" placeholder="Search treks" aria-label="Search treks">
    </div>
    <div class="table-rounded bg-white p-3">
      <p v-if="loading">Loading treks…</p>
      <table v-else class="table table-hover mb-0">
        <thead><tr><th>Name</th><th>Location</th><th>Difficulty</th><th>Slots</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
          <tr v-for="trek in filtered" :key="trek.id">
            <td>{{ trek.name }}</td><td>{{ trek.location }}</td><td>{{ trek.difficulty }}</td>
            <td>{{ trek.available_slots }}/{{ trek.total_slots }}</td><td>{{ trek.status }}</td>
            <td class="text-nowrap">
              <RouterLink class="btn btn-sm btn-outline-primary me-1" :to="`/admin/treks/${trek.id}/edit`">Edit</RouterLink>
              <button class="btn btn-sm btn-outline-danger" type="button" @click="remove(trek)">Delete</button>
            </td>
          </tr>
          <tr v-if="!filtered.length"><td colspan="6">No treks match the search.</td></tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
