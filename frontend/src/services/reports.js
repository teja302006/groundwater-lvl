import { api } from './api'

function download(blob, filename) {
  const url = window.URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => window.URL.revokeObjectURL(url), 1000)
}

export const reportsApi = {
  pdf: async (params) => {
    const response = await api.get('/reports/pdf', { params, responseType: 'blob' })
    download(response.data, `groundwater_report_${params.dataset_id}.pdf`)
  },
  csv: async (params) => {
    const response = await api.get('/reports/csv', { params, responseType: 'blob' })
    download(response.data, `groundwater_report_${params.dataset_id}.csv`)
  },
}
