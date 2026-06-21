# BOSS Semi-Auto Apply Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small semi-auto BOSS apply loop that generates a greeting, records it locally, opens BOSS, attempts to fill the greeting, and leaves final sending to the user.

**Architecture:** Add a persistent `job_apply_assists` table, a focused apply-assist service for AI greeting generation and BOSS page automation, two FastAPI endpoints under job routes, and a compact UI panel in the existing jobs workbench. The BOSS automation must stop before final send and must record blocked or failed states.

**Tech Stack:** FastAPI, SQLite, Pydantic, OpenAI-compatible SDK, DrissionPage, Vue 3, Element Plus, Axios, pytest, vue-tsc, Vite.

---

## File Structure

- Create `scripts/migrate_job_apply_assists.py`
  - Creates `job_apply_assists` and indexes.
- Create `api/services/apply_assist_service.py`
  - Builds AI greeting prompt, parses AI response, records assist rows, and performs BOSS semi-auto fill.
- Modify `api/schemas.py`
  - Adds `BossAssistApplyRequest`.
- Modify `api/routes/jobs.py`
  - Adds `POST /api/jobs/{job_id}/greeting` and `POST /api/jobs/{job_id}/boss-assist-apply`.
- Modify `web/src/api/types.ts`
  - Adds apply-assist response types.
- Modify `web/src/api/jobs.ts`
  - Adds frontend API calls.
- Modify `web/src/views/JobsWorkbenchView.vue`
  - Adds greeting panel and buttons.
- Create `tests/test_apply_assist_service.py`
  - Unit tests for prompt, parsing, DB row creation, and automation result mapping.
- Create `tests/test_apply_assist_route.py`
  - Route tests for greeting generation and BOSS assist request validation.

---

### Task 1: Database Migration

**Files:**
- Create: `scripts/migrate_job_apply_assists.py`

- [ ] **Step 1: Create the migration script**

Create `scripts/migrate_job_apply_assists.py`:

```python
from pathlib import Path
import sqlite3


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"


def migrate() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS job_apply_assists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                resume_id INTEGER,
                greeting_text TEXT NOT NULL,
                assist_status TEXT NOT NULL DEFAULT 'generated',
                error_message TEXT,
                model TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id),
                FOREIGN KEY (resume_id) REFERENCES resumes(id)
            )
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_job_apply_assists_job_id "
            "ON job_apply_assists(job_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_job_apply_assists_resume_id "
            "ON job_apply_assists(resume_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_job_apply_assists_status "
            "ON job_apply_assists(assist_status)"
        )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
    print("job_apply_assists migration complete")
```

- [ ] **Step 2: Run migration**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe scripts\migrate_job_apply_assists.py
```

Expected:

```text
job_apply_assists migration complete
```

- [ ] **Step 3: Verify table exists**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -c "import sqlite3; c=sqlite3.connect('data/career_pilot.db'); print([r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name='job_apply_assists'\")]); c.close()"
```

Expected:

```text
['job_apply_assists']
```

---

### Task 2: Apply Assist Service

**Files:**
- Create: `api/services/apply_assist_service.py`
- Test: `tests/test_apply_assist_service.py`

- [ ] **Step 1: Write service tests**

Create `tests/test_apply_assist_service.py`:

```python
import json

import pytest

from api.services.apply_assist_service import (
    ApplyAssistBlockedError,
    build_greeting_prompt,
    parse_greeting_response,
)


def test_build_greeting_prompt_contains_job_and_resume_context():
    prompt = build_greeting_prompt(
        job={"title": "前端开发", "company": "示例公司", "description": "需要 Vue 和 TypeScript"},
        resume={"content": "熟悉 Vue3、TypeScript 和接口联调"},
    )

    assert "前端开发" in prompt
    assert "示例公司" in prompt
    assert "需要 Vue 和 TypeScript" in prompt
    assert "熟悉 Vue3" in prompt
    assert "不虚构" in prompt
    assert "greeting_text" in prompt


def test_parse_greeting_response_accepts_json_code_block():
    result = parse_greeting_response(
        "```json\n"
        + json.dumps({"greeting_text": "您好，我熟悉 Vue3 和 TypeScript，希望有机会沟通这个岗位。"}, ensure_ascii=False)
        + "\n```"
    )

    assert result["greeting_text"].startswith("您好")


def test_parse_greeting_response_rejects_missing_text():
    with pytest.raises(ValueError):
        parse_greeting_response(json.dumps({"message": "hello"}))
```

- [ ] **Step 2: Run service tests and confirm failure**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m pytest tests/test_apply_assist_service.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'api.services.apply_assist_service'
```

- [ ] **Step 3: Implement service helpers**

Create `api/services/apply_assist_service.py`:

```python
import json
import random
import time
from pathlib import Path

from openai import OpenAI

from api.config import AI_API_KEY_NAMES, AI_BASE_URL_NAMES, AI_MODEL_NAMES, get_config_value
from api.db import row_to_dict
from boss.browser import create_browser_page
from boss.cookies import apply_boss_cookies


class ApplyAssistBlockedError(Exception):
    pass


class ApplyAssistAutomationError(Exception):
    pass


PROJECT_ROOT = Path(__file__).resolve().parents[2]
COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"


def build_greeting_prompt(job: dict, resume: dict) -> str:
    lines = [
        "你是求职沟通助手，请根据岗位 JD 和候选人简历生成一条 BOSS 直聘打招呼语。",
        "只返回 JSON，不要返回 Markdown 或解释文字。",
        "JSON 字段必须包含 greeting_text。",
        "打招呼语长度控制在 80 到 160 个中文字符。",
        "语气自然、礼貌、像真实求职者。",
        "突出 1 到 3 个与 JD 匹配的技能或项目经验。",
        "不虚构简历里没有的经历、技能、学历或成果。",
        "不要出现“我是 AI”“根据 JD 分析”等字样。",
        "",
        "【岗位】",
        f"岗位名称：{job.get('title') or ''}",
        f"公司名称：{job.get('company') or ''}",
        f"岗位 JD：{job.get('description') or ''}",
        "",
        "【简历】",
        resume.get("content") or "",
    ]
    return "\n".join(lines)


def clean_json_text(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned.removeprefix("```json").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```").strip()
    if cleaned.endswith("```"):
        cleaned = cleaned.removesuffix("```").strip()
    return cleaned


def parse_greeting_response(raw_response: str) -> dict:
    result = json.loads(clean_json_text(raw_response))
    greeting_text = str(result.get("greeting_text", "")).strip()
    if not greeting_text:
        raise ValueError("AI 返回内容缺少 greeting_text")
    return {"greeting_text": greeting_text}


def generate_greeting(job: dict, resume: dict) -> dict:
    api_key = get_config_value(*AI_API_KEY_NAMES)
    base_url = get_config_value(*AI_BASE_URL_NAMES)
    model = get_config_value(*AI_MODEL_NAMES)

    if not api_key:
        raise ValueError("AI_API_KEY 未配置")
    if not base_url:
        raise ValueError("AI_BASE_URL 未配置")
    if not model:
        raise ValueError("AI_MODEL 未配置")

    client = OpenAI(api_key=api_key, base_url=base_url)
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你只输出合法 JSON，不输出 Markdown。"},
            {"role": "user", "content": build_greeting_prompt(job, resume)},
        ],
        temperature=0.3,
    )
    parsed = parse_greeting_response(completion.choices[0].message.content or "")
    return {"greeting_text": parsed["greeting_text"], "model": model}


def insert_apply_assist(cursor, job_id: int, resume_id: int | None, greeting_text: str, model: str | None) -> dict:
    cursor.execute(
        """
        INSERT INTO job_apply_assists (
            job_id,
            resume_id,
            greeting_text,
            assist_status,
            model
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (job_id, resume_id, greeting_text, "generated", model),
    )
    assist_id = cursor.lastrowid
    cursor.execute("SELECT * FROM job_apply_assists WHERE id = ?", (assist_id,))
    return row_to_dict(cursor.fetchone())


def update_apply_assist_status(cursor, assist_id: int, status: str, error_message: str | None = None) -> dict:
    cursor.execute(
        """
        UPDATE job_apply_assists
        SET assist_status = ?,
            error_message = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (status, error_message, assist_id),
    )
    cursor.execute("SELECT * FROM job_apply_assists WHERE id = ?", (assist_id,))
    return row_to_dict(cursor.fetchone())


def is_blocked_boss_page(page) -> str | None:
    text = page.ele("xpath://body", timeout=5).text if page.ele("xpath://body", timeout=5) else ""
    blocked_keywords = ["登录", "验证码", "安全验证", "账号异常", "请先登录"]
    for keyword in blocked_keywords:
        if keyword in text:
            return keyword
    return None


def try_fill_boss_greeting(job_url: str, greeting_text: str) -> dict:
    if not job_url:
        raise ApplyAssistBlockedError("岗位链接为空")

    page = create_browser_page()
    try:
        apply_boss_cookies(page, str(COOKIE_PATH))
        page.get(job_url)
        page.wait.ele_displayed("xpath://body", timeout=20)

        blocked_reason = is_blocked_boss_page(page)
        if blocked_reason:
            raise ApplyAssistBlockedError(f"BOSS 页面被阻断: {blocked_reason}")

        button_selectors = [
            'xpath://a[contains(text(), "立即沟通")]',
            'xpath://button[contains(text(), "立即沟通")]',
            'xpath://a[contains(text(), "继续沟通")]',
            'xpath://button[contains(text(), "继续沟通")]',
        ]
        for selector in button_selectors:
            button = page.ele(selector, timeout=3)
            if button:
                button.click()
                time.sleep(random.uniform(2.0, 4.0))
                break

        input_selectors = [
            'xpath://textarea',
            'xpath://div[contains(@class, "chat-input")]//textarea',
            'xpath://div[contains(@class, "input-area")]//textarea',
            'xpath://div[@contenteditable="true"]',
        ]
        for selector in input_selectors:
            input_ele = page.ele(selector, timeout=4)
            if input_ele:
                input_ele.input(greeting_text)
                return {"status": "filled", "message": "已尝试填入打招呼语，请人工确认并发送。"}

        return {"status": "manual_required", "message": "已打开 BOSS 页面，但未找到可填入的输入框。"}
    finally:
        # 不关闭浏览器，保留页面给用户人工确认。
        pass
```

- [ ] **Step 4: Run service tests and confirm pass**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m pytest tests/test_apply_assist_service.py -v
```

Expected:

```text
3 passed
```

---

### Task 3: Backend Routes

**Files:**
- Modify: `api/schemas.py`
- Modify: `api/routes/jobs.py`
- Test: `tests/test_apply_assist_route.py`

- [ ] **Step 1: Add schema**

Add to `api/schemas.py`:

```python
class BossAssistApplyRequest(BaseModel):
    assist_id: int
```

- [ ] **Step 2: Write route tests**

Create `tests/test_apply_assist_route.py`:

```python
from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_greeting_route_is_registered():
    routes = {route.path for route in app.routes}
    assert "/api/jobs/{job_id}/greeting" in routes


def test_boss_assist_apply_route_is_registered():
    routes = {route.path for route in app.routes}
    assert "/api/jobs/{job_id}/boss-assist-apply" in routes
```

- [ ] **Step 3: Run route tests and confirm failure**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m pytest tests/test_apply_assist_route.py -v
```

Expected:

```text
FAILED tests/test_apply_assist_route.py::test_greeting_route_is_registered
FAILED tests/test_apply_assist_route.py::test_boss_assist_apply_route_is_registered
```

- [ ] **Step 4: Add route imports**

Modify imports in `api/routes/jobs.py`:

```python
from api.schemas import ApplicationStatusRequest, BossAssistApplyRequest, ReviewStatusRequest
from api.services.apply_assist_service import (
    ApplyAssistAutomationError,
    ApplyAssistBlockedError,
    generate_greeting,
    insert_apply_assist,
    try_fill_boss_greeting,
    update_apply_assist_status,
)
```

- [ ] **Step 5: Add greeting route**

Append to `api/routes/jobs.py`:

```python
@router.post("/{job_id}/greeting")
def generate_job_greeting(job_id: int) -> dict:
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        job_row = cursor.fetchone()
        if job_row is None:
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")

        cursor.execute(
            "SELECT * FROM resumes WHERE target_job_id = ? AND resume_type = 'job_custom' ORDER BY id DESC LIMIT 1",
            (job_id,),
        )
        resume_row = cursor.fetchone()
        if resume_row is None:
            cursor.execute("SELECT * FROM resumes WHERE status = 'active' ORDER BY id DESC LIMIT 1")
            resume_row = cursor.fetchone()
        if resume_row is None:
            raise HTTPException(status_code=400, detail="当前没有可用于生成打招呼语的简历")

        job = row_to_dict(job_row)
        resume = row_to_dict(resume_row)
        try:
            generated = generate_greeting(job, resume)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"AI 打招呼语生成失败: {exc}") from exc

        assist = insert_apply_assist(
            cursor=cursor,
            job_id=job_id,
            resume_id=resume["id"],
            greeting_text=generated["greeting_text"],
            model=generated["model"],
        )
        conn.commit()
        return assist
    finally:
        conn.close()
```

- [ ] **Step 6: Add BOSS assist route**

Append to `api/routes/jobs.py`:

```python
@router.post("/{job_id}/boss-assist-apply")
def boss_assist_apply(job_id: int, payload: BossAssistApplyRequest) -> dict:
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        job_row = cursor.fetchone()
        if job_row is None:
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")

        cursor.execute(
            "SELECT * FROM job_apply_assists WHERE id = ? AND job_id = ?",
            (payload.assist_id, job_id),
        )
        assist_row = cursor.fetchone()
        if assist_row is None:
            raise HTTPException(status_code=404, detail=f"辅助投递记录不存在: {payload.assist_id}")

        job = row_to_dict(job_row)
        assist = row_to_dict(assist_row)
        update_apply_assist_status(cursor, payload.assist_id, "opened")
        conn.commit()

        try:
            result = try_fill_boss_greeting(job.get("job_url") or "", assist["greeting_text"])
            updated = update_apply_assist_status(cursor, payload.assist_id, result["status"])
            conn.commit()
            return {
                "assist_id": payload.assist_id,
                "job_id": job_id,
                "assist_status": updated["assist_status"],
                "message": result["message"],
            }
        except ApplyAssistBlockedError as exc:
            updated = update_apply_assist_status(cursor, payload.assist_id, "blocked", str(exc))
            conn.commit()
            return {
                "assist_id": payload.assist_id,
                "job_id": job_id,
                "assist_status": updated["assist_status"],
                "message": str(exc),
            }
        except ApplyAssistAutomationError as exc:
            updated = update_apply_assist_status(cursor, payload.assist_id, "failed", str(exc))
            conn.commit()
            return {
                "assist_id": payload.assist_id,
                "job_id": job_id,
                "assist_status": updated["assist_status"],
                "message": str(exc),
            }
    finally:
        conn.close()
```

- [ ] **Step 7: Run route tests**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m pytest tests/test_apply_assist_route.py tests/test_apply_assist_service.py -v
```

Expected:

```text
5 passed
```

---

### Task 4: Frontend API Types

**Files:**
- Modify: `web/src/api/types.ts`
- Modify: `web/src/api/jobs.ts`

- [ ] **Step 1: Add types**

Add to `web/src/api/types.ts`:

```ts
export interface JobApplyAssist {
  id: number
  job_id: number
  resume_id?: number | null
  greeting_text: string
  assist_status: string
  error_message?: string | null
  model?: string | null
  created_at?: string | null
  updated_at?: string | null
}

export interface BossAssistApplyPayload {
  assist_id: number
}

export interface BossAssistApplyResult {
  assist_id: number
  job_id: number
  assist_status: string
  message: string
}
```

- [ ] **Step 2: Add API functions**

Modify imports in `web/src/api/jobs.ts`:

```ts
import type { ApiListResponse, BossAssistApplyPayload, BossAssistApplyResult, Job, JobApplyAssist } from './types'
```

Add functions:

```ts
export async function generateJobGreeting(jobId: number) {
  const response = await http.post<JobApplyAssist>(`/api/jobs/${jobId}/greeting`)
  return response.data
}

export async function bossAssistApply(jobId: number, payload: BossAssistApplyPayload) {
  const response = await http.post<BossAssistApplyResult>(`/api/jobs/${jobId}/boss-assist-apply`, payload)
  return response.data
}
```

- [ ] **Step 3: Run frontend type check**

Run:

```powershell
cd web
npm.cmd run type-check
```

Expected:

```text
vue-tsc --build
```

Exit code must be `0`.

---

### Task 5: Jobs Workbench UI

**Files:**
- Modify: `web/src/views/JobsWorkbenchView.vue`

- [ ] **Step 1: Add imports and state**

Modify imports:

```ts
import { bossAssistApply, generateJobGreeting, getJob, listJobs, updateApplicationStatus, updateReviewStatus } from '@/api/jobs'
import type { AiConfig, Job, JobApplyAssist, Resume, ResumeMatch } from '@/api/types'
```

Add state:

```ts
const latestApplyAssist = ref<JobApplyAssist | null>(null)
const generatingGreeting = ref(false)
const assistingApply = ref(false)
const markingApplied = ref(false)
```

- [ ] **Step 2: Add handlers**

Add functions:

```ts
async function handleGenerateGreeting() {
  if (!selectedJob.value) return
  if (!aiConfig.value?.ready) {
    ElMessage.warning('AI 配置尚未就绪')
    return
  }
  generatingGreeting.value = true
  try {
    latestApplyAssist.value = await generateJobGreeting(selectedJob.value.id)
    ElMessage.success('打招呼语已生成')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '打招呼语生成失败')
  } finally {
    generatingGreeting.value = false
  }
}

async function handleBossAssistApply() {
  if (!selectedJob.value || !latestApplyAssist.value) return
  assistingApply.value = true
  try {
    const result = await bossAssistApply(selectedJob.value.id, { assist_id: latestApplyAssist.value.id })
    latestApplyAssist.value = {
      ...latestApplyAssist.value,
      assist_status: result.assist_status,
      error_message: result.assist_status === 'filled' ? null : result.message,
    }
    ElMessage.info(result.message)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '半自动投递启动失败')
  } finally {
    assistingApply.value = false
  }
}

async function handleMarkApplied() {
  if (!selectedJob.value) return
  markingApplied.value = true
  try {
    const updated = await updateApplicationStatus(selectedJob.value.id, {
      status: 'applied',
      notes: latestApplyAssist.value?.greeting_text || null,
    })
    selectedJob.value = { ...selectedJob.value, ...updated }
    const index = jobs.value.findIndex((job) => job.id === updated.id)
    if (index >= 0) jobs.value[index] = { ...jobs.value[index], ...updated }
    ElMessage.success('已标记为已投递')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '标记投递失败')
  } finally {
    markingApplied.value = false
  }
}

async function copyGreeting() {
  if (!latestApplyAssist.value?.greeting_text) return
  await navigator.clipboard.writeText(latestApplyAssist.value.greeting_text)
  ElMessage.success('打招呼语已复制')
}
```

- [ ] **Step 3: Clear apply assist when switching job**

Inside `selectJob(job: Job)`, before loading match history:

```ts
latestApplyAssist.value = null
```

- [ ] **Step 4: Add template panel**

In the right-side match panel, near existing AI match buttons, add:

```vue
<section class="apply-assist-card">
  <h2>BOSS 半自动投递</h2>
  <div class="apply-actions">
    <el-button :loading="generatingGreeting" @click="handleGenerateGreeting">生成打招呼语</el-button>
    <el-button
      type="primary"
      :disabled="!latestApplyAssist"
      :loading="assistingApply"
      @click="handleBossAssistApply"
    >
      半自动投递到 BOSS
    </el-button>
  </div>
  <p v-if="!latestApplyAssist" class="muted-text">先生成打招呼语，再打开 BOSS 辅助投递。</p>
  <div v-else class="greeting-box">
    <small>状态：{{ latestApplyAssist.assist_status }}</small>
    <p>{{ latestApplyAssist.greeting_text }}</p>
    <p v-if="latestApplyAssist.error_message" class="error-text">{{ latestApplyAssist.error_message }}</p>
    <div class="apply-actions">
      <el-button @click="copyGreeting">复制</el-button>
      <el-button :loading="markingApplied" @click="handleMarkApplied">标记已投递</el-button>
    </div>
  </div>
</section>
```

- [ ] **Step 5: Add scoped styles**

Add styles:

```css
.apply-assist-card {
  display: grid;
  gap: 10px;
  padding: 14px;
  border: 1px solid var(--cp-line);
  border-radius: var(--cp-radius);
  background: var(--cp-panel-soft);
}

.apply-assist-card h2 {
  margin: 0;
  color: var(--cp-text);
  font-size: 15px;
}

.apply-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.greeting-box {
  display: grid;
  gap: 8px;
  padding: 12px;
  border: 1px solid #caebdc;
  border-radius: 6px;
  background: #fff;
}

.greeting-box p {
  margin: 0;
  color: var(--cp-text);
  line-height: 1.7;
  white-space: pre-wrap;
}

.muted-text {
  margin: 0;
  color: var(--cp-muted);
  line-height: 1.6;
}

.error-text {
  color: var(--cp-red) !important;
}
```

- [ ] **Step 6: Run frontend checks**

Run:

```powershell
cd web
npm.cmd run type-check
npm.cmd run build-only
```

Expected:

```text
type-check exits 0
vite build exits 0
```

---

### Task 6: Manual Verification

**Files:**
- No code edits.

- [ ] **Step 1: Start backend**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m uvicorn api.main:app --reload --port 8000
```

Expected:

```text
Application startup complete.
```

- [ ] **Step 2: Start frontend**

Run:

```powershell
cd web
npm.cmd run dev
```

Expected:

```text
Local: http://localhost:5173/
```

- [ ] **Step 3: Verify greeting generation**

Open:

```text
http://127.0.0.1:5173/
```

Actions:

```text
选择一个有 job_url 的 BOSS 岗位
点击生成打招呼语
确认右侧显示 greeting_text
点击复制，确认剪贴板内容可用
```

- [ ] **Step 4: Verify semi-auto apply**

Actions:

```text
点击半自动投递到 BOSS
确认浏览器打开 BOSS 页面
如果输入框被填入，人工检查内容，但不要让系统自动发送
如果页面被阻断，确认前端显示 blocked 或 manual_required
```

- [ ] **Step 5: Verify local application status**

Actions:

```text
人工发送后回到 CareerPilot
点击标记已投递
切换到已投递视图
确认该岗位出现
```

---

### Task 7: Final Verification

**Files:**
- No code edits.

- [ ] **Step 1: Run backend tests**

Run:

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m pytest tests/test_apply_assist_service.py tests/test_apply_assist_route.py tests/test_ai_polish_schema.py tests/test_ai_service.py tests/test_ai_polish_route.py -v
```

Expected:

```text
All tests pass
```

- [ ] **Step 2: Run frontend checks**

Run:

```powershell
cd web
npm.cmd run type-check
npm.cmd run build-only
```

Expected:

```text
Both commands exit 0
```

- [ ] **Step 3: Check git status**

Run:

```powershell
git status --short
```

Expected:

```text
Only intentional files are modified or added.
```

- [ ] **Step 4: Commit when user approves**

Suggested commit:

```powershell
git add api scripts tests web docs
git commit -m "feat: add boss semi-auto apply assist"
```
