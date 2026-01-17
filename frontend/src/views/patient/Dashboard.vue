<template>
  <div class="container py-4">
    <h2>Patient Dashboard</h2>

    <div v-if="msg" class="alert" :class="alertClass">{{ msg }}</div>

    <hr />

    <!-- Departments -->
    <h4>Departments</h4>
    <button class="btn btn-sm btn-outline-primary mb-2" @click="fetchDepartments">
      Refresh Departments
    </button>
    <ul class="list-group mb-4">
      <li v-for="d in departments" :key="d.id" class="list-group-item">
        {{ d.name }} — {{ d.description }}
      </li>
    </ul>

    <!-- Doctors -->
    <h4>Doctors</h4>
    <button class="btn btn-sm btn-outline-primary mb-2" @click="fetchDoctors">
      Refresh Doctors
    </button>

    <ul class="list-group mb-4">
      <li v-for="doc in doctors" :key="doc.id" class="list-group-item">
        <strong>{{ doc.name }}</strong> — {{ doc.department }} — {{ doc.experience }} yrs
        <br />
        <small>Email: {{ doc.email || "-" }} | Phone: {{ doc.phone || "-" }}</small>
        <br />
        <button class="btn btn-outline-secondary btn-sm mt-2 me-2" @click="loadAvailability(doc)">
          View Availability
        </button>
        <button class="btn btn-success btn-sm mt-2" @click="selectDoctor(doc)">Book</button>
      </li>
    </ul>

    <!-- Booking Box -->
    <div v-if="bookingDoctor" class="mt-4 p-3 border rounded bg-light">
      <h5>Book Appointment with {{ bookingDoctor.name }}</h5>

      <label>Date</label>
      <input v-model="date" type="date" class="form-control mb-2" />

      <label>Time</label>
      <input v-model="time" type="time" class="form-control mb-2" />

      <button class="btn btn-primary me-2" @click="submitBooking">Confirm</button>
      <button class="btn btn-secondary" @click="bookingDoctor = null">Cancel</button>
    </div>

    <!-- Availability display -->
    <div v-if="availability.length" class="mt-4 p-3 border rounded bg-light">
      <h5>Availability for {{ availabilityDoctorName }}</h5>
      <ul class="list-group">
        <li v-for="a in availability" :key="a.id" class="list-group-item">
          <strong>{{ a.date }}</strong><br />
          Morning: {{ a.morning_start || 'N/A' }} - {{ a.morning_end || 'N/A' }}<br />
          Evening: {{ a.evening_start || 'N/A' }} - {{ a.evening_end || 'N/A' }}
        </li>
      </ul>
    </div>

    <hr />

    <!-- Appointments -->
    <div class="d-flex justify-content-between align-items-center mb-2">
      <h4>Your Appointments</h4>
      <button class="btn btn-sm btn-outline-secondary" @click="exportCsv">
        Export as CSV
      </button>
    </div>

    <button class="btn btn-sm btn-outline-primary mb-2" @click="fetchAppointments">
      Refresh Appointments
    </button>

    <ul class="list-group">
      <li v-for="a in appointments" :key="a.id" class="list-group-item">
        <div class="d-flex justify-content-between align-items-center">
          <div>
            <strong>Doctor:</strong> {{ a.doctor }}<br />
            <strong>Date:</strong> {{ a.date }} — {{ a.time }}<br />
            <strong>Status:</strong> {{ a.status }}
            <span v-if="a.paid" class="badge bg-success ms-2">Paid</span>
            <span v-else class="badge bg-warning ms-2">Unpaid</span>
          </div>
          <div>
            <button
              v-if="a.status === 'booked'"
              class="btn btn-danger btn-sm me-2"
              @click="cancelAppointment(a.id)"
            >
              Cancel
            </button>
            <button
              v-if="!a.paid && a.status === 'booked'"
              class="btn btn-warning btn-sm"
              @click="goToPayment(a)"
            >
              Pay ₹500
            </button>
          </div>
        </div>

        <div v-if="a.treatment" class="mt-2 small">
          <strong>Diagnosis:</strong> {{ a.treatment.diagnosis || "-" }}<br />
          <strong>Prescription:</strong> {{ a.treatment.prescription || "-" }}
        </div>

        
      </li>
    </ul>

    <hr />

    <router-link to="/" class="btn btn-danger mt-3">Logout</router-link>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "PatientDashboard",
  data() {
    return {
      departments: [],
      doctors: [],
      availability: [],
      availabilityDoctorName: "",
      appointments: [],
      bookingDoctor: null,
      date: "",
      time: "",
      msg: "",
      msgOk: false
    };
  },
  computed: {
    alertClass() {
      return this.msgOk ? "alert-success" : "alert-danger";
    }
  },
  mounted() {
    this.fetchDepartments();
    this.fetchDoctors();
    this.fetchAppointments();
  },
  methods: {
    tokenHeader() {
      return { headers: { Authorization: `Bearer ${this.$store.state.auth.token}` } };
    },

    async fetchDepartments() {
      try {
        const res = await api.get("/patient/departments");
        this.departments = res.data || [];
      } catch (err) {
        this.msg = "Failed loading departments";
        this.msgOk = false;
      }
    },

    async fetchDoctors() {
      try {
        const res = await api.get("/patient/doctors");
        this.doctors = res.data || [];
      } catch (err) {
        this.msg = "Failed loading doctors";
        this.msgOk = false;
      }
    },

    selectDoctor(doc) {
      this.bookingDoctor = doc;
      this.date = "";
      this.time = "";
    },

    async loadAvailability(doc) {
      try {
        const res = await api.get("/patient/doctors/" + doc.id + "/availability");
        this.availability = res.data || [];
        this.availabilityDoctorName = doc.name;
      } catch (err) {
        this.msg = "Failed loading availability";
        this.msgOk = false;
      }
    },

    async submitBooking() {
      if (!this.bookingDoctor || !this.date || !this.time) {
        this.msg = "Please select doctor, date and time";
        this.msgOk = false;
        return;
      }
      try {
        const payload = {
          doctor_id: this.bookingDoctor.id,
          date: this.date,
          time: this.time
        };
        await api.post("/patient/appointments", payload, this.tokenHeader());
        this.msg = "Appointment booked!";
        this.msgOk = true;
        this.bookingDoctor = null;
        this.fetchAppointments();
      } catch (err) {
        this.msg = (err.response && err.response.data && err.response.data.error) || "Failed booking";
        this.msgOk = false;
      }
    },

    async fetchAppointments() {
      try {
        const res = await api.get("/patient/appointments", this.tokenHeader());
        this.appointments = res.data || [];
      } catch (err) {
        this.msg = "Failed loading appointments";
        this.msgOk = false;
      }
    },

    async cancelAppointment(id) {
      try {
        await api.post(`/patient/appointments/${id}/cancel`, {}, this.tokenHeader());
        this.msg = "Appointment cancelled";
        this.msgOk = true;
        this.fetchAppointments();
      } catch (err) {
        this.msg = "Failed to cancel";
        this.msgOk = false;
      }
    },

    goToPayment(appt) {
      this.$router.push({
        name: "payment",
        query: {
          appointmentId: appt.id,
          amount: 500
        }
      });
    },

    async exportCsv() {
      try {
        const res = await api.get("/patient/export", {
          ...this.tokenHeader(),
          responseType: "blob"
        });
        const blob = new Blob([res.data], { type: "text/csv;charset=utf-8;" });
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.setAttribute("download", "appointments.csv");
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } catch (err) {
        this.msg = "Failed to export CSV";
        this.msgOk = false;
      }
    },

    // New: view/refresh prescription for a specific appointment
    async viewPrescription(appt) {
      try {
        const res = await api.get(`/patient/appointments/${appt.id}/treatment`, this.tokenHeader());
        appt.treatment = res.data.treatment;
        this.msg = "Prescription loaded";
        this.msgOk = true;
      } catch (err) {
        this.msg = "Failed to load prescription";
        this.msgOk = false;
      }
    }
  }
};
</script>
