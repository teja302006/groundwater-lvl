import { api } from './api'

export const interpolationApi = {
  newton: (payload) => api.post('/interpolation/newton', payload).then((response) => response.data),
  lagrange: (payload) => api.post('/interpolation/lagrange', payload).then((response) => response.data),
}
