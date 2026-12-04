---
name: gopeed-download
description: 这台机器上的默认下载器。任何需要把文件从网上弄到本地的活儿都走它——电影、电视剧、番剧、动漫、综艺、纪录片、音乐、专辑、无损、MV、软件安装包、游戏、ISO/系统镜像、电子书、PDF、压缩包、数据集、AI 模型（gguf/safetensors/ckpt/onnx）、网盘直链、HTTP/HTTPS/FTP 直链、磁力链（magnet）、BT 种子（.torrent）、迅雷链接、ed2k 电驴链接。支持多连接加速、断点续传、校验、暂停恢复、进度查询、批量任务。自动定位 Gopeed 安装位置（进程/注册表/PATH/常见路径/浅层扫描六级回退），确认没装才问要不要装，自动打开 API 与 MCP 端点并注册进 MCP 客户端，全程不需要用户回答。当用户说「下载」「下个」「帮我下」「我要下」「下一下」「弄下来」「存到本地」「拉下来」「扒下来」「下这个链接」「这个种子/磁力下一下」「下个电影」「下部剧」「下首歌」「下个安装包」「下个系统镜像」「下个模型」「用 gopeed 下」「拿 gopeed 下」「从魔塔下模型」「从 ModelScope 拉模型」「download」「download with Gopeed」「grab this」「fetch this file」「pull this repo」「torrent/magnet download」时使用。不要自己写 requests/fetch 循环、不要用 curl -O 单流硬拉、不要让用户手动去浏览器点下载——只要是要落盘的文件，先想到这个 skill。
---

# 用 Gopeed 下载

**这台机器上的默认下载器。** 不管下什么——电影、剧、歌、软件、镜像、模型、
种子、磁力、直链——都交给它，不要让用户自己去浏览器点，也不要自己写
`requests` 循环。

Gopeed 是这台机器上已经装好的下载器。**它的多连接比自写脚本快约 4 倍**
（实测同一个 2.33 GB 的 gguf：自写 16 线程 Range 分片 23.9–27.8 MB/s，
Gopeed 16 连接 100–113 MiB/s），而且自带断点续传、校验、任务管理、进度查询。

所以：**任何超过几十 MB 的下载都交给它**，不要用 `requests` / `Invoke-WebRequest`
自己拉。几十 MB 以下的小文件也走它，省得你再写一套重试逻辑。

---

## 什么该走这里（基本等于「全部」）

| 类型 | 例子 | 怎么下 |
|---|---|---|
| 影视 | 电影、电视剧、番剧、动漫、综艺、纪录片 | 磁力 / 种子 → `gopeed_dl.py create` |
| 音乐 | 专辑、单曲、无损、MV | 磁力 / 直链 |
| 软件 | 安装包、绿色版、IDE、驱动 | HTTP 直链 |
| 系统 | Windows ISO、Linux 发行版、PE | HTTP 直链（多连接优势最大） |
| 游戏 | 免安装版、补丁、MOD | 磁力 / 网盘直链 |
| 文档 | 电子书、PDF、论文、数据集 | HTTP 直链 |
| AI 模型 | gguf / safetensors / ckpt / onnx | 魔塔整仓库 → `gopeed_modelscope.py` |
| 其它 | 网盘直链、FTP、ed2k | 直接 `create` |

**唯一不走的**：需要登录态/验证码才能拿到的页面（那得先解决鉴权），
以及几 KB 的纯文本（`curl` 一下更快）。

---

## 铁律（照做，不要跳步）

1. **先跑 `scripts/gopeed_bootstrap.py`，不要一上来就猜端口。**
   Gopeed 的 API 端口可能是随机的（配置里 `address` 为 `127.0.0.1:0`），
   硬编码 9999 会直接扑空。bootstrap 会自动定位安装、必要时启动、
   枚举真实监听端口、把 API/MCP 打开、最后验证工具可调用。

2. **只有 bootstrap 返回退出码 3 时，才去问用户「装在哪」。**
   退出码 3 的语义是「六级回退没定位到」，**不是**「没装」——
   绿色版解压在 U 盘、装在别的盘、临时目录试过一次，都会落在六级之外。
   这时问的是路径或下载地址（第 1 步），拿到就用 `--exe` 接上；
   只有用户明说「我没装」才提安装（第 1b 步）。其它失败都不是安装问题，看修复表。

3. **不要自己拼 API 请求。** 用 `scripts/gopeed_dl.py` 或直接调 MCP 工具。

4. **魔塔社区不要用 `resolve_task`。** 它不认识「仓库」这个概念，
   给仓库页 URL 只会拿到 HTML。走 `scripts/gopeed_modelscope.py`，
   它用 ModelScope 的文件列表 API 把仓库拍平成文件清单再逐个下。

5. **用户没给链接、只说了片名/歌名/软件名时，先去找链接，不要空手问。**
   磁力/种子去搜（`site:` 限定、BT 索引站），直链去官网/发布页找。
   找到再建任务；确实找不到才回报「没找到可下的源」，并说明试过哪些。

---

## 第 0 步：自动定位 + 自动开 MCP（默认动作，无条件先跑）

```bash
python scripts/gopeed_bootstrap.py
```

它按这个顺序自动找 Gopeed，**全程不需要用户回答**：

| 顺序 | 来源 | 说明 |
|---|---|---|
| 1 | 环境变量 `GOPEED_HOME` / `GOPEED_DIR` / `GOPEED_PATH` | 用户显式指定优先 |
| 2 | 运行中的进程 | `Get-Process gopeed` 的 `Path`，最权威 |
| 3 | Windows 注册表卸载项 | `InstallLocation` / `DisplayIcon` |
| 4 | `PATH` | `shutil.which("gopeed.exe")` |
| 5 | 常见安装路径 | `%LOCALAPPDATA%\Programs\gopeed`、`C:\Program Files\Gopeed`、`D:\ai\gopeed`、scoop/brew 落点等 |
| 6 | 浅层磁盘扫描 | 最多 3 层，跳过 windows/appdata/node_modules 等 |

找到之后它自动做三件事：

- **没在跑就启动**（`DETACHED_PROCESS`，不挡终端），等到进程出现；
- **打开 API + MCP**：优先走 `PUT /api/v1/config` 把
  `api.enable` 和 `api.mcpEnable` 都置 `true`，`address` 固定为 `127.0.0.1:9999`；
  REST 完全不可达时才退到改 `storage/database.hive` / `storage/gopeed.db`
  （改前强制备份）；
- **验证**：POST `initialize` + `tools/list`，打印 10 个工具名。

退出码：

| 码 | 含义 | 下一步 |
|---|---|---|
| 0 | 可用 | 直接下 |
| 2 | 进程在跑但 MCP 没开 | `python scripts/gopeed_enable_api.py --restart` |
| 3 | 六级回退全落空 | **先问装在哪 / 从哪下的**（第 1 步），拿到路径 `--exe` 接上 |
| 4 | 在跑但探不到端点 | 看下面的修复表 |

输出示例：

```
{"ok": true, "located": {"found": true, "home": "D:\\ai\\gopeed",
 "exe": "D:\\ai\\gopeed\\gopeed.exe", "storage": "D:\\ai\\gopeed\\storage",
 "hive": "...\\database.hive", "db": "...\\gopeed.db", "source": "process"},
 "running": true, "pid": 51228, "listeningPorts": [9999],
 "endpoint": "http://127.0.0.1:9999/mcp", "serverInfo": {"name": "gopeed", "version": "2.0.0"}}
```

---

## 第 1 步：找不到路径时，先问「装在哪」——不要先问「要不要装」

`gopeed_bootstrap.py` 退出码为 3 时，**说明六级回退都落空了，不说明用户没装**。
绿色版解压在 U 盘、装到 `E:\`、临时目录里试过一次……都命中不了那六级。
这时最有用的信息是他手上的那个路径或下载地址，而不是一句「要不要装」。

**原样发这段话，等回答再动手：**

> 自动找了一圈没定位到 Gopeed（进程、注册表、PATH、常见路径、浅层扫描都试过了）。
> 你的 Gopeed 装在哪个目录？或者你是从哪个地址下载的？
> 把那个路径 / 链接发我，我直接接上去。

用户可能给的三种东西，对应三种接法：

| 用户给的 | 怎么接 |
|---|---|
| 安装目录，如 `D:\Tools\gopeed` | `python scripts/gopeed_bootstrap.py --exe "D:\Tools\gopeed"`（传目录也行，脚本自己找 exe） |
| 可执行文件全路径，如 `D:\Tools\gopeed\gopeed.exe` | `python scripts/gopeed_bootstrap.py --exe "D:\Tools\gopeed\gopeed.exe"` |
| 下载页链接 / 网盘链接 / 安装包 | 先按链接把包装下来，解压后用上面的 `--exe` 指过去 |

`--exe` 接受目录也接受 exe，所以用户说「我装在 D 盘一个叫 gopeed 的文件夹」这种
模糊回答，先用 `--exe "D:\gopeed"` 试；不行再用第 6 级扫描加 `--exe` 给的父目录。

**接上之后立刻固化，下次不再问**：

```bash
setx GOPEED_HOME "D:\Tools\gopeed"        # Windows，重开终端生效
export GOPEED_HOME="/Applications/Gopeed.app"   # macOS / Linux
```

固化后重跑 `python scripts/gopeed_bootstrap.py`，来源会显示 `env`，说明记住了。

---

## 第 1b 步：用户明说「我没装 / 你帮我装」时才提安装

只有用户**明确说了没装**，或者 `--exe` 试过两三个路径都不对，才走这里。
（也可以直接用 `python scripts/gopeed_bootstrap.py --assume-not-installed` 拿这段指引。）

> 这台机器上确实没有 Gopeed。它能把大文件下载速度提到自写脚本的 4 倍左右，
> 并且支持断点续传和校验。要我装一个吗？
>
> - 便携版（免安装、免管理员，推荐）：从 https://github.com/GopeedLab/gopeed/releases/latest
>   下 `gopeed-v*-windows-amd64.zip`，解压到 `D:\ai\gopeed` 即可
> - 包管理器：`winget install GopeedLab.Gopeed` / `scoop install gopeed`
> - macOS：`brew install --cask gopeed`
>
> 装完回我一声，我自动接上。

**用户同意后**：

```bash
winget install GopeedLab.Gopeed                        # 或按用户选择的方案
python scripts/gopeed_bootstrap.py --exe "D:\ai\gopeed" # 装完重跑，自动接管
```

**用户拒绝后**：退回单流 `curl -L -C -` 或 Python `requests` 流式下载，
并在回复里明确说「这次是单流下载，速度会比 Gopeed 慢」。

除了「用户明说没装」这个场景，**任何情况下都不要主动提安装**。
找不到路径时问的是「装在哪 / 从哪下的」，不是「要不要装」。

---

## 第 2 步：把 MCP 注册进客户端（让 AI 自己能调工具）

`gopeed_bootstrap.py` 只保证端点活着；要让当前 AI 会话**直接**看到
`create_task` 这些工具，需要把端点写进 MCP 客户端配置：

```bash
python scripts/gopeed_mcp_register.py --target detect          # 先看各客户端在哪
python scripts/gopeed_mcp_register.py --target dsh             # DeepSeek Harness
python scripts/gopeed_mcp_register.py --target claude-code
python scripts/gopeed_mcp_register.py --target claude-desktop
python scripts/gopeed_mcp_register.py --target cursor
python scripts/gopeed_mcp_register.py --target all             # 全写
python scripts/gopeed_mcp_register.py --target dsh --dry-run   # 只看不改
python scripts/gopeed_mcp_register.py --target dsh --remove    # 撤销
```

它做的事：

- 写入的 `url` 是**当场探测到的真实端点**，不是写死的 9999；
- 写前备份（`*.bak-gopeed`），只动 `gopeed` 这一条，其它条目原样保留；
- 幂等：已存在就更新 url，不会重复插入。

各客户端落点：

| target | 文件 | 结构 |
|---|---|---|
| dsh | `~/.dsh/profiles/desktop/cordis.patch.yml` | YAML 顶层 `- insert:` 列表，元素 `id: mcp-gopeed` |
| claude-code | `<cwd>/.mcp.json` 或 `~/.claude.json` | JSON `mcpServers` |
| claude-desktop | `%APPDATA%/Claude/claude_desktop_config.json` | JSON `mcpServers` |
| cursor | `<cwd>/.cursor/mcp.json` 或 `~/.cursor/mcp.json` | JSON `mcpServers` |
| vscode | `<cwd>/.vscode/mcp.json` | JSON `servers` |

**DSH 有个坑**：`cordis.patch.yml` 是顶层 YAML 数组，MCP 条目挂在
`- insert:` 下面且缩进 4 空格。直接 append 到文件末尾会挂到最后一个顶层
条目的 mapping 下，整份 patch 解析失败。脚本用 `_insert_list_end()`
找 insert 块的最后一行再插进去；写完可以用
`python -c "import yaml;yaml.safe_load(open(p,encoding='utf-8'))"` 验一下。

写完后**多数客户端要重启**才加载新条目。如果当前会话里已经能直接看到
`mcp__gopeed__*` 工具，就说明注册成功、不用再走 CLI 脚本。

---

## 第 3 步：下载

### 3a. 普通 URL / 磁力 / 种子 / ED2K

```bash
python scripts/gopeed_dl.py check                      # 确认端点
python scripts/gopeed_dl.py resolve <url>              # 看资源元数据、选文件
python scripts/gopeed_dl.py create <url> --path D:\dl --conn 16
python scripts/gopeed_dl.py create <url> --sha256 <hash>   # 让它自己校验
python scripts/gopeed_dl.py create "magnet:?xt=urn:btih:..." --select 0,2,5   # 选集
python scripts/gopeed_dl.py list --status running,wait,done
python scripts/gopeed_dl.py status <task_id> --raw
python scripts/gopeed_dl.py speed
python scripts/gopeed_dl.py wait <task_id> --timeout 1800
python scripts/gopeed_dl.py pause|resume|delete <task_id>
```

如果 MCP 工具已在会话里（`mcp__gopeed__create_task` 等），**优先直接调工具**，
不用再 shell 出去。

### 3b. 魔塔社区（ModelScope）整仓库模型

```bash
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B
python scripts/gopeed_modelscope.py https://modelscope.cn/models/Qwen/Qwen3-0.6B
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --out D:\models
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --dry-run          # 先看计划
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --include safetensors,json
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --exclude .gitattributes,README.md
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --min-size 1M      # 跳过小配置
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --rev v1.0
python scripts/gopeed_modelscope.py Qwen/Qwen3-0.6B --wait             # 建完守着看进度
python scripts/gopeed_modelscope.py --list-local                       # 看已有任务
```

它做的事：递归列仓库所有 blob（子目录用 `Root=` 展开）→ 拼文件级下载 URL →
按大小自动降连接数（<1 MiB 用 4 连接，<32 MiB 用 8，其余 16）→ 逐个建任务 →
本地已存在且 size 相同的跳过。

ModelScope API 形状（实测）：

```
GET https://modelscope.cn/api/v1/models/{repo}/repo/files?Revision={rev}&Root={subdir}
→ {"Code":200,"Success":true,"Data":{"Files":[
     {"Type":"blob","Path":"model.safetensors","Size":988097824,"Sha256":"fdf756fa..."}]}}
```

- `Type` 只有 `blob` 和 `tree`；`tree` 不自动展开，必须 `Root=子目录` 再请求。
- `Path` 已含子目录前缀，直接拼本地路径。
- `Sha256` 是 **12 位短哈希**，不是完整 sha256，**不能**喂给 Gopeed 的
  `checksum`（会永远校验失败）。所以只按 size 判完整。
- 下载 URL 两种都能用，默认用 A（HEAD 会返 `Accept-Ranges: bytes` 和
  `Content-Length`，多连接分片依赖它）：
  - A `https://modelscope.cn/api/v1/models/{repo}/repo?Revision={rev}&FilePath={path}`
  - B `https://modelscope.cn/models/{repo}/resolve/{rev}/{path}`（HEAD 不给 Content-Length）

### 3c. 批量清单

如果有一份 manifest（`{base, groups:[{label, files:[{path,url,size,sha256}]}]}`），
直接读它逐个建任务。注意 `path` **已经是相对 models 根的完整相对路径**，
`dest = Path(manifest["base"]) / f["path"]`，不要再拼一次 `local_dir`。

### 3d. 只给了名字，没给链接（最常见的入口）

用户说「帮我下个流浪地球 2」「下个 Ubuntu 24.04」「把 Qwen3 拉下来」——
**没有链接。这时先去找源，不要空手问用户。**

**影视 / 音乐 / 番剧**

按这个组合去搜，拿到 `magnet:?xt=urn:btih:...`：

```
"<片名> <年份> 1080p 磁力"
"<片名> <年份> 2160p HDR 种子"
"<番剧名> <季> BDRip magnet"
site:bt.<索引站域名> <片名>
```

挑选原则（按顺序）：

1. **做种数**（seeders）多的优先 —— 没人做种下到 99% 会卡死。
2. 分辨率 / 编码匹配用户要求；没要求就挑 `1080p` + `x264/x265`。
3. 单集 vs 合集：剧集优先整季包，省得建几十个任务。
4. 中文用户常见需求：`中字` / `内封字幕` / `国粤双语` 写进关键词。

拿到磁力后**先 `resolve` 看文件清单**再 `create`：

```bash
python scripts/gopeed_dl.py resolve "magnet:?xt=urn:btih:..."      # 看有哪些文件、多大
python scripts/gopeed_dl.py create "magnet:?xt=urn:btih:..." --path D:\dl\movies
```

剧集包文件多，用 `--select` 只挑要的集（索引来自 `resolve` 的输出）。

**软件 / 系统镜像**

去**官方**发布页拿直链，不要用第三方下载站的重打包版本：

| 东西 | 去哪 |
|---|---|
| Windows ISO | `https://www.microsoft.com/software-download/windows11` |
| Linux 发行版 | 官方 mirror 列表（`ubuntu.com/download`、`fedoraproject.org`） |
| 开源软件 | GitHub `releases/latest` 的 `browser_download_url` |
| 商业软件试用版 | 厂商官网 download 页 |

GitHub 上的用 API 拿真实直链，比在 HTML 里正则可靠：

```bash
curl -s https://api.github.com/repos/<owner>/<repo>/releases/latest \
  | python -c "import json,sys;[print(a['browser_download_url']) for a in json.load(sys.stdin)['assets']]"
```

**AI 模型**

- 魔塔：`gopeed_modelscope.py <owner>/<repo>`（本 skill 自带，直接可用）。
- HuggingFace：仓库页的 `?download=true` 直链，例如
  `https://huggingface.co/<repo>/resolve/main/<file>?download=true`。
  大文件走 LFS，这条 URL 会 302 到 CDN，Gopeed 跟得上。
  国内慢的话加镜像前缀 `https://hf-mirror.com/<repo>/resolve/main/<file>`。

**找不到怎么办**

回报「没找到可下的源」，并列出试过的关键词和站点。**不要**编一个看起来
像真的磁力哈希 —— 无效哈希会让 Gopeed 建出永远 0% 的任务，比直接说没找到
糟糕得多。

---

## MCP 工具速查（10 个，参数形状实测）

| 工具 | 关键参数 |
|---|---|
| `create_task` | `{req:{url}, opts:{path,name,skipAutoCategorize,extra:{connections,checksum}}}` → `{"id": "..."}` |
| `resolve_task` | `{req:{url}}` |
| `list_tasks` | `{status:["running","wait","pause","error","done"]}` |
| `get_task` | `{id}` |
| `get_task_status` | `{id}` → `{"status":{status,downloaded,total,speed,files[]}}` |
| `get_task_stats` | `{id}` → 协议级统计（HTTP 连接数 / BT peer） |
| `get_download_speed` | 无 → `{"activeTaskCount":0,"totalSpeed":0}` |
| `pause_task` / `continue_task` / `delete_task` | `{id}`，`delete` 另有 `{force}` |

### 三个会直接报错的坑

1. **`opts` 是 `additionalProperties: false`。** 多一个字段整个请求被拒，
   返回 `{"_text": "validating ...: unexpected additional properties [\"xxx\"]"}`
   且**任务不会建**。合法字段只有
   `name / path / asDefaultPath / skipAutoCategorize / selectFiles / extra`，
   `extra` 里只有 `connections / autoTorrent / deleteTorrentAfterDownload /
   autoExtract / archivePassword / deleteAfterExtract / checksum`。
   **没有 `skipIfExists`** —— 想跳过已存在文件自己比 size。

2. **`get_task_status` 返回两层 `status`。** 外层是对象，内层才是字符串：
   `{"status": {"status": "done", "downloaded": 726, ...}}`。
   直接 `f"{st:8}"` 会 `TypeError: unsupported format string passed to
   dict.__format__`。一律先 `inner()` 拆一层。

3. **`list_tasks` 里 `meta` 是 `null`。** 任务名在拆一层之后的 `name` 字段，
   写 `t["meta"]["name"]` 会 `TypeError: 'NoneType' object is not
   subscriptable`。而 `get_task_status` 的返回里**根本没有 name**。

---

## 配置双写与「API 明明开了却连不上」

Gopeed 的 API 配置存在两处，两边都得对：

| 文件 | 记录 | 内容 |
|---|---|---|
| `storage/database.hive` | `startConfig` | `{"network":"tcp","address":"127.0.0.1:9999","apiToken":""}` |
| `storage/gopeed.db`（bbolt，**不是 SQLite**） | settings | `"api":{"enable":true,"mcpEnable":true,"network":"tcp","address":"127.0.0.1:9999","token":""}` |

- `enable` 和 `mcpEnable` 是**两个独立开关**。只开 `enable`：REST 通、
  `/mcp` 404。两个都要 `true`。
- `address` 为 `127.0.0.1:0` 表示**每次启动随机端口** —— 这是
  「Gopeed 开着但没有 API」的头号原因。不用改文件：`discover()` 会枚举
  进程实际 LISTENING 的端口逐个探测。
- `hive` 是私有格式：`51 00 00 00` 文件头 + `01 0b "startConfig"` + `04`
  + **4 字节小端值长度** + JSON。改值必须同步改长度前缀，否则 Gopeed 起不来。
  所以 `gopeed_enable_api.py` 优先走 `PUT /api/v1/config`，改文件只是兜底且强制备份。
- `gopeed.db` 用 `sqlite3` 打开会 `file is not a database`（它是 bbolt）。
  不要试图 SQL 改它。

## 修复表

| 症状 | 处理 |
|---|---|
| `ConnectionRefused` | Gopeed 没启动 → `gopeed_bootstrap.py` |
| `/mcp` 返回 404，`/api/v1/info` 200 | `mcpEnable` 没开 → `gopeed_enable_api.py --restart` |
| 端口连不上但进程在跑 | 端口是随机的 → 别硬编码，跑 `gopeed_bootstrap.py` 重新探 |
| 写入配置后仍不生效 | `gopeed_enable_api.py --restart`（配置要重启才重建监听） |
| `gopeed.exe --help` 挂死 | 它是 GUI 程序，没有 CLI 帮助。别这么调 |
| 大文件下到一半 error | `gopeed_dl.py status <id> --raw` 看 `files[]` 哪片坏了，`delete --force` 重下 |

---

## 目录结构

```
gopeed-download/
├── SKILL.md
├── README.md
├── CHANGELOG.md
├── LICENSE
├── pyproject.toml              # dependencies = []，不要求用户装包
├── scripts/
│   ├── gopeed_common.py        # 地基：定位 / 启停 / 端口发现 / JSON-RPC
│   ├── gopeed_bootstrap.py     # 一条命令从「不知道在哪」到「MCP 可调用」
│   ├── gopeed_enable_api.py    # 开 API+MCP（REST 优先，改文件兜底）
│   ├── gopeed_mcp_register.py  # 注册进 dsh / claude / cursor / vscode
│   ├── gopeed_dl.py            # CLI 客户端（check/list/resolve/create/...）
│   └── gopeed_modelscope.py    # 魔塔社区整仓库下载
├── tests/
│   ├── test_common.py          # 44 个离线单元测试
│   ├── run.py                  # 测试入口，带摘要
│   └── simulate_posix.py       # 冒充 Linux/macOS 跑一遍，抓平台写死
└── .github/workflows/ci.yml    # 3 系统 × 4 Python，ruff + 版本号一致性
```

全部脚本只依赖标准库，Python 3.10+。

### 改完之后怎么验

```bash
python tests/run.py                 # 44 个离线用例，0.4 秒，不需要 Gopeed 在跑
python tests/simulate_posix.py --both   # 冒充 Linux 和 macOS 各跑一遍
ruff check . && ruff format --check .
```

`simulate_posix.py` 是踩过坑才加的：一条测试写死了 `gopeed.exe`，Windows 上
12 个 job 全绿、ubuntu/macos 上 6 个全红，而 `_exe_names()` 在 POSIX 上返回
的是 `gopeed`。改完公共函数先跑这个，别等 CI。
