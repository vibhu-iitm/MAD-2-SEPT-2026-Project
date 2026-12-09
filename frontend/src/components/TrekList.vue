<script setup>
import { onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import api from '../api'

const filters = reactive({ difficulty: '', location: '' })
const treks = ref([])
const error = ref('')

async function load() {
  error.value = ''
  try {
    const result = await api.trekker.treks(filters)
    treks.value = result.treks
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h2 class="mb-3">Browse Treks</h2>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <form class="row g-2 mb-4" @submit.prevent="load">
      <div class="col-md-4">
        <select v-model="filters.difficulty" class="form-select"><option value="">All difficulties</option><option>Easy</option><option>Moderate</option><option>Hard</option></select>
      </div>
      <div class="col-md-4"><input v-model="filters.location" class="form-control" placeholder="Location"></div>
      <div class="col-md-4"><button class="btn btn-custom btn-success w-100" type="submit">Filter</button></div>
    </form>
    <div class="row g-4">
      <div v-for="trek in treks" :key="trek.id" class="col-md-4">
        <div :class="['trek-card', { 'trek-card-unavailable': ['Closed', 'Completed'].includes(trek.status) }]">
          <div class="trek-card-media position-relative">
            <img v-if="trek.image_url" :src="trek.image_url" :alt="trek.name">
            <span class="badge-slots">{{ ['Closed', 'Completed'].includes(trek.status) ? trek.status : `${trek.available_slots} slots` }}</span>
          </div>
          <div class="p-3">
            <h5>{{ trek.name }}</h5><p>{{ trek.location }}</p><p>{{ trek.difficulty }} | {{ trek.duration }}</p>
            <button v-if="['Closed', 'Completed'].includes(trek.status)" class="btn btn-secondary" type="button" disabled>Trip {{ trek.status }}</button>
            <RouterLink v-else class="btn btn-custom btn-success" :to="`/trekker/treks/${trek.id}`">View Trip</RouterLink>
          </div>
        </div>
      </div>
      <div v-if="!treks.length" class="col-12">No treks match the filters.</div>
    </div>
  </section>
</template>
