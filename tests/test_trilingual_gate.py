"""验证三语报告与进程状态必须一致。"""
from __future__ import annotations

import unittest
from subprocess import CompletedProcess
from unittest.mock import patch

from deploy import ci_checks as ci


class TrilingualGate(unittest.TestCase):
    def test_status(self) -> None:
        known = "[FAIL] metformin combo 查询\n"
        for code, passed, rows, expected in [
            (2, 78, "", "FAIL"), (2, 82, "", "FAIL"),
            (1, 81, "", "FAIL"), (0, 81, known, "FAIL"),
            (1, 81, "[FAIL] unknown combo\n", "FAIL"),
            (1, 81, known, "PASS"), (0, 82, "", "PASS"),
        ]:
            proc = CompletedProcess([], code, rows + f"案例 82（通过 {passed}）", "")
            with self.subTest(proc=proc), patch.object(ci, "DB"), patch.object(
                ci, "_run", return_value=proc
            ), patch.object(ci, "record") as record:
                ci.check_trilingual(False)
                self.assertEqual(record.call_args.args[0], expected)
