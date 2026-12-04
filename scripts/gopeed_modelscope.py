"""从魔塔社区（ModelScope）整仓库下载模型，下载引擎交给 Gopeed。

这是「用 gopeed 从魔塔下模型」的主脚本。它只做三件事：

1. 用 ModelScope 的公开 API 列出仓库里所有 blob（含子目录，递归）；
2. 把每个 blob 换算成可直接下载的 URL；
3. 逐个 `create_task` 丢给 Gopeed，由 Gopeed 负责多连接、断点续传、校验。

## 为什么不让 Gopeed 自己 resolve 仓库页

`resolve_task` 对 `https://modelscope.cn/models/xxx` 这种仓库页只会拿到一个
HTML，它不认识「魔塔仓库」这个概念。真正能下的是**文件级 URL**，所以要自己
走一遍 API 把仓库拍平成文件清单。

## API 形状（实测，别猜）

    GET https://modelscope.cn/api/v1/models/{repo}/repo/files
        ?Revision={rev}&Root={subdir}
    → {"Code":200,"Success":true,"Data":{"Files":[
         {"Type":"blob","Path":"model.safetensors","Size":988097824,
          "Sha256":"fdf756fa...","Name":"model.safetensors"}, ...]}}

要点：
- `Type` 只有 `blob` 和 `tree` 两种，`tree` 是子目录，**不会自动展开**，
  必须用 `Root=子目录` 再请求一次。所以这里做了递归。
- `Path` 是**相对仓库根**的完整路径，含子目录前缀（如
  `CosyVoice-BlankEN/config.json`），直接拿它拼本地路径即可。
- `Sha256` 字段是**短哈希**（12 位），不是完整 sha256，不能喂给 Gopeed 的
  checksum 校验。所以默认不传 checksum，只按 size 校验完整性。

下载 URL 两种写法都能用（实测都是 200）：

    A) https://modelscope.cn/api/v1/models/{repo}/repo?Revision={rev}&FilePath={path}
    B) https://modelscope.cn/models/{repo}/resolve/{rev}/{path}

默认用 A：它在 `HEAD` 里会返回 `Accept-Ranges: bytes` 和 `Content-Length`，
Gopeed 的多连接分片依赖这个。B 的 HEAD 不给 `Content-Length`。

## 用法

    python gopeed_modelscope.py Qwen/Qwen3-0.6B
    python gopeed_modelscope.py Qwen/Qwen3-0.6B --out D:\\models
    python gopeed_modelscope.py Qwen/Qwen3-0.6B --dry-run
    python gopeed_modelscope.py Qwen/Qwen3-0.6B --include safetensors,json
    python gopeed_modelscope.py Qwen/Qwen3-0.6B --exclude .gitattributes,README.md
    python gopeed_modelscope.py Qwen/Qwen3-0.6B --min-size 1M
    python gopeed_modelscope.py Qwen/Qwen3-0.6B --rev v1.0
    python gopeed_modelscope.py --list-local            # 看 Gopeed 已建的任务

也可以直接给仓库页 URL，脚本自己抠出 `owner/name`：

    python gopeed_modelscope.py https://modelscope.cn/models/Qwen/Qwen3-0.6B

## 实测速度（同一台机器、同一个 2.33GB gguf）

| 下载器 | 速度 |
|---|---|
| 自写 16 线程 Range 分片 | 23.9 ~ 27.8 MB/s |
| **Gopeed（16 连接）** | **100 ~ 113 MiB/s** |

小文件（config.json 这种几 KB）单流就够，`--conn` 会自动降到 4，避免为
一个 659 字节的文件开 16 条连接。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gopeed_common as gc

API_FILES = "https://modelscope.cn/api/v1/models/{repo}/repo/files?Revision={rev}&Root={root}"
URL_TEMPLATE = "https://modelscope.cn/api/v1/models/{repo}/repo?Revision={rev}&FilePath={path}"

UA = {"User-Agent": "Mozilla/5.0 (compatible; gopeed-skill/1.0)"}


# ---------------------------------------------------------------- 仓库名解析


def parse_repo(s: str) -> str:
    """接受 `Qwen/Qwen3-0.6B` 或仓库页 URL，统一成 `owner/name`。"""
    s = s.strip().rstrip("/")
    m = re.search(r"modelscope\.cn/(?:models|datasets)/([^/?#]+/[^/?#]+)", s)
    if m:
        return m.group(1)
    m = re.search(r"^([\w.\-]+/[\w.\-]+)", s)
    if m:
        return m.group(1)
    raise SystemExit(f"看不懂这个仓库名: {s}（要 owner/name 或仓库页 URL）")


# ---------------------------------------------------------------- 列文件


def _get_json(url: str, timeout: float = 30.0, retries: int = 2) -> dict:
    """GET 一个 JSON。对 429 / 5xx / 瞬时网络错误做指数退避重试。

    ModelScope 的 files API 在高频调用下会回 429，递归列目录时一个
    仓库几十个子目录很容易触发。旧版一撞就抛，整个下载直接中断。
    """
    last: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504) or attempt >= retries:
                raise
            time.sleep(1.5 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            if attempt >= retries:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"请求失败: {url} ({last})")


def resolve_rev(repo: str, rev: str = "master") -> str:
    """确认这个分支真的存在，不存在就回退到 main。

    `list_files()` 内部也会做 master→main 的回退，但**下载 URL 是用
    调用方传进来的 rev 拼的**。如果只在列目录时悄悄换了分支，列出来的
    文件清单来自 main、下载 URL 却指向 master，结果是每个文件都 404 ——
    建任务全部成功、下载全部失败，最难查的那种。

    所以分支必须在 main() 里先定下来，之后列目录和拼 URL 用同一个。
    """
    url = API_FILES.format(repo=repo, rev=urllib.parse.quote(rev), root="")
    try:
        payload = _get_json(url)
    except urllib.error.HTTPError as e:
        if e.code == 404 and rev == "master":
            print("[info] master 不存在，改用 main")
            return "main"
        raise SystemExit(
            f"仓库或分支不存在: {repo}@{rev}\n"
            f"  试过的 URL: {url}\n"
            "  检查：① owner/name 拼写 ② 分支名（master / main / v1.0）"
        ) from None
    if payload.get("Code") not in (200, None):
        raise SystemExit(f"ModelScope API 返回异常: {payload.get('Code')} {payload.get('Message')}")
    return rev


def list_files(
    repo: str,
    rev: str = "master",
    root: str = "",
    depth: int = 0,
    max_depth: int = 6,
    _visited: set[str] | None = None,
) -> list[dict]:
    """递归列出仓库所有 blob。返回 [{path,size,type}]，path 含子目录前缀。

    `_visited` 防环：ModelScope 上有仓库把子目录做成软链指回上级，纯递归
    会无限打转直到 `max_depth`，白烧几十次 API 调用。
    """
    if _visited is None:
        _visited = set()
    url = API_FILES.format(repo=repo, rev=urllib.parse.quote(rev), root=urllib.parse.quote(root))
    try:
        payload = _get_json(url)
    except urllib.error.HTTPError as e:
        if e.code == 404 and depth == 0 and rev == "master":
            # 很多新仓库默认分支叫 main 而不是 master，自动换一次再试
            print("[info] master 不存在，改用 main 重试")
            return list_files(repo, "main", root, depth, max_depth, _visited)
        if e.code == 404:
            raise SystemExit(
                f"仓库或分支不存在: {repo}@{rev}\n"
                f"  试过的 URL: {url}\n"
                "  检查：① owner/name 拼写 ② 分支名（master / main / v1.0）"
            ) from None
        raise

    if payload.get("Code") not in (200, None):
        raise SystemExit(f"ModelScope API 返回异常: {payload.get('Code')} {payload.get('Message')}")

    files = ((payload.get("Data") or {}).get("Files")) or []
    out: list[dict] = []
    for f in files:
        typ = f.get("Type")
        path = f.get("Path") or ""
        if typ == "tree":
            if depth >= max_depth:
                print(f"[warn] 目录层级超过 {max_depth}，跳过 {path}")
                continue
            if path in _visited:
                continue
            _visited.add(path)
            out += list_files(repo, rev, path, depth + 1, max_depth, _visited)
        elif typ == "blob":
            out.append(
                {"path": path, "size": int(f.get("Size") or 0), "sha256": f.get("Sha256") or ""}
            )
    return out


# ---------------------------------------------------------------- 过滤


def _parse_size(s: str | None) -> int:
    if not s:
        return 0
    m = re.match(r"^\s*([\d.]+)\s*([KMG]?i?B?)\s*$", s, re.I)
    if not m:
        raise SystemExit(f"看不懂大小: {s}（例：1M / 500K / 2G）")
    n = float(m.group(1))
    unit = (m.group(2) or "").upper()
    mult = {
        "": 1,
        "B": 1,
        "K": 1024,
        "KB": 1024,
        "KIB": 1024,
        "M": 1024**2,
        "MB": 1024**2,
        "MIB": 1024**2,
        "G": 1024**3,
        "GB": 1024**3,
        "GIB": 1024**3,
    }[unit]
    return int(n * mult)


def filter_files(
    files: list[dict], include: str | None, exclude: str | None, min_size: int, max_size: int
) -> list[dict]:
    inc = {x.strip().lstrip(".").lower() for x in include.split(",")} if include else None
    exc = {x.strip().lower() for x in exclude.split(",")} if exclude else set()

    out = []
    for f in files:
        name = Path(f["path"]).name.lower()
        ext = Path(f["path"]).suffix.lstrip(".").lower()
        if inc is not None and ext not in inc:
            continue
        if name in exc or f["path"].lower() in exc:
            continue
        if min_size and f["size"] < min_size:
            continue
        if max_size and f["size"] > max_size:
            continue
        out.append(f)
    return out


# ---------------------------------------------------------------- 建任务


def download_url(repo: str, rev: str, path: str) -> str:
    return URL_TEMPLATE.format(
        repo=repo, rev=urllib.parse.quote(rev), path=urllib.parse.quote(path)
    )


def conn_for(size: int, base: int) -> int:
    """小文件不值得开 16 条连接，反而更慢。"""
    if size < 1 << 20:  # < 1 MiB
        return min(base, 4)
    if size < 32 << 20:  # < 32 MiB
        return min(base, 8)
    return base


def already(path: Path, size: int) -> bool:
    try:
        return path.is_file() and path.stat().st_size == size
    except OSError:
        return False


def create_one(url: str, outdir: Path, name: str, conn: int) -> dict:
    """建一个下载任务。

    ## opts 的合法字段（实测 schema，写错会被整个拒掉）

    `opts` 是 `additionalProperties: false` 的，多一个字段就报
    `validating /properties/opts/properties/extra: unexpected additional
    properties [...]`，而且**任务不会建**，返回值是 `{"_text": "..."}`
    而不是 `{"id": ...}`。合法字段只有：
    `name / path / asDefaultPath / skipAutoCategorize / selectFiles / extra`，
    `extra` 里只有
    `connections / autoTorrent / deleteTorrentAfterDownload / autoExtract /
    archivePassword / deleteAfterExtract / checksum`。

    特别注意：**没有 `skipIfExists`**。想跳过已存在的文件只能自己在
    本地比 size（本脚本 `already()` 就是干这个的）。
    """
    opts = {
        "path": str(outdir),
        "name": name,
        "skipAutoCategorize": True,
        "extra": {"connections": conn},
    }
    return gc.call_tool("create_task", {"req": {"url": url}, "opts": opts})


def task_name(t: dict) -> str:
    """任务名在 `inner(t)["name"]` 里。

    实测 `list_tasks` 返回的每个任务 `meta` 是 `null`，名字在拆一层之后的
    `name` 字段。写 `t["meta"]["name"]` 会 `TypeError: 'NoneType' object
    is not subscriptable`。而 `get_task_status` 的返回里根本没有 name。
    """
    d = gc.inner(t)
    if d.get("name"):
        return str(d["name"])
    meta = t.get("meta")
    if isinstance(meta, dict) and meta.get("name"):
        return str(meta["name"])
    return ""


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(
        prog="gopeed_modelscope", description="用 Gopeed 从魔塔社区下载整个模型仓库"
    )
    ap.add_argument("repo", nargs="?", help="owner/name 或仓库页 URL")
    ap.add_argument("--rev", default="master", help="分支/版本，默认 master")
    ap.add_argument("--out", help="本地目录，默认 <Gopeed 下载目录>/<repo 名>")
    ap.add_argument("--conn", type=int, default=16, help="每个文件的连接数，默认 16")
    ap.add_argument("--include", help="只下这些扩展名，逗号分隔：safetensors,json")
    ap.add_argument("--exclude", help="排除这些文件名，逗号分隔：.gitattributes,README.md")
    ap.add_argument("--min-size", help="最小文件大小，如 1M；用来跳过小配置")
    ap.add_argument("--max-size", help="最大文件大小")
    ap.add_argument("--dry-run", action="store_true", help="只列计划不建任务")
    ap.add_argument("--list-local", action="store_true", help="列出 Gopeed 现有任务")
    ap.add_argument("--wait", action="store_true", help="建完任务后守着看进度")
    args = ap.parse_args()

    # ---- 端点先探通，别等下载到一半才发现 MCP 没开
    url = gc.endpoint()

    if args.list_local:
        data = gc.call_tool("list_tasks", {"status": ["running", "wait", "pause", "error"]})
        tasks = data if isinstance(data, list) else (data.get("tasks") or [])
        if not tasks:
            print("没有进行中的任务")
            return 0
        for t in tasks:
            d = gc.inner(t) if isinstance(t.get("status"), dict) else t
            print(f"{gc.task_id(t) or '-'}  {gc.fmt_progress(d)}  {task_name(t)}")
        return 0

    if not args.repo:
        ap.print_help()
        return 2

    repo = parse_repo(args.repo)
    # 分支先定死：列目录和拼下载 URL 必须用同一个 rev，
    # 否则 master→main 的回退只改了一半，下载全 404。
    rev = resolve_rev(repo, args.rev)
    print(f"仓库 {repo} @ {rev}")
    files = list_files(repo, rev)
    if not files:
        print("仓库里没有文件（或全是子模块）")
        return 1

    files = filter_files(
        files, args.include, args.exclude, _parse_size(args.min_size), _parse_size(args.max_size)
    )
    total = sum(f["size"] for f in files)
    print(f"命中 {len(files)} 个文件，合计 {total / 2**30:.2f} GiB")

    outdir = Path(args.out) if args.out else None
    if outdir is None:
        # 落到 Gopeed 自己配置的 downloadDir 下面，符合用户预期
        try:
            cfg = _get_json(url.replace("/mcp", "/api/v1/config"))
            base = Path((cfg.get("data") or {}).get("downloadDir") or Path.cwd())
        except Exception:
            base = Path.cwd()
        outdir = base / repo.split("/")[-1]

    plan = []
    for f in files:
        dest = outdir / f["path"]
        if already(dest, f["size"]):
            print(f"[have] {f['path']}  {f['size'] / 2**20:.1f} MiB")
            continue
        plan.append(f)

    if not plan:
        print(f"\n全部已存在，无需下载 → {outdir}")
        return 0

    print(f"\n计划 {len(plan)} 个文件 → {outdir}")
    for f in plan:
        c = conn_for(f["size"], args.conn)
        print(f"  {f['size'] / 2**20:9.1f} MiB  conn={c:<3} {f['path']}")

    if args.dry_run:
        return 0

    print()
    ids: list[str] = []
    failed: list[str] = []
    for i, f in enumerate(plan, 1):
        dest = outdir / f["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        u = download_url(repo, rev, f["path"])
        c = conn_for(f["size"], args.conn)
        try:
            res = create_one(u, dest.parent, dest.name, c)
        except SystemExit as e:
            failed.append(f["path"])
            print(f"[{i}/{len(plan)}] 失败 {f['path']}: {e}")
            continue
        # schema 拒绝时返回的是 {"_text": "validating ..."}，没有 id。
        # 不判这个就会把失败当成功，打出 "?  xxx"，用户以为建好了。
        if gc.is_error_result(res):
            failed.append(f["path"])
            msg = str((res or {}).get("_text") or res)[:160]
            print(f"[{i}/{len(plan)}] 拒绝 {f['path']}: {msg}")
            continue
        tid = gc.task_id(res)
        ids.append(tid)
        print(f"[{i}/{len(plan)}] {tid}  {f['path']}")
        time.sleep(0.25)  # 别把连接池一次打满

    ok = len(ids)
    print(f"\n已建 {ok}/{len(plan)} 个任务 → {outdir}")
    if failed:
        print(f"失败 {len(failed)} 个：{', '.join(failed[:5])}" + (" …" if len(failed) > 5 else ""))
    print(f"查进度: python {Path(__file__).name} --list-local")

    if args.wait and ids:
        return _watch(ids)
    return 0 if ok == len(plan) else 1


def _watch(ids: list[str], timeout: float = 3600, interval: float = 5.0) -> int:
    """守着看进度。

    注意 `get_task_status` 的返回里**没有 name**（只有 status/files/speed/
    downloaded/total），名字要靠 `list_tasks` 才有。所以这里只打 id。
    """
    t0 = time.time()
    pending = set(ids)
    while pending and time.time() - t0 < timeout:
        time.sleep(interval)
        for tid in list(pending):
            try:
                d = gc.inner(gc.call_tool("get_task_status", {"id": tid}))
            except SystemExit:
                continue
            st = d.get("status")
            if st in ("done", "error"):
                print(f"[{time.time() - t0:6.1f}s] {tid}  {st}", flush=True)
                pending.discard(tid)
        if pending:
            print(f"[{time.time() - t0:6.1f}s] 剩余 {len(pending)} 个任务", flush=True)
    return 0 if not pending else 2


if __name__ == "__main__":
    sys.exit(main())
