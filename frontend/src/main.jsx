import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { StoreProvider } from './store'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Chat from './pages/Chat'
import Upload from './pages/Upload'
import Analysis from './pages/Analysis'
import Compare from './pages/Compare'
import Draft from './pages/Draft'
import Library from './pages/Library'
import Auth from './pages/Auth'
import Settings from './pages/Settings'
import './index.css'
createRoot(document.getElementById('root')).render(<StoreProvider><BrowserRouter><Routes>
  <Route element={<Layout />}>
    <Route index element={<Dashboard />} /><Route path="chat" element={<Chat />} /><Route path="upload" element={<Upload />} />
    <Route path="analysis/:id?" element={<Analysis />} /><Route path="compare" element={<Compare />} /><Route path="draft" element={<Draft />} />
    <Route path="library" element={<Library />} /><Route path="settings" element={<Settings />} />
  </Route>
  <Route path="login" element={<Auth />} />
</Routes></BrowserRouter></StoreProvider>)
