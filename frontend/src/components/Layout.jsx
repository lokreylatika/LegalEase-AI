
import { useState, useEffect } from 'react'
import {
  NavLink,
  Outlet,
  useLocation,
  useNavigate
} from 'react-router-dom'
import * as I from 'lucide-react'
import { Disclaimer } from './ui'
import { api } from '../services/api'

const nav = [
  ['/', 'Dashboard', I.LayoutDashboard],
  ['/chat', 'AI Chatbot', I.MessagesSquare],
  ['/upload', 'Upload', I.Upload],
  ['/analysis', 'Analysis', I.FileSearch],
  ['/compare', 'Compare', I.GitCompare],
  ['/draft', 'Drafting', I.PenLine],
  ['/library', 'Library', I.Library],
  ['/settings', 'Settings', I.Settings]
]

export default function Layout() {
  const [small, setSmall] = useState(false)
  const [open, setOpen] = useState(false)
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState('loading')
  const [retry, setRetry] = useState(0)

  const { pathname } = useLocation()
  const navigate = useNavigate()

  // Verify authentication with FastAPI
  useEffect(() => {
    const controller = new AbortController()

    async function checkAuth() {
      const token = localStorage.getItem('token')

      if (!token) {
        setUser(null)
        setStatus('signed-out')
        return
      }

      try {
        const response = await api.get('/auth/me', {
          signal: controller.signal
        })

        setUser(response.data)
        setStatus('signed-in')

      } catch (error) {
        if (controller.signal.aborted) return

        setUser(null)

        if (error.response?.status === 401) {
          localStorage.removeItem('token')
          setStatus('signed-out')
        } else {
          setStatus('error')
        }
      }
    }

    checkAuth()

    return () => controller.abort()

  }, [pathname, retry])

  // Sign out
  function handleLogout() {
  localStorage.removeItem('token')

  window.dispatchEvent(new Event('auth-change'))

  setUser(null)
  setStatus('signed-out')

  navigate('/login', { replace: true })
}
  return (
    <div className="md:flex min-h-screen">

      {/* Mobile header */}
      <div className="flex items-center justify-between bg-navy p-4 text-white md:hidden">
        <div className="flex items-center gap-2">
          <I.Scale className="text-gold" />
          <b>LegalEase AI</b>
        </div>

        <button
          aria-label="Toggle menu"
          onClick={() => setOpen(!open)}
        >
          {open ? <I.X /> : <I.Menu />}
        </button>
      </div>

      {/* Sidebar */}
      <aside
        className={`
          ${open ? 'block' : 'hidden'}
          md:flex md:flex-col
          md:sticky md:top-0 md:h-screen
          md:overflow-y-auto shrink-0
          bg-navy p-3 text-slate-200
          transition-all duration-300
          ${small ? 'md:w-24' : 'md:w-64'}
        `}
      >

        {/* Logo and expand/collapse button */}
        <div className="mb-7 hidden items-center justify-between gap-2 md:flex">

          <div className="flex min-w-0 items-center gap-2">
            <I.Scale
              size={24}
              className="shrink-0 text-gold"
            />

            {!small && (
              <span className="whitespace-nowrap font-display text-lg text-white">
                LegalEase AI
              </span>
            )}
          </div>

          <button
            onClick={() => setSmall(!small)}
            title={small ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={small ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-expanded={!small}
            className="shrink-0 rounded-md p-1 hover:bg-white/10"
          >
            {small ? (
              <I.PanelLeftOpen size={18} />
            ) : (
              <I.PanelLeftClose size={18} />
            )}
          </button>

        </div>

        {/* Navigation links */}
        <nav className="space-y-2">

          {nav.map(([to, label, Icon]) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              title={label}
              onClick={() => setOpen(false)}
              className={({ isActive }) => `
                flex items-center gap-3
                rounded-lg border-l-2
                px-3 py-2.5 text-sm
                ${small ? 'md:justify-center' : ''}
                ${
                  isActive
                    ? 'border-gold bg-white/10 text-white'
                    : 'border-transparent hover:bg-white/5'
                }
              `}
            >
              <Icon size={19} className="shrink-0" />

              <span className={small ? 'md:hidden' : ''}>
                {label}
              </span>

            </NavLink>
          ))}

        </nav>

        {/* Account section */}
        <div className="mt-auto border-t border-white/20 pt-4">

          {status === 'loading' ? (

            <p className="text-xs text-slate-300">
              Checking session...
            </p>

          ) : status === 'signed-in' && user ? (

            <>
              {/* User profile */}
              <div
                className={`
                  mb-4 flex items-center gap-3 px-2
                  ${small ? 'md:justify-center' : ''}
                `}
              >

                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-gold font-bold text-navy">

                  {user.name?.charAt(0).toUpperCase() || 'U'}

                </div>

                <div className={`min-w-0 ${small ? 'md:hidden' : ''}`}>

                  <p className="truncate font-semibold text-white">
                    {user.name}
                  </p>

                  <p className="truncate text-xs text-slate-400">
                    {user.email}
                  </p>

                  <p className="mt-1 text-xs text-green-400">
                    ● Signed in
                  </p>

                </div>

              </div>

              {/* Sign out button */}
              <button
                onClick={handleLogout}
                title="Sign out"
                className={`
                  flex w-full items-center gap-3
                  rounded-lg px-3 py-2.5 text-sm
                  hover:bg-red-500/20 hover:text-red-300
                  ${small ? 'md:justify-center' : ''}
                `}
              >

                <I.LogOut size={19} />

                <span className={small ? 'md:hidden' : ''}>
                  Sign out
                </span>

              </button>

            </>

          ) : status === 'error' ? (

            <div className="space-y-2 px-2">
              <p className="text-xs text-amber-300">
                Session could not be verified.
              </p>

              <button
                onClick={() => setRetry(n => n + 1)}
                className="text-sm underline"
              >
                Retry
              </button>

              <button
                onClick={handleLogout}
                className="block text-sm"
              >
                Sign out
              </button>
            </div>

          ) : (

            <NavLink
              to="/login"
              title="Sign in"
              className={`
                flex items-center gap-3
                rounded-lg px-3 py-2.5 text-sm
                hover:bg-white/10
                ${small ? 'md:justify-center' : ''}
              `}
            >

              <I.LogIn size={19} />

              <span className={small ? 'md:hidden' : ''}>
                Sign in
              </span>

            </NavLink>

          )}

        </div>

      </aside>

      {/* Page content */}
      <main
        key={pathname}
        className="page min-w-0 flex-1 p-4 md:p-8"
      >

        <div className="mx-auto max-w-6xl">
          <Outlet />
          <Disclaimer />
        </div>

      </main>

    </div>
  )
}
