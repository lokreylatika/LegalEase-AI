import axios from 'axios'
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000', timeout: 300000 })
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c })

// Demo data is used only if the server is unreachable or the route does not exist.
// Every other error reaches the UI.
async function call(request, demo) {
  try { return { data: (await request).data, demo: false } }
  catch (e) {
    const s = e.response?.status
    if (!e.response || [404, 405, 501].includes(s)) {
      if (localStorage.getItem('token')) throw new Error('Backend unavailable or API route missing. Check FastAPI and the API URL.')
      return { data: demo, demo: true }
    }
    const d = e.response.data?.detail
    throw new Error(typeof d === 'string' ? d : `Request failed (${s})`)
  }
}
const form = (obj) => { const f = new FormData(); Object.entries(obj).forEach(([k, v]) => [].concat(v).forEach(x => f.append(k, x))); return f }

export const sampleAnalysis = {
  summary: 'Sample residential lease for 11 months with a refundable deposit, a lock-in period and one-sided termination rights.',
  clauses: [
    { title: 'Termination', text: 'Landlord may terminate with 7 days notice.', risk: 'high', note: 'Notice is short and not mutual.' },
    { title: 'Security deposit', text: 'Deposit refunded within 90 days of vacating.', risk: 'medium', note: 'Ask for 30 days and itemised deductions.' },
    { title: 'Rent', text: 'Rent is payable by the 5th of each month.', risk: 'low', note: 'Standard term.' }]
}
export const login = async (mode, body) => {
  try {
    const response = await api.post(
      `/auth/${mode}`,
      body
    )

    return {
      data: response.data,
      demo: false
    }

  } catch (error) {

    if (!error.response) {
      throw new Error(
        'Unable to connect to the backend. Check FastAPI and MongoDB.'
      )
    }

    const detail = error.response.data?.detail

    throw new Error(
      typeof detail === 'string'
        ? detail
        : `Authentication failed: HTTP ${error.response.status}`
    )
  }
}
export const upload = (file, onProgress) => call(api.post('/documents/upload', form({ file }), { onUploadProgress: e => e.total && onProgress(Math.round(e.loaded * 100 / e.total)) }), { id: `demo-${Date.now()}` })
export const analyze = (id, language, model) => call(api.post(`/documents/${id}/analyze`, { language, model }), sampleAnalysis)
export const chat = (message, files, history, model, language, chatId) => call(api.post('/chat', form({ message, files, history: JSON.stringify(history), model, language, chat_id: String(chatId) })),
  { answer: '**Demo reply.** The backend is not connected, so your question and files were not analysed.\n\n- Check notice periods\n- Check deposit and penalty terms', sources: ['Sample lease, clause 4 (demo)'] })
export const compare = (a, b) => call(api.post('/documents/compare', form({ file_a: a, file_b: b })), {
  rows: [['Term: 11 months.', 'Term: 11 months.'], ['Notice period: 30 days.', 'Notice period: 7 days.'], ['Deposit: 2 months rent.', 'Deposit: 3 months rent.'], ['', 'Late fee: 2% per day.']] })
export const draft = (type, fields, language, model) => call(api.post('/drafts', { type, fields, language, model }), {
  content: `${type.toUpperCase()} (DEMO TEMPLATE)\n\nDate: ${fields.date}\nBetween: ${fields.partyA}\nAnd: ${fields.partyB}\n\n1. Purpose and terms\n${fields.terms}\n\n2. Governing law\nThe laws of India apply.\n\n3. Signatures\n\n________________        ________________` })
