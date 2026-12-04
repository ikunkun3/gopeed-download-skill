#!/usr/bin/env python
"""测试入口：跑完全部离线用例，打一张可读的摘要。

    python tests/run.py            # 全部
    python tests/run.py -v         # 逐条
    python tests/run.py TestParseBody   # 只跑一个类

不需要装 Gopeed、不连网。CI 里就是这个命令。
"""

from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))


def _resolve(names: list[str]) -> list[str]:
    """允许 `TestParseBody` 这种裸类名。

    unittest 的 loadTestsFromNames 要求 `module.Class`，但手敲时没人愿意
    每次都写 `test_common.TestParseBody`。裸名默认补 test_common 前缀。
    """
    out = []
    for n in names:
        if "." in n or n.startswith("test_"):
            out.append(n)
        else:
            out.append(f"test_common.{n}")
    return out


def main() -> int:
    argv = list(sys.argv[1:])
    verbose = "-v" in argv
    argv = [a for a in argv if a != "-v"]

    loader = unittest.TestLoader()
    if argv:
        suite = loader.loadTestsFromNames(_resolve(argv))
    else:
        suite = loader.discover(
            str(ROOT / "tests"), pattern="test_*.py", top_level_dir=str(ROOT / "tests")
        )

    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1, buffer=not verbose)
    t0 = time.perf_counter()
    result = runner.run(suite)
    dt = time.perf_counter() - t0

    total = result.testsRun
    bad = len(result.failures) + len(result.errors)
    print()
    print("=" * 58)
    print(
        f"  用例 {total}   失败 {len(result.failures)}   "
        f"错误 {len(result.errors)}   跳过 {len(result.skipped)}   "
        f"耗时 {dt:.2f}s"
    )
    if bad:
        for case, tb in result.failures + result.errors:
            print(f"\n--- {case}")
            print(tb)
    else:
        print("  全部通过 —— 离线用例不依赖 Gopeed 进程")
    print("=" * 58)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
