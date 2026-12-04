"""在 Windows 上模拟 Linux / macOS 跑一遍离线测试。

CI 的 ubuntu/macos 六个 job 全红，而本地全绿 —— 说明有测试把平台写死了。
这里把 gopeed_common 的 IS_WIN / IS_MAC 强行改成目标平台的值再跑一遍，
让平台相关的失败在本地就暴露出来。

    python tests/simulate_posix.py          # 模拟 Linux
    python tests/simulate_posix.py --mac    # 模拟 macOS
    python tests/simulate_posix.py --both   # 两个都跑

macOS 和 Linux 走的是不同分支：`_exe_names()` 在 macOS 上返回
`["Gopeed", "gopeed"]`（.app 包里那个大写可执行文件），在 Linux 上只返回
`["gopeed"]`。只测一个平台会漏掉另一个。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import gopeed_common as gc

TESTS_DIR = Path(__file__).resolve().parent


def run_as(platform: str) -> bool:
    """把模块伪装成 `platform`，跑全部用例。返回是否全过。"""
    gc.IS_WIN = False
    gc.IS_MAC = platform == "macos"
    print(f"\n=== 模拟 {platform} (IS_WIN=False IS_MAC={gc.IS_MAC}) ===", flush=True)
    suite = unittest.TestLoader().discover(str(TESTS_DIR), pattern="test_common.py")
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return result.wasSuccessful()


def main() -> int:
    args = set(sys.argv[1:])
    if "--both" in args:
        targets = ["linux", "macos"]
    elif "--mac" in args:
        targets = ["macos"]
    else:
        targets = ["linux"]

    failed = [p for p in targets if not run_as(p)]
    if failed:
        print(f"\n失败: {', '.join(failed)}")
        return 1
    print(f"\n全部通过 ({', '.join(targets)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
