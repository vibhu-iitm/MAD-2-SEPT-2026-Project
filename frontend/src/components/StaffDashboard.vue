<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import api from '../api'

const data = ref(null)
const updates = ref({})
const error = ref('')

onMounted(async () => {
  try {
    data.value = await api.staff.dashboard()
    for (const trek of data.value.treks) {
      updates.value[trek.id] = { slots: trek.available_slots, status: trek.status }
    }
  } catch (requestError) {
    error.value = requestError.message
  }
})

async function updateTrek(trek) {
  error.value = ''
  try {
    await api.staff.updateTrek(trek.id, updates.value[trek.id])
    const refreshed = await api.staff.dashboard()
    data.value = refreshed
    for (const updatedTrek of refreshed.treks) {
      updates.value[updatedTrek.id] = {
        slots: updatedTrek.available_slots,
        status: updatedTrek.status,
      }
    }
  } catch (requestError) {
    error.value = requestError.message
  }
}

function printReport() {
  window.print()
}

function printEvent(trekId) {
  const reports = document.querySelectorAll('.event-report')
  reports.forEach((report) => report.classList.toggle('print-excluded', report.id !== `eventReport${trekId}`))
  window.print()
  reports.forEach((report) => report.classList.remove('print-excluded'))
}
</script>

<template>
  <section>
    <h2 class="mb-4">Staff Dashboard</h2>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <template v-if="data">
      <div class="no-print">
        <div class="row g-3 mb-4 dashboard-stats">
          <div class="col-md-4"><div class="stat-card"><h6>Assigned Treks</h6><h3>{{ data.treks.length }}</h3></div></div>
          <div class="col-md-4"><div class="stat-card"><h6>Participants</h6><h3>{{ data.participants }}</h3></div></div>
          <div class="col-md-4"><div class="stat-card"><h6>Ongoing Treks</h6><h3>{{ data.ongoing }}</h3></div></div>
        </div>
        <div class="table-rounded bg-white p-3">
          <table class="table table-hover mb-0">
            <thead><tr><th>Trek</th><th>Location</th><th>Slots</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              <template v-for="trek in data.treks" :key="trek.id">
                <tr>
                  <td>{{ trek.name }}</td><td>{{ trek.location }}</td><td>{{ trek.available_slots }}</td><td>{{ trek.status }}</td>
                  <td class="text-nowrap">
                    <RouterLink class="btn btn-sm btn-outline-primary me-1" :to="`/staff/treks/${trek.id}/participants`">Participants</RouterLink>
                    <button class="btn btn-sm btn-outline-secondary" type="button" data-bs-toggle="collapse" :data-bs-target="`#update${trek.id}`">Update</button>
                  </td>
                </tr>
                <tr class="collapse" :id="`update${trek.id}`">
                  <td colspan="5">
                    <form class="d-flex gap-2" @submit.prevent="updateTrek(trek)">
                      <input v-model.number="updates[trek.id].slots" class="form-control" type="number" min="0" required>
                      <select v-model="updates[trek.id].status" class="form-select">
                        <option>Open</option><option>Full</option><option>Pending</option><option>Completed</option><option>Closed</option>
                      </select>
                      <button class="btn btn-custom btn-primary" type="submit">Save</button>
                    </form>
                  </td>
                </tr>
              </template>
              <tr v-if="!data.treks.length"><td colspan="5">No assigned treks</td></tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h3>Event Participant Report</h3>
        <button class="btn btn-primary no-print" type="button" @click="printReport">Print All</button>
      </div>
      <div class="print-only staff-print-report">
        <header class="report-header">
          <div><h1>Trekking Management</h1><p>Event Participant Report</p></div>
          <div class="report-meta">
            <strong>Report ID</strong><span>STF-{{ new Date().toISOString().slice(0, 16).replace(/[-T:]/g, '') }}</span>
            <strong>Printed</strong><span>{{ new Date().toLocaleString() }}</span>
          </div>
        </header>
      </div>
      <section v-for="report in data.reports" :id="`eventReport${report.trek.id}`" :key="report.trek.id" class="event-report table-rounded bg-white p-3 mb-4">
        <button class="btn btn-primary no-print mb-3" type="button" @click="printEvent(report.trek.id)">Print This Event</button>
        <h4>{{ report.trek.name }}</h4>
        <p>{{ report.trek.location }} | {{ report.trek.start_date || 'Date not set' }}<template v-if="report.trek.end_date"> to {{ report.trek.end_date }}</template></p>
        <p><strong>Total Participants:</strong> {{ report.count }}</p>
        <table class="table table-bordered mb-0">
          <thead><tr><th>Participant</th><th>Email</th><th>Contact</th><th>Participants</th><th>Booking Date</th></tr></thead>
          <tbody>
            <tr v-for="booking in report.bookings" :key="booking.id">
              <td>{{ booking.trekker.username }}</td><td>{{ booking.trekker.email }}</td><td>{{ booking.trekker.contact_number || 'Not provided' }}</td>
              <td>{{ booking.participants }}</td><td>{{ new Date(booking.booking_date).toLocaleDateString() }}</td>
            </tr>
            <tr v-if="!report.bookings.length"><td colspan="5">No participants booked</td></tr>
          </tbody>
        </table>
      </section>
      <p v-if="!data.reports.length">No assigned events to report.</p>
    </template>
  </section>
</template>
