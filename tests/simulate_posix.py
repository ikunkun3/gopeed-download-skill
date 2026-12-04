"""在 Windows 上模拟 Linux/macOS 跑一遍离线测试。

CI 的 ubuntu/macos 六个 job 全红，而本地全绿 —— 说明有测试把平台写死了。
这里把 gopeed_common 的 IS_WIN / IS_MAC 强行改成 Linux 的值再跑一遍，
让平台相关的失败在本地就暴露出来。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import gopeed_common as gc

gc.IS_WIN = False
gc.IS_MAC = False

loader = unittest.TestLoader()
suite = loader.discover(str(Path(__file__).resolve().parent), pattern="test_common.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
