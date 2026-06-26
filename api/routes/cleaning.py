from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from api.db import DB_PATH
from api.services.ai_cleaning_service import evaluate_job_for_cleaning
from api.services.cleaning_service import CleaningService


router = APIRouter(prefix="/api", tags=["数据清洗"])
service = CleaningService(DB_PATH)


class CareerTypeRequest(BaseModel):
    name: str = Field(min_length=1,max_length=50)
    description: str = ""

class CareerTypeUpdateRequest(BaseModel):
    name: str | None = Field(default=None,min_length=1,max_length=50)
    description: str | None = None
    enabled: bool | None = None

class RuleRequest(BaseModel):
    name: str
    phase: Literal["normalize","filter"]
    field: str
    operator: str
    parameters: dict[str,Any] = Field(default_factory=dict)
    message: str | None = None
    enabled: bool = True

class RuleGroupRequest(BaseModel):
    name: str
    logic: Literal["and","or"] = "and"
    rules: list[RuleRequest] = Field(default_factory=list)

class RuleSetRequest(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    career_type_id: int = Field(gt=0)
    description: str = ""
    groups: list[RuleGroupRequest] = Field(default_factory=list)

class PreviewRequest(BaseModel):
    rule_set_id: int
    career_type_id: int
    scope_type: Literal["batch","unprocessed","rejected"]
    crawl_task_id: int | None = None

class TaskRequest(PreviewRequest):
    preview_token: str

class ReviewRequest(BaseModel):
    round: Literal["rule","ai"]
    decision: Literal["approve","reject"]
    edited_fields: dict[str,Any] = Field(default_factory=dict)
    note: str = ""

class AiProfileRequest(BaseModel):
    name: str
    career_type_id: int
    target_role: str
    focus: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    pass_score: int = Field(default=75,ge=0,le=100)
    min_confidence: float = Field(default=.8,ge=0,le=1)
    model: str = ""

class AiTaskRequest(BaseModel):
    cleaning_task_id: int
    profile_id: int
    confirmed: bool
    resume_id: int | None = None


def _translate_error(exc: Exception):
    if isinstance(exc,KeyError): raise HTTPException(status_code=404,detail="记录不存在") from exc
    raise HTTPException(status_code=400,detail=str(exc)) from exc


@router.get("/career-types")
def list_career_types(include_disabled: bool=False) -> dict:
    items=service.list_career_types(include_disabled=include_disabled); return {"items":items,"count":len(items)}

@router.post("/career-types")
def create_career_type(payload: CareerTypeRequest) -> dict:
    try: return service.create_career_type(**payload.model_dump())
    except Exception as exc: _translate_error(exc)

@router.patch("/career-types/{career_type_id}")
def update_career_type(career_type_id: int,payload: CareerTypeUpdateRequest) -> dict:
    try: return service.update_career_type(career_type_id,**payload.model_dump())
    except Exception as exc: _translate_error(exc)

@router.get("/cleaning/rule-sets")
def list_rule_sets(career_type_id: int | None=None) -> dict:
    items=service.list_rule_sets(career_type_id); return {"items":items,"count":len(items)}

@router.post("/cleaning/rule-sets")
def create_rule_set(payload: RuleSetRequest) -> dict:
    try: return service.create_rule_set(name=payload.name,career_type_id=payload.career_type_id,description=payload.description,groups=[group.model_dump() for group in payload.groups])
    except Exception as exc: _translate_error(exc)

@router.post("/cleaning/rule-sets/{rule_set_id}/activate")
def activate_rule_set(rule_set_id: int) -> dict:
    try: return service.activate_rule_set(rule_set_id)
    except Exception as exc: _translate_error(exc)

@router.post("/cleaning/preview")
def preview(payload: PreviewRequest) -> dict:
    try: return service.preview(**payload.model_dump())
    except Exception as exc: _translate_error(exc)

@router.get("/cleaning/tasks")
def list_tasks(career_type_id: int | None=None) -> dict:
    items=service.list_tasks(career_type_id); return {"items":items,"count":len(items)}

@router.post("/cleaning/tasks")
def create_task(payload: TaskRequest) -> dict:
    try: return service.create_task(**payload.model_dump())
    except Exception as exc: _translate_error(exc)

@router.get("/cleaning/tasks/{task_id}")
def get_task(task_id: int) -> dict:
    try: return service.get_task(task_id)
    except Exception as exc: _translate_error(exc)

@router.get("/cleaning/tasks/{task_id}/results")
def list_task_results(task_id: int) -> dict:
    items=service.list_results(task_id); return {"items":items,"count":len(items)}

@router.get("/cleaning/records")
def list_records(career_type_id: int | None=None,rule_status: str | None=None,ai_status: str | None=None) -> dict:
    items=service.list_records(career_type_id,rule_status,ai_status); return {"items":items,"count":len(items)}

@router.get("/cleaning/reviews")
def list_reviews(career_type_id: int | None=None) -> dict:
    items=service.list_records(career_type_id); return {"items":items,"count":len(items)}

@router.post("/cleaning/reviews/{record_id}")
def review_record(record_id: int,payload: ReviewRequest) -> dict:
    try: return service.review_record(record_id,round_name=payload.round,decision=payload.decision,edited_fields=payload.edited_fields,note=payload.note)
    except Exception as exc: _translate_error(exc)

@router.get("/ai-cleaning/profiles")
def list_ai_profiles(career_type_id: int | None=None) -> dict:
    items=service.list_ai_profiles(career_type_id); return {"items":items,"count":len(items)}

@router.post("/ai-cleaning/profiles")
def create_ai_profile(payload: AiProfileRequest) -> dict:
    try: return service.create_ai_profile(**payload.model_dump())
    except Exception as exc: _translate_error(exc)

@router.post("/cleaning/tasks/{task_id}/ai-preview")
def ai_preview(task_id: int,profile_id: int=Query(gt=0)) -> dict:
    try: return service.ai_preview(task_id,profile_id)
    except Exception as exc: _translate_error(exc)

@router.post("/ai-cleaning/tasks")
def create_ai_task(payload: AiTaskRequest) -> dict:
    resume_snapshot=None
    if payload.resume_id:
        with service.connect() as conn:
            row=conn.execute("SELECT content FROM resumes WHERE id=?",(payload.resume_id,)).fetchone()
            if not row: raise HTTPException(status_code=404,detail="简历不存在")
            resume_snapshot=row["content"]
    try:
        return service.run_ai_task(cleaning_task_id=payload.cleaning_task_id,profile_id=payload.profile_id,confirmed=payload.confirmed,evaluator=evaluate_job_for_cleaning,resume_id=payload.resume_id,resume_snapshot=resume_snapshot)
    except Exception as exc: _translate_error(exc)
