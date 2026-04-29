# Weixin To Markdown

把微信公众号文章链接转换成 Markdown，并通过 GitHub Actions 手动触发执行。

这个目录是一个新的独立项目，不是在原 `markdown-proxy` skill 根目录上直接改。后面你可以把整个 `markdown-dev` 目录挪到任何 GitHub 仓库位置，再继续开发和验证。

## 当前状态

- 已有独立项目骨架
- 已切换为 `uv` 管理 Python 依赖
- 已生成 `uv.lock`
- 已有工作流草稿和保存脚本草稿
- 已补齐需求、设计、tasks、续做说明文档
- 已完成 `uv sync --frozen`
- 已完成 `uv run --no-sync python scripts/save_weixin_markdown.py --help`
- 还没有做真实公众号链接的本地验证和 GitHub Actions 实跑验证

如果下次回来继续做，先看这些文件：

1. [docs/resume-context.md](docs/resume-context.md)
2. [docs/requirements.md](docs/requirements.md)
3. [docs/design.md](docs/design.md)
4. [docs/tasks.md](docs/tasks.md)

## 项目结构

```text
.
|-- .github/workflows/weixin-to-md.yml
|-- .python-version
|-- pyproject.toml
|-- uv.lock
|-- docs/
|   |-- requirements.md
|   |-- design.md
|   |-- tasks.md
|   `-- resume-context.md
|-- scripts/
|   |-- fetch_weixin.py
|   `-- save_weixin_markdown.py
`-- README.md
```

## 目标

这个项目的 v1 目标很明确：

- 在 GitHub Actions 页面手动输入一个 `mp.weixin.qq.com` 链接
- 用 Playwright 优先抓取公众号正文
- 失败时可选回退到 `r.jina.ai` 和 `defuddle.md`
- 生成 UTF-8 Markdown 文件
- 上传为 workflow artifact
- 可选提交回仓库

默认输出目录和文件名约定：

```text
articles/YYYYMMDD-文章标题.md
```

## 本地开发命令

安装依赖：

```bash
$env:UV_CACHE_DIR=".uv-cache"
$env:PLAYWRIGHT_BROWSERS_PATH=".playwright-browsers"
$env:UV_PYTHON_PREFERENCE="only-system"
uv sync
uv run python -m playwright install chromium
```

运行脚本：

```bash
$env:UV_CACHE_DIR=".uv-cache"
$env:PLAYWRIGHT_BROWSERS_PATH=".playwright-browsers"
$env:UV_PYTHON_PREFERENCE="only-system"
uv run --no-sync python scripts/save_weixin_markdown.py "https://mp.weixin.qq.com/s/xxxxx" --output-dir articles
```

输出 JSON：

```bash
$env:UV_CACHE_DIR=".uv-cache"
$env:PLAYWRIGHT_BROWSERS_PATH=".playwright-browsers"
$env:UV_PYTHON_PREFERENCE="only-system"
uv run --no-sync python scripts/save_weixin_markdown.py "https://mp.weixin.qq.com/s/xxxxx" --output-dir articles --json
```

禁用代理回退：

```bash
$env:UV_CACHE_DIR=".uv-cache"
$env:PLAYWRIGHT_BROWSERS_PATH=".playwright-browsers"
$env:UV_PYTHON_PREFERENCE="only-system"
uv run --no-sync python scripts/save_weixin_markdown.py "https://mp.weixin.qq.com/s/xxxxx" --output-dir articles --no-proxy-fallback
```

## GitHub Actions 入口

workflow 文件位于：

- [`.github/workflows/weixin-to-md.yml`](.github/workflows/weixin-to-md.yml)

触发方式：

```text
Actions -> Weixin To Markdown -> Run workflow
```

输入参数：

- `url`: 公众号文章链接
- `output_dir`: 输出目录，默认 `articles`
- `enable_proxy_fallback`: Playwright 失败时是否尝试代理回退
- `commit_result`: 是否把生成的 Markdown 提交回仓库

## 当前风险

- 微信公众号反爬和校验页会影响 GitHub-hosted runner 成功率
- `fetch_weixin.py` 依赖页面 DOM 结构，后续可能需要跟着微信页面调整
- 当前只支持单链接手动触发，批量模式留到后续阶段
- 当前这台 Windows 机器的用户目录 `uv` cache 有权限问题，因此本项目默认使用仓库内 `.uv-cache/`
- 当前这台 Windows 机器运行 `uv` 时，建议同时设置 `UV_PYTHON_PREFERENCE=only-system`

## 说明

这个项目虽然放在 `markdown-proxy` 目录下面，但它是新的独立项目。后面继续开发时，不要再回去直接改原 skill 根目录，而是只在 `markdown-dev` 里继续推进。
