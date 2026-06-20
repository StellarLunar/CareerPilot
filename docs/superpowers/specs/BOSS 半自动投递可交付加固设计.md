# BOSS 半自动投递可交付加固设计

更新日期：2026-06-20

## 目标

使半自动投递能够迁移到另一台 Windows 电脑。在安装 Chrome、完成首次人工登录后，可以继续打开岗位、识别页面并填入打招呼语。

自动化始终停止在发送前。

## 架构

- `BrowserSession`：使用专用 Chrome 用户目录启动 DrissionPage。
- `PageStateDetector`：识别正常、未登录、安全验证、岗位失效和未知页面。
- `SelectorRegistry`：集中管理沟通入口和输入框的候选选择器。
- `ApplyAssistService`：编排页面打开、状态检测、元素定位和文本填入。
- `DiagnosticRecorder`：保存最小化、脱敏的失败诊断。

现有 API 与 `job_apply_assists` 状态体系保持兼容。岗位采集使用的 Cookie 机制不在本次修改范围内。

## 浏览器登录

半自动投递使用 `data/browser_profiles/boss_apply/` 作为专用 Chrome 用户目录。

新电脑不迁移登录态。首次运行由用户手动登录 BOSS，之后复用专用 Chrome 用户目录。

## 运行流程

1. 用户发起半自动投递。
2. 系统使用专用 Chrome 用户目录打开岗位页面。
3. 系统识别页面状态。
4. 未登录时保持浏览器打开，状态记为 `blocked`，提示用户登录后重试。
5. 正常页面依次尝试多组沟通入口选择器。
6. 点击入口后重新查找 DOM，避免复用失效元素。
7. 找到输入框后填入打招呼语，并读取内容校验。
8. 校验成功后状态记为 `filled`。
9. 无法识别入口或输入框时记为 `manual_required`。
10. 验证码、安全验证或岗位失效记为 `blocked`。
11. 浏览器启动、连接或代码异常记为 `failed`。

只允许针对页面加载和失效 DOM 进行有限重试。

## 诊断数据

为 `job_apply_assists` 增加可空字段 `diagnostic_json TEXT`。

允许保存：

- `page_state`
- `failure_stage`
- `attempted_selectors`
- `page_url`
- `page_title`

不得保存完整 HTML、截图、Cookie、聊天内容或其他 Chrome 调试数据。

`error_message` 继续保存供前端展示的简短中文提示。

## 隐私与仓库规则

以下内容不得提交到 Git：

- BOSS Cookie
- Chrome 用户目录
- 测试 profile
- 本地诊断日志
- 浏览器缓存和调试数据

数据库迁移必须可重复执行，并兼容已有记录。

## 测试

自动测试覆盖：

- Chrome profile 路径和启动参数
- 页面状态识别
- 多候选选择器
- 失效 DOM 的有限重试
- 状态映射
- 诊断数据脱敏
- 数据库迁移
- 后端接口
- 前端类型检查和构建
- 不存在自动点击发送的行为

人工验收覆盖：

1. 已登录 profile 能填入打招呼语。
2. 全新 profile 能提示手动登录。
3. 登录后重新执行能够填入。
4. DOM 无法识别时能够安全降级。
5. 全程停止在发送前。
6. 在另一台 Windows + Chrome 电脑上能够完成相同流程。

## 不在本次范围

- 自动点击发送
- 批量投递
- 验证码处理
- 自动修复未知 DOM
- 远程更新选择器
- macOS 或 Linux 适配
- 修改岗位采集 Cookie 机制
