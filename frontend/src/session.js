import { ref } from 'vue'
import api from './api'

export const sessionUser = ref(null)
let sessionLoaded = false

export function setSessionUser(user) {
  sessionUser.value = user
  sessionLoaded = true
}

export async function loadSession() {
  if (sessionLoaded) return sessionUser.value
  const result = await api.auth.me()
  sessionUser.value = result.user
  sessionLoaded = true
  return sessionUser.value
}
