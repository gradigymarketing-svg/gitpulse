import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import gitpulse  # noqa: E402

SAMPLE = (
    "@@aaa\tAlice\t2026-03-02T10:15:00+05:30\n"
    "10\t2\tsrc/app.py\n"
    "-\t-\tlogo.png\n"
    "\n"
    "@@bbb\tBob\t2026-03-03T23:40:00+00:00\n"
    "1\t1\tsrc/app.py\n"
)


class ParseTests(unittest.TestCase):
    def test_parse_and_binary_files(self):
        commits = gitpulse.parse_log(SAMPLE)
        self.assertEqual(len(commits), 2)
        self.assertEqual(commits[0].files, [("src/app.py", 10, 2), ("logo.png", 0, 0)])

    def test_analyze(self):
        r = gitpulse.analyze(gitpulse.parse_log(SAMPLE), top=3)
        self.assertEqual(r["total_commits"], 2)
        self.assertEqual(r["total_authors"], 2)
        self.assertEqual(r["by_weekday"]["Mon"], 1)  # 2026-03-02 is a Monday
        self.assertEqual(r["by_hour"][23], 1)
        self.assertEqual(r["hot_files"][0], {"path": "src/app.py", "churn": 14})

    def test_empty(self):
        r = gitpulse.analyze([])
        self.assertEqual(gitpulse.render(r), "No commits found.")


class EndToEnd(unittest.TestCase):
    def test_real_repo(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
            git("init", "-q")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "Tester")
            with open(os.path.join(d, "a.txt"), "w") as f:
                f.write("hello\nworld\n")
            git("add", ".")
            git("commit", "-qm", "first")
            commits = gitpulse.parse_log(gitpulse.run_git_log(d, None, None))
            self.assertEqual(len(commits), 1)
            self.assertEqual(commits[0].author, "Tester")
            self.assertEqual(commits[0].files, [("a.txt", 2, 0)])
            report = gitpulse.analyze(commits)
            json.dumps(report)  # must be serializable


if __name__ == "__main__":
    unittest.main()
