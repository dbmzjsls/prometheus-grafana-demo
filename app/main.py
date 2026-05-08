"""
==========================================================
Prometheus + Grafana 监控 Demo — FastAPI 应用
==========================================================
模拟「千绘智能电商平台」的核心业务路由，
通过 prometheus-fastapi-instrumentator 暴露 /metrics 端点
==========================================================

核心概念：
1. Instrumentator 自动采集：请求数、响应时间、状态码
2. 自定义 Counter/Gauge/Histogram：业务指标
3. /metrics 端点 → Prometheus scrape → Grafana 查询
"""

import time
import random
import asyncio
from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import BaseModel, Field
from typing import Optional

# ---------- 1. Prometheus 指标库 ----------
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from prometheus_client import Counter, Histogram, Gauge

# ========== 自定义业务指标 ==========
# Counter（只增不减）：统计各服务调用次数
COPYWRITING_REQUESTS = Counter(
    "copywriting_requests_total",
    "文案生成请求总数",
    ["language", "status"]
)
IMAGE_GENERATION_REQUESTS = Counter(
    "image_generation_requests_total",
    "图片生成请求总数",
    ["dimension", "status"]
)
BATCH_TASKS = Counter(
    "batch_tasks_total",
    "批量任务提交总数",
    ["task_type"]
)

# Histogram（分布统计）：统计处理耗时分布
COPYWRITING_DURATION = Histogram(
    "copywriting_duration_seconds",
    "文案生成耗时（秒）",
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
)
IMAGE_GENERATION_DURATION = Histogram(
    "image_generation_duration_seconds",
    "图片生成耗时（秒）",
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

# Gauge（可增可减）：统计当前状态
ACTIVE_TASKS = Gauge(
    "active_tasks_count",
    "当前正在执行的任务数"
)

# ========== FastAPI 应用 ==========
app = FastAPI(
    title="AI 内容共创平台 API",
    description="模拟千绘智能电商平台核心接口，集成 Prometheus 指标采集",
    version="1.0.0"
)

# ---------- 2. 挂载 Prometheus 仪表化 ----------
instrumentator = Instrumentator(
    should_group_status_codes=True,          # 2xx/3xx/4xx/5xx 分组
    should_ignore_untemplated=True,          # 忽略未模板化路径
    should_instrument_requests_inprogress=True,  # 正在处理的请求数
    inprogress_labels=True,
)

# 自动采集的指标包括：
# - http_requests_total（请求计数）
# - http_request_duration_seconds_bucket（响应时间分布）
# - http_requests_inprogress（正在处理的请求数）

instrumentator.add(metrics.request_size())      # 请求体大小
instrumentator.add(metrics.response_size())     # 响应体大小
instrumentator.instrument(app).expose(app)       # 暴露 /metrics 端点

# ========== 数据模型 ==========
class CopywritingRequest(BaseModel):
    product_name: str = Field(..., description="商品名称")
    language: str = Field(default="zh", description="目标语言")
    tone: Optional[str] = Field(default="professional", description="语气风格")
    keywords: list[str] = Field(default_factory=list, description="关键词")

class ImageRequest(BaseModel):
    product_name: str
    style: str = Field(default="ecommerce", description="图片风格")
    dimension: str = Field(default="1024x1024", description="图片尺寸")

class BatchRequest(BaseModel):
    task_type: str = Field(..., description="任务类型: copywriting/images/videos")
    items: list[dict] = Field(..., description="任务列表")

# ========== 业务路由 ==========

# --- 根路由 ---
@app.get("/")
async def root():
    return {"service": "AI Content Co-creation Platform", "status": "running"}


# --- 健康检查 ---
@app.get("/health")
async def health():
    return {"status": "healthy"}


# --- 文案生成 (模拟千绘 copywriting_service) ---
@app.post("/api/v1/copywriting/generate")
async def generate_copywriting(req: CopywritingRequest):
    """
    模拟文案生成：随机 0.3~3 秒延迟，5% 概率模拟失败
    """
    start = time.time()

    # 模拟处理时间
    delay = random.uniform(0.3, 3.0)
    await asyncio.sleep(delay)

    # 模拟 5% 失败率
    if random.random() < 0.05:
        COPYWRITING_REQUESTS.labels(language=req.language, status="error").inc()
        COPYWRITING_DURATION.observe(time.time() - start)
        raise HTTPException(status_code=500, detail="AI 服务暂时不可用")

    COPYWRITING_REQUESTS.labels(language=req.language, status="success").inc()
    COPYWRITING_DURATION.observe(time.time() - start)

    return {
        "product": req.product_name,
        "language": req.language,
        "tone": req.tone,
        "copy": f"[{req.language}] {req.product_name} — 专业品质，值得信赖！限时优惠中…",
        "elapsed_ms": round((time.time() - start) * 1000, 2)
    }


# --- 图片生成 (模拟千绘 image_service) ---
@app.post("/api/v1/images/generate")
async def generate_image(req: ImageRequest):
    """
    模拟图片生成：随机 0.5~5 秒延迟，偶尔超时
    """
    start = time.time()

    delay = random.uniform(0.5, 5.0)
    await asyncio.sleep(delay)

    # 模拟 8% 失败率
    if random.random() < 0.08:
        IMAGE_GENERATION_REQUESTS.labels(dimension=req.dimension, status="error").inc()
        IMAGE_GENERATION_DURATION.observe(time.time() - start)
        raise HTTPException(status_code=500, detail="图片渲染引擎异常")

    IMAGE_GENERATION_REQUESTS.labels(dimension=req.dimension, status="success").inc()
    IMAGE_GENERATION_DURATION.observe(time.time() - start)

    return {
        "product": req.product_name,
        "style": req.style,
        "dimension": req.dimension,
        "image_url": f"https://cdn.example.com/images/{random.randint(1000,9999)}.png",
        "elapsed_ms": round((time.time() - start) * 1000, 2)
    }


# --- 批量任务提交 (模拟千绘 Celery 异步任务) ---
@app.post("/api/v1/batch/submit")
async def submit_batch(req: BatchRequest):
    """模拟批量任务提交"""
    BATCH_TASKS.labels(task_type=req.task_type).inc()
    ACTIVE_TASKS.inc(len(req.items))

    return {
        "batch_id": f"batch_{random.randint(100000, 999999)}",
        "task_type": req.task_type,
        "item_count": len(req.items),
        "status": "queued",
        "message": f"{len(req.items)} 个任务已加入队列"
    }


@app.post("/api/v1/batch/{batch_id}/complete")
async def complete_batch_task(batch_id: str = Path(...)):
    """模拟任务完成，减少活跃任务计数"""
    count = random.randint(1, 5)
    ACTIVE_TASKS.dec(count)
    return {"batch_id": batch_id, "completed": count, "status": "done"}


# --- Dashboard 统计 (模拟千绘 dashboard) ---
@app.get("/api/v1/dashboard/stats")
async def dashboard_stats():
    """模拟仪表盘统计查询"""
    await asyncio.sleep(random.uniform(0.05, 0.3))
    return {
        "total_users": random.randint(1200, 1500),
        "total_products": random.randint(8000, 12000),
        "total_copywriting": random.randint(50000, 80000),
        "total_images": random.randint(20000, 40000),
        "active_today": ACTIVE_TASKS._value.get()
    }


# --- 商品查询 (模拟千绘 products) ---
@app.get("/api/v1/products")
async def list_products(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100)
):
    """模拟商品列表查询"""
    await asyncio.sleep(random.uniform(0.05, 0.2))
    return {
        "page": page,
        "size": size,
        "total": 5000,
        "items": [
            {"id": i, "name": f"商品_{i}", "price": round(random.uniform(9.9, 299.9), 2)}
            for i in range((page - 1) * size + 1, (page - 1) * size + min(size, 5))
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
