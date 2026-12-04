"""一条命令把 Gopeed 从「不知道在哪」带到「MCP 可调用」。

用法：
    python gopeed_bootstrap.py              # 自动定位 → 启动 → 探测 → 打印下一步
    python gopeed_bootstrap.py --json       # 机器可读
    python gopeed_bootstrap.py --no-start   # 只诊断，不启动进程
    python gopeed_bootstrap.py --exe "D:\\Tools\\gopeed"        # 用户给了路径，直接接上
    python gopeed_bootstrap.py --assume-not-installed           # 用户已确认没装，给安装指引

退出码：
    0  端点可用，可以开始下载
    2  Gopeed 已找到但 MCP 没开（需要跑 gopeed_enable_api.py）
    3  六级回退全落空 —— 默认**先问用户装在哪 / 从哪下的**（ASK_HINT），
       拿到路径用 --exe 重跑即可；用户明说没装才给安装指引（--assume-not-installed）
    4  找到了、在跑，但所有端口都不应答（配置被改坏 / 被防火墙拦）

## 设计原则

**先自动定位，找不到才问人；问的是「装在哪」，不是「要不要装」。**
定位来源按可信度排序：
环境变量 → 运行中的进程 → Windows 注册表 → PATH → 常见安装路径 → 浅层扫描。
六级全落空时，用户很可能只是装在非常规目录（U 盘、绿色版、别的盘），
这时最有用的信息是他手上的那个路径或下载地址，而不是一句「要不要装」。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gopeed_common as gc

ASK_HINT = """
自动定位没找到 Gopeed。**先问用户一句，别急着让他装**：

    你的 Gopeed 装在哪个目录？或者你是从哪个地址下载的？
    把那个路径 / 链接发我，我直接接上去。

用户给出的三种回答，对应三种接法：

| 用户给的东西 | 接法 |
|---|---|
| 安装目录，如 D:\\Tools\\gopeed | `--exe "D:\\Tools\\gopeed"`（传目录也行，脚本自己找 exe） |
| 可执行文件全路径 | `--exe "D:\\Tools\\gopeed\\gopeed.exe"` |
| 下载页链接 / 网盘链接 | 先照链接下下来，解压后用上面的 `--exe` 指过去 |

拿到路径后立刻跑：

    python scripts/gopeed_bootstrap.py --exe "<用户给的路径>"

成功就长期记住，下次不用再问：

    setx GOPEED_HOME "<安装目录>"          # Windows，重开终端生效
    export GOPEED_HOME="<安装目录>"         # macOS / Linux

只有用户明确说「我没装 / 你帮我装」时，才给下面的安装选项。
""".strip()

DOWNLOAD_HINT = """
这台机器上确实没有 Gopeed。两条路：

A. 用户手上有安装包 / 已经下过 —— 让他给路径，用 --exe 接上
      python scripts/gopeed_bootstrap.py --exe "<安装目录或 gopeed.exe>"

B. 让用户装一个（这是唯一该主动提安装的场景）

   1) 便携版（推荐，无需安装、无需管理员）
      https://github.com/GopeedLab/gopeed/releases/latest
      下 gopeed-v*-windows-amd64.zip → 解压到 D:\\ai\\gopeed
      然后：python scripts/gopeed_bootstrap.py --exe "D:\\ai\\gopeed"

   2) 包管理器
      winget install GopeedLab.Gopeed
      scoop install gopeed

   3) macOS
      brew install --cask gopeed

装好之后重跑本脚本，它会自动认出来。
""".strip()


def report(info: dict, running: bool, pid: int | None, disc: dict) -> dict:
    return {
        "located": info,
        "running": running,
        "pid": pid,
        "listeningPorts": gc.listening_ports(pid) if running else [],
        "endpoint": disc.get("url"),
        "port": disc.get("port"),
        "serverInfo": disc.get("serverInfo"),
        "triedPorts": disc.get("tried"),
    }


def _apply_exe_arg(info: dict, exe: str) -> dict:
    """`--exe` 既接受可执行文件，也接受安装目录。

    用户手上通常只有「我装在 D:\\Tools\\gopeed」这个信息，逼他补上
    `\\gopeed.exe` 是多余摩擦；而传目录时旧代码直接判 `is_file()` 失败，
    静默退回自动探测，看起来像 `--exe` 没生效。
    """
    p = Path(exe).expanduser()
    if p.is_dir():
        for n in gc._exe_names():
            cand = p / n
            if cand.is_file():
                p = cand
                break
    if not p.is_file():
        return info

    home = p.parent
    info.update(
        {
            "found": True,
            "home": str(home),
            "exe": str(p),
            "storage": str(home / "storage") if (home / "storage").is_dir() else None,
            "source": "cli-arg",
        }
    )
    if info["storage"]:
        hive = home / "storage" / "database.hive"
        db = home / "storage" / "gopeed.db"
        info["hive"] = str(hive) if hive.is_file() else None
        info["db"] = str(db) if db.is_file() else None
    return info


def _auto_enable(info: dict, args) -> bool:
    """进程内直接开 API/MCP，不 subprocess 另一个脚本。

    旧版只打印「请跑 gopeed_enable_api.py --restart」，多一步人工。
    这里直接复用同一套 REST 逻辑：开开关 → 必要时重启 → 重新探测。
    """
    import urllib.error
    import urllib.request

    port = args.port

    def base_candidates() -> list[str]:
        out = [f"http://127.0.0.1:{p}" for p in gc.listening_ports()]
        out.append(f"http://127.0.0.1:{port}")
        return out

    def reachable() -> str | None:
        for b in base_candidates():
            try:
                with urllib.request.urlopen(b + "/api/v1/info", timeout=2) as r:
                    if r.status == 200:
                        return b
            except (urllib.error.URLError, OSError):
                continue
        return None

    base = reachable()
    if base:
        try:
            with urllib.request.urlopen(base + "/api/v1/config", timeout=8) as r:
                cfg = json.loads(r.read().decode("utf-8"))["data"]
            cur = cfg.get("api") or {}
            merged = {
                **cur,
                "enable": True,
                "mcpEnable": True,
                "network": "tcp",
                "address": f"127.0.0.1:{port}",
            }
            merged.setdefault("token", "")
            cfg["api"] = merged
            req = urllib.request.Request(
                base + "/api/v1/config",
                data=json.dumps(cfg, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="PUT",
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, KeyError, ValueError):
            base = None

    # 文件层兜底：REST 完全不通时至少把端口固定下来，重启后才可能起来
    if not base:
        try:
            import gopeed_enable_api as ea

            if info.get("hive"):
                ea._patch_hive(Path(info["hive"]), port)
            if info.get("db"):
                ea._patch_db(Path(info["db"]), port)
        except (ImportError, OSError, RuntimeError):
            pass

    # 配置写入后必须重启才重建监听
    gc.stop()
    time.sleep(1.5)
    if not gc.start(info.get("exe"), wait=30):
        return False
    time.sleep(2.0)
    return bool(gc.discover(force=True)["url"])


def main() -> int:
    ap = argparse.ArgumentParser(prog="gopeed_bootstrap")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-start", action="store_true", help="只诊断，不拉起进程")
    ap.add_argument("--exe", help="gopeed 可执行文件**或安装目录**")
    ap.add_argument("--wait", type=float, default=25.0, help="等启动的秒数")
    ap.add_argument(
        "--auto-enable",
        action="store_true",
        help="端点不可用时自动开 API/MCP 并重启（默认只给指引）",
    )
    ap.add_argument("--port", type=int, default=9999, help="--auto-enable 时用的端口")
    ap.add_argument(
        "--assume-not-installed",
        action="store_true",
        help="用户已确认「我没装」，直接给安装指引（默认是先问路径）",
    )
    ap.add_argument("--version", action="version", version=f"gopeed-skill {gc.version()}")
    args = ap.parse_args()

    say = (lambda *a: None) if args.json else print

    # ---- 1. 定位
    info = gc.locate()
    if args.exe:
        info = _apply_exe_arg(info, args.exe)
        if info["source"] != "cli-arg":
            say(f"[warn] --exe 指向的路径不是 Gopeed：{args.exe}（继续用自动探测结果）")

    if not info["found"]:
        # 找不到 ≠ 没装。先问用户装在哪 / 从哪下的，拿到路径用 --exe 接上；
        # 只有用户明说「我没装」才给安装指引。
        hint = DOWNLOAD_HINT if args.assume_not_installed else ASK_HINT
        if args.json:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "reason": "not-installed" if args.assume_not_installed else "need-path",
                        "ask": None if args.assume_not_installed else ASK_HINT,
                        "hint": hint,
                        "retry": 'python scripts/gopeed_bootstrap.py --exe "<用户给的路径>"',
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print(hint)
        return 3

    say(f"安装目录 : {info['home']}   (来源: {info['source']})")
    say(f"可执行   : {info['exe'] or '未找到'}")
    say(f"配置库   : hive={info['hive'] or '-'}  db={info['db'] or '-'}")

    # ---- 2. 启动
    running = gc.is_running()
    if not running and not args.no_start:
        say("进程未运行，正在启动 …")
        ok = gc.start(info.get("exe"), wait=args.wait)
        running = gc.is_running()
        if not ok:
            if args.json:
                print(
                    json.dumps(
                        {"ok": False, "reason": "start-failed", "located": info}, ensure_ascii=False
                    )
                )
            else:
                print("启动失败。手动打开一次 Gopeed，再重跑本脚本。")
            return 4
        time.sleep(1.5)  # 让监听 socket 就绪
        say("已启动。")

    pid = gc.pid_of()
    say(f"进程     : {'运行中 pid=' + str(pid) if running else '未运行'}")

    if not running:
        if args.json:
            print(
                json.dumps(
                    {"ok": False, "reason": "not-running", "located": info}, ensure_ascii=False
                )
            )
        else:
            print("\n未运行且要求不启动。手动打开 Gopeed 后重跑。")
        return 4

    # ---- 3. 发现端点
    disc = gc.discover(force=True)
    ports = gc.listening_ports(pid)
    say(f"监听端口 : {ports or '无'}")

    if disc["url"]:
        si = disc["serverInfo"]
        say(f"MCP      : {disc['url']}   {si.get('name')} {si.get('version')}")
        say("\n可用。下一步：")
        say('  python scripts/gopeed_dl.py create "<URL>" --path "D:\\Downloads"')
        if args.json:
            print(json.dumps({"ok": True, **report(info, running, pid, disc)}, ensure_ascii=False))
        return 0

    # ---- 4. 在跑但没端点：区分「没开 API」和「开了但端口不通」
    say(f"探测过端口 {disc['tried']}，都不应答。")

    # 4a. 先试自动开启 —— 用户要的是「自己开起来」，不是「告诉我怎么开」
    if args.auto_enable:
        say("自动开启 API/MCP …")
        if _auto_enable(info, args):
            disc = gc.discover(force=True)
            if disc["url"]:
                si = disc["serverInfo"]
                say(f"MCP      : {disc['url']}   {si.get('name')} {si.get('version')}")
                say("\n可用。下一步：")
                say('  python scripts/gopeed_dl.py create "<URL>" --path "D:\\Downloads"')
                if args.json:
                    print(
                        json.dumps(
                            {"ok": True, **report(info, gc.is_running(), gc.pid_of(), disc)},
                            ensure_ascii=False,
                        )
                    )
                return 0
        say("自动开启没成功，退回手工指引。")

    if not ports:
        say("\nGopeed 进程活着但一个端口都没监听 —— API/MCP 没启用。")
        say("自动开启：")
        say("  python scripts/gopeed_enable_api.py --restart")
        say("或一条命令搞定：")
        say("  python scripts/gopeed_bootstrap.py --auto-enable")
        rc = 2
    else:
        say(f"\n有监听端口 {ports}，但 /mcp 不应答。可能是：")
        say("  · mcpEnable=false（只开了 REST API 没开 MCP）")
        say("  · 端口被防火墙拦")
        say("先试：python scripts/gopeed_enable_api.py --restart --force-port")
        rc = 4

    if args.json:
        print(
            json.dumps(
                {"ok": False, "reason": "no-endpoint", **report(info, running, pid, disc)},
                ensure_ascii=False,
            )
        )
    return rc


if __name__ == "__main__":
    sys.exit(main())
