<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'

const bookings = ref([])
const error = ref('')

onMounted(async () => {
  try {
    const result = await api.trekker.history()
    bookings.value = result.bookings
  } catch (requestError) {
    error.value = requestError.message
  }
})
</script>

<template>
  <section>
    <h2 class="mb-3">Trek History</h2>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <div class="table-rounded bg-white p-3">
      <div class="table-responsive">
        <table class="table table-hover align-middle mb-0">
          <thead><tr><th>Booking ID</th><th>Trip</th><th>Location</th><th>Booked On</th><th>Trip Dates</th><th>Slots</th><th>Status</th><th>Payment</th><th>Ticket</th></tr></thead>
          <tbody>
            <tr v-for="booking in bookings" :key="booking.id">
              <td>BK-{{ String(booking.id).padStart(6, '0') }}</td><td>{{ booking.trek.name }}</td><td>{{ booking.trek.location }}</td>
              <td>{{ new Date(booking.booking_date).toLocaleString() }}</td>
              <td>{{ booking.trek.start_date || 'Not set' }}<template v-if="booking.trek.end_date"> to {{ booking.trek.end_date }}</template></td>
              <td>{{ booking.participants }}</td><td>{{ booking.status }}</td><td>{{ booking.payment_status }}</td>
              <td><a class="btn btn-sm btn-outline-success" :href="api.trekker.receiptUrl(booking.id)">Download</a></td>
            </tr>
            <tr v-if="!bookings.length"><td colspan="9">No booking history</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>
