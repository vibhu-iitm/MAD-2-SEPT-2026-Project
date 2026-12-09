import { createRouter, createWebHistory } from 'vue-router'
import { loadSession } from './session'
import { homeForRole } from './roles'
import LoginView from './components/LoginView.vue'
import RegisterView from './components/RegisterView.vue'
import ProfileView from './components/ProfileView.vue'
import AdminDashboard from './components/AdminDashboard.vue'
import AdminTreks from './components/AdminTreks.vue'
import TrekForm from './components/TrekForm.vue'
import AdminStaff from './components/AdminStaff.vue'
import AdminUsers from './components/AdminUsers.vue'
import StaffDashboard from './components/StaffDashboard.vue'
import StaffParticipants from './components/StaffParticipants.vue'
import TrekkerDashboard from './components/TrekkerDashboard.vue'
import TrekList from './components/TrekList.vue'
import TrekDetail from './components/TrekDetail.vue'
import BookingsView from './components/BookingsView.vue'
import HistoryView from './components/HistoryView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/dashboard' },
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/register', component: RegisterView, meta: { public: true } },
    { path: '/dashboard', redirect: '/login' },
    { path: '/admin', component: AdminDashboard, meta: { role: 'admin' } },
    { path: '/admin/treks', component: AdminTreks, meta: { role: 'admin' } },
    { path: '/admin/treks/new', component: TrekForm, meta: { role: 'admin' } },
    { path: '/admin/treks/:id/edit', component: TrekForm, meta: { role: 'admin' } },
    { path: '/admin/staff', component: AdminStaff, meta: { role: 'admin' } },
    { path: '/admin/users', component: AdminUsers, meta: { role: 'admin' } },
    { path: '/staff', component: StaffDashboard, meta: { role: 'staff' } },
    { path: '/staff/treks/:id/participants', component: StaffParticipants, meta: { role: 'staff' } },
    { path: '/trekker', component: TrekkerDashboard, meta: { role: 'trekker' } },
    { path: '/trekker/treks', component: TrekList, meta: { role: 'trekker' } },
    { path: '/trekker/treks/:id', component: TrekDetail, meta: { role: 'trekker' } },
    { path: '/trekker/bookings', component: BookingsView, meta: { role: 'trekker' } },
    { path: '/trekker/history', component: HistoryView, meta: { role: 'trekker' } },
    { path: '/profile', component: ProfileView, meta: { authenticated: true } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  const user = await loadSession()
  if (to.meta.public) {
    return user ? homeForRole(user) : true
  }
  if (!user) return '/login'
  if (to.meta.role && user.role !== to.meta.role) return homeForRole(user)
  if (to.meta.authenticated || to.meta.role) return true
  return homeForRole(user)
})

export default router
