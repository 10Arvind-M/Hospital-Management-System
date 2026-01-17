<template>
  <div class="container py-4">
    <h2>Admin Dashboard</h2>

    <div v-if="msg" class="alert" :class="alertClass">
      {{ msg }}
    </div>

    <hr />

    <!-- Stats -->
    <div class="row mb-4">
      <div class="col-md-3">
        <div class="card text-center">
          <div class="card-body">
            <h5 class="card-title">Doctors</h5>
            <p class="card-text display-6">{{ stats.doctorsCount }}</p>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="card text-center">
          <div class="card-body">
            <h5 class="card-title">Patients</h5>
            <p class="card-text display-6">{{ stats.patientsCount }}</p>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="card text-center">
          <div class="card-body">
            <h5 class="card-title">Appointments</h5>
            <p class="card-text display-6">{{ stats.appointmentsCount }}</p>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="card text-center">
          <div class="card-body">
            <h6 class="card-title">Upcoming / Completed</h6>
            <p class="card-text">{{ stats.upcoming }} / {{ stats.completed }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Departments -->
    <h4>Departments</h4>
    <button class="btn btn-primary mb-2" @click="fetchDepartments">Refresh</button>

    <form class="row g-2 mb-3" @submit.prevent="addDepartment">
      <div class="col-md-4">
        <input v-model="newDept.name" type="text" class="form-control" placeholder="New Department Name" />
      </div>
      <div class="col-md-5">
        <input v-model="newDept.description" type="text" class="form-control" placeholder="Description" />
      </div>
      <div class="col-md-3">
        <button class="btn btn-success w-100">Add Department</button>
      </div>
    </form>

    <ul class="list-group mb-4">
      <li v-for="d in departments" :key="d.id" class="list-group-item">
        <strong>{{ d.name }}</strong> — {{ d.description }}
      </li>
    </ul>

    <hr />

    <!-- Doctors -->
    <h4>Doctors</h4>
    <button class="btn btn-primary mb-2" @click="fetchDoctors">Refresh</button>

    <!-- Add doctor -->
    <form class="row g-2 mb-3" @submit.prevent="addDoctor">
      <div class="col-md-2">
        <input v-model="newDoctor.username" type="text" class="form-control" placeholder="Username" />
      </div>
      <div class="col-md-2">
        <input v-model="newDoctor.password" type="password" class="form-control" placeholder="Password" />
      </div>
      <div class="col-md-2">
        <input v-model="newDoctor.name" type="text" class="form-control" placeholder="Name" />
      </div>
      <div class="col-md-2">
        <input v-model="newDoctor.department_name" type="text" class="form-control" placeholder="Department Name" />
      </div>
      <div class="col-md-2">
        <input v-model.number="newDoctor.experience" type="number" class="form-control" placeholder="Exp (yrs)" />
      </div>
      <div class="col-md-2">
        <button class="btn btn-success w-100">Add Doctor</button>
      </div>
    </form>

    <ul class="list-group mb-4">
      <li v-for="doc in doctors" :key="doc.id" class="list-group-item d-flex justify-content-between align-items-center">
        <div>
          {{ doc.name }} — {{ doc.department }} — {{ doc.experience }} yrs
          <span v-if="!doc.is_active" class="badge bg-danger ms-2">Inactive</span>
        </div>
        <div>
          <button
            v-if="doc.is_active"
            class="btn btn-sm btn-outline-danger me-2"
            @click="deactivateDoctor(doc.id)"
          >
            Deactivate
          </button>
          <button class="btn btn-sm btn-outline-secondary" @click="loadDoctorHistory(doc)">
            View History
          </button>
        </div>
      </li>
    </ul>

    <!-- Doctor history -->
    <div v-if="selectedDoctor" class="mb-4 p-3 border rounded bg-light">
      <h5>History for Dr. {{ selectedDoctor.name }}</h5>
      <ul class="list-group">
        <li v-for="a in doctorHistory" :key="a.id" class="list-group-item">
          {{ a.date }} {{ a.time }} — Patient: {{ a.patient }} — Status: {{ a.status }}
          <div v-if="a.treatment">
            <div><strong>Diagnosis:</strong> {{ a.treatment.diagnosis }}</div>
            <div><strong>Prescription:</strong> {{ a.treatment.prescription }}</div>
            <div><strong>Notes:</strong> {{ a.treatment.notes }}</div>
          </div>
        </li>
      </ul>
    </div>

    <hr />

    <!-- Patients -->
    <h4>Patients</h4>
    <button class="btn btn-primary mb-2" @click="fetchPatients">Load Patients</button>

    <ul class="list-group mb-4">
      <li
        v-for="p in patients"
        :key="p.id"
        class="list-group-item"
      >
        <div class="d-flex justify-content-between align-items-center">
          <div>
            <strong>{{ p.name }}</strong> — {{ p.email || '-' }} — {{ p.phone || '-' }}
          </div>
          <button class="btn btn-sm btn-outline-secondary" @click="loadPatientHistory(p)">
            View History
          </button>
        </div>
      </li>
    </ul>

    <!-- Selected patient history -->
    <div v-if="selectedPatient" class="mb-4 p-3 border rounded bg-light">
      <h5>History for {{ selectedPatient.name }}</h5>
      <ul class="list-group">
        <li v-for="a in patientHistory" :key="a.id" class="list-group-item">
          {{ a.date }} {{ a.time }} — Doctor: {{ a.doctor }} — Status: {{ a.status }}
          <div v-if="a.treatment">
            <div><strong>Diagnosis:</strong> {{ a.treatment.diagnosis }}</div>
            <div><strong>Prescription:</strong> {{ a.treatment.prescription }}</div>
          </div>
        </li>
      </ul>
    </div>

    <hr />

    <router-link to="/" class="btn btn-danger">Logout</router-link>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "AdminDashboard",
  data() {
    return {
      departments: [],
      doctors: [],
      patients: [],
      selectedPatient: null,
      patientHistory: [],
      selectedDoctor: null,
      doctorHistory: [],
      msg: "",
      msgOk: false,
      newDept: { name: "", description: "" },
      newDoctor: {
        username: "",
        password: "",
        name: "",
        department_name: "",
        experience: 0
      },
      stats: {
        doctorsCount: 0,
        patientsCount: 0,
        appointmentsCount: 0,
        upcoming: 0,
        completed: 0
      }
    };
  },
  computed: {
    alertClass() {
      return this.msgOk ? "alert-success" : "alert-danger";
    }
  },
  mounted() {
    this.fetchStats();
    this.fetchDepartments();
    this.fetchDoctors();
  },
  methods: {
    tokenHeader() {
      return { headers: { Authorization: "Bearer " + this.$store.state.auth.token } };
    },

    async fetchStats() {
      try {
        const res = await api.get("/admin/stats", this.tokenHeader());
        this.stats = res.data;
      } catch (err) {
        // ignore
      }
    },

    async fetchDepartments() {
      try {
        const res = await api.get("/admin/departments", this.tokenHeader());
        this.departments = res.data || [];
      } catch (err) {
        this.msg = "Failed loading departments";
        this.msgOk = false;
      }
    },

    async addDepartment() {
      if (!this.newDept.name) {
        this.msg = "Department name required";
        this.msgOk = false;
        return;
      }
      try {
        await api.post("/admin/departments", this.newDept, this.tokenHeader());
        this.msg = "Department added";
        this.msgOk = true;
        this.newDept = { name: "", description: "" };
        this.fetchDepartments();
      } catch (err) {
        this.msg = "Failed adding department";
        this.msgOk = false;
      }
    },

    async fetchDoctors() {
      try {
        const res = await api.get("/admin/doctors", this.tokenHeader());
        this.doctors = res.data || [];
      } catch (err) {
        this.msg = "Failed loading doctors";
        this.msgOk = false;
      }
    },

    async addDoctor() {
      if (!this.newDoctor.username || !this.newDoctor.password || !this.newDoctor.name) {
        this.msg = "Username, password, and name required";
        this.msgOk = false;
        return;
      }
      try {
        const payload = {
          username: this.newDoctor.username,
          password: this.newDoctor.password,
          name: this.newDoctor.name,
          department_name: this.newDoctor.department_name,
          experience: this.newDoctor.experience
        };
        await api.post("/admin/doctors", payload, this.tokenHeader());
        this.msg = "Doctor added";
        this.msgOk = true;
        this.newDoctor = {
          username: "",
          password: "",
          name: "",
          department_name: "",
          experience: 0
        };
        this.fetchDoctors();
      } catch (err) {
        this.msg = "Failed adding doctor";
        this.msgOk = false;
      }
    },

    async deactivateDoctor(id) {
      try {
        await api.delete("/admin/doctors/" + id, this.tokenHeader());
        this.msg = "Doctor deactivated";
        this.msgOk = true;
        this.fetchDoctors();
      } catch (err) {
        this.msg = "Failed to deactivate doctor";
        this.msgOk = false;
      }
    },

    async fetchPatients() {
      try {
        const res = await api.get("/admin/patients", this.tokenHeader());
        this.patients = res.data || [];
      } catch (err) {
        this.msg = "Failed loading patients";
        this.msgOk = false;
      }
    },

    async loadPatientHistory(p) {
      try {
        const res = await api.get("/admin/patients/" + p.id + "/history", this.tokenHeader());
        this.selectedPatient = p;
        this.patientHistory = res.data || [];
      } catch (err) {
        this.msg = "Failed loading patient history";
        this.msgOk = false;
      }
    },

    // NEW: load doctor's full appointment history (includes treatment if present)
    async loadDoctorHistory(doc) {
      try {
        const res = await api.get("/admin/doctors/" + doc.id + "/history", this.tokenHeader());
        this.selectedDoctor = doc;
        this.doctorHistory = res.data || [];
      } catch (err) {
        this.msg = "Failed loading doctor history";
        this.msgOk = false;
      }
    }
  }
};
</script>
