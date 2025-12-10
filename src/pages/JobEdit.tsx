import React, { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'

type Job = {
  id?: string
  name: string
  description: string
  schedule_type: string
  cron_expr?: string
  interval_seconds?: number
  enabled: boolean
  command_type: string
  command?: string
  timeout_seconds: number
  max_concurrency: number
  script_id?: string
  script_version?: number
  script_args?: string[]
}

type Script = { script_id: string; name: string; version: number }

const defaultJob: Job = {
  name: '',
  description: '',
  schedule_type: 'interval',
  interval_seconds: 60,
  enabled: true,
  command_type: 'shell',
  command: 'echo hello',
  timeout_seconds: 60,
  max_concurrency: 1,
}

const JobEditPage: React.FC = () => {
  const { id } = useParams()
  const navigate = useNavigate()
  const [job, setJob] = useState<Job>(defaultJob)
  const [scripts, setScripts] = useState<Script[]>([])

  useEffect(() => {
    api.get('/api/scripts').then(res => setScripts(res.data))
    if (id) {
      api.get(`/api/jobs/${id}`).then(res => setJob(res.data))
    }
  }, [id])

  const save = async () => {
    if (id) {
      await api.put(`/api/jobs/${id}`, job)
    } else {
      await api.post('/api/jobs', job)
    }
    navigate('/')
  }

  return (
    <div className="card">
      <h2>{id ? '编辑任务' : '新建任务'}</h2>
      <input className="input" placeholder="名称" value={job.name} onChange={e => setJob({ ...job, name: e.target.value })} />
      <textarea className="input" placeholder="描述" value={job.description} onChange={e => setJob({ ...job, description: e.target.value })} />
      <div>
        <label>调度类型</label>
        <select value={job.schedule_type} onChange={e => setJob({ ...job, schedule_type: e.target.value })}>
          <option value="cron">cron</option>
          <option value="interval">interval</option>
        </select>
      </div>
      {job.schedule_type === 'cron' ? (
        <input className="input" placeholder="* * * * *" value={job.cron_expr || ''} onChange={e => setJob({ ...job, cron_expr: e.target.value })} />
      ) : (
        <input className="input" type="number" value={job.interval_seconds || 60} onChange={e => setJob({ ...job, interval_seconds: Number(e.target.value) })} />
      )}
      <div>
        <label>命令类型</label>
        <select value={job.command_type} onChange={e => setJob({ ...job, command_type: e.target.value })}>
          <option value="shell">Shell</option>
          <option value="script">脚本</option>
        </select>
      </div>
      {job.command_type === 'shell' ? (
        <input className="input" placeholder="/bin/echo hi" value={job.command} onChange={e => setJob({ ...job, command: e.target.value })} />
      ) : (
        <div>
          <label>脚本</label>
          <select value={job.script_id} onChange={e => setJob({ ...job, script_id: e.target.value })}>
            <option value="">选择脚本</option>
            {scripts.map(s => (
              <option key={s.script_id} value={s.script_id}>{s.name} v{s.version}</option>
            ))}
          </select>
          <input className="input" placeholder="脚本参数 空格分隔" value={(job.script_args || []).join(' ')} onChange={e => setJob({ ...job, script_args: e.target.value.split(' ') })} />
        </div>
      )}
      <input className="input" type="number" value={job.timeout_seconds} onChange={e => setJob({ ...job, timeout_seconds: Number(e.target.value) })} />
      <div>
        <label>启用</label>
        <input type="checkbox" checked={job.enabled} onChange={e => setJob({ ...job, enabled: e.target.checked })} />
      </div>
      <button className="button" onClick={save}>保存</button>
    </div>
  )
}

export default JobEditPage
