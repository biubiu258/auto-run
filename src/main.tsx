import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import JobsPage from './pages/Jobs'
import JobEditPage from './pages/JobEdit'
import RunDetailPage from './pages/RunDetail'
import ScriptList from './pages/Scripts'
import ScriptDetail from './pages/ScriptDetail'
import './style.css'

const App = () => (
  <BrowserRouter>
    <div className="layout">
      <header>
        <h1>任务调度平台</h1>
        <nav>
          <Link to="/">任务</Link>
          <Link to="/scripts">脚本</Link>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<JobsPage />} />
          <Route path="/jobs/new" element={<JobEditPage />} />
          <Route path="/jobs/:id" element={<JobEditPage />} />
          <Route path="/runs/:runId" element={<RunDetailPage />} />
          <Route path="/scripts" element={<ScriptList />} />
          <Route path="/scripts/:scriptId" element={<ScriptDetail />} />
        </Routes>
      </main>
    </div>
  </BrowserRouter>
)

ReactDOM.createRoot(document.getElementById('root')!).render(<App />)
