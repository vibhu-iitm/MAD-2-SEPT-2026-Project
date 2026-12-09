<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'

const users = ref([])
const error = ref('')

async function load() {
  try {
    const result = await api.admin.users()
    users.value = result.users
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function blacklist(user) {
  if (!window.confirm(`Blacklist ${user.username}?`)) return
  error.value = ''
  try {
    await api.admin.blacklistUser(user.id)
    users.value = users.value.filter((item) => item.id !== user.id)
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h2 class="mb-3">Trekkers</h2>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <div class="table-rounded bg-white p-3">
      <table class="table table-hover mb-0">
        <thead><tr><th>Name</th><th>Login ID</th><th>Email</th><th>Contact</th><th>Actions</th></tr></thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>{{ user.username }}</td><td>{{ user.user_id }}</td><td>{{ user.email }}</td><td>{{ user.contact_number }}</td>
            <td><button class="btn btn-sm btn-danger" type="button" @click="blacklist(user)">Blacklist</button></td>
          </tr>
          <tr v-if="!users.length"><td colspan="5">No trekkers</td></tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
