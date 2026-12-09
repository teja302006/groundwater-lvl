import { api } from './api'

export const comparisonApi = {
  run: (payload) => api.post('/comparison', payload).then((response) => response.data),
  latest: (datasetId) =>
    api.get('/comparison/latest', { params: { dataset_id: datasetId } }).then((response) => response.data),
}
