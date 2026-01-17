<template>
  <div class="container py-4">
    <h2>Payment</h2>

    <div v-if="msg" class="alert" :class="success ? 'alert-success' : 'alert-danger'">
      {{ msg }}
    </div>

    <div v-if="appointmentId">
      <p>
        You are paying for appointment <strong>#{{ appointmentId }}</strong>.<br />
        Amount: <strong>₹{{ amount }}</strong>
      </p>

      <form @submit.prevent="pay">
        <div class="mb-3">
          <label class="form-label">Name on Card</label>
          <input v-model="cardName" type="text" class="form-control" required />
        </div>

        <div class="mb-3">
          <label class="form-label">Card Number</label>
          <input v-model="cardNumber" type="text" class="form-control" required />
        </div>

        <div class="row mb-3">
          <div class="col-md-6">
            <label class="form-label">Expiry (MM/YY)</label>
            <input v-model="expiry" type="text" class="form-control" required />
          </div>
          <div class="col-md-6">
            <label class="form-label">CVV</label>
            <input v-model="cvv" type="password" class="form-control" required />
          </div>
        </div>

        <button class="btn btn-primary">Pay Now</button>
      </form>
    </div>
    <div v-else>
      <p>No appointment selected.</p>
    </div>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "Payment",
  data() {
    return {
      appointmentId: null,
      amount: 0,
      cardName: "",
      cardNumber: "",
      expiry: "",
      cvv: "",
      msg: "",
      success: false
    };
  },
  mounted() {
    this.appointmentId = this.$route.query.appointmentId || null;
    this.amount = this.$route.query.amount ? Number(this.$route.query.amount) : 0;
  },
  methods: {
    tokenHeader() {
      return { headers: { Authorization: "Bearer " + this.$store.state.auth.token } };
    },
    async pay() {
      this.msg = "";
      if (!this.appointmentId) {
        this.msg = "Invalid appointment";
        this.success = false;
        return;
      }
      try {
        const payload = {
          appointment_id: Number(this.appointmentId),
          amount: this.amount,
          method: "online"
        };
        await api.post("/patient/pay", payload, this.tokenHeader());
        this.msg = "Payment successful!";
        this.success = true;
        // redirect back to patient dashboard in the same tab
        this.$router.push("/patient");
      } catch (err) {
        this.msg = "Payment failed";
        this.success = false;
      }
    }
  }
};
</script>
