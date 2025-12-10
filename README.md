# Python 定时任务控制平台

基于 FastAPI + APScheduler + React 的简易调度平台，支持任务创建、手动运行、停止、超时终止、日志 WebSocket 推送以及脚本上传版本化。

## 后端启动
```
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## 前端启动
```
npm install
npm run dev
```

默认后端地址 `http://localhost:8000`，可通过 `VITE_API_BASE` 覆盖。

## 关键能力
- APScheduler 触发 cron / interval 任务。
- RunManager 子进程执行（shell 或上传脚本），stdout/stderr 写入 `app/storage/logs/{run_id}.log` 并推送 WebSocket `/ws/runs/{run_id}/logs`。
- 超时监控超出 `timeout_seconds` 自动 terminate->kill。
- 并发限制：`max_concurrency=1` 时正在运行则 409 拒绝。
- 服务重启时会修复运行中记录为 `server_restart`。
- 脚本上传接口 `/api/scripts/upload`，限制 10MB、扩展名白名单 .py/.sh，版本自增并存储于 `app/storage/scripts/{script_id}/{version}/main.py`。

## 示例任务
1. **每 10 秒 echo 一行**：创建 interval 任务 `command_type=shell`，`command="echo tick $(date)"`，`interval_seconds=10`。
2. **打印 100 行并 sleep 测试超时**：shell 命令 `command="for i in $(seq 1 100); do echo line $i; sleep 1; done"`，设置 `timeout_seconds=3` 可观察超时停止。

## API 速览
- `GET /api/jobs`、`POST /api/jobs`、`PUT /api/jobs/{id}`、`DELETE /api/jobs/{id}`
- `POST /api/jobs/{id}/enable|disable|run`
- `GET /api/runs?job_id=&status=`、`GET /api/runs/{run_id}`、`POST /api/runs/{run_id}/stop`
- `GET /api/runs/{run_id}/log?offset=&tail=`
- `POST /api/scripts/upload`、`GET /api/scripts`、`GET /api/scripts/{script_id}`
- WebSocket: `/ws/runs/{run_id}/logs?tail=200`

## 上传脚本并引用
1. 前端“脚本列表”上传 `.py` 文件，得到 `script_id` 与版本号。
2. 创建任务选择命令类型“脚本”，选择脚本与版本、填写参数（空格分隔）。
3. 运行时以子进程 `python -u main.py args...` 执行，对应日志同样流式推送。

> 风险提示：运行上传脚本具有安全风险，生产环境建议容器隔离与权限最小化。
