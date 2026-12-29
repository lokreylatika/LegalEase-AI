import { useState } from 'react'
import { draft } from '../services/api'
import { useStore } from '../store'
import { Title, Demo, Err, Spinner } from '../components/ui'
export default function Draft() {
  const { prefs } = useStore()
  const [type, setType] = useState('Rental agreement'), [r, setR] = useState(null), [text, setText] = useState(''), [error, setError] = useState(''), [busy, setBusy] = useState(false)
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('')
    try { const x = await draft(type, Object.fromEntries(new FormData(e.target)), prefs.language, prefs.model); setR(x); setText(x.data.content) }
    catch (x) { setError(x.message) } finally { setBusy(false) }
  }
  function save() {
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' })); a.download = `${type}.txt`; a.click(); URL.revokeObjectURL(a.href)
  }
  return <><Title sub="Fill in the details, then edit the draft">Legal drafting</Title>
    <div className="grid gap-4 lg:grid-cols-2"><form onSubmit={submit} className="card space-y-3">
      <select aria-label="Type" className="field" value={type} onChange={e => setType(e.target.value)}>{['Rental agreement', 'Non-disclosure agreement', 'Employment agreement', 'Legal notice'].map(t => <option key={t}>{t}</option>)}</select>
      <input name="partyA" required className="field" placeholder="First party or sender" /><input name="partyB" required className="field" placeholder="Second party or recipient" />
      <input name="date" type="date" required className="field" aria-label="Date" /><textarea name="terms" required rows="5" className="field" placeholder="Key terms or facts" />
      <button className="btn" disabled={busy}>{busy && <Spinner />}Generate draft</button><Err>{error}</Err></form>
      <div className="card">{r ? <><Demo show={r.demo} /><textarea aria-label="Draft" rows="18" className="field" value={text} onChange={e => setText(e.target.value)} /><button className="btn2 mt-2" onClick={save}>Download .txt</button></> : <p className="text-sm text-slate-500">Your draft appears here.</p>}</div></div></>
}
