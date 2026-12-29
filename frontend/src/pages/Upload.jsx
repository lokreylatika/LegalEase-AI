import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { UploadCloud } from 'lucide-react'
import { upload } from '../services/api'
import { useStore } from '../store'
import { Title, Err } from '../components/ui'
export default function Upload() {
  const { setDocs, setFiles } = useStore(), go = useNavigate()
  const [pct, setPct] = useState(null), [error, setError] = useState(''), [over, setOver] = useState(false)
  async function send(file) {
    if (!file || pct !== null) return
    setError('')
    if (!/\.(pdf|docx|png|jpe?g)$/i.test(file.name) || file.size > 20e6) return setError('Choose a PDF, DOCX, PNG or JPG under 20 MB.')
    setPct(0)
    try {
      const { data, demo } = await upload(file, setPct)
      setDocs(d => [{ id: data.id, name: file.name, date: new Date().toISOString().slice(0, 10), demo }, ...d])
      setFiles(f => ({ ...f, [data.id]: file }))
      go(`/analysis/${data.id}`)
    } catch (e) { setError(e.message); setPct(null) }
  }
  return <><Title sub="PDF, DOCX, PNG or JPG, up to 20 MB">Upload a document</Title>
    <label onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); send(e.dataTransfer.files[0]) }}
      className={`card flex cursor-pointer flex-col items-center gap-3 border-2 border-dashed py-16 text-center focus-within:border-gold ${over ? 'border-gold bg-amber-50' : ''}`}>
      <UploadCloud size={40} className="text-gold" />Drop a file here or click to browse
      <input type="file" className="sr-only" accept=".pdf,.docx,.png,.jpg,.jpeg" onChange={e => send(e.target.files[0])} />
      {pct !== null && <div className="w-64"><progress className="w-full accent-navy" value={pct} max="100" /><p className="text-xs">{pct < 100 ? `Uploading ${pct}%` : 'Processing'}</p></div>}
    </label><Err>{error}</Err></>
}
