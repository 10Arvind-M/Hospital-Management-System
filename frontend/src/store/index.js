import { createStore } from "vuex";

const authModule = {
  namespaced: true,
  state: () => ({
    token: localStorage.getItem("token") || "",
    role: localStorage.getItem("role") || "",
  }),
  mutations: {
    setAuth(state, payload) {
      state.token = payload.token || "";
      state.role = payload.role || "";
      localStorage.setItem("token", state.token);
      localStorage.setItem("role", state.role);
    },
    clearAuth(state) {
      state.token = "";
      state.role = "";
      localStorage.removeItem("token");
      localStorage.removeItem("role");
    },
  },
};

const store = createStore({
  modules: {
    auth: authModule,
  },
});

export default store;
