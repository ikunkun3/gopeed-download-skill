"""Gopeed 公共层：定位安装 → 判断运行 → 发现 MCP 端点 → 发 JSON-RPC。

这个文件是整个 skill 的地基。其它脚本都 `from gopeed_common import ...`，
不要再各自硬编码 `D:\\ai\\gopeed`。

## 为什么需要「发现端点」而不是写死 9999

Gopeed 的 API 监听地址存在两处：

1. `storage/database.hive` 里的 `startConfig`（Flutter 侧写入）
   `{"network":"tcp","address":"127.0.0.1:9999","apiToken":""}`
2. `storage/gopeed.db` 里的 settings 记录（Go 侧写入）
   `"api":{"enable":true,"mcpEnable":true,"network":"tcp","address":"127.0.0.1:9999","token":""}`

其中 `address` 为 `127.0.0.1:0` 时表示**每次启动随机端口**——这是绝大多数
「Gopeed 明明开着但没有 API」的根因。硬编码 9999 会直接扑空。

所以本模块的做法是：先读配置拿候选端口，再枚举该进程实际 LISTENING 的端口，
逐个 POST `initialize` 探测，谁能应答就是谁。不需要改任何文件就能连上。
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

IS_WIN = platform.system() == "Windows"
IS_MAC = platform.system() == "Darwin"

# 探到的端口会被写进这里，同一次会话里后续调用不必重复扫描
_ENDPOINT_CACHE: str | None = None

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}


# ---------------------------------------------------------------- 定位安装

def _candidate_dirs() -> list[Path]:
    """按「最可能 → 最不可能」排列的安装目录候选。"""
    home = Path.home()
    out: list[Path] = []

    # 1) 用户显式指定
    for env in ("GOPEED_HOME", "GOPEED_DIR", "GOPEED_PATH"):
        v = os.environ.get(env)
        if v:
            p = Path(v)
            out.append(p if p.suffix.lower() == ".exe" else p)

    if IS_WIN:
        local = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
        roaming = Path(os.environ.get("APPDATA", home / "AppData/Roaming"))
        out += [
            local / "Programs" / "gopeed",
            local / "Programs" / "Gopeed",
            local / "Gopeed",
            local / "gopeed",
            roaming / "gopeed",
            Path(r"C:\Program Files\Gopeed"),
            Path(r"C:\Program Files (x86)\Gopeed"),
            Path(r"D:\ai\gopeed"),
            Path(r"D:\Gopeed"),
            Path(r"D:\Program Files\Gopeed"),
            local / "Microsoft" / "WinGet" / "Links",
        ]
    elif IS_MAC:
        out += [
            Path("/Applications/Gopeed.app/Contents/MacOS"),
            Path("/Applications/Gopeed.app"),
            home / "Applications" / "Gopeed.app" / "Contents" / "MacOS",
        ]
    else:
        out += [
            Path("/opt/gopeed"),
            Path("/usr/local/bin"),
            Path("/usr/bin"),
            home / ".local" / "bin",
            home / "Applications",
        ]

    # 便携版 / scoop 常见落点
    out += [
        home / "scoop" / "apps" / "gopeed" / "current",
        home / "Downloads" / "gopeed",
        home / "Desktop" / "gopeed",
    ]
    return out


def _exe_names() -> list[str]:
    if IS_WIN:
        return ["gopeed.exe"]
    if IS_MAC:
        return ["Gopeed", "gopeed"]
    return ["gopeed"]


def _looks_like_home(p: Path) -> bool:
    """目录里得有 storage/ 或可执行文件，才算 Gopeed 的根目录。"""
    if not p.is_dir():
        return False
    if (p / "storage").is_dir():
        return True
    return any((p / n).is_file() for n in _exe_names())


def _normalize(p: Path) -> Path | None:
    """把任意命中路径收敛成「Gopeed 根目录」。"""
    p = p.expanduser()
    if p.is_file() and p.suffix.lower() == ".exe":
        return p.parent
    if p.is_file() and p.name.lower() in ("gopeed", "gopeed.exe"):
        # macOS .app 内的 MacOS/ 目录
        return p.parent
    if p.is_dir() and _looks_like_home(p):
        return p
    # .app 包
    if p.suffix == ".app" and p.is_dir():
        inner = p / "Contents" / "MacOS"
        if inner.is_dir():
            return inner
    return None


def _from_process() -> Path | None:
    """正在运行的 gopeed 进程 → 它的 exe 路径。这是最权威的来源。"""
    try:
        if IS_WIN:
            ps = (
                "Get-Process gopeed -ErrorAction SilentlyContinue | "
                "Select-Object -First 1 -ExpandProperty Path"
            )
            r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                               capture_output=True, text=True, timeout=15)
            line = (r.stdout or "").strip().splitlines()
            if line and line[0].strip():
                return Path(line[0].strip())
        else:
            r = subprocess.run(["pgrep", "-f", "gopeed"], capture_output=True, text=True)
            for pid in (r.stdout or "").split():
                link = Path(f"/proc/{pid}/exe")
                if link.exists():
                    return Path(os.readlink(link))
    except Exception:
        pass
    return None


def _from_registry() -> Path | None:
    """Windows 注册表卸载项里的 InstallLocation / DisplayIcon。"""
    if not IS_WIN:
        return None
    roots = [
        r"HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    script = (
        "$ErrorActionPreference='SilentlyContinue';"
        "foreach($r in @(" + ",".join(f"'{x}'" for x in roots) + ")){"
        " Get-ChildItem $r | ForEach-Object {"
        "  $p = Get-ItemProperty $_.PSPath;"
        "  if($p.DisplayName -match 'Gopeed'){"
        "   if($p.InstallLocation){$p.InstallLocation}"
        "   if($p.DisplayIcon){$p.DisplayIcon}"
        "  } } }"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                           capture_output=True, text=True, timeout=25)
        for line in (r.stdout or "").splitlines():
            s = line.strip().strip('"')
            if not s:
                continue
            # DisplayIcon 形如 "C:\...\gopeed.exe,0"
            s = s.split(",")[0]
            got = _normalize(Path(s))
            if got:
                return got
    except Exception:
        pass
    return None


def _from_path_env() -> Path | None:
    for n in _exe_names():
        hit = shutil.which(n)
        if hit:
            return _normalize(Path(hit))
    return None


def _shallow_scan(max_depth: int = 3) -> Path | None:
    """最后手段：在常见盘根上做浅层扫描。刻意限制深度，避免全盘 IO 风暴。"""
    roots: list[Path] = []
    if IS_WIN:
        for letter in "CDEFGH":
            d = Path(f"{letter}:\\")
            if d.exists():
                roots.append(d)
    else:
        roots += [Path.home(), Path("/opt"), Path("/usr/local")]

    names = {n.lower() for n in _exe_names()}
    skip = {"windows", "winsxs", "system32", "node_modules", ".git", "$recycle.bin",
            "programdata", "appdata", "temp", "cache"}

    def walk(p: Path, depth: int):
        if depth > max_depth:
            return None
        try:
            for child in p.iterdir():
                if not child.is_dir():
                    continue
                if child.name.lower() in skip:
                    continue
                if child.name.lower() in names:
                    return child
                if (child / "gopeed.exe").is_file():
                    return child
                got = walk(child, depth + 1)
                if got:
                    return got
        except (PermissionError, OSError):
            pass
        return None

    for r in roots:
        got = walk(r, 0)
        if got:
            return got
    return None


def locate() -> dict:
    """返回 Gopeed 的安装信息。找不到时 found=False，其余字段为空。

    {
      "found": bool, "home": str|None, "exe": str|None,
      "storage": str|None, "hive": str|None, "db": str|None,
      "source": "env|process|registry|known-path|PATH|scan|none"
    }
    """
    result = {"found": False, "home": None, "exe": None, "storage": None,
              "hive": None, "db": None, "source": "none"}

    probes = [
        ("process", _from_process),
        ("registry", _from_registry),
        ("PATH", _from_path_env),
    ]

    home: Path | None = None
    for name, fn in probes:
        try:
            p = fn()
        except Exception:
            p = None
        if p:
            home = _normalize(p) or p
            result["source"] = name
            break

    if home is None:
        for cand in _candidate_dirs():
            got = _normalize(cand)
            if got:
                home = got
                result["source"] = "known-path"
                break

    if home is None:
        got = _shallow_scan()
        if got:
            home = got
            result["source"] = "scan"

    if home is None:
        return result

    result["found"] = True
    result["home"] = str(home)
    for n in _exe_names():
        f = home / n
        if f.is_file():
            result["exe"] = str(f)
            break
    if not result["exe"] and IS_MAC:
        # .app 包的情况：exe 在 Contents/MacOS 下
        for n in ("Gopeed", "gopeed"):
            f = home / n
            if f.is_file():
                result["exe"] = str(f)
                break

    storage = home / "storage"
    result["storage"] = str(storage) if storage.is_dir() else None
    if storage.is_dir():
        hive = storage / "database.hive"
        db = storage / "gopeed.db"
        result["hive"] = str(hive) if hive.is_file() else None
        result["db"] = str(db) if db.is_file() else None
    return result


# ---------------------------------------------------------------- 运行状态

def pid_of() -> int | None:
    try:
        if IS_WIN:
            r = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq gopeed.exe", "/NH", "/FO", "CSV"],
                capture_output=True, text=True, errors="replace", timeout=15)
            for line in (r.stdout or "").splitlines():
                parts = [x.strip('"') for x in line.split(",")]
                if len(parts) >= 2 and parts[0].lower() == "gopeed.exe":
                    try:
                        return int(parts[1])
                    except ValueError:
                        continue
        else:
            r = subprocess.run(["pgrep", "-x", "gopeed"], capture_output=True, text=True)
            pids = (r.stdout or "").split()
            if pids:
                return int(pids[0])
    except Exception:
        pass
    return None


def is_running() -> bool:
    return pid_of() is not None


def start(exe: str | None = None, wait: float = 25.0) -> bool:
    """启动 Gopeed 并等它出现进程。返回是否已在运行。"""
    if is_running():
        return True
    info = locate()
    exe = exe or info.get("exe")
    if not exe:
        return False
    try:
        if IS_WIN:
            subprocess.Popen([exe], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        elif IS_MAC:
            subprocess.Popen(["open", "-a", "Gopeed"])
        else:
            subprocess.Popen([exe], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        return False
    t0 = time.time()
    while time.time() - t0 < wait:
        if is_running():
            return True
        time.sleep(0.5)
    return is_running()


def stop() -> bool:
    """关闭 Gopeed（用于「改完配置要重启才生效」的场景）。"""
    pid = pid_of()
    if not pid:
        return True
    try:
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                           capture_output=True, timeout=20)
        else:
            os.kill(pid, 15)
    except Exception:
        return False
    t0 = time.time()
    while time.time() - t0 < 15:
        if not is_running():
            return True
        time.sleep(0.4)
    return not is_running()


def listening_ports(pid: int | None = None) -> list[int]:
    """该进程（默认 gopeed）所有 LISTENING 的 TCP 端口，升序。"""
    pid = pid or pid_of()
    if not pid:
        return []
    ports: set[int] = set()
    try:
        if IS_WIN:
            r = subprocess.run(["netstat", "-ano", "-p", "tcp"],
                               capture_output=True, text=True, errors="replace", timeout=25)
            for line in (r.stdout or "").splitlines():
                parts = line.split()
                if len(parts) < 5 or parts[3].upper() != "LISTENING":
                    continue
                if parts[-1] != str(pid):
                    continue
                m = re.search(r":(\d+)$", parts[1])
                if m:
                    ports.add(int(m.group(1)))
        elif IS_MAC:
            r = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-a", "-p", str(pid)],
                               capture_output=True, text=True)
            for line in (r.stdout or "").splitlines():
                m = re.search(r":(\d+)\s+\(LISTEN\)", line)
                if m:
                    ports.add(int(m.group(1)))
        else:
            r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True)
            for line in (r.stdout or "").splitlines():
                if f"pid={pid}" not in line:
                    continue
                m = re.search(r":(\d+)\s", line)
                if m:
                    ports.add(int(m.group(1)))
    except Exception:
        pass
    return sorted(ports)


# ---------------------------------------------------------------- 读配置里的候选端口

def _configured_ports(info: dict) -> list[int]:
    """从 hive / gopeed.db 里抠出 address 的端口；`:0` 视为未知，丢弃。"""
    ports: list[int] = []
    for key in ("hive", "db"):
        p = info.get(key)
        if not p:
            continue
        try:
            raw = Path(p).read_bytes()
        except OSError:
            continue
        for m in re.finditer(rb"127\.0\.0\.1:(\d{1,5})", raw):
            n = int(m.group(1))
            if 0 < n < 65536:
                ports.append(n)
        for m in re.finditer(rb'"(?:address|addr)"\s*:\s*"([^"]+)"', raw):
            hit = re.search(rb":(\d{1,5})$", m.group(1))
            if hit:
                n = int(hit.group(1))
                if 0 < n < 65536:
                    ports.append(n)
    seen, out = set(), []
    for n in ports:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


# ---------------------------------------------------------------- RPC

def rpc(url: str, method: str, params: dict | None = None, rid: int = 1,
        timeout: float = 15.0) -> dict:
    body = json.dumps({"jsonrpc": "2.0", "id": rid, "method": method,
                       "params": params or {}}).encode()
    req = urllib.request.Request(url, data=body, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def probe(url: str, timeout: float = 2.0) -> dict | None:
    """能完成 initialize 握手就算命中。返回 serverInfo，否则 None。"""
    try:
        res = rpc(url, "initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "gopeed-skill", "version": "1.0"},
        }, timeout=timeout)
    except Exception:
        return None
    if "result" not in res:
        return None
    return res["result"].get("serverInfo") or {}


def discover(timeout: float = 2.0, force: bool = False) -> dict:
    """发现可用的 MCP 端点。

    返回 {"url": str|None, "port": int|None, "serverInfo": dict, "tried": [int]}

    顺序：缓存 → 配置端口 → 进程实际监听端口 → 9999 兜底。
    """
    global _ENDPOINT_CACHE
    if _ENDPOINT_CACHE and not force:
        si = probe(_ENDPOINT_CACHE, timeout)
        if si is not None:
            return {"url": _ENDPOINT_CACHE,
                    "port": int(_ENDPOINT_CACHE.rsplit(":", 1)[1].split("/")[0]),
                    "serverInfo": si, "tried": []}

    info = locate()
    cands: list[int] = []
    cands += _configured_ports(info)
    cands += listening_ports()
    cands += [9999]

    tried, seen = [], set()
    for port in cands:
        if port in seen:
            continue
        seen.add(port)
        tried.append(port)
        url = f"http://127.0.0.1:{port}/mcp"
        si = probe(url, timeout)
        if si is not None:
            _ENDPOINT_CACHE = url
            return {"url": url, "port": port, "serverInfo": si, "tried": tried}

    return {"url": None, "port": None, "serverInfo": {}, "tried": tried}


def endpoint(force: bool = False) -> str:
    """拿一个可用端点，拿不到就带着修复指引退出。"""
    d = discover(force=force)
    if d["url"]:
        return d["url"]
    raise SystemExit(
        "找不到 Gopeed 的 MCP 端点。\n"
        f"  已探测端口: {d['tried']}\n"
        "  按顺序检查：\n"
        "   1) Gopeed 没启动        → python scripts/gopeed_bootstrap.py\n"
        "   2) API/MCP 没在 GUI 打开 → python scripts/gopeed_enable_api.py --restart\n"
        "   3) 端口是随机 :0        → 上面两步会自动枚举真实端口，不用改文件\n"
    )


def call_tool(name: str, arguments: dict | None = None, url: str | None = None) -> dict | list:
    url = url or endpoint()
    res = rpc(url, "tools/call", {"name": name, "arguments": arguments or {}})
    if "error" in res:
        raise SystemExit(f"MCP 错误: {res['error']}")
    for part in res.get("result", {}).get("content", []):
        if part.get("type") == "text":
            txt = part["text"]
            try:
                return json.loads(txt)
            except json.JSONDecodeError:
                return {"_text": txt}
    return res.get("result", {})


def inner(data) -> dict:
    """拆掉外层 {"status": {...}}。

    实测 `get_task_status` 返回
    `{"status": {"status": "done", "downloaded": 29, ...}}` —— 外层 status 是
    对象，内层 status 才是字符串。所有读取都走这里，否则
    `f"{st:8}"` 会 `TypeError: unsupported format string passed to dict.__format__`。
    """
    if isinstance(data, dict) and isinstance(data.get("status"), dict):
        return data["status"]
    return data if isinstance(data, dict) else {}


def fmt_progress(d: dict) -> str:
    st = d.get("status", "?")
    done = d.get("downloaded", 0) or 0
    total = d.get("total", 0) or 0
    pct = (done / total * 100) if total else 0.0
    spd = d.get("speed", 0) or 0
    return (f"{str(st):8} {pct:5.1f}%  "
            f"{done / 1048576:9.1f}/{total / 1048576:9.1f} MiB  "
            f"{spd / 1048576:6.2f} MiB/s")


def task_name(t: dict) -> str:
    """任务名取 `inner(t)["name"]`。

    实测 `list_tasks` 返回的每个任务里 `meta` 是 `null`，
    名字在拆一层之后的 `name` 字段。写 `t["meta"]["name"]` 会
    `TypeError: 'NoneType' object is not subscriptable`。
    """
    d = inner(t)
    if d.get("name"):
        return str(d["name"])
    meta = t.get("meta")
    if isinstance(meta, dict) and meta.get("name"):
        return str(meta["name"])
    return ""


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
    with socket.socket() as s:
        s.settimeout(timeout)
        return s.connect_ex((host, port)) == 0


if __name__ == "__main__":
    print(json.dumps({"locate": locate(), "pid": pid_of(),
                      "listening": listening_ports(),
                      "discover": discover()}, ensure_ascii=False, indent=2))
