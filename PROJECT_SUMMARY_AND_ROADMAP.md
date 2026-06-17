# CareerPilot 项目总结与后续路线图

## 1. 项目初心

CareerPilot 是从旧项目重构出来的新项目。

旧项目中 BOSS 采集依赖 `boss-cli`，存在明显问题：

- 抓取少量岗位后容易停止。
- 出现 Cookie 或 Session 异常后，会删除对应的 Cookie 凭据。
- 采集流程不够透明，不方便排查问题。
- 项目结构偏重，不适合继续扩展。

所以新项目的目标是：

```text
从零搭建一个更清晰、更稳定、更可扩展的求职岗位管理工具。
```

第一版不追求大而全，而是先打通核心闭环：

```text
BOSS 采集
  ↓
数据清洗
  ↓
SQLite 入库
  ↓
自动过滤
  ↓
人工筛选
  ↓
投递状态管理
  ↓
CSV 导出
```

## 2. 当前项目路径

```text
D:\project\CareerPilot
```

## 3. 当前环境

使用 Anaconda 管理 Python 环境。

```powershell
conda activate careerpilot
```

目前主要使用：

- Python
- DrissionPage
- requests
- SQLite

## 4. 当前项目结构

```text
CareerPilot/
├── main.py
├── boss/
│   ├── browser.py
│   ├── cities.py
│   ├── cookies.py
│   ├── parser.py
│   └── scraper.py
├── core/
│   ├── db.py
│   ├── models.py
│   └── rules.py
├── config/
│   └── filter_rules.json
├── data/
│   ├── cookies/
│   ├── exports/
│   └── career_pilot.db
└── scripts/
    ├── crawl_boss.py
    ├── filter_jobs.py
    ├── list_passed_jobs.py
    ├── list_liked_jobs.py
    ├── mark_job.py
    ├── manage_application.py
    ├── list_applications.py
    ├── export_passed_jobs.py
    ├── export_applications.py
    ├── reset_filter_status.py
    └── 若干 check、debug、migrate 脚本
```

## 5. 我们约定的协作方式

后续继续开发时，仍然遵守这些原则：

- 一个文件一个文件推进。
- 不一次性创建一堆文件。
- 给代码时，每一行都要有注释。
- 用户自己在本地写代码，Codex 负责指导、解释和排查。
- 涉及 BOSS 页面访问的脚本必须注意风控。
- 默认先用 SQLite，不急着上 MySQL。
- 自动投递不要太早做，等基础流程稳定后再单独设计。

## 6. 已完成内容

### 6.1 BOSS 采集方案替换

新项目不再使用 `boss-cli`。

现在使用 DrissionPage 浏览器采集方案。

已完成模块：

```text
boss/cookies.py
boss/browser.py
boss/parser.py
boss/scraper.py
```

主要能力：

- 加载并注入 BOSS Cookie。
- 打开 BOSS 搜索页。
- 根据关键词和城市采集岗位。
- 解析岗位详情页。
- 获取岗位标题、公司、薪资、城市、经验、学历、公司规模、行业、描述和链接。
- 支持滚动加载更多岗位。
- 支持稳定抓取 30 条左右岗位。

### 6.2 BOSS 风控处理

当前采集脚本已经加入保守等待策略：

- 详情页之间随机等待。
- 每采集 3 个岗位长暂停。
- 每采集 10 个岗位大暂停。
- 遇到登录、验证、安全提示时，后续应停止采集。

注意：后续所有访问 BOSS 的测试脚本，都要默认小批量、慢速、可停止。

### 6.3 城市接口

已实现：

```text
boss/cities.py
```

通过 BOSS 城市接口获取城市代码：

```text
https://www.zhipin.com/wapi/zpCommon/data/city.json
```

现在可以这样采集：

```powershell
python main.py crawl --keyword 数据分析 --city 深圳 --limit 3
python main.py crawl --keyword 数据分析 --city 北京 --limit 3
python main.py crawl --keyword 数据分析 --city 南京 --limit 3
```

城市名会自动转换成 BOSS 城市 code。

### 6.4 SQLite 数据库

第一阶段使用 SQLite。

数据库路径：

```text
data/career_pilot.db
```

核心表：

```text
jobs
```

主要字段包括：

```text
id
source
source_job_id
title
company
salary
city
experience
education
company_size
industry
description
job_url
filter_status
filter_reasons
review_status
application_status
applied_at
notes
created_at
```

去重逻辑：

```text
UNIQUE(source, source_job_id)
```

重复岗位不会重复入库。

### 6.5 自动过滤规则

过滤配置文件：

```text
config/filter_rules.json
```

当前支持：

- 允许城市。
- 最低薪资。
- 标题否决词。
- 描述否决词。
- 学历排除。
- 经验排除。

过滤结果写入数据库：

```text
filter_status = pending / passed / rejected
filter_reasons = JSON 字符串
```

当前业务偏好：

- 广州可以保留。
- 销售相关岗位可以保留。
- 不要粗暴屏蔽所有包含“销售”的岗位。

### 6.6 薪资过滤优化

已把薪资过滤从“最高薪资判断”改成“最低月薪判断”。

规则：

```text
如果 min_salary_k = 10：

7-12K      拒绝
10-15K     通过
15-25K·16薪 通过
```

测试脚本：

```text
scripts/check_salary_filter.py
```

已经测试通过。

注意：如果 `config/filter_rules.json` 里是：

```json
"min_salary_k": 4
```

那么 `5-10K`、`6-11K`、`8-13K` 仍然会通过。

如果希望低于 10K 的岗位被过滤，需要改成：

```json
"min_salary_k": 10
```

然后重新执行：

```powershell
python scripts\reset_filter_status.py
python main.py filter
python main.py export --type passed
```

### 6.7 人工筛选

已新增字段：

```text
review_status
```

状态：

```text
pending
liked
ignored
```

标记想投岗位：

```powershell
python main.py mark-job --id 12 --status liked
```

查看想投岗位：

```powershell
python main.py list-liked
```

### 6.8 投递状态管理

已新增字段：

```text
application_status
applied_at
notes
```

投递状态：

```text
not_applied
applied
interviewing
rejected
offered
```

标记投递状态：

```powershell
python main.py manage-application --id 12 --status applied --notes "已投递，等待回复"
python main.py manage-application --id 12 --status interviewing --notes "已约面试"
```

规则：

- 首次标记为 `applied` 时写入 `applied_at`。
- 后续状态变化不会覆盖首次投递时间。
- `notes` 可以自由更新。

查询投递进度：

```powershell
python main.py applications --status all
python main.py applications --status interviewing
```

### 6.9 CSV 导出

导出自动过滤通过岗位：

```powershell
python main.py export --type passed
```

导出人工想投岗位：

```powershell
python main.py export --type liked
```

导出投递记录：

```powershell
python main.py export-applications
```

导出目录：

```text
data/exports/
```

### 6.10 统一命令入口

已新增：

```text
main.py
```

当前支持命令：

```powershell
python main.py crawl --keyword 前端开发 --city 深圳 --limit 3
python main.py filter
python main.py list-liked
python main.py mark-job --id 12 --status liked
python main.py manage-application --id 12 --status interviewing --notes "已约面试"
python main.py applications --status all
python main.py export --type passed
python main.py export --type liked
python main.py export-applications
```

只有 `crawl` 会访问 BOSS。

其他命令都只操作本地 SQLite。

## 7. 第一版当前状态

第一版已经完成并提交 Git。

第一版闭环如下：

```text
采集
  ↓
去重入库
  ↓
自动过滤
  ↓
人工筛选
  ↓
投递跟踪
  ↓
CSV 导出
```

完整流程示例：

```powershell
python main.py crawl --keyword 前端开发 --city 深圳 --limit 3
python main.py filter
python main.py export --type passed
python main.py mark-job --id 12 --status liked
python main.py list-liked
python main.py manage-application --id 12 --status applied --notes "已投递"
python main.py applications --status all
python main.py export-applications
```

## 8. Git 注意事项

`.gitignore` 应该排除：

```gitignore
data/cookies/
data/*.db
data/exports/
__pycache__/
*.pyc
```

尤其不能提交 BOSS Cookie。

## 9. 后续版本路线图

### V1：已完成

目标：完成岗位采集和管理的基础闭环。

已完成：

- BOSS 采集。
- Cookie 注入。
- 城市接口。
- 数据清洗。
- SQLite 入库。
- 去重。
- 自动过滤。
- 人工筛选。
- 投递状态管理。
- CSV 导出。
- 统一命令入口。

### V2：稳定性和数据质量

目标：把第一版做稳，让系统更可靠、更可解释。

建议任务：

1. 修正过滤配置。
   - 根据实际需要调整 `min_salary_k`。
   - 如果希望最低 10K，配置为 `10`。

2. 导出 rejected 岗位。
   - 增加导出拒绝岗位和拒绝原因。
   - 支持命令：

```powershell
python main.py export --type rejected
```

3. 增加过滤统计。
   - 总岗位数。
   - passed 数。
   - rejected 数。
   - pending 数。
   - liked 数。
   - ignored 数。

4. 优化过滤规则。
   - 公司规模过滤。
   - 行业过滤。
   - 外包识别。
   - 培训机构识别。
   - 兼职、日结、实习过滤。

5. 优化数据清洗。
   - 薪资解析更准确。
   - 识别 13 薪、16 薪。
   - 城市、经验、学历字段继续清洗。
   - 公司为空时增强解析。

6. 增加采集日志。
   - 采集关键词。
   - 城市。
   - 开始时间。
   - 结束时间。
   - 新增数量。
   - 重复数量。
   - 异常原因。

7. 异常恢复。
   - 每采集一条就入库。
   - 中途失败不丢全部数据。
   - 遇到验证页面立即停止。
   - 支持后续继续采集。

### V3：AI 岗位评分和修改建议

目标：迁移旧项目里的 AI 分析能力，让系统不只是采集岗位，而是能判断岗位值不值得投。

这一版是项目智能化的核心。

建议新增能力：

1. JD 评分。
   - 对岗位 JD 打分。
   - 评分范围可以是 0-100。
   - 判断岗位是否匹配当前求职目标。

2. AI 分析原因。
   - 为什么适合。
   - 为什么不适合。
   - 有哪些风险点。
   - 是否建议投递。

3. 风险识别。
   - 外包风险。
   - 销售占比过高。
   - 薪资虚高。
   - 学历不匹配。
   - 经验不匹配。
   - 岗位描述过于模糊。

4. 简历匹配建议。
   - 根据 JD 分析简历缺失关键词。
   - 给出简历修改建议。
   - 提醒应该突出哪些项目经验。
   - 生成岗位定制版简历摘要。

5. 数据库建议新增字段。

```text
ai_score
ai_summary
ai_risks
ai_suggestions
ai_evaluated_at
```

6. 命令设计示例。

```powershell
python main.py ai-score --id 12
python main.py ai-score --status liked
python main.py export --type ai
```

7. 第一阶段 AI 只分析 JD。
   - 先不自动改简历。
   - 先不自动投递。
   - 先把 AI 评分和建议存入数据库。

### V4：可视化管理界面

目标：从命令行工具升级为本地岗位管理系统。

建议能力：

1. 岗位列表。
   - 查看所有岗位。
   - 查看 passed/rejected。
   - 查看 liked/ignored。

2. 投递管理。
   - 修改投递状态。
   - 编辑备注。
   - 查看投递时间线。

3. AI 结果展示。
   - 展示 AI 分数。
   - 展示 AI 总结。
   - 展示风险点。
   - 展示简历修改建议。

4. Dashboard。
   - 采集总数。
   - 通过数量。
   - 拒绝数量。
   - 想投数量。
   - 已投递数量。
   - 面试中数量。
   - 城市分布。
   - 薪资分布。

5. 规则配置界面。
   - 可视化编辑 `filter_rules.json`。
   - 不需要手写 JSON。
   - 后续支持不同关键词使用不同规则。

### V5：半自动或自动投递

目标：在前面数据、规则、AI、界面稳定后，再考虑投递自动化。

不建议过早做自动投递。

原因：

- BOSS 风控强。
- 页面变化频繁。
- 登录状态需要维护。
- 需要识别是否已经投递。
- 需要处理验证码或安全页面。
- 需要控制投递节奏。
- 需要记录投递结果。

更稳妥的路线：

```text
先做半自动投递，再考虑自动投递。
```

半自动投递可以是：

- 打开岗位页面。
- AI 生成打招呼语。
- 用户确认。
- 用户手动点击投递。
- 系统记录投递状态。

## 10. 新聊天窗口继续建议

如果开启新聊天窗口，可以直接从这里继续：

```text
我们正在开发 CareerPilot。V1 已经完成并提交。下一步进入 V2，先修正过滤配置，然后做 rejected 岗位导出和过滤统计。
```

建议下一步优先做：

```text
导出 rejected 岗位和拒绝原因。
```

因为这能帮助判断过滤规则是否过严或过松。

## 11. 当前最近的待处理问题

最近发现的问题：

- 薪资解析函数已经改成最低月薪判断。
- 测试脚本 `scripts/check_salary_filter.py` 已经通过。
- 但导出的 passed 结果里仍然有低薪岗位。
- 诊断发现当前配置是：

```text
min_salary_k = 4
```

所以低薪岗位通过是配置导致的，不是薪资解析函数失效。

如果要按最低 10K 过滤，需要修改：

```text
config/filter_rules.json
```

把：

```json
"min_salary_k": 4
```

改为：

```json
"min_salary_k": 10
```

然后执行：

```powershell
python -m json.tool config\filter_rules.json
python scripts\reset_filter_status.py
python main.py filter
python main.py export --type passed
```

## 12. 重要提醒

涉及 BOSS 访问时必须谨慎：

- 不要高频请求。
- 不要大批量测试。
- 默认 limit 小一点。
- 遇到验证、安全、登录页面要停止。
- 优先保护账号安全。

不涉及 BOSS 的命令，比如过滤、导出、查询、状态管理，可以正常频繁运行。
