import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'

type Job = {
  id: string
  name: string
  description: string
  schedule_type: string
  cron_expr?: string
  interval_seconds?: number
  enabled: boolean
}

type Run = {
  run_id: string
  job_id: string
  status: string
  start_time: string
}

const JobsPage: React.FC = () => {
  const [jobs, setJobs] = useState<Job[]>([])
  const [runs, setRuns] = useState<Record<string, Run | undefined>>({})
  const navigate = useNavigate()

  const loadJobs = async () => {
    const res = await api.get('/api/jobs')
    setJobs(res.data)
    const runRes = await api.get('/api/runs')
    const latest: Record<string, Run> = {}
    for (const r of runRes.data as Run[]) {
      if (!latest[r.job_id]) latest[r.job_id] = r
    }
    setRuns(latest)
  }

  useEffect(() => {
    loadJobs()
  }, [])

  const toggle = async (job: Job) => {
    await api.post(`/api/jobs/${job.id}/${job.enabled ? 'disable' : 'enable'}`)
    loadJobs()
  }

  const run = async (job: Job) => {
    const res = await api.post(`/api/jobs/${job.id}/run`)
    navigate(`/runs/${res.data.run_id}`)
  }

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
        <h2>任务列表</h2>
        <button className="button" onClick={() => navigate('/jobs/new')}>新建任务</button>
      </div>
      <table className="table">
        <thead>
          <tr>
            <th>名称</th><th>调度</th><th>启用</th><th>最近运行</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map(j => (
            <tr key={j.id}>
              <td>{j.name}</td>
              <td>{j.schedule_type === 'cron' ? j.cron_expr : `${j.interval_seconds}s`}</td>
              <td>{j.enabled ? '是' : '否'}</td>
              <td>{runs[j.id]?.status}</td>
              <td>
                <button className="button" onClick={() => toggle(j)}>{j.enabled ? '禁用' : '启用'}</button>
                <button className="button" onClick={() => navigate(`/jobs/${j.id}`)}>编辑</button>
                <button className="button" onClick={() => run(j)}>手动运行</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default JobsPage
