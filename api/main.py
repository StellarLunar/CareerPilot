from api.db import DB_PATH  # 从数据库模块导入数据库路径，用于健康检查接口
from api.routes.ai import router as ai_router  # 导入 AI 相关路由
from fastapi import FastAPI  # 导入 FastAPI，用来创建后端应用
from fastapi.middleware.cors import CORSMiddleware  # 导入 CORS 中间件，方便后续前端访问
from api.routes.jobs import router as jobs_router  # 导入岗位相关路由
from api.routes.resumes import router as resumes_router  # 导入简历库相关路由
from api.routes.crawl import router as crawl_router, task_service as crawl_task_service
from api.services.cookie_service import ensure_cookie_schema
from api.routes.cleaning import router as cleaning_router, service as cleaning_service



app = FastAPI(title="CareerPilot API")  # 创建 FastAPI 应用对象

ensure_cookie_schema(DB_PATH)
crawl_task_service.ensure_schema()
crawl_task_service.fail_interrupted_tasks()
cleaning_service.ensure_schema()


app.add_middleware(  # 给后端添加跨域配置
    CORSMiddleware,  # 使用 FastAPI 内置的 CORS 中间件
    allow_origins=[ # 允许访问后端的前端地址列表
    "http://localhost:3000", # 保留之前可能用过的本地前端地址
    "http://127.0.0.1:3000", # 保留之前可能用过的本地前端地址
    "http://localhost:5173", # 允许 Vite 默认开发服务器访问后端
    "http://127.0.0.1:5173", # 允许使用 127.0.0.1 打开的 Vite 前端访问后端
], # 前端地址列表结束
    allow_credentials=True,  # 允许携带凭证，后续如果需要 Cookie 可用
    allow_methods=["*"],  # 允许所有 HTTP 方法
    allow_headers=["*"],  # 允许所有请求头
)  # CORS 配置结束

app.include_router(jobs_router)  # 挂载岗位相关接口路由
app.include_router(ai_router)  # 挂载 AI 相关接口路由
app.include_router(resumes_router)  # 挂载简历库相关接口路由
app.include_router(crawl_router)
app.include_router(cleaning_router)


@app.get("/api/health")  # 定义健康检查接口
def health_check() -> dict:  # 定义健康检查函数
    return {"status": "ok", "database": DB_PATH.exists()}  # 返回服务状态和数据库是否存在








