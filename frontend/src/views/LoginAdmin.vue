<template>
  <div class="container py-5">
    <h2>Admin Login</h2>

    <div v-if="msg" class="alert" :class="success ? 'alert-success' : 'alert-danger'">
      {{ msg }}
    </div>

    <form @submit.prevent="login">
      <label>Username</label>
      <input v-model="username" type="text" class="form-control mb-2" />

      <label>Password</label>
      <input v-model="password" type="password" class="form-control mb-3" />

      <button class="btn btn-primary">Login</button>
    </form>

    <router-link to="/" class="btn btn-secondary mt-3">Back</router-link>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "LoginAdmin",
  data() {
    return {
      username: "",
      password: "",
      msg: "",
      success: false,
    };
  },
  methods: {
    async login() {
      this.msg = "";

      try {
        const res = await api.post("/login", {
          username: this.username,
          password: this.password,
          expected_role: "admin",
        });

        const data = res.data;
        // ❌ data.user?.role  →  ✅ safe access compatible with old Babel
        const role = data.user && data.user.role ? data.user.role : null;

        if (role !== "admin") {
          this.msg = "Role mismatch. This login is only for Admin.";
          this.success = false;
          return;
        }

        this.$store.commit("auth/setAuth", {
          token: data.token,
          role: role,
        });

        this.success = true;
        this.msg = "Login successful!";
        this.$router.push("/admin");
      } catch (err) {
        let detail = "Login failed";

        if (err.response && err.response.data) {
          if (err.response.data.details) detail = err.response.data.details;
          else if (err.response.data.error) detail = err.response.data.error;
        }

        this.msg = detail;
        this.success = false;
      }
    },
  },
};
</script>
