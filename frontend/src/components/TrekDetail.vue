<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import api from '../api'

const route = useRoute()
const router = useRouter()
const trek = ref(null)
const alreadyBooked = ref(false)
const error = ref('')
const booking = ref(false)

async function load() {
  try {
    const result = await api.trekker.trek(route.params.id)
    trek.value = result.trek
    alreadyBooked.value = result.already_booked
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function book() {
  error.value = ''
  booking.value = true
  try {
    await api.trekker.book(trek.value.id)
    await router.push('/trekker/bookings')
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    booking.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-if="error" class="alert alert-danger">{{ error }}</div>
  <p v-if="!trek && !error">Loading trek…</p>
  <div v-if="trek" class="card trek-detail-card overflow-hidden">
    <div v-if="trek.image_url" class="trek-detail-media"><img :src="trek.image_url" :alt="trek.name"></div>
    <div class="p-4">
      <div class="d-flex justify-content-between align-items-start">
        <div><h2>{{ trek.name }}</h2><p class="text-muted">{{ trek.location }}</p></div>
        <span class="badge text-bg-success">{{ trek.available_slots }} slots available</span>
      </div>
      <div class="row g-3 my-3">
        <div class="col-md-4"><strong>Difficulty</strong><div>{{ trek.difficulty }}</div></div>
        <div class="col-md-4"><strong>Duration</strong><div>{{ trek.duration || 'Not specified' }}</div></div>
        <div class="col-md-4"><strong>Status</strong><div>{{ trek.status }}</div></div>
        <div class="col-md-6"><strong>Start Date</strong><div>{{ trek.start_date || 'Not set' }}</div></div>
        <div class="col-md-6"><strong>End Date</strong><div>{{ trek.end_date || 'Not set' }}</div></div>
      </div>
      <h4>About this trip</h4><p>{{ trek.description || 'Trip details will be provided by the organizer.' }}</p>
      <button v-if="alreadyBooked" class="btn btn-secondary mt-3" type="button" disabled>Already Booked</button>
      <button v-else-if="trek.status !== 'Open'" class="btn btn-secondary mt-3" type="button" disabled>{{ trek.status }} - Booking Unavailable</button>
      <button v-else-if="trek.available_slots > 0" class="btn btn-custom btn-success mt-3" type="button" :disabled="booking" @click="book">{{ booking ? 'Booking…' : 'Book This Trip' }}</button>
      <button v-else class="btn btn-secondary mt-3" type="button" disabled>Fully Booked</button>
      <RouterLink class="btn btn-outline-secondary rounded-pill mt-3 ms-2" to="/trekker/treks">Back to Treks</RouterLink>
    </div>
  </div>
</template>
