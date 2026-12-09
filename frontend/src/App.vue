<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import api from './api'
import { loadSession, sessionUser, setSessionUser } from './session'

const route = useRoute()
const router = useRouter()
const menuOpen = ref(false)
const loading = ref(true)
const bootError = ref('')
const user = computed(() => sessionUser.value)

const navigation = computed(() => {
  if (user.value?.role === 'admin') {
    return [
      { to: '/admin', label: 'Dashboard', icon: 'bi-speedometer2' },
      { to: '/admin/treks', label: 'Treks', icon: 'bi-map' },
      { to: '/admin/staff', label: 'Staff', icon: 'bi-person-workspace' },
      { to: '/admin/users', label: 'Trekkers', icon: 'bi-people' },
    ]
  }
  if (user.value?.role === 'staff') {
    return [{ to: '/staff', label: 'Dashboard', icon: 'bi-speedometer2' }]
  }
  if (user.value?.role === 'trekker') {
    return [
      { to: '/trekker', label: 'Dashboard', icon: 'bi-speedometer2' },
      { to: '/trekker/treks', label: 'Browse Treks', icon: 'bi-map' },
      { to: '/trekker/bookings', label: 'My Bookings', icon: 'bi-ticket' },
      { to: '/trekker/history', label: 'History', icon: 'bi-clock-history' },
      { to: '/profile', label: 'Edit Profile', icon: 'bi-person-circle' },
    ]
  }
  return []
})

const shellClass = computed(() => {
  if (!user.value) return 'auth-page'
  return `${user.value.role}-video-page`
})

const videoSource = computed(() => {
  if (user.value?.role === 'admin') return '/images/gemini_generated_video_cd37d2ee.mp4'
  if (user.value?.role === 'staff') return '/images/gemini_generated_video_bbae0ee4.mp4'
  if (user.value?.role === 'trekker') return '/images/gemini_generated_video_a46d0e29.mp4'
  return ''
})

onMounted(async () => {
  try {
    await loadSession()
  } catch (error) {
    bootError.value = error.message
  } finally {
    loading.value = false
  }
})

async function logout() {
  try {
    await api.auth.logout()
    setSessionUser(null)
    menuOpen.value = false
    await router.replace('/login')
  } catch (error) {
    bootError.value = error.message
  }
}

</script>

<template>
  <div :class="['app-shell', shellClass]">
    <div v-if="loading" class="app-loading">Loading Trekking Management…</div>
    <template v-else>
      <video v-if="user" :class="`${user.role}-video`" autoplay muted loop playsinline>
        <source :src="videoSource" type="video/mp4">
      </video>
      <div v-if="user" :class="`${user.role}-video-overlay`"></div>

      <div v-if="user" class="app-layout">
        <aside class="sidebar">
          <div class="sidebar-header">
            <h4 class="text-center mb-0">Trek Manager</h4>
            <button
              class="sidebar-toggle"
              type="button"
              :aria-expanded="menuOpen"
              aria-controls="roleNavigation"
              aria-label="Toggle navigation"
              @click="menuOpen = !menuOpen"
            >
              <span class="sidebar-toggle-icon" aria-hidden="true"></span>
            </button>
          </div>
          <nav id="roleNavigation" :class="['sidebar-menu', { show: menuOpen }]" aria-label="Main navigation">
            <RouterLink
              v-for="item in navigation"
              :key="item.to"
              :to="item.to"
              :class="{ active: route.path === item.to }"
              @click="menuOpen = false"
            >
              <i :class="['bi', item.icon]"></i> {{ item.label }}
            </RouterLink>
          </nav>
        </aside>

        <main class="main-content">
          <nav :class="['navbar', `navbar-${user.role}`, 'px-3', 'mb-4', 'rounded']">
            <span class="navbar-text text-white">Welcome, {{ user.username }}</span>
            <div class="navbar-actions">
              <RouterLink class="btn btn-light" to="/profile">Profile</RouterLink>
              <button class="btn btn-light" type="button" @click="logout">Logout</button>
            </div>
          </nav>
          <div class="container-fluid px-3">
            <div v-if="bootError" class="alert alert-danger">{{ bootError }}</div>
            <RouterView />
          </div>
        </main>
      </div>

      <main v-else class="auth-main">
        <div v-if="bootError" class="alert alert-danger auth-boot-error">{{ bootError }}</div>
        <RouterView />
      </main>
    </template>

    <footer class="site-footer no-print">
      © 2026 Vibhanshu Tiwari | 23F2003053. All rights reserved. Trekking Management App.
    </footer>
  </div>
</template>
