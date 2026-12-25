from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH_0153 = ROOT / "tools/gamescope/patches/0153-reach-windows-larger-on-one-axis.patch"
PATCH_0158 = ROOT / "tools/gamescope/patches/0158-fit-x-screen-to-steam-game-windows.patch"
CPP_TEST = ROOT / "tools/gamescope/tests/screen-fit.cpp"

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@")


def apply_file_patch(lines, patch_text, rel_path):
    current = None
    i = 0
    raw = patch_text.splitlines()
    out = list(lines)
    delta = 0
    while i < len(raw):
        line = raw[i]
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else line[4:]
            i += 1
            continue
        m = HUNK_RE.match(line)
        if current == rel_path and m:
            old_start = int(m.group(1))
            idx = 0 if old_start == 0 else old_start - 1 + delta
            i += 1
            removed = 0
            replacement = []
            while i < len(raw) and not raw[i].startswith(("@@ ", "diff --git ", "--- ", "+++ ")):
                hline = raw[i]
                if hline.startswith("+"):
                    replacement.append(hline[1:])
                elif hline.startswith("-"):
                    removed += 1
                elif hline.startswith(" "):
                    assert out[idx + removed] == hline[1:]
                    replacement.append(hline[1:])
                    removed += 1
                i += 1
            out[idx:idx + removed] = replacement
            delta += len(replacement) - removed
            continue
        i += 1
    return out


class GamescopeScreenFitTest(unittest.TestCase):
    def test_screen_fit_header_and_cpp_suite_pass(self):
        compiler = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
        if not compiler:
            self.skipTest("no C++ compiler")
        lines = apply_file_patch([], PATCH_0153.read_text(), "src/screen_fit.h")
        lines = apply_file_patch(lines, PATCH_0158.read_text(), "src/screen_fit.h")
        with tempfile.TemporaryDirectory() as tmp:
            inc = Path(tmp) / "src"
            inc.mkdir()
            (inc / "screen_fit.h").write_text("\n".join(lines) + "\n")
            exe = Path(tmp) / "test-screen-fit"
            subprocess.run(
                [compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG", "-I", str(inc), str(CPP_TEST), "-o", str(exe)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_steam_games_use_single_axis_and_centered_fit_unless_override_redirect(self):
        patch = PATCH_0158.read_text()
        self.assertIn("return !override_redirect;", patch)
        self.assertIn("w >= 32 && h >= 32 && w <= 8192 && h <= 8192", patch)
        self.assertIn("const bool bSingleAxis = bGame && screen_fit_single_axis(", patch)


if __name__ == "__main__":
    unittest.main()
