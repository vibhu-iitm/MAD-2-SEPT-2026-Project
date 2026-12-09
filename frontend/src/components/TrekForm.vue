<script setup>
import { onMounted, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import api from '../api'

const route = useRoute()
const router = useRouter()
const form = reactive({
  name: '',
  location: '',
  duration: '',
  slots: 1,
  difficulty: 'Moderate',
  status: 'Open',
  start_date: '',
  end_date: '',
  description: '',
  image_url: '',
})
const error = ref('')
const loading = ref(false)
const editing = Boolean(route.params.id)

onMounted(async () => {
  if (!editing) return
  loading.value = true
  try {
    const result = await api.admin.trek(route.params.id)
    Object.assign(form, result.trek, { slots: result.trek.available_slots })
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
})

async function submit() {
  error.value = ''
  loading.value = true
  try {
    if (editing) await api.admin.updateTrek(route.params.id, form)
    else await api.admin.createTrek(form)
    await router.push('/admin/treks')
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="card rounded-4 p-4">
    <h3>{{ editing ? 'Edit Trek' : 'Add Trek' }}</h3>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <p v-if="loading && editing">Loading trek…</p>
    <form v-else @submit.prevent="submit">
      <div class="row g-3">
        <div class="col-md-6"><label class="form-label" for="trekName">Name</label><input id="trekName" v-model="form.name" class="form-control" required></div>
        <div class="col-md-6"><label class="form-label" for="trekLocation">Location</label><input id="trekLocation" v-model="form.location" class="form-control" required></div>
        <div class="col-md-4"><label class="form-label" for="trekDuration">Duration</label><input id="trekDuration" v-model="form.duration" class="form-control" required></div>
        <div class="col-md-4"><label class="form-label" for="trekSlots">Slots</label><input id="trekSlots" v-model.number="form.slots" class="form-control" type="number" min="0" required></div>
        <div class="col-md-4"><label class="form-label" for="trekDifficulty">Difficulty</label><select id="trekDifficulty" v-model="form.difficulty" class="form-select"><option>Easy</option><option>Moderate</option><option>Hard</option></select></div>
        <div v-if="editing" class="col-md-4"><label class="form-label" for="trekStatus">Status</label><select id="trekStatus" v-model="form.status" class="form-select"><option>Open</option><option>Full</option><option>Pending</option><option>Completed</option><option>Closed</option></select></div>
        <div class="col-md-6"><label class="form-label" for="trekStart">Start Date</label><input id="trekStart" v-model="form.start_date" class="form-control" type="date" required></div>
        <div class="col-md-6"><label class="form-label" for="trekEnd">End Date</label><input id="trekEnd" v-model="form.end_date" class="form-control" type="date" required></div>
        <div class="col-12"><label class="form-label" for="trekDescription">Description</label><textarea id="trekDescription" v-model="form.description" class="form-control" rows="4" required></textarea></div>
        <div class="col-12">
          <label class="form-label" for="trekImage">Image URL</label>
          <input id="trekImage" v-model="form.image_url" class="form-control" type="url" placeholder="https://example.com/trek-image.jpg">
          <div v-if="form.image_url" class="trek-image-preview mt-2"><img :src="form.image_url" alt="Trek image preview"></div>
        </div>
      </div>
      <div class="d-flex gap-2 mt-3">
        <button class="btn btn-custom btn-danger" type="submit" :disabled="loading">{{ loading ? 'Saving…' : (editing ? 'Save Changes' : 'Create Trek') }}</button>
        <RouterLink class="btn btn-outline-secondary" to="/admin/treks">Cancel</RouterLink>
      </div>
    </form>
  </div>
</template>
