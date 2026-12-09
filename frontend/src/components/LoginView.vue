<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import api from '../api'
import { homeForRole } from '../roles'
import { setSessionUser } from '../session'

const router = useRouter()
const route = useRoute()
const identifier = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)
const notice = ref('')

onMounted(() => {
  notice.value = String(route.query.registered || '')
})

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const result = await api.auth.login(identifier.value, password.value)
    setSessionUser(result.user)
    await router.replace(homeForRole(result.user))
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
        <h3 class="text-center mb-3">Sign In</h3>
        <div v-if="notice" class="alert alert-success" role="status">{{ notice }}</div>
        <div v-if="error" class="login-error mb-3" role="alert">{{ error }}</div>
        <div class="mb-3">
          <label class="form-label email-id-emphasis" for="loginIdentifier">User ID | Email ID</label>
          <input id="loginIdentifier" v-model="identifier" class="form-control" autocomplete="username" required>
        </div>
        <div class="mb-3">
          <label class="form-label" for="loginPassword">Password</label>
          <input id="loginPassword" v-model="password" class="form-control" type="password" autocomplete="current-password" required>
        </div>
        <button class="btn auth-submit w-100" type="submit" :disabled="loading">
          {{ loading ? 'Signing in…' : 'Login' }}
        </button>
        <p class="text-center mt-3 mb-0">
          <RouterLink to="/register">Create trekker account</RouterLink>
        </p>
      </form>
    </div>
  </section>
</template>
