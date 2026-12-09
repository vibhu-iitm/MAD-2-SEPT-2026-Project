<script setup>
import { reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const form = reactive({
  username: '',
  email: '',
  role: '',
  contact_number: '',
  password: '',
  confirm_password: '',
})
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const result = await api.auth.register(form)
    await router.push({ path: '/login', query: { registered: result.message } })
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="auth-page">
    <video class="auth-video" autoplay muted loop playsinline>
      <source src="/images/gemini_generated_video_a46d0e29.mp4" type="video/mp4">
    </video>
    <div class="auth-overlay"></div>
    <div class="auth-wrap">
      <form class="auth-card p-4" @submit.prevent="submit">
        <h3 class="text-center mb-3">Account Registration</h3>
        <div v-if="error" class="login-error mb-3" role="alert">{{ error }}</div>
        <div class="mb-3">
          <label class="form-label" for="registerName">Full Name</label>
          <input id="registerName" v-model="form.username" class="form-control" required>
        </div>
        <div class="mb-3">
          <label class="form-label" for="registerEmail">Email</label>
          <input id="registerEmail" v-model="form.email" class="form-control" type="email" required>
        </div>
        <div class="mb-3">
          <label class="form-label" for="registerRole">Register As</label>
          <select id="registerRole" v-model="form.role" class="form-select" required>
            <option disabled value="">Choose account type</option>
            <option value="trekker">Trekker User</option>
            <option value="staff">Staff</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label" for="registerContact">Contact Number</label>
          <input id="registerContact" v-model="form.contact_number" class="form-control" required>
        </div>
        <div class="row g-3">
          <div class="col-md-6">
            <label class="form-label" for="registerPassword">Password</label>
            <input id="registerPassword" v-model="form.password" class="form-control" type="password" minlength="6" required>
          </div>
          <div class="col-md-6">
            <label class="form-label" for="registerConfirm">Confirm Password</label>
            <input id="registerConfirm" v-model="form.confirm_password" class="form-control" type="password" minlength="6" required>
          </div>
        </div>
        <button class="btn btn-success w-100 mt-3" type="submit" :disabled="loading">
          {{ loading ? 'Registering…' : 'Register' }}
        </button>
        <p class="text-center mt-3 mb-0">
          <RouterLink to="/login">Back to login</RouterLink>
        </p>
      </form>
    </div>
  </section>
</template>
