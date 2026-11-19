// Routes and the shared navigation bar.
(() => {
  const { createApp } = Vue;
  const { createRouter, createWebHistory, useRouter } = VueRouter;
  const { state, clearSession, LoginPage, RegisterPage, ProfilePage, DashboardPage } = window.TMA;
  const router = createRouter({
    history: createWebHistory(),
    routes: [
      { path: "/", redirect: () => state.token ? "/dashboard" : "/login" },
      { path: "/login", component: LoginPage, meta: { guestOnly: true } },
      { path: "/register", component: RegisterPage, meta: { guestOnly: true } },
      { path: "/dashboard", component: DashboardPage, meta: { requiresAuth: true } },
      { path: "/profile", component: ProfilePage, meta: { requiresAuth: true } },
      { path: "/:pathMatch(.*)*", redirect: "/" },
    ],
  });

  router.beforeEach((to) => {
    if (to.meta.requiresAuth && !state.token) {
      return { path: "/login", query: { redirect: to.fullPath } };
    }
    if (to.meta.guestOnly && state.token) return "/dashboard";
  });

  const App = {
    template: `
      <div>
        <nav class="navbar navbar-expand navbar-dark navbar-tma">
          <div class="container">
            <RouterLink class="navbar-brand fw-semibold d-flex align-items-center gap-2" to="/">
              TMA V2
            </RouterLink>
            <div class="d-flex align-items-center gap-3">
              <template v-if="state.user">
                <span class="text-white small d-none d-sm-inline">{{ state.user.username }} <span class="badge text-bg-secondary">{{ roleLabel(state.user.role) }}</span></span>
                <RouterLink v-if="state.user.role === 'user'" class="btn btn-sm btn-outline-light" to="/profile">Profile</RouterLink>
                <RouterLink class="btn btn-sm btn-outline-light" to="/dashboard">Dashboard</RouterLink>
                <button class="btn btn-sm btn-light" @click="logout">Logout</button>
              </template>
              <template v-else>
                <RouterLink class="text-white text-decoration-none" to="/login">Login</RouterLink>
                <RouterLink class="btn btn-sm btn-outline-light" to="/register">Register</RouterLink>
              </template>
            </div>
          </div>
        </nav>
        <RouterView />
        <footer class="container py-4 text-center text-secondary small">TMA V2 · IITM MAD-2 project</footer>
      </div>`,
    setup() {
      const routerInstance = useRouter();
      function roleLabel(role) {
        return { admin: "Administrator", staff: "Trek Staff", user: "Trekker" }[role] || role;
      }
      function logout() {
        clearSession();
        routerInstance.push("/login");
      }
      return { state, roleLabel, logout };
    },
  };

  createApp(App).use(router).mount("#app");
})();
