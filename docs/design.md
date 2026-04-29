# Design

## 1. 设计目标

这个项目的设计重点不是做一个复杂框架，而是把“公众号链接转 Markdown”拆成清晰、可维护、可在 GitHub Actions 中执行的最小闭环。

## 2. 架构概览

```text
workflow_dispatch
  -> .github/workflows/weixin-to-md.yml
  -> scripts/save_weixin_markdown.py
     -> scripts/fetch_weixin.py
     -> proxy fallback (r.jina.ai / defuddle.md)
  -> articles/*.md
  -> upload-artifact / optional git commit
```

## 3. 模块职责

### 3.1 `.github/workflows/weixin-to-md.yml`

职责：

- 提供 `workflow_dispatch` 输入界面
- 安装 `uv` 和 Python 环境
- 执行转换脚本
- 读取 JSON 结果
- 上传产物
- 按需 commit 回仓库

### 3.2 `scripts/fetch_weixin.py`

职责：

- 使用 Playwright 打开公众号页面
- 解析标题、作者、发布时间、正文
- 将正文转换为基础 Markdown 内容

定位：

- 这是底层抓取器
- 不直接负责保存文件
- 不直接负责 workflow 编排

### 3.3 `scripts/save_weixin_markdown.py`

职责：

- 作为 CLI 主入口
- 调用 `fetch_weixin.py`
- 管理输出目录和文件命名
- 在失败时尝试代理回退
- 输出结构化 JSON，供 GitHub Actions 读取
- 通过退出码表达成功或失败

## 4. 数据流

### 4.1 成功路径

1. 用户在 GitHub Actions 页面输入文章链接
2. workflow 启动 Ubuntu runner
3. `uv sync` 安装依赖
4. Playwright 安装 Chromium
5. `save_weixin_markdown.py` 调用 `fetch_weixin.py`
6. 生成 Markdown 文件
7. workflow 上传 `articles/` 目录
8. 如启用 `commit_result`，再提交到仓库

### 4.2 失败回退路径

1. Playwright 抓取失败
2. 如果允许回退，尝试 `r.jina.ai`
3. 如果失败，再尝试 `defuddle.md`
4. 如果仍失败，脚本返回错误 JSON 和非零退出码
5. workflow 失败，用户查看日志

## 5. 关键设计决策

### 5.1 继续复用现有抓取逻辑，而不是从零重写

原因：

- `fetch_weixin.py` 已经具备最核心的公众号抓取能力
- 当前项目要解决的是“工作流化”和“可持续执行”，不是重新发明抓取器

### 5.2 保存与抓取解耦

原因：

- 抓取逻辑和 workflow 逻辑职责不同
- `save_weixin_markdown.py` 更适合作为 CI 入口
- 这样后面做批量模式时也更容易扩展

### 5.3 先支持单链接手动触发

原因：

- 最容易验证闭环
- 公众号反爬风险高，先缩小变量
- 如果单篇都不稳定，批量模式只会放大问题

### 5.4 先兼容 GitHub-hosted runner，再保留切换 self-hosted 的空间

原因：

- 初期最省事
- 适合验证仓库结构和流程
- 如果稳定性不够，再切换 runner，不需要重写脚本层

## 6. 依赖管理

项目统一使用 `uv`：

- 元数据放在 `pyproject.toml`
- Python 版本通过 `.python-version` 固定到 `3.13`
- 已生成并提交 `uv.lock`
- 本地开发和 CI 都使用 `uv sync --frozen`
- 本机如果用户目录 cache 有权限问题，统一切到仓库内 `.uv-cache`
- Playwright 浏览器缓存也放到仓库内 `.playwright-browsers`
- 在当前这台机器上，`uv` 还需要设置 `UV_PYTHON_PREFERENCE=only-system`

## 7. 风险与缓解

### 风险 1：GitHub-hosted runner 被微信识别为异常环境

缓解：

- 保留代理回退
- 在文档中明确 self-hosted runner 是后备路线

### 风险 2：Markdown 内容格式不稳定

缓解：

- 先保证正文可用
- 后续再补格式测试和示例对比

### 风险 3：脚本成功但 workflow 不易定位输出文件

缓解：

- JSON 输出里明确返回 `output_path` 和 `output_dir`
- workflow 从 JSON 读取再上传 artifact

## 8. 下一步设计增量

后续如果 v1 跑通，可以按顺序加：

1. `uv.lock`
2. 单元测试
3. 样例输入输出
4. 批量 URL 文件输入
5. self-hosted runner 专用 workflow 变体
