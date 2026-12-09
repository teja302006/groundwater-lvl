import { api } from './api'

export const estimationApi = {
  estimate: (payload) => api.post('/estimation', payload).then((response) => response.data),
}
