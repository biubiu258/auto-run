import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'

type Script = { script_id: string; name: string; language: string; version: number; created_at: string }

const ScriptsPage: React.FC = () => {
  const [scripts, setScripts] = useState<Script[]>([])
  const navigate = useNavigate()

  const load = async () => {
    const res = await api.get('/api/scripts')
    setScripts(res.data)
  }

  useEffect(() => { load() }, [])

  const upload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const name = prompt('脚本名称') || file.name
    const form = new FormData()
    form.append('file', file)
    form.append('name', name)
    form.append('description', '')
    await api.post('/api/scripts/upload', form)
    load()
  }

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
        <h2>脚本列表</h2>
        <label className="button">
          上传脚本
          <input type="file" style={{ display: 'none' }} onChange={upload} />
        </label>
      </div>
      <table className="table">
        <thead><tr><th>名称</th><th>语言</th><th>最新版本</th><th>创建时间</th><th>操作</th></tr></thead>
        <tbody>
          {scripts.map(s => (
            <tr key={s.script_id}>
              <td>{s.name}</td>
              <td>{s.language}</td>
              <td>{s.version}</td>
              <td>{s.created_at}</td>
              <td><button className="button" onClick={() => navigate(`/scripts/${s.script_id}`)}>查看</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default ScriptsPage
