"""Gopeed MCP 的命令行客户端 —— 不给 curl 也能用，端点自动探测。

用法：
    python gopeed_dl.py check
    python gopeed_dl.py list [--status running,done]
    python gopeed_dl.py resolve <url>
    python gopeed_dl.py create <url> [--path DIR] [--name NAME] [--conn 16] [--sha256 HASH]
    python gopeed_dl.py status <task_id> [--raw]
    python gopeed_dl.py speed
    python gopeed_dl.py pause <task_id>
    python gopeed_dl.py resume <task_id>
    python gopeed_dl.py delete <task_id> [--force]
    python gopeed_dl.py wait <task_id> [--timeout 600] [--interval 3]

跟旧版的区别：端点不再硬编码 `127.0.0.1:9999`，而是通过 `gopeed_common`
先定位安装、再探出真实端口（Gopeed 的 API 端口可能是随机的）。

`create` 支持 `--sha256`，让 Gopeed 自己校验，坏分片会直接报错而不是静默写完。

## 返回值形状（实测，别猜）

`get_task_status` 返回
`{"status": {"status": "done", "downloaded": 29, "total": 29, "speed": 29,
  "files": [{"index":0,"downloaded":29,"size":29}], ...}}`

—— **外层 `status` 是对象，内层 `status` 才是字符串**。所有读取都走
`_inner()` 拆一层，否则 `f"{st:8}"` 会
`TypeError: unsupported format string passed to dict.__format__`。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gopeed_common as gc


def _endpoint() -> str:
    url = gc.endpoint()
    if not url:
        raise SystemExit(
            "Gopeed MCP 端点不可用。\n"
            "  先跑: python scripts/gopeed_bootstrap.py\n"
            "  它会自动定位安装、必要时启动、并把 API/MCP 打开。"
        )
    return url


def call(name: str, arguments: dict | None = None) -> dict | list:
    return gc.call_tool(name, arguments or {}, _endpoint())


_inner = gc.inner
_fmt_progress = gc.fmt_progress


# ---------------------------------------------------------------- 子命令


def cmd_check(_a) -> int:
    url = _endpoint()
    # 注意：gc.rpc 返回的是**完整 JSON-RPC 信封**，result 在里面一层
    init = (
        gc.rpc(
            url,
            "initialize",
            {
                "protocolVersion": gc.PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "gopeed-dl", "version": gc.version()},
            },
        )
        or {}
    ).get("result", {})
    info = init.get("serverInfo", {})
    tools = (gc.rpc(url, "tools/list") or {}).get("result", {}).get("tools", [])
    print(f"OK  {info.get('name')} {info.get('version')}  tools={len(tools)}")
    print(f"    端点 {url}")
    print("    " + ", ".join(t["name"] for t in tools))
    return 0


def cmd_list(a) -> int:
    args: dict = {}
    if a.status:
        args["status"] = a.status.split(",")
    data = call("list_tasks", args)
    tasks = data if isinstance(data, list) else (data.get("tasks") or [])
    if not tasks:
        print("没有任务")
        return 0
    for t in tasks:
        d = _inner(t) if isinstance(t.get("status"), dict) else t
        print(f"{gc.task_id(t) or '-'}  {_fmt_progress(d)}  {gc.task_name(t)}")
    return 0


def cmd_resolve(a) -> int:
    data = call("resolve_task", {"req": {"url": a.url}})
    print(json.dumps(data, ensure_ascii=False, indent=2)[:6000])
    return 0


def cmd_create(a) -> int:
    opts: dict = {}
    if a.path:
        opts["path"] = a.path
    if a.name:
        opts["name"] = a.name
    if a.select:
        # 只下指定的文件（索引来自 resolve 的 files[].index）。
        # 种子/磁力里塞了样片、字幕、NFO 时用它挑。
        try:
            opts["selectFiles"] = [int(x) for x in a.select.split(",") if x.strip()]
        except ValueError:
            print("--select 只接受逗号分隔的整数索引，例如 --select 0,2,5", file=sys.stderr)
            return 1
    extra: dict = {}
    if a.conn:
        extra["connections"] = a.conn
    if a.sha256:
        extra["checksum"] = {"algorithm": "sha256", "expected": a.sha256}
    if extra:
        opts["extra"] = extra
    args: dict = {"req": {"url": a.url}}
    if opts:
        args["opts"] = opts
    data = call("create_task", args)
    print(json.dumps(data, ensure_ascii=False, indent=2)[:2000])
    # schema 拒绝时返回 {"_text": "validating ..."}，没有 id。
    # 旧版照样 exit 0，脚本化调用（CI / 批量）会以为建成功了。
    if gc.is_error_result(data):
        print("\n建任务被拒绝（见上面的 _text）。检查 opts 里有没有多余字段。", file=sys.stderr)
        return 1
    tid = gc.task_id(data)
    if tid:
        print(f"\n任务 id: {tid}")
    return 0


def cmd_status(a) -> int:
    data = call("get_task_status", {"id": a.id})
    d = _inner(data)
    print(_fmt_progress(d))
    for f in d.get("files", []):
        print(f"  [{f.get('index')}] {f.get('downloaded')}/{f.get('size')}")
    if a.raw:
        print(json.dumps(data, ensure_ascii=False, indent=2)[:4000])
    return 0


def cmd_speed(_a) -> int:
    print(json.dumps(call("get_download_speed"), ensure_ascii=False, indent=2))
    return 0


def cmd_pause(a) -> int:
    print(json.dumps(call("pause_task", {"id": a.id}), ensure_ascii=False)[:500])
    return 0


def cmd_resume(a) -> int:
    print(json.dumps(call("continue_task", {"id": a.id}), ensure_ascii=False)[:500])
    return 0


def cmd_delete(a) -> int:
    print(json.dumps(call("delete_task", {"id": a.id, "force": a.force}), ensure_ascii=False)[:500])
    return 0


def cmd_wait(a) -> int:
    t0 = time.time()
    last = ""
    while time.time() - t0 < a.timeout:
        d = _inner(call("get_task_status", {"id": a.id}))
        line = _fmt_progress(d)
        if line != last:
            print(f"[{time.time() - t0:6.1f}s] {line}", flush=True)
            last = line
        st = d.get("status")
        if st in ("done", "error"):
            print(f"\n结束: {st}")
            return 0 if st == "done" else 1
        time.sleep(a.interval)
    print(f"\n超时 {a.timeout}s，任务仍在跑")
    return 2


def main() -> int:
    p = argparse.ArgumentParser(prog="gopeed_dl")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check").set_defaults(fn=cmd_check)

    lp = sub.add_parser("list")
    lp.add_argument("--status", help="逗号分隔: ready,running,pause,wait,error,done")
    lp.set_defaults(fn=cmd_list)

    rp = sub.add_parser("resolve")
    rp.add_argument("url")
    rp.set_defaults(fn=cmd_resolve)

    cp = sub.add_parser("create")
    cp.add_argument("url")
    cp.add_argument("--path")
    cp.add_argument("--name")
    cp.add_argument("--conn", type=int, default=16)
    cp.add_argument("--sha256")
    cp.add_argument(
        "--select",
        metavar="0,2,5",
        help="只下这些文件索引（来自 resolve 的 files[].index），种子/磁力选集用",
    )
    cp.set_defaults(fn=cmd_create)

    sp = sub.add_parser("status")
    sp.add_argument("id")
    sp.add_argument("--raw", action="store_true")
    sp.set_defaults(fn=cmd_status)

    sub.add_parser("speed").set_defaults(fn=cmd_speed)

    pp = sub.add_parser("pause")
    pp.add_argument("id")
    pp.set_defaults(fn=cmd_pause)

    up = sub.add_parser("resume")
    up.add_argument("id")
    up.set_defaults(fn=cmd_resume)

    dp = sub.add_parser("delete")
    dp.add_argument("id")
    dp.add_argument("--force", action="store_true")
    dp.set_defaults(fn=cmd_delete)

    wp = sub.add_parser("wait")
    wp.add_argument("id")
    wp.add_argument("--timeout", type=int, default=600)
    wp.add_argument("--interval", type=float, default=3.0)
    wp.set_defaults(fn=cmd_wait)

    a = p.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
