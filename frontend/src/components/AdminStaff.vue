<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../api'

const staff = ref([])
const unassignedTreks = ref([])
const showCreate = ref(false)
const assign = reactive({ staff_id: '', trek_id: '' })
const form = reactive({ username: '', email: '', password: '', contact: '', experience: '', specialization: '' })
const query = ref('')
const error = ref('')
const notice = ref('')
const filteredStaff = computed(() => staff.value.filter((profile) =>
  `${profile.username} ${profile.email} ${profile.experience} ${profile.status}`.toLowerCase().includes(query.value.toLowerCase()),
))

async function load() {
  try {
    const result = await api.admin.staff()
    staff.value = result.staff
    unassignedTreks.value = result.unassigned_treks
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function createStaff() {
  error.value = ''
  notice.value = ''
  try {
    await api.admin.createStaff(form)
    notice.value = 'Staff account created and is waiting for approval.'
    Object.assign(form, { username: '', email: '', password: '', contact: '', experience: '', specialization: '' })
    showCreate.value = false
    await load()
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function changeStatus(profile, action) {
  error.value = ''
  try {
    await api.admin.updateStaffStatus(profile.id, action)
    await load()
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function assignTrek() {
  error.value = ''
  try {
    await api.admin.assignStaff(assign.staff_id, assign.trek_id)
    assign.staff_id = ''
    assign.trek_id = ''
    await load()
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(load)
</script>

<template>
  <section>
    <div class="d-flex justify-content-between mb-3">
      <h2>Staff</h2>
      <button class="btn btn-custom btn-danger" type="button" @click="showCreate = !showCreate">{{ showCreate ? 'Cancel' : 'Create New' }}</button>
    </div>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <div v-if="notice" class="alert alert-success">{{ notice }}</div>
    <div v-if="showCreate" class="card p-4 mb-3">
      <form @submit.prevent="createStaff">
        <div class="row g-3">
          <div class="col-md-6"><label class="form-label">Username</label><input v-model="form.username" class="form-control" required></div>
          <div class="col-md-6"><label class="form-label">Email</label><input v-model="form.email" class="form-control" type="email" required></div>
          <div class="col-md-4"><label class="form-label">Password</label><input v-model="form.password" class="form-control" type="password" minlength="6" required></div>
          <div class="col-md-4"><label class="form-label">Contact</label><input v-model="form.contact" class="form-control" required></div>
          <div class="col-md-4"><label class="form-label">Experience</label><input v-model="form.experience" class="form-control" required></div>
          <div class="col-12"><label class="form-label">Specialization</label><input v-model="form.specialization" class="form-control" required></div>
        </div>
        <button class="btn btn-custom btn-danger mt-3">Create Staff</button>
      </form>
    </div>
    <div class="search-pill input-group mb-3"><input v-model="query" class="form-control" placeholder="Search staff"></div>
    <div class="table-rounded bg-white p-3">
      <table class="table table-hover mb-0">
        <thead><tr><th>Name</th><th>Email</th><th>Experience</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
          <tr v-for="profile in filteredStaff" :key="profile.id">
            <td>{{ profile.username }}</td><td>{{ profile.email }}</td><td>{{ profile.experience }}</td><td>{{ profile.status }}</td>
            <td class="text-nowrap">
              <button v-if="!['active', 'approved'].includes(profile.status)" class="btn btn-sm btn-success me-1" type="button" @click="changeStatus(profile, 'approve')">Approve</button>
              <button class="btn btn-sm btn-danger" type="button" @click="changeStatus(profile, 'blacklist')">Blacklist</button>
            </td>
          </tr>
          <tr v-if="!filteredStaff.length"><td colspan="5">No staff match the search.</td></tr>
        </tbody>
      </table>
    </div>
    <div class="table-rounded bg-white p-3 mt-4">
      <h5>Assign Trek</h5>
      <form class="row g-2" @submit.prevent="assignTrek">
        <div class="col-md-5">
          <select v-model="assign.staff_id" class="form-select" required>
            <option disabled value="">Select staff</option>
            <option v-for="profile in staff" :key="profile.id" :value="profile.id">{{ profile.username }}</option>
          </select>
        </div>
        <div class="col-md-5">
          <select v-model="assign.trek_id" class="form-select" required>
            <option disabled value="">Select trek</option>
            <option v-for="trek in unassignedTreks" :key="trek.id" :value="trek.id">{{ trek.name }}</option>
          </select>
        </div>
        <div class="col-md-2"><button class="btn btn-custom btn-danger w-100" type="submit">Assign</button></div>
      </form>
    </div>
  </section>
</template>
