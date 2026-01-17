import axios from 'axios'

const state = {
  token: localStorage.getItem('token') || null,
  userRole: localStorage.getItem('userRole') || null
}

const mutations = {
  setToken(state, token) {
    state.token = token
    localStorage.setItem('token', token)
  },
  setUserRole(state, role) {
    state.userRole = role
    localStorage.setItem('userRole', role)
  },
  clearAuth(state) {
    state.token = null
    state.userRole = null
    localStorage.removeItem('token')
    localStorage.removeItem('userRole')
  }
}

const actions = {
  async login({ commit }, credentials) {
    try {
      const response = await axios.post('http://localhost:5000/api/login', credentials)
      const accessToken = response.data.access_token || response.data.accessToken
      const role = response.data.role || response.data.user_role || response.data.userRole

      if (accessToken) {
        commit('setToken', accessToken)
        commit('setUserRole', role || 'patient')
        return true
      }
      return false
    } catch (error) {
      console.error('Login error:', error)
      return false
    }
  },
  async register(_, userData) {
    try {
      await axios.post('http://localhost:5000/api/register', userData)
      return true
    } catch (error) {
      console.error('Registration error:', error)
      return false
    }
  },

  logout({ commit }) {
    commit('clearAuth')
  }
}

export default {
  namespaced: true,
  state,
  mutations,
  actions
}
