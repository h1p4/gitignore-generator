import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gitignore_gen as gg  # noqa: E402


def touch(root, rel, content=""):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = gg.main(argv)
    return code, out.getvalue(), err.getvalue()


class DetectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_by_extension_and_marker(self):
        touch(self.root, "src/app.py")
        touch(self.root, "package.json", "{}")
        touch(self.root, "cmd/main.go")
        self.assertEqual(gg.detect_languages(self.root), ["go", "node", "python"])

    def test_skips_dependency_folders(self):
        touch(self.root, "node_modules/lib/x.rb")
        touch(self.root, ".venv/lib/y.php")
        touch(self.root, "main.rs")
        self.assertEqual(gg.detect_languages(self.root), ["rust"])

    def test_empty_folder(self):
        self.assertEqual(gg.detect_languages(self.root), [])

    def test_not_a_directory(self):
        with self.assertRaises(NotADirectoryError):
            gg.detect_languages(os.path.join(self.root, "missing"))


class BuildTests(unittest.TestCase):
    def test_no_duplicate_rules(self):
        content = gg.build_gitignore(["python", "node"], [])
        rules = [ln for ln in content.splitlines()
                 if ln and not ln.startswith("#")]
        self.assertEqual(len(rules), len(set(rules)))
        self.assertIn("__pycache__/", rules)
        self.assertIn("node_modules/", rules)

    def test_extras_included(self):
        content = gg.build_gitignore([], gg.DEFAULT_EXTRAS)
        self.assertIn(".env", content)
        self.assertIn(".DS_Store", content)

    def test_unknown_template(self):
        with self.assertRaises(ValueError):
            gg.build_gitignore(["cobol"], [])

    def test_merge_adds_only_missing(self):
        existing = "node_modules/\ncustom.txt"
        merged = gg.merge_gitignore(existing, "node_modules/\ndist/\n")
        self.assertTrue(merged.startswith("node_modules/\ncustom.txt\n"))
        self.assertEqual(merged.count("node_modules/"), 1)
        self.assertIn("dist/", merged)

    def test_merge_nothing_new(self):
        existing = "dist/\n"
        self.assertEqual(gg.merge_gitignore(existing, "# c\ndist/\n"), existing)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        touch(self.root, "app.py")
        self.target = os.path.join(self.root, ".gitignore")

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        with open(self.target, encoding="utf-8") as fh:
            return fh.read()

    def test_writes_file(self):
        code, _, err = run_main([self.root])
        self.assertEqual(code, 0)
        self.assertIn("python", err)
        self.assertIn("__pycache__/", self.read())

    def test_refuses_overwrite_without_flag(self):
        touch(self.root, ".gitignore", "keep\n")
        code, _, err = run_main([self.root])
        self.assertEqual(code, 1)
        self.assertIn("ya existe", err)
        self.assertEqual(self.read(), "keep\n")

    def test_merge_keeps_existing(self):
        touch(self.root, ".gitignore", "keep\n")
        code, _, _ = run_main([self.root, "--merge"])
        self.assertEqual(code, 0)
        content = self.read()
        self.assertTrue(content.startswith("keep\n"))
        self.assertIn("__pycache__/", content)

    def test_force_overwrites(self):
        touch(self.root, ".gitignore", "keep\n")
        code, _, _ = run_main([self.root, "--force"])
        self.assertEqual(code, 0)
        self.assertNotIn("keep", self.read())

    def test_stdout_does_not_write(self):
        code, out, _ = run_main([self.root, "--stdout", "--lang", "go",
                                 "--no-extras"])
        self.assertEqual(code, 0)
        self.assertIn("go.work", out)
        self.assertNotIn(".DS_Store", out)
        self.assertFalse(os.path.exists(self.target))

    def test_unknown_lang(self):
        code, _, err = run_main([self.root, "--lang", "cobol"])
        self.assertEqual(code, 2)
        self.assertIn("cobol", err)

    def test_list(self):
        code, out, _ = run_main(["--list"])
        self.assertEqual(code, 0)
        self.assertIn("python", out)

    def test_missing_path(self):
        code, _, err = run_main([os.path.join(self.root, "nope")])
        self.assertEqual(code, 1)
        self.assertIn("Error", err)


if __name__ == "__main__":
    unittest.main()
