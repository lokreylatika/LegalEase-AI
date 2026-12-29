import { useState } from 'react'
import { compare } from '../services/api'
import { Title, Demo, Err, Spinner } from '../components/ui'
export default function Compare() {
  const [files, setFiles] = useState([]), [r, setR] = useState(null), [error, setError] = useState(''), [busy, setBusy] = useState(false)
  async function run() {
    setBusy(true); setError('')
    try { setR(await compare(files[0], files[1])) } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const pick = (i, f) => { setR(null); setFiles(x => Object.assign([...x], { [i]: f })) }
  return <><Title sub="Highlighted rows differ between the two versions">Compare documents</Title>
    <div className="grid gap-3 sm:grid-cols-2">{['Original', 'Revised'].map((l, i) => <label key={l} className="card text-sm">{l}<input type="file" className="field mt-2" accept=".pdf,.docx,.png,.jpg,.jpeg" onChange={e => pick(i, e.target.files[0])} /></label>)}</div>
    <button className="btn my-4" disabled={!files[0] || !files[1] || busy} onClick={run}>{busy && <Spinner />}Compare</button><Err>{error}</Err>
    {r && <><Demo show={r.demo} /><div className="card overflow-x-auto"><div className="min-w-[30rem]">{r.data.rows.map(([a, b], i) => <div key={i} className="grid grid-cols-2 gap-3 border-b border-slate-100 py-1 text-sm">
      <p className={`p-2 ${a !== b ? 'bg-red-50' : ''}`}>{a || '(not present)'}</p><p className={`p-2 ${a !== b ? 'bg-emerald-50' : ''}`}>{b || '(removed)'}</p></div>)}</div></div></>}</>
}
