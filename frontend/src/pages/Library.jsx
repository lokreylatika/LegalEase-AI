import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Trash2, Pencil } from 'lucide-react'
import { useStore } from '../store'
import { Title } from '../components/ui'
export default function Library() {
  const { docs, setDocs } = useStore(), [q, setQ] = useState('')
  const list = docs.filter(d => d.name.toLowerCase().includes(q.toLowerCase()))
  const rename = d => { const name = prompt('New name', d.name)?.trim(); if (name) setDocs(ds => ds.map(x => x.id === d.id ? { ...x, name } : x)) }
  return <><Title sub="Saved in this browser">Legal library</Title>
    <input className="field mb-4" placeholder="Search by name" aria-label="Search" value={q} onChange={e => setQ(e.target.value)} />
    <div className="card">{!list.length && <p className="text-sm">No matching documents.</p>}
      {list.map(d => <div key={d.id} className="flex items-center gap-3 border-b border-slate-100 py-3 text-sm"><Link className="min-w-0 flex-1 truncate hover:text-gold" to={`/analysis/${d.id}`}>{d.name}</Link>
        <span className="text-xs text-slate-400">{d.sample ? 'Sample' : d.demo ? 'Local only' : d.date}</span>
        <button aria-label="Rename" onClick={() => rename(d)}><Pencil size={15} /></button><button aria-label="Delete" onClick={() => confirm(`Remove ${d.name}?`) && setDocs(ds => ds.filter(x => x.id !== d.id))}><Trash2 size={15} /></button></div>)}</div></>
}
