<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import Chart from 'chart.js/auto'
import api from '../api'

const data = ref(null)
const error = ref('')
const chartCanvas = ref(null)
let chart
const printedAt = new Date()
const statLabels = {
  treks: 'Total Treks',
  users: 'Users',
  staff: 'Staff',
  bookings: 'Bookings',
}

onMounted(async () => {
  try {
    data.value = await api.admin.dashboard()
    await nextTick()
    chart = new Chart(chartCanvas.value, {
      type: 'bar',
      data: {
        labels: data.value.labels,
        datasets: [{
          label: 'Bookings',
          data: data.value.data,
          backgroundColor: 'rgba(255, 255, 255, 0.72)',
          borderColor: '#fff',
          borderWidth: 1,
          borderRadius: 8,
        }],
      },
      options: {
        responsive: true,
        scales: {
          x: { ticks: { color: '#fff' }, grid: { color: 'rgba(255,255,255,.12)' } },
          y: { beginAtZero: true, ticks: { color: '#fff', precision: 0 }, grid: { color: 'rgba(255,255,255,.12)' } },
        },
        plugins: { legend: { labels: { color: '#fff' } } },
      },
    })
  } catch (requestError) {
    error.value = requestError.message
  }
})

onBeforeUnmount(() => chart?.destroy())

function printReport() {
  window.print()
}
</script>

<template>
  <section>
    <div class="d-flex justify-content-between align-items-center mb-4 no-print">
      <h2 class="mb-0">Admin Dashboard</h2>
      <button class="btn btn-custom btn-dark" type="button" @click="printReport">
        <i class="bi bi-printer"></i> Print Report
      </button>
    </div>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <template v-if="data">
      <div class="print-only admin-print-report">
        <header class="report-header">
          <div><h1>Trekking Management</h1><p>Administrative Operations Report</p></div>
          <div class="report-meta">
            <strong>Report ID</strong><span>ADM-{{ printedAt.toISOString().slice(0, 16).replace(/[-T:]/g, '') }}</span>
            <strong>Printed</strong><span>{{ printedAt.toLocaleString() }}</span>
          </div>
        </header>
        <div class="report-summary">
          <div v-for="(value, key) in data.stats" :key="key"><span>{{ statLabels[key] }}</span><strong>{{ value }}</strong></div>
        </div>
      </div>
      <div class="row g-3 mb-4 dashboard-stats no-print">
        <div v-for="(value, key) in data.stats" :key="key" class="col-md-3">
          <div class="stat-card"><h6>{{ statLabels[key] }}</h6><h3>{{ value }}</h3></div>
        </div>
      </div>
      <div class="card p-3 mb-4 no-print">
        <h5>Bookings by Trek</h5>
        <canvas ref="chartCanvas" height="90"></canvas>
      </div>
      <div class="table-rounded bg-white p-3 mb-4 print-section">
        <h5>All Treks</h5>
        <table class="table table-hover mb-0">
          <thead><tr><th>Name</th><th>Location</th><th>Difficulty</th><th>Duration</th><th>Available Slots</th><th>Total Slots</th><th>Status</th></tr></thead>
          <tbody>
            <tr v-for="trek in data.treks" :key="trek.id">
              <td>{{ trek.name }}</td><td>{{ trek.location }}</td><td>{{ trek.difficulty }}</td><td>{{ trek.duration || 'Not specified' }}</td>
              <td>{{ trek.available_slots }}</td><td>{{ trek.total_slots }}</td><td>{{ trek.status }}</td>
            </tr>
            <tr v-if="!data.treks.length"><td colspan="7">No treks</td></tr>
          </tbody>
        </table>
      </div>
      <div class="table-rounded bg-white p-3 print-section">
        <h5>All Bookings</h5>
        <table class="table table-hover mb-0">
          <thead><tr><th>Booking ID</th><th>Booking Date</th><th>Trek</th><th>Trekker</th><th>Email</th><th>Participants</th><th>Status</th><th>Payment</th></tr></thead>
          <tbody>
            <tr v-for="booking in data.bookings" :key="booking.id">
              <td>BK-{{ String(booking.id).padStart(6, '0') }}</td>
              <td>{{ new Date(booking.booking_date).toLocaleString() }}</td>
              <td>{{ booking.trek.name }}</td><td>{{ booking.trekker.username }}</td><td>{{ booking.trekker.email }}</td>
              <td>{{ booking.participants }}</td><td>{{ booking.status }}</td><td>{{ booking.payment_status }}</td>
            </tr>
            <tr v-if="!data.bookings.length"><td colspan="8">No bookings</td></tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>
</template>
