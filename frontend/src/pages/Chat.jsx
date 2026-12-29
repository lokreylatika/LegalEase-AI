import { useState, useRef, useEffect } from 'react'
import Markdown from 'react-markdown'
import { Paperclip, Send, Plus, Trash2 } from 'lucide-react'
import { chat } from '../services/api'
import { useStore } from '../store'
import { Title, Demo, Err, Spinner } from '../components/ui'
export default function Chat() {
  const { chats, setChats, prefs, setPrefs } = useStore()
  const [active, setActive] = useState(chats[0]?.id), [text, setText] = useState(''), [files, setFiles] = useState([]), [busy, setBusy] = useState(false), [error, setError] = useState('')
  const msgs = chats.find(c => c.id === active)?.messages || [], end = useRef()
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest' }) }, [msgs.length])
  const add = (id, msg) => setChats(cs => cs.map(c => c.id === id ? { ...c, messages: [...c.messages, msg] } : c))
  async function send(e) {
    e.preventDefault()
    const q = text.trim(); if (!q || busy) return
    const id = chats.some(c => c.id === active) ? active : Date.now()
    if (id !== active) { setChats(cs => [{ id, title: q.slice(0, 40), messages: [] }, ...cs]); setActive(id) }
    add(id, { role: 'user', content: q, files: files.map(f => f.name) })
    setText(''); setBusy(true); setError('')
    try {
      const { data, demo } = await chat(q, files, msgs.map(({ role, content }) => ({ role, content })), prefs.model, prefs.language, id)
      add(id, { role: 'assistant', content: data.answer, sources: data.sources, demo }); setFiles([])
    } catch (x) { setError(x.message); setText(q) } finally { setBusy(false) }
  }
  return <><Title sub="Ask about clauses, rights or your documents">AI Chatbot</Title>
    <div className="grid gap-4 lg:grid-cols-[14rem_1fr]">
      <div className="card max-h-40 overflow-auto !p-3 lg:max-h-[34rem]"><button className="btn w-full" onClick={() => setActive(null)}><Plus size={14} />New chat</button>
        {chats.map(c => <div key={c.id} className={`mt-1 flex items-center rounded p-2 text-sm ${c.id === active ? 'bg-slate-100' : ''}`}><button className="flex-1 truncate text-left" onClick={() => setActive(c.id)}>{c.title}</button><button aria-label="Delete chat" onClick={() => setChats(cs => cs.filter(x => x.id !== c.id))}><Trash2 size={13} /></button></div>)}</div>
      <div className="card flex h-[34rem] flex-col">
        <select aria-label="Model" className="field !w-auto self-end" value={prefs.model} onChange={e => setPrefs({ ...prefs, model: e.target.value })}><option value="gemini">Gemini</option><option value="llama">Llama</option></select>
        <div className="flex-1 space-y-3 overflow-auto py-3">{!msgs.length && <p className="text-sm text-slate-500">Try “What should I check before signing a lease?”</p>}
          {msgs.map((m, i) => <div key={i} className={`md max-w-[85%] rounded-xl p-3 text-sm ${m.role === 'user' ? 'ml-auto bg-navy text-white' : 'bg-slate-100'}`}><Demo show={m.demo} /><Markdown>{m.content}</Markdown>
            {m.files?.map(f => <div key={f} className="text-xs opacity-70">Attached: {f}</div>)}
            {m.sources?.length > 0 && <div className="mt-2 border-t border-gold pt-1 text-xs">Sources: {m.sources.map((s, j) => <div key={j}>[{j + 1}] {typeof s === 'string' ? s : s.title}</div>)}</div>}</div>)}
          {busy && <Spinner />}<div ref={end} /></div>
        <Err>{error}</Err>{files.length > 0 && <button className="mb-1 text-left text-xs" onClick={() => setFiles([])}>{files.map(f => f.name).join(', ')} (remove)</button>}
        <form onSubmit={send} className="flex gap-2"><label className="btn2 cursor-pointer" title="Attach"><Paperclip size={16} /><input type="file" multiple className="sr-only" accept=".pdf,.docx,.png,.jpg,.jpeg" onChange={e => setFiles([...e.target.files])} /></label>
          <input className="field" aria-label="Message" value={text} onChange={e => setText(e.target.value)} placeholder="Type your question" /><button className="btn" disabled={busy} aria-label="Send"><Send size={16} /></button></form>
      </div></div></>
}
