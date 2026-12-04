"""一条命令把 Gopeed 从「不知道在哪」带到「MCP 可调用」。

用法：
    python gopeed_bootstrap.py              # 自动定位 → 启动 → 探测 → 打印下一步
    python gopeed_bootstrap.py --json       # 机器可读
    python gopeed_bootstrap.py --no-start   # 只诊断，不启动进程

退出码：
    0  端点可用，可以开始下载
    2  Gopeed 已找到但 MCP 没开（需要跑 gopeed_enable_api.py）
    3  找不到 Gopeed 安装（需要用户下载，见下方 DOWNLOAD_HINT）
    4  找到了、在跑，但所有端口都不应答（配置被改坏 / 被防火墙拦）

## 设计原则

**先自动定位，找不到才问人。** 定位来源按可信度排序：
运行中的进程 → Windows 注册表 → PATH → 常见安装路径 → 浅层扫描。
只有全部落空才输出下载指引，不会一上来就让用户装东西。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gopeed_common as gc  # noqa: E402

DOWNLOAD_HINT = """
找不到本机的 Gopeed 安装。三个选择，按顺序试：

1) 便携版（推荐，无需安装）
   https://github.com/GopeedLab/gopeed/releases/latest
   下载 gopeed-v*-windows-amd64.zip，解压到任意目录，
   然后设置环境变量指向它：
       setx GOPEED_HOME "D:\\Tools\\gopeed"
   或直接重跑：
       python scripts/gopeed_bootstrap.py --exe "D:\\Tools\\gopeed\\gopeed.exe"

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


def main() -> int:
    ap = argparse.ArgumentParser(prog="gopeed_bootstrap")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-start", action="store_true", help="只诊断，不拉起进程")
    ap.add_argument("--exe", help="直接指定 gopeed 可执行文件路径")
    ap.add_argument("--wait", type=float, default=25.0, help="等启动的秒数")
    args = ap.parse_args()

    say = (lambda *a: None) if args.json else print

    # ---- 1. 定位
    info = gc.locate()
    if args.exe:
        p = Path(args.exe).expanduser()
        if p.is_file():
            home = p.parent
            info.update({
                "found": True, "home": str(home), "exe": str(p),
                "storage": str(home / "storage") if (home / "storage").is_dir() else None,
                "source": "cli-arg",
            })
            if info["storage"]:
                hive = home / "storage" / "database.hive"
                db = home / "storage" / "gopeed.db"
                info["hive"] = str(hive) if hive.is_file() else None
                info["db"] = str(db) if db.is_file() else None

    if not info["found"]:
        if args.json:
            print(json.dumps({"ok": False, "reason": "not-installed"}, ensure_ascii=False))
        else:
            print(DOWNLOAD_HINT)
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
                print(json.dumps({"ok": False, "reason": "start-failed",
                                  "located": info}, ensure_ascii=False))
            else:
                print("启动失败。手动打开一次 Gopeed，再重跑本脚本。")
            return 4
        time.sleep(1.5)  # 让监听 socket 就绪
        say("已启动。")

    pid = gc.pid_of()
    say(f"进程     : {'运行中 pid=' + str(pid) if running else '未运行'}")

    if not running:
        if args.json:
            print(json.dumps({"ok": False, "reason": "not-running", "located": info},
                             ensure_ascii=False))
        else:
            print("\n未运行且要求不启动。手动打开 Gopeed 后重跑。")
        return 4

    # ---- 3. 发现端点
    disc = gc.discover(force=True)
    ports = gc.listening_ports(pid)
    say(f"监听端口 : {ports or '无'}")

    if disc["url"]:
        si = disc["serverInfo"]
        say(f"MCP      : {disc['url']}   "
            f"{si.get('name')} {si.get('version')}")
        say("\n可用。下一步：")
        say('  python scripts/gopeed_dl.py create "<URL>" --path "D:\\Downloads"')
        if args.json:
            print(json.dumps({"ok": True, **report(info, running, pid, disc)},
                             ensure_ascii=False))
        return 0

    # ---- 4. 在跑但没端点：区分「没开 API」和「开了但端口不通」
    say(f"探测过端口 {disc['tried']}，都不应答。")
    if not ports:
        say("\nGopeed 进程活着但一个端口都没监听 —— API/MCP 没启用。")
        say("自动开启：")
        say("  python scripts/gopeed_enable_api.py --restart")
        rc = 2
    else:
        say(f"\n有监听端口 {ports}，但 /mcp 不应答。可能是：")
        say("  · mcpEnable=false（只开了 REST API 没开 MCP）")
        say("  · 端口被防火墙拦")
        say("先试：python scripts/gopeed_enable_api.py --restart --force-port")
        rc = 4

    if args.json:
        print(json.dumps({"ok": False, "reason": "no-endpoint",
                          **report(info, running, pid, disc)}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
