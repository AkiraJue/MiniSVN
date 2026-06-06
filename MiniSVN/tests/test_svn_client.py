import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from minisvn.errors import MiniSVNError
from minisvn.svn_client import SVNClient, parse_status


WORKING_COPY = Path("/tmp/work").resolve()


class SVNClientTests(unittest.TestCase):
    def test_parse_status_output(self) -> None:
        entries = parse_status("M       src/main.py\n?       new.txt\nA  +    copied.txt\n")

        self.assertEqual(entries[0].code, "M")
        self.assertEqual(entries[0].path, "src/main.py")
        self.assertEqual(entries[1].code, "?")
        self.assertEqual(entries[1].path, "new.txt")
        self.assertEqual(entries[2].code, "A  +")
        self.assertEqual(entries[2].path, "copied.txt")

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_status_runs_svn_status(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 0, "M file.txt\n", "")

        result = SVNClient(WORKING_COPY).status(["file.txt"])

        self.assertEqual(result.stdout, "M file.txt\n")
        run_mock.assert_called_once_with(
            ["svn", "status", "file.txt"],
            cwd=WORKING_COPY,
            text=True,
            capture_output=True,
            check=False,
        )

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_update_accepts_revision(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 0, "Updated to revision 10.\n", "")

        SVNClient(WORKING_COPY).update(["src"], "10")

        run_mock.assert_called_once_with(
            ["svn", "update", "-r", "10", "src"],
            cwd=WORKING_COPY,
            text=True,
            capture_output=True,
            check=False,
        )

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_commit_passes_message_and_paths(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 0, "Committed revision 11.\n", "")

        SVNClient(WORKING_COPY).commit("fix bug", ["file.txt"])

        run_mock.assert_called_once_with(
            ["svn", "commit", "-m", "fix bug", "file.txt"],
            cwd=WORKING_COPY,
            text=True,
            capture_output=True,
            check=False,
        )

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_revert_can_be_recursive(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 0, "Reverted 'src'\n", "")

        SVNClient(WORKING_COPY).revert(["src"], recursive=True)

        run_mock.assert_called_once_with(
            ["svn", "revert", "--recursive", "src"],
            cwd=WORKING_COPY,
            text=True,
            capture_output=True,
            check=False,
        )

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_log_accepts_limit(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 0, "------------------------------------------------------------------------\n", "")

        SVNClient(WORKING_COPY).log(["."], limit=5)

        run_mock.assert_called_once_with(
            ["svn", "log", "--limit", "5", "."],
            cwd=WORKING_COPY,
            text=True,
            capture_output=True,
            check=False,
        )

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_diff_runs_svn_diff(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 0, "--- file.txt\n", "")

        SVNClient(WORKING_COPY).diff(["file.txt"])

        run_mock.assert_called_once_with(
            ["svn", "diff", "file.txt"],
            cwd=WORKING_COPY,
            text=True,
            capture_output=True,
            check=False,
        )

    @patch("minisvn.svn_client.shutil.which", return_value="/usr/bin/svn")
    @patch("minisvn.svn_client.subprocess.run")
    def test_svn_error_is_user_facing(self, run_mock, _which_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(["svn"], 1, "", "svn: E155007: not a working copy\n")

        with self.assertRaisesRegex(MiniSVNError, "not a working copy"):
            SVNClient(WORKING_COPY).status()

    @patch("minisvn.svn_client.shutil.which", return_value=None)
    def test_missing_svn_binary_is_user_facing(self, _which_mock) -> None:
        with self.assertRaisesRegex(MiniSVNError, "brew install subversion"):
            SVNClient(WORKING_COPY).status()


if __name__ == "__main__":
    unittest.main()
