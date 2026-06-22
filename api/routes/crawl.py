from fastapi import APIRouter, HTTPException, Query, Request

from api.schemas import CookieContentRequest, CrawlTaskCreateRequest
from api.services.cookie_service import (
    get_cookie_status,
    list_cookie_history,
    revalidate_active_cookie,
    submit_cookie,
)
from api.services.crawl_task_service import (
    CrawlTaskService,
    InvalidTaskStateError,
    TaskConflictError,
)


router = APIRouter(prefix="/api/crawl", tags=["crawl"])
LOCAL_CLIENTS = {"127.0.0.1", "::1", "localhost", "testclient"}
task_service = CrawlTaskService()


def require_local_request(request: Request) -> None:
    host = request.client.host if request.client else ""
    if host not in LOCAL_CLIENTS:
        raise HTTPException(status_code=403, detail="Cookie 管理接口仅允许本机访问")


@router.get("/cookies/status")
def cookie_status(request: Request) -> dict:
    require_local_request(request)
    return get_cookie_status()


@router.get("/cookies/history")
def cookie_history(request: Request, limit: int = Query(default=20, ge=1, le=100)) -> dict:
    require_local_request(request)
    items = list_cookie_history(limit=limit)
    return {"items": items, "count": len(items)}


@router.put("/cookies")
def update_cookie(payload: CookieContentRequest, request: Request) -> dict:
    require_local_request(request)
    try:
        return submit_cookie(payload.content)
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/cookies/validate")
def validate_current_cookie(request: Request) -> dict:
    require_local_request(request)
    try:
        return revalidate_active_cookie()
    except (FileNotFoundError, ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/tasks", status_code=202)
def create_crawl_task(payload: CrawlTaskCreateRequest) -> dict:
    if not payload.risk_acknowledged:
        raise HTTPException(status_code=422, detail="请先确认登录状态并同意低频抓取")
    if not get_cookie_status().get("ready"):
        raise HTTPException(status_code=422, detail="请先配置并验证有效的 BOSS Cookie")
    try:
        task = task_service.create_task(keyword=payload.keyword, city=payload.city, limit=payload.limit)
    except TaskConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    task_service.start_task(task["id"])
    return task


@router.get("/tasks")
def list_crawl_tasks(limit: int = Query(default=10, ge=1, le=50)) -> dict:
    items = task_service.list_tasks(limit)
    return {"items": items, "count": len(items)}


@router.get("/tasks/{task_id}")
def get_crawl_task(task_id: int) -> dict:
    try:
        return task_service.get_task(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="抓取任务不存在") from exc


@router.get("/tasks/{task_id}/logs")
def get_crawl_task_logs(task_id: int, after_id: int = Query(default=0, ge=0)) -> dict:
    get_crawl_task(task_id)
    items = task_service.list_logs(task_id, after_id)
    return {"items": items, "count": len(items)}


@router.get("/tasks/{task_id}/results")
def get_crawl_task_results(task_id: int, after_id: int = Query(default=0, ge=0)) -> dict:
    get_crawl_task(task_id)
    items = task_service.list_results(task_id, after_id)
    return {"items": items, "count": len(items)}


def _control_task(task_id: int, action: str) -> dict:
    try:
        return getattr(task_service, f"request_{action}")(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="抓取任务不存在") from exc
    except InvalidTaskStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/pause")
def pause_crawl_task(task_id: int) -> dict:
    return _control_task(task_id, "pause")


@router.post("/tasks/{task_id}/resume")
def resume_crawl_task(task_id: int) -> dict:
    return _control_task(task_id, "resume")


@router.post("/tasks/{task_id}/stop")
def stop_crawl_task(task_id: int) -> dict:
    return _control_task(task_id, "stop")
