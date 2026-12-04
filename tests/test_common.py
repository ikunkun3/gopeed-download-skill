"""离线单元测试 —— 不碰网络、不需要装 Gopeed。

跑法：

    python -m unittest discover -s tests -v
    python tests/run.py            # 同上，但带彩色摘要

设计原则：所有测试只测**纯函数**和**可以用临时文件伪造的 IO**。
凡是要连 127.0.0.1:9999 的一律不打真实请求 —— 那属于集成测试，
由 `scripts/gopeed_bootstrap.py` 自己覆盖，CI 里没有 Gopeed 也不会红。
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import gopeed_common as gc


class TestParseBody(unittest.TestCase):
    """`_parse_body` —— SSE 与 JSON 两种响应形态。

    这是 v1.1.0 修的最要命的 bug：MCP streamable-http 回 SSE 时
    旧代码对整个 body 做 `json.loads()`，直接 `JSONDecodeError`。
    """

    def test_plain_json(self):
        raw = b'{"jsonrpc":"2.0","id":1,"result":{"ok":true}}'
        got = gc._parse_body(raw, "application/json")
        self.assertEqual(got["result"], {"ok": True})

    def test_plain_json_without_ctype(self):
        """服务端偶尔不回 Content-Type，不能因此判失败。"""
        raw = b'{"result":{"ok":1}}'
        self.assertEqual(gc._parse_body(raw, "")["result"], {"ok": 1})

    def test_sse_single_event(self):
        raw = b'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"ok":true}}\n\n'
        got = gc._parse_body(raw, "text/event-stream")
        self.assertEqual(got["result"], {"ok": True})

    def test_sse_multiple_events_takes_first_result(self):
        """服务端可能先推一条 notification（无 result/error），要跳过。"""
        raw = (
            b"event: message\n"
            b'data: {"jsonrpc":"2.0","method":"notifications/progress"}\n\n'
            b"event: message\n"
            b'data: {"jsonrpc":"2.0","id":1,"result":{"ok":2}}\n\n'
        )
        got = gc._parse_body(raw, "text/event-stream")
        self.assertEqual(got["result"], {"ok": 2})

    def test_sse_with_comment_and_blank(self):
        raw = b': keep-alive\n\ndata: {"id":1,"error":{"code":-32601}}\n\n'
        got = gc._parse_body(raw, "text/event-stream")
        self.assertEqual(got["error"]["code"], -32601)

    def test_sse_done_marker_skipped(self):
        raw = b'data: [DONE]\ndata: {"result":{"x":1}}\n'
        self.assertEqual(gc._parse_body(raw, "")["result"], {"x": 1})

    def test_empty_body(self):
        self.assertEqual(gc._parse_body(b"", ""), {})

    def test_garbage_raises_runtimeerror(self):
        with self.assertRaises(RuntimeError):
            gc._parse_body(b"<html>502 Bad Gateway</html>", "text/html")

    def test_json_ctype_but_sse_body(self):
        """Content-Type 说 json，body 却是 SSE —— 不能信 ctype，得看内容。"""
        raw = b'event: message\ndata: {"result":{"y":9}}\n\n'
        self.assertEqual(gc._parse_body(raw, "application/json")["result"], {"y": 9})


class TestTaskId(unittest.TestCase):
    """`task_id` —— 顶层 / taskId / 拆一层，三种都认；拿不到给空串。"""

    def test_top_level_id(self):
        self.assertEqual(gc.task_id({"id": "abc"}), "abc")

    def test_taskid_variant(self):
        self.assertEqual(gc.task_id({"taskId": "xyz"}), "xyz")

    def test_nested_under_status(self):
        self.assertEqual(gc.task_id({"status": {"id": "n1"}}), "n1")

    def test_missing_returns_empty_not_none_string(self):
        """旧版拼出 `"None"`，用户看到 `None  config.json` 一脸懵。"""
        self.assertEqual(gc.task_id({}), "")
        self.assertEqual(gc.task_id({"_text": "validating"}), "")

    def test_int_id_coerced(self):
        self.assertEqual(gc.task_id({"id": 42}), "42")


class TestIsErrorResult(unittest.TestCase):
    """`is_error_result` —— 区分「建好了」和「被 schema 拒了」。"""

    def test_validation_text_is_error(self):
        self.assertTrue(gc.is_error_result({"_text": "validating create_task arguments: ..."}))

    def test_real_id_is_not_error(self):
        self.assertFalse(gc.is_error_result({"id": "deadbeef"}))

    def test_none_is_error(self):
        self.assertTrue(gc.is_error_result(None))

    def test_list_is_error(self):
        self.assertTrue(gc.is_error_result([{"id": 1}]))


class TestInner(unittest.TestCase):
    """`inner` —— 拆掉外层 {"status": {...}}。"""

    def test_nested_status_unwrapped(self):
        d = gc.inner({"status": {"status": "done", "downloaded": 29}})
        self.assertEqual(d["status"], "done")

    def test_flat_passthrough(self):
        d = gc.inner({"status": "running", "downloaded": 1})
        self.assertEqual(d["status"], "running")

    def test_non_dict(self):
        self.assertEqual(gc.inner(None), {})
        self.assertEqual(gc.inner("x"), {})


class TestFmtProgress(unittest.TestCase):
    """`fmt_progress` —— 嵌套 status 不能让格式化炸。"""

    def test_nested_does_not_typeerror(self):
        """旧版 `f"{st:8}"` 拿到 dict 会
        `TypeError: unsupported format string passed to dict.__format__`。"""
        out = gc.fmt_progress(
            gc.inner(
                {"status": {"status": "done", "downloaded": 1048576, "total": 2097152, "speed": 0}}
            )
        )
        self.assertIn("done", out)
        self.assertIn("50.0%", out)

    def test_zero_total_no_zerodivision(self):
        self.assertIn("0.0%", gc.fmt_progress({"total": 0, "downloaded": 0}))

    def test_missing_fields(self):
        gc.fmt_progress({})  # 不抛就算过


class TestTaskName(unittest.TestCase):
    """`task_name` —— meta 是 null 时不能下标。"""

    def test_meta_null(self):
        self.assertEqual(gc.task_name({"meta": None, "status": {"name": "a.bin"}}), "a.bin")

    def test_meta_dict(self):
        self.assertEqual(gc.task_name({"meta": {"name": "m.bin"}}), "m.bin")

    def test_nothing(self):
        self.assertEqual(gc.task_name({"meta": None}), "")


class TestConfiguredPorts(unittest.TestCase):
    """`configured_ports` —— 从 hive/db 二进制里抠端口，`:0` 丢弃。"""

    def _write(self, data: bytes) -> dict:
        # NamedTemporaryFile 这里不能用 with：出作用域就被删了，
        # 而被测函数需要文件在 _write 返回后仍然存在。
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")  # noqa: SIM115
        tmp.write(data)
        tmp.close()
        self.addCleanup(lambda: Path(tmp.name).unlink(missing_ok=True))
        return {"db": tmp.name}

    def test_extracts_port(self):
        info = self._write(b'\x00\x01"address":"127.0.0.1:9999"\x00')
        self.assertIn(9999, gc.configured_ports(info))

    def test_drops_random_port_zero(self):
        """`127.0.0.1:0` 是随机端口的标记，当候选去 probe 纯属浪费。"""
        info = self._write(b'"address":"127.0.0.1:0"')
        self.assertEqual(gc.configured_ports(info), [])

    def test_dedupes(self):
        info = self._write(b"127.0.0.1:9999 127.0.0.1:9999")
        self.assertEqual(gc.configured_ports(info), [9999])

    def test_wildcard_bind_is_found(self):
        """v1.3.0 回归：GUI 里勾「允许局域网访问」后 address 变成
        `0.0.0.0:9999`。旧正则只认 127.0.0.1，这里会漏掉，候选列表空了
        就只剩 9999 兜底，用户改了端口就连不上。"""
        info = self._write(b'"address":"0.0.0.0:18080"')
        self.assertIn(18080, gc.configured_ports(info))

    def test_localhost_and_ipv6_loopback(self):
        info = self._write(b'"address":"localhost:7777" "address":"[::1]:7778"')
        ports = gc.configured_ports(info)
        self.assertIn(7777, ports)
        self.assertIn(7778, ports)

    def test_missing_file_ignored(self):
        self.assertEqual(gc.configured_ports({"db": "Z:/nope.db"}), [])

    def test_no_keys(self):
        self.assertEqual(gc.configured_ports({}), [])

    def test_large_file_only_head_read(self):
        """尾部塞一个端口，超出 8 MiB 扫描窗口就该看不见 —— 证明没整份读。"""
        head = b'"address":"127.0.0.1:9999"'
        pad = b"\x00" * (9 << 20)
        info = self._write(head + pad + b'"address":"127.0.0.1:1234"')
        ports = gc.configured_ports(info)
        self.assertIn(9999, ports)
        self.assertNotIn(1234, ports)


class TestPortOpen(unittest.TestCase):
    def test_closed_port_is_false(self):
        # 1 端口几乎不可能有人监听；万一有，测试也不该红
        self.assertFalse(gc.port_open(1, timeout=0.3))


class TestVersion(unittest.TestCase):
    def test_semver_shape(self):
        v = gc.version()
        parts = v.split(".")
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(p.isdigit() for p in parts), v)


class TestNormalize(unittest.TestCase):
    """`_normalize` —— 把用户给的各种路径收敛成安装目录。"""

    def test_nonexistent_returns_none(self):
        self.assertIsNone(gc._normalize(Path("Z:/definitely/not/here")))

    def test_directory_that_looks_like_home(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "gopeed"
            (root / "storage").mkdir(parents=True)
            (root / "gopeed.exe").write_bytes(b"MZ")
            got = gc._normalize(root)
            self.assertIsNotNone(got)
            self.assertEqual(got.resolve(), root.resolve())

    def test_exe_path_resolves_to_parent(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "gopeed"
            (root / "storage").mkdir(parents=True)
            exe = root / "gopeed.exe"
            exe.write_bytes(b"MZ")
            got = gc._normalize(exe)
            self.assertIsNotNone(got)
            self.assertEqual(got.resolve(), root.resolve())

    def test_macos_app_bundle_resolves_to_MacOS_dir(self):
        """macOS 的安装形态是 `Gopeed.app/Contents/MacOS/Gopeed`。

        这条分支在 Windows 上平时跑不到，但 CI 有 macos-latest ——
        `_normalize` 的 `.app` 处理要是坏了，macOS 用户传安装目录就会失败。
        """
        with tempfile.TemporaryDirectory() as d:
            app = Path(d) / "Gopeed.app"
            inner = app / "Contents" / "MacOS"
            inner.mkdir(parents=True)
            (inner / "Gopeed").write_bytes(b"\xcf\xfa\xed\xfe")
            got = gc._normalize(app)
            self.assertIsNotNone(got)
            self.assertEqual(got.resolve(), inner.resolve())


class TestLookLikeHome(unittest.TestCase):
    def test_storage_dir_counts(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "storage").mkdir()
            self.assertTrue(gc._looks_like_home(p))

    def test_exe_counts(self):
        # 用当前平台的真实可执行文件名。写死 "gopeed.exe" 会让 Linux/macOS 的
        # CI 全红 —— _exe_names() 在那里返回的是 "gopeed"，不是 "gopeed.exe"。
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / gc._exe_names()[0]).write_bytes(b"MZ")
            self.assertTrue(gc._looks_like_home(p))

    def test_empty_dir_does_not(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(gc._looks_like_home(Path(d)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
