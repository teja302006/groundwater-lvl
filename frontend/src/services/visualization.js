import { api } from './api'

export const visualizationApi = {
  data: (params) => api.get('/visualization/data', { params }).then((response) => response.data),
}
