<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'

const route = useRoute()
const trek = ref(null)
const bookings = ref([])
const error = ref('')

onMounted(async () => {
  try {
    const result = await api.staff.participants(route.params.id)
    trek.value = result.trek
    bookings.value = result.bookings
  } catch (requestError) {
    error.value = requestError.message
  }
})
</script>

<template>
  <section>
    <template v-if="trek">
      <h2 class="mb-3">{{ trek.name }} Participants</h2>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div class="table-rounded bg-white p-3">
        <table class="table table-hover mb-0">
          <thead><tr><th>Name</th><th>Email</th><th>Participants</th><th>Status</th><th>Payment</th></tr></thead>
          <tbody>
            <tr v-for="booking in bookings" :key="booking.id">
              <td>{{ booking.trekker.username }}</td><td>{{ booking.trekker.email }}</td><td>{{ booking.participants }}</td><td>{{ booking.status }}</td><td>{{ booking.payment_status }}</td>
            </tr>
            <tr v-if="!bookings.length"><td colspan="5">No participants</td></tr>
          </tbody>
        </table>
      </div>
    </template>
    <div v-else-if="error" class="alert alert-danger">{{ error }}</div>
    <p v-else>Loading participants…</p>
  </section>
</template>
