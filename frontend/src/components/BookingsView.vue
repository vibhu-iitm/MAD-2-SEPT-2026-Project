<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'

const bookings = ref([])
const error = ref('')
const notice = ref('')

async function load() {
  try {
    const result = await api.trekker.bookings()
    bookings.value = result.bookings
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function cancel(booking) {
  if (!window.confirm(`Cancel the booking for ${booking.trek.name}?`)) return
  error.value = ''
  notice.value = ''
  try {
    await api.trekker.cancelBooking(booking.id)
    notice.value = 'Booking cancelled.'
    await load()
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h2 class="mb-3">My Bookings</h2>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <div v-if="notice" class="alert alert-success">{{ notice }}</div>
    <div class="table-rounded bg-white p-3">
      <table class="table table-hover mb-0">
        <thead><tr><th>Trek</th><th>Date</th><th>Participants</th><th>Status</th><th>Payment</th><th>Action</th></tr></thead>
        <tbody>
          <tr v-for="booking in bookings" :key="booking.id">
            <td>{{ booking.trek.name }}</td><td>{{ new Date(booking.booking_date).toLocaleDateString() }}</td>
            <td>{{ booking.participants }}</td><td>{{ booking.status }}</td><td>{{ booking.payment_status }}</td>
            <td class="text-nowrap">
              <a class="btn btn-sm btn-outline-success me-1" :href="api.trekker.receiptUrl(booking.id)">Ticket</a>
              <button v-if="booking.status === 'Booked'" class="btn btn-sm btn-outline-danger" type="button" @click="cancel(booking)">Cancel</button>
            </td>
          </tr>
          <tr v-if="!bookings.length"><td colspan="6">No bookings</td></tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
