# BOSS 半自动投递小闭环设计

更新日期：2026-06-19

## 目标

本版本完成两个小闭环：

1. 根据岗位 JD 和岗位定制简历，生成一条适合 BOSS 直聘的打招呼语。
2. 打开 BOSS 岗位页面，尝试把打招呼语填入沟通输入框，但不自动点击最终发送或投递。

本版本明确不做全自动投递。最后的发送、沟通、投递动作必须由用户人工确认。

## 用户流程

用户在岗位工作台选中一个岗位。

用户点击“生成打招呼语”，系统读取当前岗位、对应岗位定制简历或当前启用简历，调用 AI 生成一条短消息。

用户确认打招呼语后，点击“半自动投递到 BOSS”。

系统打开该岗位的 BOSS 链接，注入本地 Cookie，检测页面是否可访问。

如果能找到沟通入口和输入框，系统尝试填入打招呼语，然后停住，等待用户人工点击发送。

如果找不到输入框、遇到登录页、验证页或安全页，系统停止操作，并在本地记录原因。前端展示打招呼语，用户可以手动复制。

用户完成手动发送后，回到 CareerPilot 点击“标记已投递”，系统更新岗位投递状态。

## 新增数据表

新增表：`job_apply_assists`

字段：

```text
id
job_id
resume_id
greeting_text
assist_status
error_message
model
created_at
updated_at
```

`assist_status` 第一版取值：

```text
generated
opened
filled
manual_required
blocked
failed
```

含义：

```text
generated：已生成打招呼语
opened：已打开 BOSS 岗位页
filled：已尝试填入输入框，等待用户手动发送
manual_required：页面已打开，但需要用户手动粘贴或操作
blocked：遇到登录、验证、安全页等阻断
failed：执行过程异常失败
```

## 后端接口

新增接口一：

```text
POST /api/jobs/{job_id}/greeting
```

作用：

生成 BOSS 打招呼语，并写入 `job_apply_assists`。

返回：

```json
{
  "id": 1,
  "job_id": 31,
  "resume_id": 5,
  "greeting_text": "您好，我对贵公司的前端开发岗位很感兴趣...",
  "assist_status": "generated",
  "model": "deepseek-v4-flash"
}
```

新增接口二：

```text
POST /api/jobs/{job_id}/boss-assist-apply
```

请求体：

```json
{
  "assist_id": 1
}
```

作用：

打开 BOSS 岗位页，尝试进入沟通区域并填入打招呼语。接口不点击最终发送。

返回：

```json
{
  "assist_id": 1,
  "job_id": 31,
  "assist_status": "filled",
  "message": "已尝试填入打招呼语，请在 BOSS 页面人工确认并发送。"
}
```

## AI 生成规则

AI 输入：

```text
岗位标题
公司名称
岗位 JD
岗位定制简历内容
```

AI 输出只允许 JSON：

```json
{
  "greeting_text": "..."
}
```

打招呼语要求：

```text
长度控制在 80 到 160 个中文字符。
语气自然、礼貌、像真实求职者。
突出 1 到 3 个与 JD 匹配的技能或项目经验。
不虚构简历里没有的经历、技能、学历或成果。
不出现“我是 AI”“根据 JD 分析”等字样。
```

## BOSS 页面安全边界

本版本允许：

```text
打开岗位详情页
点击沟通入口
填写打招呼语
停在发送前
记录辅助状态
```

本版本禁止：

```text
自动点击发送
自动点击投递
自动批量投递
绕过验证码或安全验证
在登录失效时继续操作
高频连续打开多个岗位
```

遇到以下页面状态必须停止：

```text
登录页
验证码页
安全验证页
账号异常提示
岗位链接为空
BOSS 页面结构无法识别
```

## 前端入口

入口放在岗位工作台右侧简历匹配面板附近。

新增两个按钮：

```text
生成打招呼语
半自动投递到 BOSS
```

展示内容：

```text
最新打招呼语
辅助状态
失败原因
复制按钮
标记已投递按钮
```

`标记已投递` 复用现有岗位投递状态接口：

```text
POST /api/jobs/{job_id}/application-status
```

## 验证方式

后端验证：

```powershell
D:\Software\Anaconda\envs\careerpilot\python.exe -m pytest tests/test_apply_assist_schema.py tests/test_apply_assist_route.py -v
```

前端验证：

```powershell
cd web
npm.cmd run type-check
npm.cmd run build-only
```

人工验证：

```text
1. 打开岗位工作台
2. 选择一个有 job_url 的 BOSS 岗位
3. 点击生成打招呼语
4. 确认前端展示生成结果
5. 点击半自动投递到 BOSS
6. 确认 BOSS 页面打开
7. 如果成功填入，用户手动点击发送
8. 回到 CareerPilot 标记已投递
```

## 第一版不做

```text
不做批量投递
不做自动发送
不做验证码处理
不做 PDF 或附件上传
不做打招呼语多版本历史界面
不做自动识别发送是否成功
```
