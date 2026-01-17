<template>
  <div class="container mt-4">
    <h1>Doctors</h1>
    <div class="mb-3">
      <button class="btn btn-secondary" @click="fetchDoctors">Refresh</button>
    </div>

    <div class="row">
      <div v-for="doc in doctors" :key="doc.id" class="col-md-4 mb-3">
        <div class="card">
          <div class="card-body">
            <h5 class="card-title">{{ doc.name }}</h5>
            <p class="card-text">
              {{ doc.department || '-' }} • {{ (doc.experience || 0) + ' years' }}
            </p>
            <p v-if="doc.email" class="card-text"><strong>Email:</strong> {{ doc.email }}</p>
            <p v-if="doc.phone" class="card-text"><strong>Phone:</strong> {{ doc.phone }}</p>
            <button class="btn btn-outline-primary me-2" @click="checkAvailability(doc.id)">Check Availability</button>
            <button class="btn btn-primary" @click="openBooking(doc.id)">Book</button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="availability.length" class="mt-4">
      <h4>Availability</h4>
      <div class="list-group">
        <div v-for="a in availability" :key="a.id" class="list-group-item">
          <strong>{{ a.date }}</strong>
          <div>Morning: {{ a.morning_start || 'N/A' }} - {{ a.morning_end || 'N/A' }}</div>
          <div>Evening: {{ a.evening_start || 'N/A' }} - {{ a.evening_end || 'N/A' }}</div>
        </div>
      </div>
    </div>

    <!-- Booking modal -->
    <div v-if="booking.visible" class="modal-backdrop">
      <div class="modal d-block" tabindex="-1">
        <div class="modal-dialog">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">Book Appointment</h5>
              <button type="button" class="btn-close" @click="closeBooking"></button>
            </div>
            <div class="modal-body">
              <div class="mb-3">
                <label class="form-label">Date</label>
                <input type="date" class="form-control" v-model="booking.date" />
              </div>
              <div class="mb-3">
                <label class="form-label">Time</label>
                <input type="time" class="form-control" v-model="booking.time" />
              </div>
            </div>
            <div class="modal-footer">
              <button class="btn btn-secondary" @click="closeBooking">Close</button>
              <button class="btn btn-primary" @click="submitBooking">Confirm Booking</button>
            </div>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "Doctors",
  data() {
    return {
      doctors: [],
      availability: [],
      booking: {
        visible: false,
        doctorId: null,
        date: "",
        time: "",
      },
    };
  },
  created() {
    this.fetchDoctors();
  },
  methods: {
    tokenHeader() {
      const token = this.$store.state.auth.token;
      return { headers: { Authorization: `Bearer ${token}` } };
    },

    async fetchDoctors() {
      try {
        const deptId = this.$route.query.department_id;
        const url = deptId
          ? `/patient/doctors?department_id=${deptId}`
          : "/patient/doctors";
        const { data } = await api.get(url, this.tokenHeader());
        this.doctors = data || [];
      } catch (err) {
        console.error("fetchDoctors error", err);
        alert("Failed to load doctors");
      }
    },

    async checkAvailability(doctorId) {
      try {
        const { data } = await api.get(
          `/patient/doctors/${doctorId}/availability`,
          this.tokenHeader()
        );
        this.availability = data || [];
      } catch (err) {
        console.error("checkAvailability error", err);
        alert("Failed to load availability");
      }
    },

    openBooking(doctorId) {
      this.booking.visible = true;
      this.booking.doctorId = doctorId;
      this.booking.date = "";
      this.booking.time = "";
    },

    closeBooking() {
      this.booking.visible = false;
      this.booking.doctorId = null;
    },

    async submitBooking() {
      if (!this.booking.date || !this.booking.time) {
        alert("Please select date and time");
        return;
      }

      try {
        const payload = {
          doctor_id: this.booking.doctorId,
          date: this.booking.date,
          time: this.booking.time,
        };
        await api.post("/patient/appointments", payload, this.tokenHeader());
        alert("Appointment booked");
        this.closeBooking();
        this.$router.push("/patient/dashboard");
      } catch (err) {
        console.error("submitBooking error", err);
        const msg =
          (err.response &&
            err.response.data &&
            (err.response.data.error || err.response.data.message)) ||
          "Failed to book";
        alert(msg);
      }
    },
  },
};
</script>

<style scoped>
.modal-backdrop {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
