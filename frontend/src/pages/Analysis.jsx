import { useEffect, useMemo, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { analyze } from '../services/api'
import { useStore } from '../store'
import { Title, Demo, Err, Spinner } from '../components/ui'
const color = { high: 'border-red-500 bg-red-50', medium: 'border-amber-500 bg-amber-50', low: 'border-emerald-500 bg-emerald-50' }
export default function Analysis() {
  const { docs, setDocs, files, prefs } = useStore()
  const { id = docs[0]?.id } = useParams()
  const doc = docs.find(d => d.id === id), file = files[id]
  const [result, setResult] = useState(null), [error, setError] = useState(''), [busy, setBusy] = useState(false)
  const url = useMemo(() => file && URL.createObjectURL(file), [file])
  useEffect(() => () => { url && URL.revokeObjectURL(url) }, [url])
  useEffect(() => { setResult(null); setError('') }, [id])
  async function run() {
    setBusy(true); setError('')
    try { const r = await analyze(id, prefs.language, prefs.model); setResult({ ...r, id }); if (!r.demo) setDocs(ds => ds.map(d => d.id === id ? { ...d, analysed: true } : d)) }
    catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  if (!doc) return <p>Document not found. <Link className="underline" to="/upload">Upload one</Link></p>
  const r = result?.id === id ? result : null
  return <><Title sub={doc.name}>Document analysis</Title>
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="card min-h-96">{!url ? <p className="text-sm text-slate-500">No preview available. Previews last until the page is reloaded.</p>
        : file.type.startsWith('image/') ? <img src={url} alt={doc.name} /> : file.type === 'application/pdf' ? <iframe src={url} title={doc.name} className="h-[32rem] w-full" />
        : <a className="btn2" href={url} download={doc.name}>DOCX preview is not supported. Download file</a>}</div>
      <div className="space-y-3"><button className="btn" onClick={run} disabled={busy}>{busy && <Spinner />}Analyse document</button><Err>{error}</Err>
        {r && <><Demo show={r.demo} /><div className="card"><h2 className="text-xl">Summary</h2><p className="text-sm">{r.data.summary}</p></div>
          <h2 className="text-xl">Clauses and risk</h2>{r.data.clauses.map((c, i) => <div key={i} className={`rounded-lg border-l-4 p-3 text-sm ${color[c.risk]}`}><b>{c.title}</b> <span className="text-xs capitalize">({c.risk} risk)</span><p>{c.text}</p><p className="text-slate-600">{c.note}</p></div>)}</>}
      </div></div></>
}
