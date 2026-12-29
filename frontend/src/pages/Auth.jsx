import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { login } from '../services/api'
import { Err, Spinner, Disclaimer } from '../components/ui'
export default function Auth() {
  const [mode, setMode] = useState('login'), [error, setError] = useState(''), [busy, setBusy] = useState(false), go = useNavigate()
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('')
    try {
      const { data, demo } = await login(mode, Object.fromEntries(new FormData(e.target)))
      if (!demo) {
  localStorage.setItem(
    'token',
    data.access_token || data.token || ''
  )

  window.dispatchEvent(new Event('auth-change'))
}
      else alert('Demo mode: no account was created or checked.')
      go('/')
    } catch (x) { setError(x.message) } finally { setBusy(false) }
  }
  return <div className="page grid min-h-screen place-items-center bg-navy p-4"><form onSubmit={submit} className="card w-full max-w-sm space-y-3 border-t-4 border-t-gold">
    <h1 className="text-3xl">{mode === 'login' ? 'Sign in' : 'Create account'}</h1>
    {mode === 'register' && <input name="name" required className="field" placeholder="Full name" />}
    <input name="email" type="email" required className="field" placeholder="Email" /><input name="password" type="password" minLength="8" required className="field" placeholder="Password (8+ characters)" />
    <Err>{error}</Err><button className="btn w-full" disabled={busy}>{busy && <Spinner />}{mode === 'login' ? 'Sign in' : 'Register'}</button>
    <button type="button" className="text-sm underline" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>{mode === 'login' ? 'Create an account' : 'I already have an account'}</button>
    <Link to="/" className="block text-sm">Continue without signing in</Link><Disclaimer /></form></div>
}
