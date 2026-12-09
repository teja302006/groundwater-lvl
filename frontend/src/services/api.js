import axios from 'axios'

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  timeout: 60000,
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') {
      error.message = detail
    } else if (Array.isArray(detail)) {
      error.message = detail.map((item) => item.msg || item.message).join('; ')
    } else if (error.response?.data?.errors?.length) {
      error.message = error.response.data.errors
        .map((item) => `${item.field}: ${item.message}`)
        .join('; ')
    } else if (error.code === 'ECONNABORTED') {
      error.message = 'The backend did not respond in time.'
    } else if (!error.response) {
      error.message = 'Cannot reach the backend. Check that the FastAPI server is running.'
    }
    return Promise.reject(error)
  },
)

export function getErrorMessage(error) {
  return error?.message || 'Something went wrong.'
}
