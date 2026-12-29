
import {
  createContext,
  useContext,
  useEffect,
  useState
} from 'react'

import { api } from './services/api'

const Ctx = createContext()

export const useStore = () => useContext(Ctx)

function groupChats(messages) {
  const groups = new Map()

  const ordered = [...messages].sort(
    (a, b) =>
      new Date(a.created_at) - new Date(b.created_at)
  )

  for (const message of ordered) {
    const id = String(message.chat_id || message.id)

    if (!groups.has(id)) {
      groups.set(id, {
        id,
        title: message.question.slice(0, 40),
        messages: []
      })
    }

    const chat = groups.get(id)

    chat.messages.push({
      role: 'user',
      content: message.question
    })

    chat.messages.push({
      role: 'assistant',
      content: message.answer,
      sources: message.sources || [],
      demo: false
    })
  }

  return [...groups.values()].reverse()
}

export function StoreProvider({ children }) {

  // Account-specific data from the backend
  const [docs, setDocs] = useState([])
  const [chats, setChats] = useState([])
  const [files, setFiles] = useState({})
  const [loading, setLoading] = useState(false)
  const [syncError, setSyncError] = useState('')

  // UI preferences only
  const [prefs, setPrefs] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('prefs')) || {
        language: 'English',
        model: 'llama',
        theme: 'light'
      }
    } catch {
      return {
        language: 'English',
        model: 'llama',
        theme: 'light'
      }
    }
  })

  useEffect(() => {
    let controller

    async function fetchUserData() {

      controller?.abort()
      controller = new AbortController()

      const signal = controller.signal
      const token = localStorage.getItem('token')

      // Reset previous account data immediately
      setDocs([])
      setChats([])
      setFiles({})
      setSyncError('')

      if (!token) {
        setLoading(false)
        return
      }

      setLoading(true)

      try {
        const [docResponse, historyResponse] =
          await Promise.all([
            api.get('/documents', { signal }),
            api.get('/history', { signal })
          ])

        if (
          signal.aborted ||
          localStorage.getItem('token') !== token
        ) return

        setDocs(docResponse.data.documents || [])

        setChats(
          groupChats(historyResponse.data.messages || [])
        )

      } catch (error) {

        if (signal.aborted) return

        setDocs([])
        setChats([])

        setSyncError(
          error.response?.data?.detail ||
          'Unable to load account data.'
        )

      } finally {

        if (!signal.aborted) {
          setLoading(false)
        }

      }
    }

    fetchUserData()

    // Refresh whenever login or logout occurs
    window.addEventListener(
      'auth-change',
      fetchUserData
    )

    window.addEventListener(
      'storage',
      fetchUserData
    )

    return () => {
      controller?.abort()

      window.removeEventListener(
        'auth-change',
        fetchUserData
      )

      window.removeEventListener(
        'storage',
        fetchUserData
      )
    }

  }, [])

  useEffect(() => {
    localStorage.setItem(
      'prefs',
      JSON.stringify(prefs)
    )

    document.documentElement.dataset.theme =
      prefs.theme

  }, [prefs])

  // Prevent older requests from updating a new account
  const sessionToken = localStorage.getItem('token')

  const guardedSetter = setter => value => {
    if (localStorage.getItem('token') === sessionToken) {
      setter(value)
    }
  }

  return (
    <Ctx.Provider value={{
      docs,
      setDocs: guardedSetter(setDocs),
      chats,
      setChats: guardedSetter(setChats),
      files,
      setFiles: guardedSetter(setFiles),
      prefs,
      setPrefs,
      loading,
      syncError
    }}>
      {children}
    </Ctx.Provider>
  )
}
