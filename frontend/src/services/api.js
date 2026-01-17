import axios from "axios";
import store from "@/store";

const api = axios.create({
  baseURL: "http://127.0.0.1:5000/api",
});

api.interceptors.request.use((config) => {
  const t = store.state.token;
  if (t) {
    config.headers.Authorization = `Bearer ${t}`;
  }
  return config;
});

export function tokenHeader() {
  const t = store.state.token;
  return {
    headers: {
      Authorization: "Bearer " + t,
    },
  };
}

export default api;
