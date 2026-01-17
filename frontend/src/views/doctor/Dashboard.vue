<template>
  <div class="container py-4">
    <h2>Doctor Dashboard</h2>

    <div v-if="msg" class="alert" :class="alertClass">{{ msg }}</div>

    <!-- Doctor info -->
    <div v-if="profile" class="mb-4 p-3 border rounded bg-light">
      <h4>{{ profile.name }}</h4>
      <div><strong>Department:</strong> {{ profile.department || '-' }}</div>
      <div><strong>Experience:</strong> {{ profile.experience }} years</div>
      <div><strong>Email:</strong> {{ profile.email || '-' }}</div>
      <div><strong>Phone:</strong> {{ profile.phone || '-' }}</div>
    </div>

    <hr />

    <!-- Availability setup -->
    <h4>Set Availability</h4>
    <div class="row g-2 mb-3">
      <div class="col-md-3">
        <label>Date</label>
        <input v-model="availabilityForm.date" type="date" class="form-control" />
      </div>
      <div class="col-md-2">
        <label>Morning Start</label>
        <input v-model="availabilityForm.morning_start" type="time" class="form-control" />
      </div>
      <div class="col-md-2">
        <label>Morning End</label>
        <input v-model="availabilityForm.morning_end" type="time" class="form-control" />
      </div>
      <div class="col-md-2">
        <label>Evening Start</label>
        <input v-model="availabilityForm.evening_start" type="time" class="form-control" />
      </div>
      <div class="col-md-2">
        <label>Evening End</label>
        <input v-model="availabilityForm.evening_end" type="time" class="form-control" />
      </div>
      <div class="col-md-1 d-flex align-items-end">
        <button class="btn btn-primary w-100" @click="saveAvailability">Save</button>
      </div>
    </div>

    <div v-if="availability.length" class="mb-3">
      <h5>Your Upcoming Availability</h5>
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
    <h4>Your Upcoming Appointments</h4>
    <button class="btn btn-primary mb-2" @click="fetchAppointments">Refresh</button>

    <ul class="list-group mb-4">
      <li v-for="a in appointments" :key="a.id" class="list-group-item">
        <strong>Patient:</strong> {{ a.patient || '-' }} <br />
        <strong>Date:</strong> {{ a.date }} — {{ a.time }} <br />
        <strong>Status:</strong> {{ a.status }} <br />
        <strong>Paid:</strong> {{ a.paid ? 'Yes (' + (a.payment_method || 'unknown') + ')' : 'No' }}

        <div class="mt-2" v-if="a.status === 'booked'">
          <button class="btn btn-success btn-sm" @click="markCompleted(a)">
            Mark Completed<span v-if="!a.paid"> (Cash)</span>
          </button>
        </div>

        <div class="mt-2" v-if="a.treatment">
          <strong>Diagnosis:</strong> {{ a.treatment.diagnosis || '-' }}<br />
          <strong>Prescription:</strong> {{ a.treatment.prescription || '-' }}<br />
          <strong>Notes:</strong> {{ a.treatment.notes || '-' }}
        </div>

        <!-- Prescription editor toggle -->
        <div class="mt-3">
          <button class="btn btn-outline-secondary btn-sm me-2" @click="togglePrescription(a)">
            {{ a._editing ? 'Cancel' : (a.treatment ? 'Edit Prescription' : 'Add Prescription') }}
          </button>
          <button v-if="a.treatment" class="btn btn-outline-info btn-sm" @click="fetchTreatment(a)">Refresh Prescription</button>
        </div>

        <div v-if="a._editing" class="mt-2 p-2 border rounded bg-white">
          <div class="mb-2">
            <label class="form-label">Diagnosis</label>
            <input v-model="a._form.diagnosis" class="form-control" />
          </div>
          <div class="mb-2">
            <label class="form-label">Prescription</label>
            <textarea v-model="a._form.prescription" class="form-control" rows="2"></textarea>
          </div>
          <div class="mb-2">
            <label class="form-label">Notes</label>
            <textarea v-model="a._form.notes" class="form-control" rows="2"></textarea>
          </div>
          <div class="d-flex gap-2">
            <button class="btn btn-primary btn-sm" @click="savePrescription(a)">Save</button>
            <button class="btn btn-secondary btn-sm" @click="cancelEdit(a)">Cancel</button>
          </div>
        </div>
      </li>
    </ul>

    <hr />

    <router-link to="/" class="btn btn-danger">Logout</router-link>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "DoctorDashboard",
  data() {
    return {
      profile: null,
      availabilityForm: {
        date: "",
        morning_start: "",
        morning_end: "",
        evening_start: "",
        evening_end: ""
      },
      availability: [],
      appointments: [],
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
    this.fetchProfile();
    this.fetchAvailability();
    this.fetchAppointments();
  },
  methods: {
    tokenHeader() {
      return { headers: { Authorization: "Bearer " + this.$store.state.auth.token } };
    },

    async fetchProfile() {
      try {
        const res = await api.get("/doctor/profile", this.tokenHeader());
        this.profile = res.data;
      } catch (err) {
        this.msg = "Could not load profile";
        this.msgOk = false;
      }
    },

    async fetchAvailability() {
      try {
        const res = await api.get("/doctor/availability", this.tokenHeader());
        this.availability = res.data || [];
      } catch (err) {
        // not critical
      }
    },

    async saveAvailability() {
      if (!this.availabilityForm.date) {
        this.msg = "Select date for availability";
        this.msgOk = false;
        return;
      }
      try {
        await api.post("/doctor/availability", this.availabilityForm, this.tokenHeader());
        this.msg = "Availability saved";
        this.msgOk = true;
        this.fetchAvailability();
      } catch (err) {
        this.msg = "Failed to save availability";
        this.msgOk = false;
      }
    },

    async fetchAppointments() {
      try {
        const res = await api.get("/doctor/appointments", this.tokenHeader());
        // add UI helpers for each appointment
        this.appointments = (res.data || []).map(a => {
          a._editing = false;
          a._form = {
            diagnosis: (a.treatment && a.treatment.diagnosis) || "",
            prescription: (a.treatment && a.treatment.prescription) || "",
            notes: (a.treatment && a.treatment.notes) || ""
          };
          return a;
        });
      } catch (err) {
        this.msg = "Could not load appointments";
        this.msgOk = false;
      }
    },

    async markCompleted(appt) {
      try {
        const payload = {};
        // if not already paid (online), treat as cash payment
        if (!appt.paid) {
          payload.paid = true;
          payload.payment_method = "cash";
        }
        await api.post(`/doctor/appointments/${appt.id}/complete`, payload, this.tokenHeader());
        this.msg = "Appointment marked completed";
        this.msgOk = true;
        this.fetchAppointments();
      } catch (err) {
        this.msg = "Failed marking completed";
        this.msgOk = false;
      }
    },

    // prescription helpers
    togglePrescription(appt) {
      appt._editing = !appt._editing;
      if (appt._editing && !appt._form) {
        appt._form = { diagnosis: "", prescription: "", notes: "" };
      }
    },
    cancelEdit(appt) {
      appt._editing = false;
      // revert form to existing treatment if present
      appt._form.diagnosis = (appt.treatment && appt.treatment.diagnosis) || "";
      appt._form.prescription = (appt.treatment && appt.treatment.prescription) || "";
      appt._form.notes = (appt.treatment && appt.treatment.notes) || "";
    },
    async savePrescription(appt) {
      try {
        const payload = {
          diagnosis: appt._form.diagnosis,
          prescription: appt._form.prescription,
          notes: appt._form.notes
        };
        const res = await api.post(`/doctor/appointments/${appt.id}/prescription`, payload, this.tokenHeader());
        // update local appointment treatment
        appt.treatment = res.data.treatment || { diagnosis: payload.diagnosis, prescription: payload.prescription, notes: payload.notes };
        appt._editing = false;
        this.msg = "Prescription saved";
        this.msgOk = true;
      } catch (err) {
        this.msg = "Failed saving prescription";
        this.msgOk = false;
      }
    },
    async fetchTreatment(appt) {
      try {
        const res = await api.get(`/doctor/appointments/${appt.id}/treatment`, this.tokenHeader());
        appt.treatment = res.data.treatment;
        appt._form = {
          diagnosis: (appt.treatment && appt.treatment.diagnosis) || "",
          prescription: (appt.treatment && appt.treatment.prescription) || "",
          notes: (appt.treatment && appt.treatment.notes) || ""
        };
        this.msg = "Prescription refreshed";
        this.msgOk = true;
      } catch (err) {
        this.msg = "Failed fetching prescription";
        this.msgOk = false;
      }
    }
  }
};
</script>
v
