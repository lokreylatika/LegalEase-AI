import { useStore } from '../store'
import { Title } from '../components/ui'
export default function Settings() {
  const { prefs, setPrefs } = useStore()
  const rows = [['language', 'Response language', ['English', 'Hindi', 'Telugu']], ['model', 'Preferred model', ['gemini', 'llama']], ['theme', 'Theme', ['light', 'ivory']]]
  return <><Title sub="Saved automatically. Language applies to AI responses, not menus.">Settings</Title>
    <div className="card max-w-md space-y-4">{rows.map(([k, l, opts]) => <label key={k} className="block text-sm">{l}<select className="field mt-1 capitalize" value={prefs[k]} onChange={e => setPrefs({ ...prefs, [k]: e.target.value })}>{opts.map(o => <option key={o} value={o}>{o[0].toUpperCase() + o.slice(1)}</option>)}</select></label>)}</div></>
}
