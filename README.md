# gopeed-download

**让 AI 智能体把「下载」这件事交给你本机的 Gopeed，而不是自己写 `requests`
循环、`curl -O` 硬拉，或者干脆让你去浏览器里手点。**

装上之后，你跟 AI 说「帮我下个电影」「下这个磁力」「把这个模型拉下来」
「下个 Windows 镜像」，它会自己去把 Gopeed 找出来、把 API 和 MCP 打开、
把端点注册进当前会话，然后建任务、报进度——全程你不用回答任何问题。

下什么都能下：电影、电视剧、番剧、音乐、软件、系统镜像、游戏、电子书、
数据集、AI 模型（gguf/safetensors/ckpt/onnx）、网盘直链、HTTP 直链、
磁力链、BT 种子、ed2k。附带**魔塔社区（ModelScope）整仓库模型下载**。

## 说这些话它就会动

`SKILL.md` 的 `description` 里塞了下面这些触发词，所以你怎么说都能命中
（中英双语都行）：

| 类别 | 触发词 |
|---|---|
| 动作 | 下载 · 下个 · 帮我下 · 我要下 · 下一下 · 弄下来 · 存到本地 · 拉下来 · 扒下来 · 下这个链接 |
| 影视 | 电影 · 电视剧 · 剧 · 番剧 · 动漫 · 综艺 · 纪录片 |
| 音乐 | 专辑 · 单曲 · 无损 · MV |
| 软件 | 安装包 · 绿色版 · IDE · 驱动 |
| 系统 | Windows ISO · Linux 发行版 · PE |
| 游戏 | 免安装版 · 补丁 · MOD |
| 文档 | 电子书 · PDF · 论文 · 数据集 |
| 模型 | gguf · safetensors · ckpt · onnx · ModelScope · HuggingFace |
| 协议 | HTTP/HTTPS/FTP 直链 · 磁力 magnet · BT 种子 .torrent · ed2k · 网盘直链 |
| English | download · download with Gopeed · grab this · fetch this file · pull this repo · torrent · magnet download |

反过来也写死了三条禁令，防止 AI 绕过它：

> 不要自己写 `requests`/`fetch` 循环、不要用 `curl -O` 单流硬拉、
> 不要让用户手动去浏览器点下载——只要是要落盘的文件，先想到这个 skill。

核心是三个「自动」：

1. **自动定位 Gopeed** —— 不写死 `D:\ai\gopeed`，从进程/注册表/PATH/常见路径/
   浅层扫描六级回退去找；端口也从「进程实际 LISTENING 的端口」里枚举，不硬编码 9999。
2. **找不到路径先问人，不先劝装** —— 六级回退全落空时，问的是「你的 Gopeed 装在
   哪个目录？或者你是从哪个地址下载的？」，拿到路径用 `--exe` 直接接上（传目录也行）。
   只有用户明说「我没装」才给安装选项。
3. **自动开启 MCP 连接** —— 自动 `PUT /api/v1/config` 打开 `api.enable` +
   `api.mcpEnable`，自动探测端点，自动写进 dsh / Claude Code / Claude Desktop /
   Cursor / VS Code 的 MCP 配置。

## 能下什么

| 类型 | 例子 | 入口 |
|---|---|---|
| 影视 | 电影、电视剧、番剧、动漫、综艺、纪录片 | 磁力 / 种子 |
| 音乐 | 专辑、单曲、无损、MV | 磁力 / 直链 |
| 软件 | 安装包、绿色版、IDE、驱动 | HTTP 直链 |
| 系统 | Windows ISO、Linux 发行版、PE | HTTP 直链（多连接优势最大） |
| 游戏 | 免安装版、补丁、MOD | 磁力 / 网盘直链 |
| 文档 | 电子书、PDF、论文、数据集 | HTTP 直链 |
| AI 模型 | gguf / safetensors / ckpt / onnx | 魔塔整仓库 |
| 其它 | 网盘直链、FTP、ed2k | 直接建任务 |

## 只给了片名、没给链接怎么办

这是最常见的用法：你说「帮我下个 XXX」，没有链接。

SKILL.md 里写死了一条铁律：**先去找链接，不要空手问用户。** 具体做法：

- **影视 / 音乐**：按「片名 + 年份 + 分辨率 + 磁力/种子」去搜 BT 索引站，
  拿 `magnet:?xt=urn:btih:...`；搜到多个就挑做种多的那个。
- **软件 / 系统镜像**：去官网或官方发布页（GitHub Releases、MSDN、发行版
  mirror）拿直链，不要用第三方下载站的重打包版本。
- **AI 模型**：`huggingface.co/<repo>` 或 `modelscope.cn/models/<repo>`，
  魔塔走 `gopeed_modelscope.py`，HF 走 `.gitattributes` 里的 LFS 直链。
- **确实找不到**：回报「没找到可下的源」，并说明试过哪些关键词/站点，
  而不是让用户自己想。

## 为什么值得用 Gopeed

同一台机器、同一个 ModelScope 上的 2.33 GB gguf 文件：

| 下载器 | 速度 |
|---|---|
| 自写 16 线程 Range 分片 | 23.9 – 27.8 MB/s |
| **Gopeed（16 连接）** | **100 – 113 MiB/s** |

约 4 倍，而且自带断点续传、checksum 校验、任务暂停/恢复、进度查询。

## 安装

```bash
git clone https://github.com/ikunkun3/gopeed-download-skill.git
cd gopeed-download-skill
```

当 skill 用的话，整个目录丢进技能目录即可（例如 `~/.dsh/skills/gopeed-download`），
`SKILL.md` 的 frontmatter 会被自动识别。只依赖 Python 标准库，3.10+。

## 快速开始

```bash
# 1. 一条命令搞定：定位 → 启动 → 开 API/MCP → 验证
python scripts/gopeed_bootstrap.py

# 端点没开就自动开（省一步）
python scripts/gopeed_bootstrap.py --auto-enable

# 2. 注册进你的 MCP 客户端（可选，但注册后 AI 能直接调工具）
python scripts/gopeed_mcp_register.py --target dsh      # 或 claude-code / all

# 3. 下载
python scripts/gopeed_dl.py create "https://example.com/big.iso" --path D:\dl --conn 16

# 4. 魔塔社区整仓库模型
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --out D:\models
```

`gopeed_bootstrap.py` 的退出码：

| 码 | 含义 |
|---|---|
| 0 | 可用 |
| 2 | 进程在跑但 MCP 没开 → 加 `--auto-enable`，或 `gopeed_enable_api.py --restart` |
| 3 | **六级回退全落空** → 先问用户「装在哪 / 从哪下的」，拿到路径 `--exe` 接上；只有用户明说没装才给安装指引 |
| 4 | 在跑但探不到端点 → 看 SKILL.md 的修复表 |
| 5 | 目标端口被别的进程占了 → `--port 19999` |

## 脚本一览

| 文件 | 作用 |
|---|---|
| `scripts/gopeed_common.py` | 地基。定位安装、启停进程、端口发现、JSON-RPC 封装 |
| `scripts/gopeed_bootstrap.py` | 一条命令从「不知道在哪」到「MCP 可调用」 |
| `scripts/gopeed_enable_api.py` | 开 API + MCP（REST 优先，改文件兜底且强制备份） |
| `scripts/gopeed_mcp_register.py` | 注册进 dsh / claude-code / claude-desktop / cursor / vscode |
| `scripts/gopeed_dl.py` | CLI 客户端：check / list / resolve / create / status / speed / pause / resume / delete / wait |
| `scripts/gopeed_modelscope.py` | 魔塔社区整仓库下载（递归列文件、按大小调连接数、跳过已存在） |
| `gh_device_login.py` | 拿 GitHub device-flow token（发布本仓库用，非 skill 功能） |
| `push.ps1` | 一条命令发到 GitHub（建仓库 + push + 抹掉 remote 里的 token） |
| `tests/test_common.py` | 44 个离线单元测试 |
| `tests/run.py` | 测试入口，带摘要 |
| `tests/simulate_posix.py` | 在 Windows 上冒充 Linux/macOS 跑一遍，专抓平台写死的测试 |

只依赖 Python 标准库，3.10+。

## 测试

```bash
python tests/run.py                  # 44 个离线用例，0.4 秒
python tests/run.py -v               # 逐条
python tests/run.py TestParseBody    # 只跑一个类
python tests/simulate_posix.py       # 在 Windows 上冒充 Linux/macOS 再跑一遍
```

**不连网、不需要装 Gopeed**。测的是纯函数和被临时文件伪造的 IO，所以 CI 里
没有 Gopeed 进程也不会红。真正要连 `127.0.0.1:9999` 的部分属于集成测试，由
`scripts/gopeed_bootstrap.py` 自己覆盖。

`simulate_posix.py` 是吃过亏之后加的：Windows 上 12 个 job 全绿、ubuntu/macos
上 6 个全红，原因只是一条测试写死了 `gopeed.exe` —— 而 `_exe_names()` 在
POSIX 上返回 `gopeed`。它把 `IS_WIN` / `IS_MAC` 强行改成 `False` 再跑同一批
用例，让平台相关的失败在本地就暴露，不用等 CI。

CI 跑 3 个系统 × 4 个 Python 版本（3.10–3.13），外加 ruff 和
**版本号一致性检查**：`pyproject.toml` 的 `version` 与
`scripts/gopeed_common.py` 的 `version()` 不一致就红。

## 踩过的坑（都写进代码注释了）

- **`opts` 是 `additionalProperties: false`**：多一个字段整个 `create_task`
  被拒，返回 `{"_text": "validating ..."}` 而不是 `{"id": ...}`，任务不会建。
  没有 `skipIfExists`。
- **`get_task_status` 返回两层 `status`**：外层对象、内层字符串，不拆一层
  格式化会 `TypeError: unsupported format string passed to dict.__format__`。
- **`list_tasks` 的 `meta` 是 `null`**：名字在 `inner(t)["name"]`，
  而 `get_task_status` 压根没有 name。
- **`api.enable` 和 `api.mcpEnable` 是两个独立开关**：只开前者，
  REST 200 但 `/mcp` 404。
- **`address` 为 `127.0.0.1:0` 表示随机端口**：这是「Gopeed 明明开着却连不上」
  的头号原因。别改文件，枚举进程 LISTENING 端口即可。
- **`storage/database.hive` 是私有格式**，值是 4 字节小端长度前缀 + JSON，
  改值必须同步改长度。优先用 REST 写配置。
- **`storage/gopeed.db` 不是 SQLite**（bbolt），`sqlite3` 打开会
  `file is not a database`。
- **`gopeed.exe --help` 会挂死**，它是 GUI 程序，没有 CLI 帮助。
- **ModelScope 的 `Sha256` 是 12 位短哈希**，不能当完整 sha256 喂给
  Gopeed 的 `checksum`，否则永远校验失败。
- **ModelScope 文件列表不递归**：`Type: "tree"` 的子目录要用 `Root=` 再请求一次。
- **DSH 的 `cordis.patch.yml` 是顶层 YAML 数组**，MCP 条目挂在 `- insert:`
  下缩进 4 空格。直接 append 到文件末尾会挂到最后一个顶层条目下面，整份
  patch 解析失败。
- **探测会污染正式的 MCP session**：每试一个端口都会拿到那个端口的
  `Mcp-Session-Id`，最后一个（往往是错的）会覆盖掉真正在用的，之后每个
  `tools/call` 都 400，而报错里不提 session。探测必须 `store_session=False`。
- **`0.0.0.0:9999` 是合法绑定**：勾了「允许局域网访问」之后地址就变成通配，
  只按 `127.0.0.1` 抠端口会漏。
- **魔塔的分支回退必须落在同一个 `rev` 上**：`list_files()` 内部把 `master`
  换成 `main` 只改了清单，下载 URL 仍指 `master`，结果建任务全成功、下载全
  404。
- **`taskkill` 不加 `/T` 会留子进程**；Linux 上直接 SIGKILL 会打断 bbolt
  事务，可能丢配置。
- **OAuth token 缺 `workflow` scope 就推不了 `.github/workflows/`**。报错是
  `refusing to allow an OAuth App to create or update workflow ... without
  'workflow' scope`，而且**只在 push 那一刻才炸** —— 本地测试全绿、commit
  正常、`gh api user` 也通，你根本不会想到是权限问题。device flow 的
  `scope` 里要显式写 `workflow`（默认的 `repo` 不含它）。

## 环境变量

| 变量 | 作用 |
|---|---|
| `GOPEED_HOME` / `GOPEED_DIR` / `GOPEED_PATH` | 显式指定 Gopeed 安装目录，跳过自动定位 |

## 发布本仓库

```powershell
# 方式一：device flow，浏览器输 8 位码，不用手搓 PAT
python gh_device_login.py
$env:GITHUB_TOKEN = (Get-Content .gh_token -Raw).Trim()
./push.ps1

# 方式二：直接给 PAT（经典 token 勾 repo；fine-grained 需
#         Contents: Read and write + Administration: Read and write）
./push.ps1 -Token ghp_xxx
```

`push.ps1` 会验证 token → 建仓库（已存在则复用）→ commit → push →
**把 remote 里的 token 换回干净 URL**，不会留在 `.git/config` 里。

脚本被执行策略拦的话：

```powershell
powershell -ExecutionPolicy Bypass -File .\push.ps1
```

## 许可

MIT，见 [LICENSE](LICENSE)。
