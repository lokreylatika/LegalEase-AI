import { Loader2, FlaskConical, Scale } from 'lucide-react'
export const Title = ({ children, sub }) => <header className="mb-6"><h1 className="text-3xl">{children}</h1><p className="text-sm text-slate-500">{sub}</p></header>
export const Spinner = () => <Loader2 size={16} className="animate-spin" aria-label="Loading" />
export const Demo = ({ show }) => show ? <p className="my-2 flex items-center gap-2 rounded-lg border border-dashed border-gold bg-amber-50 px-3 py-2 text-xs text-amber-900"><FlaskConical size={14} />Demo data. This is not a real result from your input.</p> : null
export const Err = ({ children }) => children ? <p role="alert" className="my-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">{children}</p> : null
export const Disclaimer = () => <footer className="mt-8 flex gap-2 text-xs text-slate-500"><Scale size={14} className="shrink-0 text-gold" />LegalEase AI provides general information, not legal advice. AI output can be wrong. Consult a qualified advocate before acting.</footer>
