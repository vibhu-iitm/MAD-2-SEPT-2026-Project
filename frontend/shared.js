// Shared login state and API client.
(() => {
  const { reactive } = Vue;
  const state = reactive({
    token: localStorage.getItem("tma_token") || "",
    user: JSON.parse(localStorage.getItem("tma_user") || "null"),
  });

  const api = axios.create({ baseURL: "/api" });
  api.interceptors.request.use((config) => {
    if (state.token) config.headers.Authorization = `Bearer ${state.token}`;
    return config;
  });

  function setSession(token, user) {
    state.token = token;
    state.user = user;
    localStorage.setItem("tma_token", token);
    localStorage.setItem("tma_user", JSON.stringify(user));
  }

  function clearSession() {
    state.token = "";
    state.user = null;
    localStorage.removeItem("tma_token");
    localStorage.removeItem("tma_user");
  }

  function errorText(error) {
    return error.response?.data?.error || "Something went wrong. Please try again.";
  }
  window.TMA = Object.assign(window.TMA || {}, { state, api, setSession, clearSession, errorText });
})();
