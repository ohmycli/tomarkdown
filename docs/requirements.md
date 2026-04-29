# Requirements

## 1. 背景

目标是把“微信公众号文章链接转 Markdown”做成一个可放到 GitHub 上运行的工作流项目，而不是继续依赖交互式 skill 手动执行。项目需要能长期保存上下文，即使会话丢失，后续也能按文档继续。

## 2. v1 目标

v1 只解决一个明确问题：

- 手动输入一个 `mp.weixin.qq.com` 链接
- 自动抓取公众号正文
- 转成 Markdown
- 保存为 `.md` 文件
- 在 GitHub Actions 中拿到产物

## 3. 范围

### 3.1 In Scope

- 单篇公众号文章转换
- GitHub Actions `workflow_dispatch` 手动触发
- Playwright 抓取正文
- 失败时可选代理回退
- 生成 UTF-8 Markdown 文件
- 文件名安全化
- 输出目录可配置
- artifact 上传
- 可选 commit 回仓库
- 本地开发命令基于 `uv`
- 项目内提供需求、设计、tasks、续做说明

### 3.2 Out of Scope

- 批量文章并行抓取
- 定时任务或 webhook 自动抓取
- 图片下载到本地并重写链接
- 绕过微信校验页
- OCR、PDF、富文本二次排版
- 面向飞书、X、网页等其他平台的统一工作流

## 4. 功能需求

### FR-1 工作流触发

必须提供 GitHub Actions 手动触发入口，至少包含以下输入：

- `url`
- `output_dir`
- `enable_proxy_fallback`
- `commit_result`

### FR-2 抓取优先级

抓取顺序必须明确：

1. Playwright 抓取公众号页面
2. 如果失败且允许回退，尝试 `r.jina.ai`
3. 如果仍失败，再尝试 `defuddle.md`

### FR-3 文件输出

成功后必须输出 Markdown 文件，并满足：

- UTF-8 编码
- 文件扩展名为 `.md`
- 文件名安全，避免 Windows 和 GitHub Runner 上的非法字符
- 默认路径为 `articles/YYYYMMDD-标题.md`

### FR-4 脚本退出语义

脚本必须区分成功和失败：

- 成功时退出码为 `0`
- 失败时退出码非 `0`
- 支持 JSON 输出，便于 workflow 读取结果

### FR-5 结果获取

工作流成功后至少要有一种稳定取回结果的方式：

- 上传 artifact

同时提供第二种可选方式：

- commit 回仓库

### FR-6 文档化续做

项目内必须保留足够的书面上下文，确保后续会话无需依赖记忆也能继续推进。

## 5. 非功能需求

- 项目应尽量自包含，方便直接移动到其他仓库
- Python 依赖统一由 `uv` 管理
- 默认先兼容 GitHub-hosted runner
- 对失败场景要有可读错误信息
- 设计上保留切换 `self-hosted runner` 的空间

## 6. 成功标准

满足以下条件可视为 v1 完成：

- 在 GitHub 仓库里手动运行一次 workflow
- 输入一个真实可访问的公众号链接
- 成功产出 Markdown 文件
- artifact 可下载
- 文件内容含标题、URL 和正文
- 文档与命令和实际仓库结构一致

## 7. 已知风险

- 微信反爬导致 GitHub-hosted runner 命中校验页
- 代理返回的内容可能不完整
- DOM 选择器随公众号页面变化而失效
- 未经真实网络验证的工作流可能需要微调
