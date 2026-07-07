// Cliente da API do PostureScan AI (via proxy do Vite → http://localhost:8000)

async function request(path, options = {}) {
  const res = await fetch(path, options)
  if (!res.ok) {
    let detail = `Erro ${res.status}`
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch { /* resposta sem corpo JSON */ }
    throw new Error(detail)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  getGuidelines: () => request('/api/exams/guidelines'),
  createPatient: (data) =>
    request('/api/patients', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),
  listPatients: () => request('/api/patients'),
  createExam: (data) =>
    request('/api/exams', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),
  getExam: (id) => request(`/api/exams/${id}`),
  uploadPhoto: (examId, view, file) => {
    const form = new FormData()
    form.append('file', file)
    return request(`/api/exams/${examId}/photos/${view}`, { method: 'POST', body: form })
  },
  analyzeExam: (id) => request(`/api/exams/${id}/analyze`, { method: 'POST' }),
  reportUrl: (id) => `/api/exams/${id}/report`,
}
