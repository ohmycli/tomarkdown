# Tasks

## 当前判断

这个项目现在处于“骨架和文档已落地，但还未完成真实验证”的阶段。下面的任务列表按优先级排序，后续继续做时直接从未完成项开始。

## Phase 0: 项目整理

- [x] 在 `markdown-dev` 下建立独立项目目录
- [x] 保留脚本目录和 workflow 目录
- [x] 切换到 `uv` 管理依赖
- [x] 生成 `uv.lock`
- [x] 写出 `README.md`
- [x] 写出 `docs/requirements.md`
- [x] 写出 `docs/design.md`
- [x] 写出 `docs/tasks.md`
- [x] 写出 `docs/resume-context.md`

## Phase 1: 依赖和本地可运行性

- [x] 运行 `uv sync --frozen`
- [ ] 运行 `uv run python -m playwright install chromium`
- [x] 运行 `uv run --no-sync python scripts/save_weixin_markdown.py --help`
- [ ] 用一个真实公众号链接本地试跑一次
- [ ] 检查输出 Markdown 的 frontmatter 和文件名是否符合预期

## Phase 2: GitHub Actions 可运行性

- [ ] 把 `markdown-dev` 推到一个独立 GitHub 仓库
- [ ] 在 GitHub 上手动触发 `Weixin To Markdown`
- [ ] 验证 `output_dir` 输入是否生效
- [ ] 验证 artifact 是否能下载
- [ ] 验证 `commit_result=true` 时是否能正常提交
- [ ] 记录第一次真实跑通的日志和限制

## Phase 3: 稳定性补强

- [ ] 给 `save_weixin_markdown.py` 增加更严格的 URL 校验
- [ ] 给代理回退增加更明确的错误分类
- [ ] 增加文件名、日期前缀、frontmatter 的单元测试
- [ ] 明确 GitHub-hosted runner 失败时的建议处理
- [ ] 评估是否需要 self-hosted runner 版本 workflow

## Phase 4: 可选增强

- [ ] 支持批量 URL 输入文件
- [ ] 支持把输出索引写入 `manifest.json`
- [ ] 支持图片下载和本地化
- [ ] 支持把文章元信息整理为更完整的 YAML frontmatter

## 下次继续时的第一步

建议严格按这个顺序继续：

1. 先读 `docs/resume-context.md`
2. 设置 repo-local cache 环境变量和 `UV_PYTHON_PREFERENCE`
3. 安装 Playwright Chromium
4. 再做一次本地真实链接试跑
5. 本地结果没问题，再推到 GitHub 验证 workflow

## 当前阻塞点

- 还没有真实网络验证
- 这台机器的默认 `uv` cache 路径有权限问题，需要使用 `.uv-cache`
- 还不知道 GitHub-hosted runner 会不会稳定通过微信校验
