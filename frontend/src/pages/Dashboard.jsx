import { Link } from 'react-router-dom'
import { Upload, MessagesSquare, GitCompare, PenLine } from 'lucide-react'
import { useStore } from '../store'
import { Title } from '../components/ui'
export default function Dashboard() {
  const { docs, chats } = useStore()
  const stats = [['Documents', docs.filter(d => !d.sample).length], ['Analysed', docs.filter(d => d.analysed).length], ['Conversations', chats.length]]
  return <><Title sub="Your counts exclude the sample document.">Dashboard</Title>
    <div className="card flex flex-wrap gap-10 border-t-4 border-t-gold">{stats.map(([l, n]) => <div key={l}><div className="font-display text-4xl text-navy">{n}</div><div className="text-sm text-slate-500">{l}</div></div>)}</div>
    <div className="my-5 flex flex-wrap gap-3">{[['/upload', 'Upload document', Upload], ['/chat', 'Ask a question', MessagesSquare], ['/compare', 'Compare', GitCompare], ['/draft', 'Draft agreement', PenLine]].map(([to, l, I]) => <Link key={to} to={to} className="btn"><I size={16} />{l}</Link>)}</div>
    <div className="card"><h2 className="mb-2 text-xl">Recent documents</h2>{!docs.length && <p className="text-sm">No documents yet. Upload one to start.</p>}
      {docs.slice(0, 5).map(d => <Link key={d.id} to={`/analysis/${d.id}`} className="flex justify-between gap-3 border-t border-slate-100 py-3 text-sm hover:text-gold"><span className="truncate">{d.name}</span><span className="shrink-0 text-slate-400">{d.sample ? 'Sample' : d.date}</span></Link>)}</div></>
}
