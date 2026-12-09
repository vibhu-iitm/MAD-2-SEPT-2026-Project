async function request(path, options = {}) {
  const headers = { Accept: 'application/json', ...options.headers }
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
  }
  const response = await fetch(`/api${path}`, {
    credentials: 'include',
    ...options,
    headers,
  })
  const contentType = response.headers.get('content-type') || ''
  const payload = contentType.includes('application/json')
    ? await response.json()
    : null
  if (!response.ok) {
    const error = new Error(payload?.error || `Request failed (${response.status})`)
    error.status = response.status
    throw error
  }
  return payload
}

const json = (method, body) => ({
  method,
  body: JSON.stringify(body),
})

export default {
  auth: {
    me: () => request('/auth/me'),
    login: (identifier, password) => request('/auth/login', json('POST', { identifier, password })),
    register: (data) => request('/auth/register', json('POST', data)),
    logout: () => request('/auth/logout', { method: 'POST' }),
    profile: () => request('/auth/profile'),
    updateProfile: (data) => request('/auth/profile', json('PUT', data)),
  },
  admin: {
    dashboard: () => request('/admin/dashboard'),
    treks: () => request('/admin/treks'),
    trek: (id) => request(`/admin/treks/${id}`),
    createTrek: (data) => request('/admin/treks', json('POST', data)),
    updateTrek: (id, data) => request(`/admin/treks/${id}`, json('PUT', data)),
    deleteTrek: (id) => request(`/admin/treks/${id}`, { method: 'DELETE' }),
    staff: () => request('/admin/staff'),
    createStaff: (data) => request('/admin/staff', json('POST', data)),
    updateStaffStatus: (id, action) => request(`/admin/staff/${id}/status`, json('PATCH', { action })),
    assignStaff: (staffId, trekId) => request(`/admin/staff/${staffId}/assign/${trekId}`, { method: 'POST' }),
    users: () => request('/admin/users'),
    blacklistUser: (id) => request(`/admin/users/${id}/status`, json('PATCH', { action: 'blacklist' })),
  },
  staff: {
    dashboard: () => request('/staff/dashboard'),
    participants: (trekId) => request(`/staff/treks/${trekId}/participants`),
    updateTrek: (trekId, data) => request(`/staff/treks/${trekId}`, json('PATCH', data)),
  },
  trekker: {
    dashboard: () => request('/trekker/dashboard'),
    treks: (filters = {}) => {
      const params = new URLSearchParams()
      if (filters.difficulty) params.set('difficulty', filters.difficulty)
      if (filters.location) params.set('location', filters.location)
      const query = params.toString()
      return request(`/trekker/treks${query ? `?${query}` : ''}`)
    },
    trek: (id) => request(`/trekker/treks/${id}`),
    book: (id) => request(`/trekker/treks/${id}/book`, { method: 'POST' }),
    bookings: () => request('/trekker/bookings'),
    history: () => request('/trekker/history'),
    cancelBooking: (id) => request(`/trekker/bookings/${id}/cancel`, { method: 'POST' }),
    receiptUrl: (id) => `/api/trekker/bookings/${id}/receipt`,
  },
}
