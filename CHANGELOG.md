# Changelog

本项目的所有重要变更都记录在这里。格式参考
[Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.2.0] - 2025-12-04

「能证明自己没坏」—— 补离线测试、CI 和三平台矩阵。上一版修了一堆静默失败，
但没有任何东西能防止它们回来。

### 新增

- **41 个离线单元测试**（`tests/test_common.py`）。不连网、不需要装 Gopeed，
  0.36 秒跑完。覆盖 `_parse_body`（JSON / SSE / 多事件 / `[DONE]` / 注释行 /
  ctype 说谎 / 垃圾输入）、`task_id`、`is_error_result`、`inner`、
  `fmt_progress`、`task_name`、`configured_ports`（含「只读文件头」的回归
  断言）、`_normalize`、`_looks_like_home`、`port_open`、`version`。
- **`tests/run.py`**：带摘要的测试入口。支持裸类名（`python tests/run.py
  TestParseBody`），不用写 `test_common.TestParseBody`。
- **GitHub Actions CI**（`.github/workflows/ci.yml`）：Ubuntu / Windows / macOS
  × Python 3.10 / 3.11 / 3.12 / 3.13 共 12 个组合跑测试，外加 ruff lint +
  format 检查，以及**版本号一致性检查**（`pyproject.toml` 与
  `gopeed_common.version()` 不一致就红）。
- **`pyproject.toml`**：项目元数据、ruff 配置、pytest 配置。刻意保持
  `dependencies = []` —— skill 不该要求用户装包。
- 全仓过一次 `ruff format`，12 个文件统一风格；`ruff check` 零告警。

### 修复

- **`configured_ports` 的 8 MiB 扫描窗口没有测试**：补了
  `test_large_file_only_head_read` —— 在文件尾部 9 MiB 之后塞一个端口，
  断言它读不到。这条测试一旦红，说明有人把「只读头部」改回了整份读。
- `tests/run.py` 裸类名会 `ModuleNotFoundError`，已加 `_resolve()`。
- `gopeed_enable_api.py` 的 `raise RuntimeError` 补 `from None`，避免
  JSON 解析栈把真正的错因淹掉。

### 变更

- `version()` 从 `1.1.0` → `1.2.0`。

## [1.1.0] - 2025-12-04

「自动找问题」第一轮：通读全部脚本，修掉会**静默出错**或**白烧用户时间**的缺陷。
没有新增功能，只是让已有的三个「自动」真的自动。

### 修复

- **MCP 响应是 SSE 时直接崩** — `gopeed_common.rpc()` 把整个响应体
  `json.loads()`，遇到 `event: message\ndata: {...}` 抛 `JSONDecodeError`。
  新增 `_parse_body(raw, ctype)`：先试整体 JSON，失败则逐行抠 `data:` 取第一条
  含 `result`/`error` 的 dict，最后兜底整段。
- **`Mcp-Session-Id` 从不回带** — streamable-http 服务端下发会话头后，后续
  请求必须回带，否则工具调用被拒。新增模块级 `_SESSION_ID`，`rpc()` 自动读写；
  `probe()` 用 `session=""` 强制不继承。补 `PROTOCOL_VERSION = "2025-06-18"`。
- **`--exe` 传安装目录时静默失效** — 旧代码只认 `is_file()`，传目录直接退回
  自动探测，看起来像参数没生效。新增 `_apply_exe_arg()`：是目录就在里面找
  `_exe_names()` 里的可执行文件；都不是则打 `[warn]` 说明继续用探测结果。
- **ModelScope 建任务失败被当成成功** — 旧代码
  `tid = res.get("id") or res.get("taskId") or "?"` 会把
  `{"_text": "validating ..."}` 打成 `?  xxx`，用户以为建好了。改为先
  `is_error_result()` 判失败、收进 `failed` 列表打 `拒绝 {path}: {msg}`，
  收尾报 `已建 N/M` 与失败清单。
- **`token` 被覆盖成空串** — `enable_api` 的 `target` 里硬编码 `"token": ""`，
  会把用户已设的 API token 清掉。改为 `{**cur, **target}` 再
  `setdefault("token", "")`，只在原本没有时补空。
- **ModelScope 目录软链导致无限递归** — `list_files()` 加 `_visited` 集合防环。
- **默认分支不是 `master` 的仓库直接 404** — `list_files()` 在
  `depth == 0 and rev == "master"` 时自动改 `main` 重试一次，并打 `[info]`。

### 改进

- **端点不可用时可自动开启** — `gopeed_bootstrap.py` 新增 `--auto-enable`
  （配合 `--port`，默认 9999）。进程内直接 `GET/PUT /api/v1/config` 打开
  `enable` + `mcpEnable`，REST 完全不通才走 hive/db 文件层兜底，然后
  `stop → start → 重新探测`。旧版只打印「请跑另一个脚本」。
- **`--show` 在 REST 不可达时不再直接失败** — 改为从 hive/db 正则抠
  `"api":{...}` 只读展示。
- **端口冲突预检** — `enable_api` 新增 `port_taken(port, exclude_self=True)`，
  目标端口被别人占时退出码 **5** 并提示 `--port 19999`（改到被占端口会让
  Gopeed 重启后监听失败，比不改更糟）。
- **`locate()` 加缓存** — `discover()` 每次都会调它，最后一级浅层扫描是磁盘
  IO。新增模块级 `_LOCATE_CACHE`，签名改 `locate(force=False)`。
- **环境变量提到探测链首位** — 新增 `_from_env()`，顺序变为
  `env → process → registry → PATH → known-path → scan`（旧版环境变量混在
  `_candidate_dirs()` 里，优先级被 process 压过）。
- **`configured_ports()` 只读文件头 8 MiB** — 旧版整份 `read_bytes()`，任务多
  时 `gopeed.db` 上百 MB，每次 discover 卡几秒。现在 `MAX_SCAN = 8 << 20`。
- **`call_tool()` 加一次重试** — 第一次失败就 `endpoint(force=True)` 重新发现
  端点再试，不再把「连不上」直接甩给用户。
- **浅层扫描收窄** — 盘符 `CDEFGH` → `DEFGH` + `Path.home()`（C 盘 3 层全扫在
  机械盘上要几十秒）；跳过 `.cache / __pycache__ / site-packages / .venv / venv`。
- **`powershell` 与 `pwsh` 都试** — 新增 `_ps(script, timeout)`，只装了
  PowerShell 7 的机器旧代码会直接失败。
- **Windows GBK 控制台不再 `UnicodeEncodeError`** — 新增
  `_ensure_utf8_stdout()`，模块导入时 `reconfigure(encoding="utf-8",
  errors="replace")`。
- 新增 `task_id()` / `is_error_result()` / `version()` 三个工具函数；
  `gopeed_bootstrap.py` 支持 `--version`。
- 异常捕获从 `except Exception` 收窄为
  `(urllib.error.URLError, OSError, RuntimeError)` 等具体类型。

### 验证

本机（Windows 11 / Python 3.12.10 / Gopeed 2.0.0）实跑：

```
python scripts\gopeed_bootstrap.py      → exit 0，MCP http://127.0.0.1:9999/mcp
python scripts\gopeed_bootstrap.py --version → gopeed-skill 1.1.0
python scripts\gopeed_enable_api.py --show   → enable/mcpEnable 均 true，端点可用
python scripts\gopeed_dl.py check            → OK gopeed 2.0.0 tools=10
python scripts\gopeed_modelscope.py Qwen/Qwen3-0.6B --dry-run → 6 文件，conn 分档正确
```

7 个脚本全部 `py_compile` 通过。

## [1.0.0] - 2025-12-04

首次发布。

### 新增

- `SKILL.md`：给 AI 智能体读的操作手册。三个「自动」（定位 / 没装才问 /
  开 MCP）+ 魔塔社区整仓下载 + 修复表。
- `scripts/gopeed_common.py`：定位安装、启停进程、端口发现、JSON-RPC 封装。
- `scripts/gopeed_bootstrap.py`：一条命令从「不知道在哪」到「MCP 可调用」。
- `scripts/gopeed_enable_api.py`：开 `api.enable` + `api.mcpEnable`
  （REST 优先，改 hive/db 兜底且强制备份）。
- `scripts/gopeed_mcp_register.py`：注册进 dsh / Claude Code / Claude Desktop /
  Cursor / VS Code。
- `scripts/gopeed_dl.py`：CLI 客户端（check / list / resolve / create / status /
  speed / pause / resume / delete / wait）。
- `scripts/gopeed_modelscope.py`：魔塔社区整仓下载（递归列文件、按大小调连接
  数、跳过已存在、`--dry-run` 预估）。
- 退出码约定：`0` 可用 / `2` 在跑但 MCP 没开 / `3` **没装** / `4` 探不到端点。

[1.2.0]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/ikunkun3/gopeed-download-skill/releases/tag/v1.0.0
