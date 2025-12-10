import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api/client'

type Script = { script_id: string; name: string; description: string; language: string; version: number; sha256: string; created_at: string }

const ScriptDetail: React.FC = () => {
  const { scriptId } = useParams()
  const [script, setScript] = useState<Script | null>(null)

  useEffect(() => {
    api.get(`/api/scripts/${scriptId}`).then(res => setScript(res.data))
  }, [scriptId])

  if (!script) return <div className="card">加载中...</div>

  return (
    <div className="card">
      <h2>{script.name}</h2>
      <p>语言: {script.language}</p>
      <p>最新版本: {script.version}</p>
      <p>SHA: {script.sha256}</p>
      <p>创建时间: {script.created_at}</p>
      <p>引用: script_id={script.script_id} version={script.version}</p>
    </div>
  )
}

export default ScriptDetail
