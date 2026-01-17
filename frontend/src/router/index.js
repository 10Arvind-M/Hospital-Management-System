import { createRouter, createWebHistory } from "vue-router";

import Home from "@/views/Home.vue";
import LoginAdmin from "@/views/LoginAdmin.vue";
import LoginDoctor from "@/views/LoginDoctor.vue";
import LoginPatient from "@/views/LoginPatient.vue";

import RegisterPatient from "@/views/RegisterPatient.vue";
import RegisterDoctor from "@/views/RegisterDoctor.vue";

import AdminDashboard from "@/views/admin/Dashboard.vue";
import DoctorDashboard from "@/views/doctor/Dashboard.vue";
import PatientDashboard from "@/views/patient/Dashboard.vue";
import Payment from "@/views/Payment.vue";

const routes = [
  { path: "/", name: "home", component: Home },
  { path: "/login/admin", name: "loginAdmin", component: LoginAdmin },
  { path: "/login/doctor", name: "loginDoctor", component: LoginDoctor },
  { path: "/login/patient", name: "loginPatient", component: LoginPatient },
  { path: "/register/patient", name: "registerPatient", component: RegisterPatient },
  { path: "/register/doctor", name: "registerDoctor", component: RegisterDoctor },
  { path: "/admin", name: "adminDashboard", component: AdminDashboard },
  { path: "/doctor", name: "doctorDashboard", component: DoctorDashboard },
  { path: "/patient", name: "patientDashboard", component: PatientDashboard },
  { path: "/payment", name: "payment", component: Payment },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
