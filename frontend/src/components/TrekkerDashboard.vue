<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import api from '../api'

const treks = ref([])
const bookings = ref([])
const error = ref('')

onMounted(async () => {
  try {
    const result = await api.trekker.dashboard()
    treks.value = result.treks
    bookings.value = result.bookings
  } catch (requestError) {
    error.value = requestError.message
  }
})
</script>

<template>
  <section>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <h2 class="mb-3">Trekker Dashboard</h2>
    <div class="d-flex justify-content-between align-items-center">
      <h4>Available Treks</h4>
      <RouterLink to="/trekker/treks">Browse all</RouterLink>
    </div>
    <div class="row g-4 mb-5">
      <div v-for="trek in treks.slice(0, 6)" :key="trek.id" class="col-md-4">
        <div :class="['trek-card', { 'trek-card-unavailable': ['Closed', 'Completed'].includes(trek.status) }]">
          <div class="trek-card-media position-relative">
            <img v-if="trek.image_url" :src="trek.image_url" :alt="trek.name">
            <span class="badge-slots">{{ trek.status === 'Closed' || trek.status === 'Completed' ? trek.status : `${trek.available_slots} slots` }}</span>
          </div>
          <div class="p-3">
            <h5>{{ trek.name }}</h5><p>{{ trek.location }} | {{ trek.difficulty }}</p>
            <button v-if="['Closed', 'Completed'].includes(trek.status)" class="btn btn-secondary" type="button" disabled>Trip {{ trek.status }}</button>
            <RouterLink v-else class="btn btn-custom btn-success" :to="`/trekker/treks/${trek.id}`">View Trip</RouterLink>
          </div>
        </div>
      </div>
      <div v-if="!treks.length" class="col-12"><p>No available treks.</p></div>
    </div>
    <h4>My Bookings</h4>
    <div class="table-rounded bg-white p-3">
      <table class="table table-hover mb-0">
        <thead><tr><th>Trek</th><th>Date</th><th>Participants</th><th>Status</th><th>Payment</th></tr></thead>
        <tbody>
          <tr v-for="booking in bookings" :key="booking.id">
            <td>{{ booking.trek.name }}</td><td>{{ new Date(booking.booking_date).toLocaleDateString() }}</td><td>{{ booking.participants }}</td><td>{{ booking.status }}</td><td>{{ booking.payment_status }}</td>
          </tr>
          <tr v-if="!bookings.length"><td colspan="5">No bookings</td></tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
