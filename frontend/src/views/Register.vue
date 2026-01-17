<template>
  <div class="container mt-5">
    <div class="row justify-content-center">
      <div class="col-md-8">
        <div class="card">
          <div class="card-body">
            <h2 class="text-center mb-4">Register</h2>
            <form @submit.prevent="handleSubmit">
              <div class="mb-3">
                <label class="form-label">Register as</label>
                <select v-model="role" class="form-select">
                  <option value="patient">Patient</option>
                  <option value="doctor">Doctor</option>
                </select>
              </div>

              <div class="mb-3">
                <label class="form-label">Username</label>
                <input type="text" class="form-control" v-model="username" required />
              </div>

              <div class="mb-3">
                <label class="form-label">Full Name</label>
                <input type="text" class="form-control" v-model="name" required />
              </div>

              <div class="mb-3">
                <label class="form-label">Phone</label>
                <input type="tel" class="form-control" v-model="phone" />
              </div>

              <div class="mb-3">
                <label class="form-label">Email</label>
                <input type="email" class="form-control" v-model="email" />
              </div>

              <div v-if="role === 'doctor'">
                <div class="mb-3">
                  <label class="form-label">Specialization</label>
                  <input type="text" class="form-control" v-model="specialization" required />
                </div>

                <div class="mb-3">
                  <label class="form-label">Experience (years)</label>
                  <input type="number" class="form-control" v-model.number="experience" min="0" />
                </div>
              </div>

              <div class="mb-3">
                <label class="form-label">Password</label>
                <input type="password" class="form-control" v-model="password" required />
              </div>

              <div class="mb-3">
                <label class="form-label">Confirm Password</label>
                <input type="password" class="form-control" v-model="confirmPassword" required />
              </div>

              <button type="submit" class="btn btn-primary w-100">Register</button>
            </form>
            <div class="text-center mt-3">
              <router-link to="/login">Already have an account? Login</router-link>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
export default {
  data() {
    return {
      role: 'patient',
      username: '',
      name: '',
      phone: '',
      email: '',
      specialization: '',
      experience: 0,
      password: '',
      confirmPassword: ''
    }
  },
  methods: {
    async handleSubmit() {
      if (this.password !== this.confirmPassword) {
        alert('Passwords do not match!')
        return
      }
      const payload = {
        username: this.username,
        password: this.password,
        role: this.role,
        name: this.name,
        phone: this.phone,
        email: this.email
      }
      if (this.role === 'doctor') {
        payload.specialization = this.specialization
        payload.experience = Number(this.experience || 0)
      }
      try {
        const res = await axios.post('http://localhost:5000/api/register', payload)
        if (res.status === 201) {
          alert('Registration successful! Please login.')
          this.$router.push({ path: '/login', query: { role: this.role } })
        }
      } catch (err) {
        alert((err.response && err.response.data && err.response.data.error) || 'Registration failed')
      }
    }
  }
}
</script>
