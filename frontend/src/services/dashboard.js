import { api } from './api'

export const dashboardApi = {
  stats: () => api.get('/stats/dashboard').then((response) => response.data),
}

export const healthApi = {
  check: () => api.get('/health').then((response) => response.data),
}
