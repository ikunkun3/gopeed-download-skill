#!/usr/bin/env python3
"""GitHub device-flow 登录：不用手搓 PAT，浏览器输 8 位码就行。

python gh_device_login.py            # 拿码 → 打印 → 轮询 → 存 token
python gh_device_login.py --token    # 只打印拿到的 token
"""

import json
import sys
import time
import urllib.parse
import urllib.request

CLIENT_ID = "178c6fc778ccc68e1d6a"  # GitHub CLI 的公开 client_id
# workflow 必须显式申请：不带的 token 推 .github/workflows/*.yml 会被
# "refusing to allow an OAuth App to create or update workflow ... without
# `workflow` scope" 挡下来，而错误信息只在 push 时才出现。
SCOPES = "repo read:org workflow"


def _post(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Accept": "application/json", "User-Agent": "gopeed-download-skill"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    start = _post("https://github.com/login/device/code", {"client_id": CLIENT_ID, "scope": SCOPES})
    if "device_code" not in start:
        print(json.dumps(start, ensure_ascii=False))
        return 1

    print("=" * 56)
    print("  在浏览器打开:  " + start["verification_uri"])
    print("  输入代码:      " + start["user_code"])
    print("=" * 56, flush=True)

    interval = int(start.get("interval", 5))
    deadline = time.time() + int(start.get("expires_in", 900))
    while time.time() < deadline:
        time.sleep(interval)
        res = _post(
            "https://github.com/login/oauth/access_token",
            {
                "client_id": CLIENT_ID,
                "device_code": start["device_code"],
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            },
        )
        if res.get("access_token"):
            tok = res["access_token"]
            with open(".gh_token", "w", encoding="utf-8") as f:
                f.write(tok)
            print("TOKEN_OK " + ("<redacted>" if "--quiet" in sys.argv else tok), flush=True)
            return 0
        err = res.get("error")
        if err == "authorization_pending":
            continue
        if err == "slow_down":
            interval += 5
            continue
        print("FAIL " + json.dumps(res, ensure_ascii=False), flush=True)
        return 1
    print("FAIL expired", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
