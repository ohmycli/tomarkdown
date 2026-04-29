# Resume Context

## 项目根目录

`C:\Users\Administrator\.codex\skills\markdown-proxy\markdown-dev`

## 这个文件的用途

如果当前 session 失效，后续任何人继续这个项目时，都先看这个文件，不要依赖聊天记录回忆上下文。

## 当前目标

把微信公众号链接转 Markdown 的能力，做成一个新的、独立的 GitHub Actions 项目。

这里强调三点：

- 这是新项目，不是在原 `markdown-proxy` skill 根目录上直接改
- 当前项目已经改为使用 `uv` 管理 Python
- 当前重点是把项目做成可继续推进的状态，不是宣称已经完全验证通过

## 当前已经有的文件

- `README.md`
- `pyproject.toml`
- `.python-version`
- `uv.lock`
- `.github/workflows/weixin-to-md.yml`
- `scripts/fetch_weixin.py`
- `scripts/save_weixin_markdown.py`
- `docs/requirements.md`
- `docs/design.md`
- `docs/tasks.md`
- `docs/resume-context.md`

## 当前已经完成的事情

- 建立了独立项目目录
- 给项目补了 workflow 草稿
- 给项目补了保存 Markdown 的脚本草稿
- 把依赖管理切到 `uv`
- 生成了 `uv.lock`
- 完成了 `uv sync --frozen`
- 完成了 `uv run --no-sync python scripts/save_weixin_markdown.py --help`
- 把需求、设计、任务拆解和续做说明写入项目文件

## 当前还没完成的事情

- 还没做本地真实链接验证
- 还没做 GitHub Actions 真实验证
- 还没确认 GitHub-hosted runner 对公众号抓取的稳定性
- 这台机器的默认 `uv` cache 目录有权限问题，已改为建议使用仓库内 `.uv-cache`
- 这台机器运行 `uv` 时，建议同时设置 `UV_PYTHON_PREFERENCE=only-system`

## 下次回来时建议的操作顺序

1. 在项目根目录设置 `$env:UV_CACHE_DIR=".uv-cache"`
2. 设置 `$env:PLAYWRIGHT_BROWSERS_PATH=".playwright-browsers"`
3. 设置 `$env:UV_PYTHON_PREFERENCE="only-system"`
4. 执行 `uv run python -m playwright install chromium`
5. 用一个真实公众号链接做一次本地试跑
6. 确认生成的 `.md` 文件结构正确
7. 推到 GitHub 后再触发 workflow

## 如果继续实现，优先关注什么

优先级最高的是验证，不是继续加功能：

1. 脚本能不能在本地用真实链接跑通
2. workflow 能不能在 GitHub 跑通
3. 微信会不会返回校验页
4. 如果 GitHub-hosted runner 不稳定，再决定是否切 `self-hosted runner`

## 当前最重要的约束

- 不要再回到原 `markdown-proxy` 根目录继续开发这个项目
- 后续修改都只在 `markdown-dev` 内进行
- 先把 v1 单链接工作流跑通，再考虑批量模式

## 续做时建议先读的文件顺序

1. `README.md`
2. `docs/requirements.md`
3. `docs/design.md`
4. `docs/tasks.md`
5. `.github/workflows/weixin-to-md.yml`
6. `scripts/save_weixin_markdown.py`
