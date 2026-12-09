<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { sessionUser, setSessionUser } from '../session'

const router = useRouter()
const form = reactive({
  username: '',
  contact_number: '',
  profile_photo_url: '',
  gender: '',
  blood_group: '',
  new_password: '',
  confirm_password: '',
})
const error = ref('')
const success = ref('')
const loading = ref(true)
const saving = ref(false)
const photoPreview = computed(() => {
  const raw = form.profile_photo_url.trim()
  if (!raw) return ''

  try {
    const url = new URL(raw)
    const host = url.hostname.toLowerCase()
    if (['drive.google.com', 'www.drive.google.com', 'drive.usercontent.google.com'].includes(host)) {
      const pathMatch = url.pathname.match(/\/file\/d\/([^/]+)/)
      const fileId = pathMatch ? pathMatch[1] : url.searchParams.get('id')
      if (fileId) {
        const thumbnail = new URL('https://drive.google.com/thumbnail')
        thumbnail.searchParams.set('id', fileId)
        thumbnail.searchParams.set('sz', 'w600')
        const resourceKey = url.searchParams.get('resourcekey')
        if (resourceKey) thumbnail.searchParams.set('resourcekey', resourceKey)
        return thumbnail.toString()
      }
    }
    if (host === 'googleusercontent.com' || host.endsWith('.googleusercontent.com')) {
      url.protocol = 'https:'
      return url.toString()
    }
  } catch {
    return raw
  }

  return raw
})

onMounted(async () => {
  try {
    const result = await api.auth.profile()
    Object.assign(form, result.user)
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
})

async function submit() {
  error.value = ''
  success.value = ''
  saving.value = true
  try {
    const profileData = sessionUser.value?.role === 'staff'
      ? {
          contact_number: form.contact_number,
          new_password: form.new_password,
          confirm_password: form.confirm_password,
        }
      : sessionUser.value?.role === 'admin'
        ? { contact_number: form.contact_number }
      : form
    const result = await api.auth.updateProfile(profileData)
    setSessionUser(result.user)
    success.value = result.message
    form.new_password = ''
    form.confirm_password = ''
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="card mx-auto p-4 profile-card">
    <div class="d-flex justify-content-between align-items-center mb-3">
      <div>
        <h2 class="mb-1">Edit Profile</h2>
        <p class="text-muted mb-0">{{ sessionUser?.role === 'admin' ? 'Update only your contact number' : sessionUser?.role === 'staff' ? 'Update your contact number or password' : 'Update your account information' }}</p>
      </div>
      <span class="badge text-bg-secondary">{{ sessionUser?.role }}</span>
    </div>
    <div v-if="loading">Loading profile…</div>
    <template v-else>
      <div v-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
      <div v-if="success" class="alert alert-success" role="status">{{ success }}</div>
      <div v-if="sessionUser?.role === 'trekker'" class="profile-photo-preview mb-3">
        <img v-if="photoPreview" :src="photoPreview" alt="Profile photo preview">
        <i v-else class="bi bi-person-circle"></i>
      </div>
      <hr>
      <form @submit.prevent="submit">
        <div class="row g-3">
          <div class="col-md-6">
            <label class="form-label" for="profileUserId">Login ID</label>
            <input id="profileUserId" class="form-control" :value="sessionUser?.user_id" readonly>
          </div>
          <div class="col-md-6">
            <label class="form-label" for="profileUsername">Full Name</label>
            <input id="profileUsername" v-model="form.username" class="form-control" :readonly="sessionUser?.role !== 'trekker'" :required="sessionUser?.role === 'trekker'">
          </div>
          <div class="col-md-6">
            <label class="form-label" for="profileEmail">Email (read-only)</label>
            <input id="profileEmail" class="form-control" :value="sessionUser?.email" readonly>
          </div>
          <div class="col-md-6">
            <label class="form-label" for="profileContact">Contact Number</label>
            <input id="profileContact" v-model="form.contact_number" class="form-control">
          </div>
          <template v-if="sessionUser?.role === 'trekker'">
            <div class="col-md-6">
              <label class="form-label" for="profileGender">Gender</label>
              <select id="profileGender" v-model="form.gender" class="form-select">
                <option value="">Prefer not to specify</option>
                <option>Male</option><option>Female</option><option>Non-binary</option><option>Prefer not to say</option>
              </select>
            </div>
            <div class="col-md-6">
              <label class="form-label" for="profileBloodGroup">Blood Group</label>
              <select id="profileBloodGroup" v-model="form.blood_group" class="form-select">
                <option value="">Select blood group</option>
                <option v-for="group in ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']" :key="group">{{ group }}</option>
              </select>
            </div>
            <div class="col-12">
              <label class="form-label" for="profilePhotoUrl">Profile Photo Link</label>
              <input id="profilePhotoUrl" v-model="form.profile_photo_url" class="form-control" type="url" placeholder="Paste a Google Drive image sharing link">
              <small>Use a public Google Drive or supported image link. Set Drive access to “Anyone with the link” so it can be displayed and printed on your ticket.</small>
            </div>
          </template>
        </div>
        <template v-if="sessionUser?.role !== 'admin'">
          <hr>
          <h5>Change Password</h5>
          <p>Leave both fields blank to keep the current password.</p>
          <div class="row g-3">
            <div class="col-md-6">
              <label class="form-label" for="newPassword">New Password</label>
              <input id="newPassword" v-model="form.new_password" class="form-control" type="password" minlength="6" autocomplete="new-password">
            </div>
            <div class="col-md-6">
              <label class="form-label" for="confirmPassword">Confirm Password</label>
              <input id="confirmPassword" v-model="form.confirm_password" class="form-control" type="password" minlength="6" autocomplete="new-password">
            </div>
          </div>
        </template>
        <div class="d-flex gap-2 mt-4">
          <button class="btn btn-success" type="submit" :disabled="saving">{{ saving ? 'Saving…' : 'Save Changes' }}</button>
          <button class="btn btn-outline-secondary" type="button" @click="router.back()">Cancel</button>
        </div>
      </form>
    </template>
  </div>
</template>
