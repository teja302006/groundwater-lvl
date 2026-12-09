import { api } from './api'

export const historyApi = {
  list: () => api.get('/history').then((response) => response.data),
  detail: (kind, id) => api.get(`/history/${kind}/${id}`).then((response) => response.data),
  remove: (kind, id) => api.delete(`/history/${kind}/${id}`),
}
