<template>
  <div class="container py-4">
    <h2>Doctor Registration</h2>

    <div v-if="msg" class="alert" :class="success ? 'alert-success' : 'alert-danger'">
      {{ msg }}
    </div>

    <form @submit.prevent="register">
      <label>Full Name</label>
      <input v-model="name" type="text" class="form-control mb-2" />

      <label>Username</label>
      <input v-model="username" type="text" class="form-control mb-2" />

      <label>Password</label>
      <input v-model="password" type="password" class="form-control mb-2" />

      <label>Email</label>
      <input v-model="email" type="email" class="form-control mb-2" />

      <label>Phone</label>
      <input v-model="phone" type="text" class="form-control mb-2" />

      <label>Department Name (e.g. Cardiology)</label>
      <input v-model="department_name" type="text" class="form-control mb-2" />

      <label>OR Department ID (optional)</label>
      <input v-model="specialization_id" type="number" class="form-control mb-2" />

      <label>Experience (years)</label>
      <input v-model="experience" type="number" class="form-control mb-3" />

      <button class="btn btn-primary">Register</button>
    </form>

    <router-link to="/" class="btn btn-secondary mt-3">Back to Home</router-link>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "RegisterDoctor",
  data() {
    return {
      name: "",
      username: "",
      password: "",
      email: "",
      phone: "",
      specialization_id: "",
      department_name: "",
      experience: "",
      msg: "",
      success: false
    };
  },
  methods: {
    async register() {
      this.msg = "";

      try {
        const payload = {
          name: this.name,
          username: this.username,
          password: this.password,
          email: this.email,
          phone: this.phone,
          department_name: this.department_name || null,
          specialization_id: this.specialization_id ? Number(this.specialization_id) : null,
          experience: this.experience ? Number(this.experience) : 0
        };

        await api.post("/register/doctor", payload);

        this.success = true;
        this.msg = "Doctor registered successfully! Please login.";
        this.$router.push("/login/doctor");

      } catch (err) {
        let detail = "Registration failed";

        if (err.response && err.response.data) {
          if (err.response.data.details) detail = err.response.data.details;
          else if (err.response.data.error) detail = err.response.data.error;
        }

        this.success = false;
        this.msg = detail;
      }
    }
  }
};
</script>
