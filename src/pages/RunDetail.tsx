import React, { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api/client'

const RunDetailPage: React.FC = () => {
  const { runId } = useParams()
  const [run, setRun] = useState<any>(null)
  const [logs, setLogs] = useState<string[]>([])
  const wsRef = useRef<WebSocket | null>(null)
  const logRef = useRef<HTMLDivElement>(null)

  const load = async () => {
    const res = await api.get(`/api/runs/${runId}`)
    setRun(res.data)
  }

  useEffect(() => {
    load()
    const ws = new WebSocket(`ws://localhost:8000/ws/runs/${runId}/logs?tail=200`)
    wsRef.current = ws
    ws.onmessage = evt => {
      const data = JSON.parse(evt.data)
      setLogs(prev => [...prev, data.message])
    }
    ws.onclose = () => {
      setTimeout(() => setLogs(prev => [...prev, '\n[ws closed]']), 0)
    }
    return () => ws.close()
  }, [runId])

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight
    }
  }, [logs])

  const stop = async () => {
    await api.post(`/api/runs/${runId}/stop`, { force: true })
    load()
  }

  if (!run) return <div className="card">加载中...</div>

  return (
    <div className="card">
      <h2>运行详情</h2>
      <p>状态: {run.status} PID: {run.pid}</p>
      <p>开始: {run.start_time} 结束: {run.end_time}</p>
      <p>退出码: {run.exit_code} 耗时: {run.duration}s</p>
      <button className="button" onClick={stop}>停止</button>
      <div className="log-viewer" ref={logRef}>
        {logs.map((l, idx) => <div key={idx}>{l}</div>)}
      </div>
    </div>
  )
}

export default RunDetailPage
