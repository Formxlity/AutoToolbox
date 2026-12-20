import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from toolbox import Item, copy_plan, duplicates, plan, scan


class ToolboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.data = {"a.PNG": b"one", "b.txt": b"two", "c.txt": b"two", "笔记": b""}
        for name, content in self.data.items():
            (self.root / name).write_bytes(content)
        self.files = scan(self.root)

    def test_top_level_only(self):
        (self.root / ".env").touch()
        (self.root / "~$draft.xlsx").touch()
        (self.root / "sub").mkdir()
        (self.root / "sub" / "nested.txt").touch()
        self.assertEqual(scan(self.root), self.files)

    def test_categories_and_no_preview_writes(self):
        items = plan(self.files, "sort")
        self.assertEqual([i.target.parent.name for i in items], ["图片", "文档", "文档", "其他"])
        self.assertEqual(len(list(self.root.iterdir())), 4)

    def test_source_preserved_and_results_separate(self):
        items = plan(self.files, "sort")
        first = copy_plan(self.root, items)
        second = copy_plan(self.root, items)
        self.assertNotEqual(first, second)
        for item in items:
            self.assertEqual((first / item.target).read_bytes(), self.data[item.source.path.name])
        self.assertEqual(scan(self.root), self.files)

    def test_rename(self):
        items = plan(self.files, "rename", "实验 3")
        out = copy_plan(self.root, items)
        self.assertEqual((out / "实验 3_001.PNG").read_bytes(), b"one")
        self.assertTrue((out / "实验 3_004").exists())
        self.assertEqual(scan(self.root), self.files)

    def test_invalid_prefix(self):
        for prefix in ["", " ", "../test", "C:\\work", "a*b", "a" * 49]:
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                plan(self.files, "rename", prefix)

    def test_equal_size_different_content(self):
        groups = duplicates(self.files)
        self.assertEqual([[f.path.name for f in g] for g in groups], [["b.txt", "c.txt"]])
        self.assertEqual(scan(self.root), self.files)

    def test_empty_files(self):
        (self.root / "空文件").touch()
        self.assertEqual(len(duplicates(scan(self.root))), 2)

    def test_changed_file(self):
        items = plan(self.files, "sort")
        (self.root / "b.txt").write_text("changed")
        with self.assertRaises(ValueError):
            copy_plan(self.root, items)
        self.assertEqual(len(list(self.root.iterdir())), 4)

    def test_outside_folder(self):
        with self.assertRaises(ValueError):
            copy_plan(self.root, [Item(self.files[0], Path("../outside"))])

    def test_disk_space(self):
        with patch("toolbox.shutil.disk_usage") as usage:
            usage.return_value.free = 0
            with self.assertRaises(OSError):
                copy_plan(self.root, plan(self.files, "sort"))


if __name__ == "__main__":
    unittest.main()
