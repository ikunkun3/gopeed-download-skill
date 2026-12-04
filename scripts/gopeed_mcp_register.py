"""把 Gopeed 的 MCP 端点注册进各种 MCP 客户端，不用手写配置。

用法：
    python gopeed_mcp_register.py --detect
    python gopeed_mcp_register.py --target dsh          # DeepSeek Harness
    python gopeed_mcp_register.py --target claude-code
    python gopeed_mcp_register.py --target claude-desktop
    python gopeed_mcp_register.py --target cursor
    python gopeed_mcp_register.py --target vscode
    python gopeed_mcp_register.py --target all
    python gopeed_mcp_register.py --target dsh --dry-run
    python gopeed_mcp_register.py --target dsh --remove

## 为什么要单独一个脚本

每个客户端存 MCP 的位置和字段名都不一样，而且很多是「已存在就追加」的
结构，手写容易把用户原有配置覆盖掉。这里统一做三件事：

1. 先探测真实端点（端口可能是随机的），写进去的是**当前可用地址**；
2. 写入前备份，写入时只动 gopeed 这一条，其它条目原样保留；
3. 幂等 —— 同一条已存在就更新，不会重复插入。

## 各客户端落点（实测）

| target          | 文件                                              | 结构 |
|-----------------|---------------------------------------------------|------|
| dsh             | ~/.dsh/profiles/desktop/cordis.patch.yml          | YAML `- insert:` 列表，元素 id=mcp-gopeed |
| claude-code     | <cwd>/.mcp.json  或 ~/.claude.json                | JSON `mcpServers` |
| claude-desktop  | %APPDATA%/Claude/claude_desktop_config.json       | JSON `mcpServers` |
| cursor          | <cwd>/.cursor/mcp.json 或 ~/.cursor/mcp.json      | JSON `mcpServers` |
| vscode          | <cwd>/.vscode/mcp.json                            | JSON `servers` |
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gopeed_common as gc

IS_WIN = platform.system() == "Windows"
HOME = Path.home()
ENTRY_NAME = "gopeed"


# ---------------------------------------------------------------- 端点


def resolve_endpoint() -> str:
    d = gc.discover(force=True)
    if not d["url"]:
        raise SystemExit(
            "Gopeed MCP 端点不可用，先跑：\n"
            "  python scripts/gopeed_bootstrap.py\n"
            "  python scripts/gopeed_enable_api.py --restart"
        )
    return d["url"]


def http_entry(url: str, client: str) -> dict:
    """每个客户端认的字段名不一样，不能一份字典通吃。

    实测各家的 remote server 写法：

    | 客户端         | 结构                                              |
    |----------------|---------------------------------------------------|
    | dsh            | YAML，`transport: streamable-http`（不走这里）     |
    | claude-code    | `{"type": "http", "url": ...}`                     |
    | claude-desktop | `{"type": "http", "url": ...}`                     |
    | cursor         | `{"url": ...}` —— 多写 `type` 会被判非法          |
    | vscode         | `{"type": "http", "url": ...}`                     |

    旧版给所有客户端都写 `"type": "streamable-http"`，那是 DSH 的 YAML 取值，
    不是 MCP 客户端的 `type` 枚举。Claude Code 只认 `stdio|sse|http`，
    拿到 `streamable-http` 会直接判配置非法、连工具列表都拉不出来。
    """
    if client == "cursor":
        return {"url": url}
    return {"type": "http", "url": url}


# ---------------------------------------------------------------- 各客户端路径


def dsh_patch_file() -> Path:
    prof = HOME / ".dsh" / "profiles" / "desktop"
    return prof / "cordis.patch.yml"


def claude_code_file() -> Path:
    local = Path.cwd() / ".mcp.json"
    if local.exists():
        return local
    global_cfg = HOME / ".claude.json"
    if global_cfg.exists():
        return global_cfg
    return local


def claude_desktop_file() -> Path:
    if IS_WIN:
        return (
            Path(os.environ.get("APPDATA", HOME / "AppData/Roaming"))
            / "Claude"
            / "claude_desktop_config.json"
        )
    if platform.system() == "Darwin":
        return HOME / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return HOME / ".config" / "Claude" / "claude_desktop_config.json"


def cursor_file() -> Path:
    local = Path.cwd() / ".cursor" / "mcp.json"
    if local.exists():
        return local
    g = HOME / ".cursor" / "mcp.json"
    return g if g.exists() else local


def vscode_file() -> Path:
    return Path.cwd() / ".vscode" / "mcp.json"


# ---------------------------------------------------------------- DSH (YAML patch)

DSH_BLOCK_RE = re.compile(
    r"^[ \t]*-[ \t]+id:[ \t]*mcp-gopeed[ \t]*\n(?:[ \t]+.*\n|[ \t]*\n)*",
    re.MULTILINE,
)


def _insert_list_end(lines: list[str]) -> int | None:
    """找到顶层 `- insert:` 那一块的最后一行下标（含）。

    `cordis.patch.yml` 是一个顶层 YAML 数组，MCP 条目都挂在一个
    `- insert:` 列表下，缩进 4 空格：

        - insert:
            - id: mcp-blender
              name: '@deepseek-ai/dsh-mcp-client'
              config: {...}
            - id: mcp-idea
              ...
        - id: agent-preset-registry      ← 下一个顶层条目，插入必须在这行之前

    所以不能简单 append 到文件末尾 —— 那样 4 空格缩进的块会挂到最后一个
    顶层条目的 mapping 下面，整份 patch 直接 YAML 解析失败。
    """
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^-[ \t]*insert:[ \t]*$", ln):
            start = i
            break
    if start is None:
        return None

    last = start
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if ln.strip() == "":
            continue
        if re.match(r"^[^\s#]", ln):  # 顶格非注释 → 下一块开始
            break
        last = j
    return last


def dsh_apply(url: str, remove: bool, dry: bool) -> str:
    f = dsh_patch_file()
    if not f.is_file():
        return f"跳过 dsh：没有 {f}"

    text = f.read_text(encoding="utf-8")
    had = bool(DSH_BLOCK_RE.search(text))

    if remove:
        if not had:
            return "dsh：没有 mcp-gopeed 条目，无需删除"
        new = DSH_BLOCK_RE.sub("", text)
        if not dry:
            shutil.copy2(f, f.with_suffix(f.suffix + ".bak-gopeed"))
            f.write_text(new, encoding="utf-8")
        return "dsh：已移除 mcp-gopeed" + ("（dry-run）" if dry else "")

    if had:
        # 只替换 url 行，保留用户其它改动
        def _repl(m: re.Match) -> str:
            body = m.group(0)
            return re.sub(r"(?m)^([ \t]*url:[ \t]*).*$", r"\g<1>" + url, body)

        new = DSH_BLOCK_RE.sub(_repl, text, count=1)
        action = "已更新 url"
    else:
        block = [
            "    - id: mcp-gopeed",
            "      name: '@deepseek-ai/dsh-mcp-client'",
            "      config:",
            "        serverName: gopeed",
            "        transport: streamable-http",
            f"        url: {url}",
            "        toolCallTimeoutMs: 120000",
        ]
        lines = text.splitlines()
        end = _insert_list_end(lines)
        if end is None:
            return (
                "dsh：找不到顶层 `- insert:` 列表，跳过。"
                "手工把下面这段加进 cordis.patch.yml 的 insert 列表：\n" + "\n".join(block)
            )
        lines[end + 1 : end + 1] = block
        new = "\n".join(lines) + "\n"
        action = f"已插入 insert 列表第 {end + 2} 行"

    if not dry:
        shutil.copy2(f, f.with_suffix(f.suffix + ".bak-gopeed"))
        f.write_text(new, encoding="utf-8")
    return f"dsh：{action} → {url}" + ("（dry-run）" if dry else f"（备份 {f.name}.bak-gopeed）")


# ---------------------------------------------------------------- JSON 类客户端


def json_apply(
    path: Path, url: str, key: str, remove: bool, dry: bool, label: str, client: str = ""
) -> str:
    exists = path.is_file()
    data: dict = {}
    if exists:
        try:
            data = json.loads(path.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            return f"{label}：{path} 不是合法 JSON，跳过"

    servers = data.get(key)
    if not isinstance(servers, dict):
        servers = {}
        data[key] = servers

    if remove:
        if ENTRY_NAME not in servers:
            return f"{label}：没有 {ENTRY_NAME} 条目"
        servers.pop(ENTRY_NAME)
        action = "已移除"
    else:
        entry = http_entry(url, client or label)
        if servers.get(ENTRY_NAME) == entry:
            return f"{label}：已是 {url}，无需改动"
        servers[ENTRY_NAME] = entry
        action = "已写入"

    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        if exists:
            shutil.copy2(path, path.with_suffix(path.suffix + ".bak-gopeed"))
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # 写完立刻读回来校验 —— 磁盘满 / 编码问题 / 别的东西同时写这个文件，
        # 都会让「报告已写入」变成谎言。
        try:
            back = json.loads(path.read_text(encoding="utf-8"))
            ok = ENTRY_NAME in (back.get(key) or {}) or remove
        except (OSError, json.JSONDecodeError):
            ok = False
        if not ok:
            return f"{label}：写入后校验失败，检查 {path}"
    return f"{label}：{action} → {path}" + ("（dry-run）" if dry else "")


# ---------------------------------------------------------------- 探测


def detect() -> dict:
    out = {}
    f = dsh_patch_file()
    out["dsh"] = {"file": str(f), "exists": f.is_file()}

    cc = claude_code_file()
    out["claude-code"] = {"file": str(cc), "exists": cc.is_file()}

    cd = claude_desktop_file()
    out["claude-desktop"] = {"file": str(cd), "exists": cd.is_file()}

    cu = cursor_file()
    out["cursor"] = {"file": str(cu), "exists": cu.is_file()}

    vs = vscode_file()
    out["vscode"] = {"file": str(vs), "exists": vs.is_file()}
    return out


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(prog="gopeed_mcp_register")
    ap.add_argument(
        "--target",
        default="detect",
        help="dsh | claude-code | claude-desktop | cursor | vscode | all | detect",
    )
    ap.add_argument("--url", help="手动指定端点，默认自动探测")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--remove", action="store_true")
    args = ap.parse_args()

    if args.target == "detect":
        print(json.dumps(detect(), ensure_ascii=False, indent=2))
        d = gc.discover()
        print(f"\n当前 MCP 端点: {d['url'] or '不可用'}")
        return 0

    url = args.url or resolve_endpoint()
    print(f"端点: {url}\n")

    targets = (
        ["dsh", "claude-code", "claude-desktop", "cursor", "vscode"]
        if args.target == "all"
        else [args.target]
    )

    rc = 0
    for t in targets:
        if t == "dsh":
            print(dsh_apply(url, args.remove, args.dry_run))
        elif t == "claude-code":
            print(
                json_apply(
                    claude_code_file(), url, "mcpServers", args.remove, args.dry_run, "claude-code"
                )
            )
        elif t == "claude-desktop":
            print(
                json_apply(
                    claude_desktop_file(),
                    url,
                    "mcpServers",
                    args.remove,
                    args.dry_run,
                    "claude-desktop",
                )
            )
        elif t == "cursor":
            print(json_apply(cursor_file(), url, "mcpServers", args.remove, args.dry_run, "cursor"))
        elif t == "vscode":
            print(json_apply(vscode_file(), url, "servers", args.remove, args.dry_run, "vscode"))
        else:
            print(f"未知 target: {t}")
            rc = 2

    if not args.dry_run and not args.remove:
        print("\n多数客户端需要重启才会加载新的 MCP 条目。")
    return rc


if __name__ == "__main__":
    sys.exit(main())
