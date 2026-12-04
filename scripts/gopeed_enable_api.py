"""把 Gopeed 的 API + MCP 打开，并把监听地址固定下来。

用法：
    python gopeed_enable_api.py                  # 打开 API/MCP（默认 127.0.0.1:9999）
    python gopeed_enable_api.py --port 9999
    python gopeed_enable_api.py --restart        # 改完重启进程让配置彻底生效
    python gopeed_enable_api.py --show           # 只看当前配置，不改
    python gopeed_enable_api.py --off            # 关掉（排查用）

## 走的是 REST，不是改文件

Gopeed 有 `PUT /api/v1/config`，返回 `{"code":0}`。用它改 `api` 字段
是官方路径，会由 Gopeed 自己落盘并重建监听，比手工改 `database.hive`
的二进制长度前缀安全得多（那个 hive 是 4 字节小端长度前缀的私有格式，
写错一个字节 Gopeed 就起不来）。

只有在 **REST 本身连不上** 时（API 完全没开、端口随机），才会退回到
hive/db 文件层面的修补，并强制先备份。

## api 字段形状（实测）

    "api": {
      "enable": true,        # REST API 总开关
      "mcpEnable": true,     # MCP 子开关，必须单独开
      "network": "tcp",
      "address": "127.0.0.1:9999",
      "token": ""            # 空 = 回环请求免鉴权
    }

`enable: true` 但 `mcpEnable: false` 是常见坑：REST 通、`/mcp` 404。
两个都得 true。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gopeed_common as gc  # noqa: E402

DEFAULT_PORT = 9999


# ---------------------------------------------------------------- REST 层

def _rest_base() -> str | None:
    """找一个 REST 能应答的 base。端点可能来自随机端口。"""
    d = gc.discover()
    if d["port"]:
        return f"http://127.0.0.1:{d['port']}"
    # MCP 没开时 discover 会失败，但 REST 可能开着 —— 再按监听端口试 /api/v1/info
    info = gc.locate()
    cands = gc.configured_ports(info) + gc.listening_ports() + [DEFAULT_PORT]
    seen = set()
    for port in cands:
        if port in seen:
            continue
        seen.add(port)
        base = f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(base + "/api/v1/info", timeout=2) as r:
                if r.status == 200:
                    return base
        except (urllib.error.URLError, OSError):
            continue
    return None


def port_taken(port: int, exclude_self: bool = True) -> bool:
    """目标端口是否已被**别的**进程占用。

    把 `address` 改成别人在用的端口，Gopeed 重启后监听会直接失败，
    整个 API 就彻底不见了 —— 比不改还糟。所以写配置前先探一下。
    """
    if not gc.port_open(port):
        return False
    if exclude_self:
        # 已经是我们自己的端口（Gopeed 正监听）就不算冲突
        d = gc.discover()
        if d["port"] == port:
            return False
    return True


def rest_get_config(base: str) -> dict:
    with urllib.request.urlopen(base + "/api/v1/config", timeout=8) as r:
        payload = json.loads(r.read().decode("utf-8"))
    if payload.get("code") != 0:
        raise RuntimeError(f"读取配置失败: {payload}")
    return payload["data"]


def rest_put_config(base: str, cfg: dict) -> None:
    body = json.dumps(cfg, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(base + "/api/v1/config", data=body,
                                 headers={"Content-Type": "application/json"},
                                 method="PUT")
    with urllib.request.urlopen(req, timeout=15) as r:
        payload = json.loads(r.read().decode("utf-8"))
    if payload.get("code") != 0:
        raise RuntimeError(f"写入配置失败: {payload}")


# ---------------------------------------------------------------- 文件层（兜底）

def _patch_hive(hive: Path, port: int) -> str:
    """改 database.hive 里的 startConfig.address。返回说明文字。

    hive 记录格式（实测）：
        51 00 00 00          文件头
        01 0b "startConfig"  01=有值, 0b=key 长度, key
        04                   04=字符串类型
        37 00 00 00          值长度，4 字节小端
        {...json...}         值
    替换值时必须同步改 4 字节小端长度前缀。
    """
    buf = bytearray(hive.read_bytes())
    key = b"startConfig"
    needle = bytes([0x01, len(key)]) + key + bytes([0x04])
    i = bytes(buf).find(needle)
    if i < 0:
        raise RuntimeError("hive 里找不到 startConfig 记录")
    len_off = i + len(needle)
    (vlen,) = struct.unpack_from("<I", buf, len_off)
    val_off = len_off + 4
    old = bytes(buf[val_off:val_off + vlen]).decode("utf-8", "replace")

    try:
        obj = json.loads(old)
    except json.JSONDecodeError:
        raise RuntimeError(f"startConfig 不是合法 JSON: {old[:120]}")

    obj["network"] = "tcp"
    obj["address"] = f"127.0.0.1:{port}"
    obj.setdefault("apiToken", "")
    new = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    nb = new.encode("utf-8")

    if old == new:
        return f"hive 已是 127.0.0.1:{port}，跳过"

    backup = hive.with_suffix(".hive.bak")
    shutil.copy2(hive, backup)
    buf[len_off:len_off + 4] = struct.pack("<I", len(nb))
    # 长度变了就得重建，不能原地覆盖
    patched = bytes(buf[:val_off]) + nb + bytes(buf[val_off + vlen:])
    hive.write_bytes(patched)
    return f"hive 已改为 {new}（备份 {backup.name}）"


def _patch_db(db: Path, port: int) -> str:
    """改 gopeed.db 里 settings 记录的 api.address。

    这个文件不是 SQLite（`file is not a database`），是 bbolt。做法是在
    原始字节里做等长/变长替换：先定位 `"api":{"enable":...,"address":"..."`，
    只替换 address 的字符串内容。bbolt 的页内元素长度若变化会破坏结构，
    所以这里只做**等长替换**（把 :0 或别的端口改成同样位数的端口）。
    改不了就返回提示，交给 REST 层处理。
    """
    raw = db.read_bytes()
    m = re.search(rb'"api":\{"enable":(true|false),"mcpEnable":(true|false),'
                  rb'"network":"tcp","address":"127\.0\.0\.1:(\d{1,5})",'
                  rb'"token":"([^"]*)"\}', raw)
    if not m:
        return "gopeed.db 里没找到可解析的 api 段，跳过（REST 层已处理）"

    cur_port = m.group(3).decode()
    new_addr = f"127.0.0.1:{port}"
    old_addr = f"127.0.0.1:{cur_port}"
    if old_addr == new_addr:
        return f"gopeed.db 已是 {new_addr}，跳过"
    if len(new_addr) != len(old_addr):
        return (f"gopeed.db 端口位数不同（{old_addr} → {new_addr}），"
                "bbolt 页长会被破坏，跳过；靠 REST 层写入即可")

    backup = db.with_suffix(".db.bak")
    if not backup.exists():
        shutil.copy2(db, backup)
    db.write_bytes(raw.replace(old_addr.encode(), new_addr.encode(), 1))
    return f"gopeed.db 已改为 {new_addr}（备份 {backup.name}）"


# ---------------------------------------------------------------- 主流程

def main() -> int:
    ap = argparse.ArgumentParser(prog="gopeed_enable_api")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--restart", action="store_true", help="改完重启 Gopeed 进程")
    ap.add_argument("--show", action="store_true", help="只显示当前配置")
    ap.add_argument("--off", action="store_true", help="关闭 API/MCP")
    ap.add_argument("--force-port", action="store_true",
                    help="REST 不可达时也强行改文件端口")
    args = ap.parse_args()

    info = gc.locate()
    if not info["found"]:
        print("找不到 Gopeed 安装。先跑：python scripts/gopeed_bootstrap.py")
        return 3

    base = _rest_base()

    # ---- --show
    if args.show:
        if base:
            cfg = rest_get_config(base)
            print(json.dumps(cfg.get("api"), ensure_ascii=False, indent=2))
            print(f"\nbase: {base}")
        else:
            print("REST 不可达，改从配置文件读（只读，不修改）。")
            for key in ("hive", "db"):
                p = info.get(key)
                if not p:
                    continue
                try:
                    raw = Path(p).read_bytes()[:8 << 20]
                except OSError as e:
                    print(f"· {key}: 读取失败 {e}")
                    continue
                m = re.search(rb'"api":\{[^}]*\}', raw)
                if m:
                    print(f"· {key}: {m.group(0).decode('utf-8', 'replace')}")
                else:
                    print(f"· {key}: 没找到 api 段")
        print(f"\nmcp 端点: {'可用' if gc.discover()['url'] else '不可用'}")
        return 0

    want_enable = not args.off
    # 注意：**不要**在这里写死 token=""。用户的 api.token 是他自己设的
    # 访问凭据，覆盖成空等于把鉴权关掉，是实打实的安全退化。token 只在
    # 首次创建（原本就没有）时补空串。
    target = {
        "enable": want_enable,
        "mcpEnable": want_enable,
        "network": "tcp",
        "address": f"127.0.0.1:{args.port}",
    }

    # ---- 端口冲突预检：改成别人占用的端口会让 Gopeed 重启后监听失败
    if want_enable and port_taken(args.port):
        print(f"端口 {args.port} 已被其它进程占用，改过去会导致 Gopeed 起不来。")
        print("换一个：python scripts/gopeed_enable_api.py --port 19999 --restart")
        return 5

    # ---- 路线 A：REST 可写（首选）
    if base:
        print(f"REST 可达: {base}")
        cfg = rest_get_config(base)
        cur = cfg.get("api") or {}
        print(f"当前 api: {json.dumps(cur, ensure_ascii=False)}")

        changed = any(cur.get(k) != v for k, v in target.items())
        if not changed:
            print("配置已是目标状态，无需修改。")
        else:
            merged = {**cur, **target}
            merged.setdefault("token", "")
            cfg["api"] = merged
            try:
                rest_put_config(base, cfg)
                print(f"已写入: {json.dumps(cfg['api'], ensure_ascii=False)}")
            except (urllib.error.URLError, OSError, RuntimeError) as e:
                print(f"写入失败: {e}")
                return 4

            # 写回后确认
            time.sleep(0.8)
            try:
                after = rest_get_config(base).get("api") or {}
                print(f"确认 api: {json.dumps(after, ensure_ascii=False)}")
            except (urllib.error.URLError, OSError, RuntimeError):
                print("（写后重读失败，端口可能已切换）")

    # ---- 路线 B：REST 不可达 → 改文件
    else:
        print("REST 不可达（API 完全没开或端口随机），走文件层修补。")
        print("文件层只能修端口，把服务真正打开仍然要 GUI 或 --force-port 后重启。")
        if info.get("hive"):
            try:
                print("· " + _patch_hive(Path(info["hive"]), args.port))
            except (OSError, RuntimeError) as e:
                print(f"· hive 修补失败: {e}")
        if info.get("db"):
            try:
                print("· " + _patch_db(Path(info["db"]), args.port))
            except (OSError, RuntimeError) as e:
                print(f"· db 修补失败: {e}")

    # ---- 重启让配置生效
    if args.restart:
        print("\n重启 Gopeed …")
        gc.stop()
        time.sleep(1.5)
        if not gc.start(info.get("exe"), wait=30):
            print("重启失败，手动打开一次 Gopeed。")
            return 4
        time.sleep(2.0)

    # ---- 终局探测
    print()
    d = gc.discover(force=True)
    if d["url"]:
        si = d["serverInfo"]
        print(f"OK  MCP 可用: {d['url']}  {si.get('name')} {si.get('version')}")
        return 0

    print(f"仍然没有 MCP 端点（试过 {d['tried']}）。")
    print("可能原因：")
    print("  · 配置写入后没重启 → 加 --restart 再跑一次")
    print("  · Gopeed 版本不支持 MCP → 需要 2.0.0 以上")
    print("  · 端口被占用 → 换 --port 19999")
    return 4


if __name__ == "__main__":
    sys.exit(main())
