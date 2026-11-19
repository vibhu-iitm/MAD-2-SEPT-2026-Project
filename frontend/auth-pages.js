// Login and registration screens.
(() => {
  const { api, setSession, errorText, state } = window.TMA;
  const { useRoute, useRouter } = VueRouter;
  const { reactive } = Vue;
  const LoginPage = {
    template: `
      <main class="container py-5">
        <div class="card mx-auto p-4 p-md-5" style="max-width: 460px">
          <div class="mb-4">
            <p class="text-secondary small mb-1">TMA V2</p>
            <h1 class="h2 mt-2">Sign in</h1>
            <p class="text-secondary mb-0">Use your account to manage trek bookings.</p>
          </div>
          <div v-if="notice" class="alert alert-success" role="status">{{ notice }}</div>
          <div v-if="message" class="alert alert-danger" role="alert">{{ message }}</div>
          <form @submit.prevent="login">
            <label class="form-label" for="login-name">Username</label>
            <input id="login-name" v-model.trim="username" class="form-control mb-3" required autocomplete="username">
            <label class="form-label" for="login-password">Password</label>
            <input id="login-password" v-model="password" type="password" class="form-control mb-4" required autocomplete="current-password">
            <button class="btn btn-primary w-100" :disabled="loading">
              <span v-if="loading" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
              {{ loading ? "Signing in..." : "Sign in" }}
            </button>
          </form>
          <p class="text-center text-secondary mt-4 mb-0">New to TMA? <RouterLink to="/register">Create an account</RouterLink></p>
        </div>
      </main>`,
    setup() {
      const router = useRouter();
      const route = useRoute();
      const username = Vue.ref("");
      const password = Vue.ref("");
      const message = Vue.ref("");
      const notice = Vue.ref(
        route.query.registered === "staff"
          ? "Staff registration submitted. Admin approval is required before sign in."
          : route.query.registered === "user"
            ? "Registration complete. Please sign in."
            : ""
      );
      const loading = Vue.ref(false);
      async function login() {
        loading.value = true;
        message.value = "";
        try {
          const response = await api.post("/login", { username: username.value, password: password.value });
          setSession(response.data.token, response.data.user);
          const requestedPath = route.query.redirect;
          const destination =
            typeof requestedPath === "string" &&
            requestedPath.startsWith("/") &&
            !requestedPath.startsWith("//")
              ? requestedPath
              : "/dashboard";
          router.push(destination);
        } catch (error) {
          message.value = errorText(error);
        } finally {
          loading.value = false;
        }
      }
      return { username, password, message, notice, loading, login };
    },
  };

  const RegisterPage = {
    template: `
      <main class="container py-5">
        <div class="card mx-auto p-4 p-md-5" style="max-width: 500px">
          <div class="mb-4">
            <p class="text-secondary small mb-1">TMA V2</p>
            <h1 class="h2 mt-2">Create an account</h1>
            <p class="text-secondary mb-0">Enter your details to register.</p>
          </div>
          <div v-if="message" class="alert" :class="success ? 'alert-success' : 'alert-danger'" role="alert">{{ message }}</div>
          <form @submit.prevent="register">
            <label class="form-label" for="register-name">Username</label>
            <input id="register-name" v-model.trim="form.username" class="form-control mb-3" required minlength="2">
            <label class="form-label" for="register-email">Email Address</label>
            <input id="register-email" v-model.trim="form.email" type="email" class="form-control mb-3" required>
            <label class="form-label" for="register-mobile">Mobile Number</label>
            <input id="register-mobile" v-model.trim="form.mobile" class="form-control" inputmode="numeric" pattern="[0-9]{10}" maxlength="10" required>
            <div class="form-text mb-3">Enter 10 digits, without spaces.</div>
            <label class="form-label" for="register-role">Account Type</label>
            <select id="register-role" v-model="form.role" class="form-select mb-3">
              <option value="user">Trekker</option><option value="staff">Trek staff</option>
            </select>
            <div v-if="form.role === 'staff'" class="alert alert-info py-2">Admin approval is required before staff can sign in.</div>
            <label class="form-label" for="register-password">Password</label>
            <input id="register-password" v-model="form.password" type="password" class="form-control" minlength="8" required>
            <div class="form-text mb-3">Use at least 8 characters.</div>
            <button class="btn btn-primary w-100" :disabled="loading">{{ loading ? "Creating account..." : "Register" }}</button>
          </form>
          <p class="text-center text-secondary mt-4 mb-0">Already have an account? <RouterLink to="/login">Sign in</RouterLink></p>
        </div>
      </main>`,
    setup() {
      const router = useRouter();
      const form = reactive({ username: "", email: "", mobile: "", password: "", role: "user" });
      const message = Vue.ref("");
      const success = Vue.ref(false);
      const loading = Vue.ref(false);
      async function register() {
        loading.value = true;
        message.value = "";
        success.value = false;
        try {
          const response = await api.post("/register", form);
          message.value = response.data.message;
          success.value = true;
          await router.push({ path: "/login", query: { registered: form.role } });
        } catch (error) {
          success.value = false;
          message.value = errorText(error);
        } finally {
          loading.value = false;
        }
      }
      return { form, message, success, loading, register };
    },
  };

  const ProfilePage = {
    template: `
      <main class="container py-5">
        <div class="card mx-auto p-4 p-md-5" style="max-width: 500px">
          <h1 class="h2 mb-4">My Profile</h1>
          <div v-if="message" class="alert" :class="messageClass" role="status">{{ message }}</div>
          <form @submit.prevent="saveProfile">
            <label class="form-label" for="profile-name">Username</label>
            <input id="profile-name" v-model.trim="form.username" class="form-control mb-3" required>
            <label class="form-label" for="profile-email">Email Address</label>
            <input id="profile-email" v-model.trim="form.email" type="email" class="form-control mb-3" required>
            <label class="form-label" for="profile-mobile">Mobile Number</label>
            <input id="profile-mobile" v-model.trim="form.mobile" class="form-control mb-3" inputmode="numeric" pattern="[0-9]{10}" maxlength="10" required>
            <label class="form-label" for="profile-password">New Password (optional)</label>
            <input id="profile-password" v-model="form.password" type="password" class="form-control mb-1" minlength="8" autocomplete="new-password">
            <div class="form-text mb-4">Leave blank to keep your current password.</div>
            <button class="btn btn-primary w-100" :disabled="loading">{{ loading ? "Saving..." : "Save Profile" }}</button>
          </form>
        </div>
      </main>`,
    setup() {
      const form = reactive({
        username: state.user.username,
        email: state.user.email,
        mobile: state.user.mobile,
        password: "",
      });
      const message = Vue.ref("");
      const messageClass = Vue.ref("alert-success");
      const loading = Vue.ref(false);

      async function saveProfile() {
        loading.value = true;
        message.value = "";
        try {
          const response = await api.patch("/profile", form);
          state.user = response.data.user;
          localStorage.setItem("tma_user", JSON.stringify(state.user));
          form.password = "";
          messageClass.value = "alert-success";
          message.value = "Profile updated.";
        } catch (error) {
          messageClass.value = "alert-danger";
          message.value = errorText(error);
        } finally {
          loading.value = false;
        }
      }

      return { form, message, messageClass, loading, saveProfile };
    },
  };
  Object.assign(window.TMA, { LoginPage, RegisterPage, ProfilePage });
})();
