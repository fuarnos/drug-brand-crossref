"""数据体检不得以可写模式打开库。"""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from db import check_data


class ReadOnlyCheck(unittest.TestCase):
    def test_connection(self) -> None:
        path = Path("副本 #1%.db")
        with patch("sys.argv", ["check_data", "--db", str(path)]), patch.object(
            check_data.sqlite3, "connect", side_effect=RuntimeError("探针")
        ) as connect, self.assertRaisesRegex(RuntimeError, "探针"):
            check_data.main()
        connect.assert_called_once_with(path.resolve().as_uri() + "?mode=ro", uri=True)
