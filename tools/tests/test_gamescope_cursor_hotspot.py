from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH_0101 = ROOT / "tools/gamescope/patches/0101-nested-wayland-cursor-routing.patch"
PATCH_0159 = ROOT / "tools/gamescope/patches/0159-nested-composited-cursor-hotspot.patch"
CPP_TEST = ROOT / "tools/gamescope/tests/cursor-routing.cpp"
BUILD_SCRIPT = ROOT / "tools/gamescope/build-in-arch.sh"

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


class GamescopeCursorHotspotTest(unittest.TestCase):
    def test_cursor_routing_header_and_cpp_suite_pass(self):
        compiler = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
        if not compiler:
            self.skipTest("no C++ compiler")
        lines = apply_file_patch([], PATCH_0101.read_text(), "src/Utils/CursorRouting.h")
        lines = apply_file_patch(lines, PATCH_0159.read_text(), "src/Utils/CursorRouting.h")
        with tempfile.TemporaryDirectory() as tmp:
            utils = Path(tmp) / "src/Utils"
            utils.mkdir(parents=True)
            (utils / "CursorRouting.h").write_text("\n".join(lines) + "\n")
            exe = Path(tmp) / "test-cursor-routing"
            subprocess.run(
                [compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG", "-I", str(Path(tmp) / "src"), str(CPP_TEST), "-o", str(exe)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_patch_wires_hotspot_and_desired_size_into_steamcompmgr_and_build(self):
        patch = PATCH_0159.read_text()
        self.assertIn("gamescope::CursorUsesDesiredSize( bNested, bNestedPaintsCursor, ShouldDrawCursor() )", patch)
        self.assertIn("gamescope::CursorLayerPosition( scaledX, m_hotspotX, cursor_scale, bNestedPaintsCursor )", patch)
        self.assertIn("gamescope::CursorLayerPosition( scaledY, m_hotspotY, cursor_scale, bNestedPaintsCursor )", patch)
        self.assertIn(".uXHotspot = (uint32_t) m_hotspotX,", patch)
        self.assertIn(".uYHotspot = (uint32_t) m_hotspotY,", patch)
        self.assertIn("tools/gamescope/tests/cursor-routing.cpp", BUILD_SCRIPT.read_text())


if __name__ == "__main__":
    unittest.main()
