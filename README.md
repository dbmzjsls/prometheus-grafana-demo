# Prometheus + Grafana 监控 Demo

基于 **FastAPI + Prometheus + Grafana** 的应用监控演示项目，模拟「千绘智能电商平台」的 AI 内容共创服务。

## 架构

```
FastAPI (app:8000)  ←———  scrape /metrics ─——  Prometheus (:9090)  ←———  query ─——  Grafana (:3000)
       ↑                                                                    │
       └── prometheus-fastapi-instrumentator                               └── 预置 Dashboard
           (自动埋点 + 自定义指标)
```

## 服务端口

| 服务 | 地址 | 说明 |
|------|------|------|
| FastAPI App | http://localhost:8000 | AI 内容共创 API |
| Prometheus | http://localhost:9090 | 指标采集与查询 |
| Grafana | http://localhost:3000 | 可视化 Dashboard |

## 快速启动

```bash
# 1. 克隆项目
git clone <repo-url>
cd prometheus-grafana-demo

# 2. （可选）自定义 Grafana 管理员密码
cp .env.example .env
# 编辑 .env 文件修改密码

# 3. 启动全部服务
docker-compose up -d

# 4. 查看运行状态
docker-compose ps
```

## Grafana 登录

- URL：`http://localhost:3000`
- 默认账号：`admin`
- 默认密码：`admin`（可通过 `.env` 文件中的 `GRAFANA_ADMIN_PASSWORD` 修改）

登录后即可看到预置的 **FastAPI 监控 Dashboard**，包含请求 QPS、延迟分位数、错误率、业务指标等面板。

## 自定义指标

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `copywriting_requests_total` | Counter | 文案生成请求（按语言/状态） |
| `image_generation_requests_total` | Counter | 图片生成请求（按尺寸/状态） |
| `batch_tasks_total` | Counter | 批量任务提交 |
| `copywriting_duration_seconds` | Histogram | 文案生成耗时分布 |
| `image_generation_duration_seconds` | Histogram | 图片生成耗时分布 |
| `active_tasks_count` | Gauge | 当前活跃任务数 |

## 技术栈

- **Python 3.11+** / FastAPI / Uvicorn
- **prometheus-fastapi-instrumentator** — 自动 HTTP 埋点
- **prometheus_client** — 自定义业务指标
- **Prometheus** — 指标采集与时序数据库
- **Grafana** — 可视化 Dashboard（含预置面板）

## License

MIT
