# CareerPilot V2 本地提交总结

更新时间：2026-06-18

## 这次 V2 做到哪里了

V2 已经从“本地脚本 + SQLite 数据处理”推进到了一个可用的本地求职控制台雏形。

当前已经具备三条主线：

1. 本地 FastAPI 后端接口。
2. DeepSeek / OpenAI-compatible AI 接入。
3. 前端页面闭环：岗位工作台、简历库、数据抓取控制台。

## 后端接口

后端已经从单个 `api/main.py` 拆分为多个模块，结构更清晰：

- `api/main.py`：FastAPI 应用入口，负责挂载路由和基础配置。
- `api/db.py`：SQLite 连接和行数据转换。
- `api/config.py`：读取 `.env` 中的 AI 配置。
- `api/schemas.py`：Pydantic 请求体模型。
- `api/routes/jobs.py`：岗位列表、岗位详情、人工筛选状态、投递状态。
- `api/routes/ai.py`：AI 配置检查、岗位 JD 评估、简历与岗位匹配。
- `api/routes/resumes.py`：简历库增删改查中的核心接口。

已经实现或验证过的接口包括：

- `GET /api/jobs`
- `GET /api/jobs/{job_id}`
- `POST /api/jobs/{job_id}/review-status`
- `POST /api/jobs/{job_id}/application-status`
- `GET /api/ai/config`
- `POST /api/jobs/{job_id}/ai-evaluate`
- `GET /api/jobs/{job_id}/ai-evaluations`
- `POST /api/jobs/{job_id}/resume-match`
- `GET /api/jobs/{job_id}/resume-matches`
- `POST /api/resumes`
- `GET /api/resumes`
- `GET /api/resumes/{resume_id}`
- `POST /api/resumes/{resume_id}`
- `POST /api/resumes/{resume_id}/activate`
- `GET /api/resumes/active/current`

## AI 接入

AI 接入采用 OpenAI-compatible 方式，当前实际调用 DeepSeek API。

已经完成：

- 从 `.env` 读取 API Key、Base URL、模型名称。
- 使用 `openai` Python SDK 的兼容接口调用 DeepSeek。
- 对岗位 JD 做基础 AI 评估。
- 对“当前启用简历 + 目标岗位 JD”做匹配分析。
- 将 AI 返回结果保存到 SQLite。

简历匹配结果已经能返回：

- 匹配分数 `score`
- 匹配等级 `grade`
- 匹配总结 `match_summary`
- 已匹配优势 `strengths`
- 风险缺口 `risks`
- 简历改写建议 `rewrite_suggestions`

用户已在 Apifox 中测试过简历岗位匹配，曾得到 `75 / B` 的有效结果。

## SQLite 表与迁移脚本

V2 继续使用 SQLite，没有切换 MySQL。

新增或使用到的迁移脚本包括：

- `scripts/migrate_resumes.py`
- `scripts/migrate_resume_job_matches.py`

当前新增的核心数据表：

- `resumes`：保存 Markdown 简历内容。
- `resume_job_matches`：保存简历与岗位 JD 的 AI 匹配结果。

当前简历内容策略：

- 第一版只存 Markdown 文本。
- 不急着做 PDF、DOCX、附件解析。
- 先保证 AI 匹配和简历改写建议链路跑通。

## 导出能力

本轮也推进过岗位导出能力。

涉及文件：

- `scripts/export_passed_jobs.py`
- `.gitignore`

目标是支持更多导出类型，尤其是 rejected 岗位导出，用于人工检查过滤规则是否误伤。

导出目录加入 `.gitignore`，避免生成的 CSV 进入 Git。

## 前端页面

新增了 `frontend/` 前端页面，当前是原生 HTML / CSS / JavaScript。

已经有三个页面：

- `frontend/index.html`
- `frontend/resumes.html`
- `frontend/crawl.html`

### 岗位工作台

`frontend/index.html` 是主页面。

当前功能：

- 展示岗位列表。
- 展示岗位详情。
- 展示右侧简历匹配报告。
- 调用当前启用简历对岗位做 AI 匹配。
- 查看匹配历史。
- 收藏岗位。
- 本地标记已投递。
- 跳转到简历库。
- 跳转到数据抓取页。

### 简历库

`frontend/resumes.html` 是简历管理页面。

当前功能：

- 查看简历列表。
- 新建 Markdown 简历。
- 更新已有简历。
- 启用当前简历。
- 预览简历正文。
- 返回岗位工作台。

### 数据抓取控制台

`frontend/crawl.html` 是数据抓取页面。

当前功能：

- 配置数据源、关键词、城市、页数上限、抓取间隔、风控模式。
- 勾选风控确认项。
- 模拟任务开始、暂停、继续、停止。
- 显示任务进度、统计、日志。
- 显示最近抓取结果表格。

重要说明：

- 当前数据抓取页没有接入真实后端抓取接口。
- 当前不会访问 Boss。
- 当前不会启动 Playwright、Selenium 或浏览器脚本。
- 当前不会写入 SQLite。
- 当前只是前端控制台和交互原型。

## 已验证内容

后端接口：

- 用户已用 Apifox 验证多个接口正常。
- 简历库接口已能返回、更新、启用简历。
- 简历岗位匹配接口已能返回有效 AI 结果。

前端页面：

- `index.html` 静态访问返回 200。
- `resumes.html` 静态访问返回 200。
- `crawl.html` 静态访问返回 200。
- 三个页面内联 JavaScript 已通过 `node --check` 检查。

本地访问地址：

```text
http://127.0.0.1:3000/index.html
http://127.0.0.1:3000/resumes.html
http://127.0.0.1:3000/crawl.html
```

## 还没有做的事情

以下内容还没有完成：

- 数据抓取页没有接真实抓取后端。
- 后端还没有 `crawl task` 任务接口。
- 还没有任务队列、后台任务状态表、抓取日志表。
- 设置页还只是入口，没有实现。
- 前端还是原生 HTML，暂时没有拆成 Vue / React 项目。
- 自动投递没有开始做。
- 没有切 MySQL。
- 简历还没有支持文件上传、PDF 解析、DOCX 解析。
- 岗位列表中的匹配分数还没有做全量批量同步。

## 下一步建议

建议下一步优先做“真实抓取任务后端”，但仍然保持保守。

推荐顺序：

1. 新增抓取任务表，例如 `crawl_tasks`。
2. 新增抓取日志表，例如 `crawl_task_logs`。
3. 后端新增抓取任务接口。
4. 前端 `crawl.html` 从模拟任务改为调用本地接口。
5. 后端再接现有 `scripts/crawl_boss.py` 或拆分后的抓取服务。
6. 抓取过程中必须保留暂停、停止、异常停止能力。

建议接口形态：

```text
POST /api/crawl/tasks
GET /api/crawl/tasks/{task_id}
GET /api/crawl/tasks/{task_id}/logs
POST /api/crawl/tasks/{task_id}/stop
```

## 本地提交前建议检查

建议提交前先运行：

```powershell
git status --short
```

检查 Python 语法：

```powershell
python -m py_compile api\main.py api\db.py api\config.py api\schemas.py api\routes\jobs.py api\routes\ai.py api\routes\resumes.py
```

检查前端内联 JavaScript 语法：

```powershell
$files = @('frontend\index.html','frontend\resumes.html','frontend\crawl.html')
foreach ($file in $files) {
  $h = Get-Content -Path $file -Raw -Encoding UTF8
  [regex]::Match($h, '<script>([\s\S]*?)</script>').Groups[1].Value | node --check -
}
```

启动后端：

```powershell
python -m uvicorn api.main:app --reload --port 8000
```

启动前端静态服务：

```powershell
python -m http.server 3000 -d frontend
```

## 本地提交建议

如果检查都通过，可以考虑本地提交：

```powershell
git add .
git commit -m "feat: complete v2 local dashboard and AI resume matching"
```

提交前需要注意：

- 不要把 `.env` 提交进去。
- 不要把导出的 CSV 提交进去。
- 不要把临时缓存文件提交进去。
- 如果有不确定的未跟踪文件，先用 `git status --short` 单独确认。
