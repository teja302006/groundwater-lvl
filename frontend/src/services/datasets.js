import { api } from './api'

export const datasetsApi = {
  list: () => api.get('/datasets').then((response) => response.data),
  get: (id) => api.get(`/datasets/${id}`).then((response) => response.data),
  create: (payload) => api.post('/datasets', payload).then((response) => response.data),
  update: (id, payload) => api.patch(`/datasets/${id}`, payload).then((response) => response.data),
  remove: (id) => api.delete(`/datasets/${id}`),
  createSample: () => api.post('/datasets/sample').then((response) => response.data),
  addMeasurement: (datasetId, payload) =>
    api.post(`/datasets/${datasetId}/measurements`, payload).then((response) => response.data),
  updateMeasurement: (id, payload) =>
    api.patch(`/datasets/measurements/${id}`, payload).then((response) => response.data),
  removeMeasurement: (id) => api.delete(`/datasets/measurements/${id}`),
  uploadCsv: (formData) => api.post('/upload/csv', formData).then((response) => response.data),
  uploadExcel: (formData) => api.post('/upload/excel', formData).then((response) => response.data),
  downloadCsv: (id) =>
    api.get(`/datasets/${id}/download/csv`, { responseType: 'blob' }).then((response) => response.data),
}
