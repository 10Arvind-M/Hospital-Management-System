<template>
  <div class="container mt-5">
    <h1 class="text-center mb-4">Hospital Management System</h1>

    <div class="row justify-content-center">
      <div class="col-md-4">
        <router-link class="btn btn-primary btn-block mb-3" to="/login/admin">
          Admin Login
        </router-link>

        <router-link class="btn btn-success btn-block mb-3" to="/login/doctor">
          Doctor Login
        </router-link>

        <router-link class="btn btn-info btn-block mb-3" to="/login/patient">
          Patient Login
        </router-link>

        <router-link class="btn btn-outline-dark btn-block" to="/register/patient">
          Patient Registration
        </router-link>

        <router-link class="btn btn-outline-secondary btn-block mt-2" to="/register/doctor">
          Doctor Registration
        </router-link>
      </div>
    </div>
  </div>
</template>

<script>
export default { name: "Home" };
</script>
