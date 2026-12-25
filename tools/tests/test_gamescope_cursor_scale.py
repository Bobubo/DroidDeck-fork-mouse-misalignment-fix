from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH_0101 = ROOT / "tools/gamescope/patches/0101-nested-wayland-cursor-routing.patch"
PATCH_0154 = ROOT / "tools/gamescope/patches/0154-cursor-follows-windows-away-from-the-origin.patch"
PATCH_0159 = ROOT / "tools/gamescope/patches/0159-nested-composited-cursor-hotspot.patch"
PATCH_0160 = ROOT / "tools/gamescope/patches/0160-match-xwayland-pointer-and-cursor-to-swapchain.patch"
CPP_TEST = ROOT / "tools/gamescope/tests/cursor-in-window.cpp"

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


HARNESS = r'''
#include "cursor_in_window.h"
#include "Utils/CursorRouting.h"

#include <algorithm>
#include <cassert>
#include <cmath>

int main()
{
	using namespace gamescope;

	const int outW = 2400, winW = 1600, swapW = 1280;
	const window_scale_sizes_t sx = window_scale_sizes( true, winW, swapW, 0 );
	const float baseScale = 1080.0f / 720.0f;
	const float baseOffset = ( outW - sx.pictureSize * baseScale ) / 2.0f;
	const float inputScale = window_input_scale( baseScale, sx.rawPictureSize, sx.rawInputSize );
	const auto [boundW, boundH] = surface_input_extent( true, winW, 720, true, swapW, 720, 1600, 720 );
	assert( boundW == 1600 && boundH == 720 );

	for ( int hostX : { 240, 600, 1200, 1800, 2159 } )
	{
		float tx = output_to_window_input( float( hostX ), -baseOffset, 1.0f / inputScale );
		tx = std::clamp( tx, 0.0f, boundW - 0.1f );
		const int x11RootX = int( tx );
		const int winX = cursor_in_window( x11RootX, 0, false );
		const float hotspotOutX = cursor_on_output( winX, sx.zoomInputSize, inputScale, baseOffset, false );
		const float layerTopLeftX = CursorLayerPosition( hotspotOutX, 16, 1.5f, false );
		const float renderedHotspotX = layerTopLeftX + 16 * 1.5f;
		assert( std::fabs( renderedHotspotX - float( hostX ) ) <= inputScale );
	}

	const float leftClamp = std::clamp( output_to_window_input( 40.0f, -baseOffset, 1.0f / inputScale ), 0.0f, boundW - 0.1f );
	const float rightClamp = std::clamp( output_to_window_input( 2360.0f, -baseOffset, 1.0f / inputScale ), 0.0f, boundW - 0.1f );
	assert( leftClamp == 0.0f );
	assert( std::fabs( rightClamp - 1599.9f ) < 1e-3f );
	return 0;
}
'''


class GamescopeCursorScaleTest(unittest.TestCase):
    def _write_headers(self, tmp_dir):
        src = Path(tmp_dir) / "src"
        utils = src / "Utils"
        utils.mkdir(parents=True)
        ciw = apply_file_patch([], PATCH_0154.read_text(), "src/cursor_in_window.h")
        ciw = apply_file_patch(ciw, PATCH_0160.read_text(), "src/cursor_in_window.h")
        (src / "cursor_in_window.h").write_text("\n".join(ciw) + "\n")
        cr = apply_file_patch([], PATCH_0101.read_text(), "src/Utils/CursorRouting.h")
        cr = apply_file_patch(cr, PATCH_0159.read_text(), "src/Utils/CursorRouting.h")
        (utils / "CursorRouting.h").write_text("\n".join(cr) + "\n")
        return src

    def test_cursor_in_window_cpp_suite_passes(self):
        compiler = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
        if not compiler:
            self.skipTest("no C++ compiler")
        with tempfile.TemporaryDirectory() as tmp:
            src = self._write_headers(tmp)
            exe = Path(tmp) / "test-cursor-in-window"
            subprocess.run(
                [compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG", "-I", str(src), str(CPP_TEST), "-o", str(exe)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_end_to_end_pillarboxed_swapchain_and_hotspot_alignment(self):
        compiler = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
        if not compiler:
            self.skipTest("no C++ compiler")
        with tempfile.TemporaryDirectory() as tmp:
            src = self._write_headers(tmp)
            harness_cpp = Path(tmp) / "harness.cpp"
            harness_exe = Path(tmp) / "harness"
            harness_cpp.write_text(HARNESS)
            subprocess.run(
                [compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG", "-I", str(src), str(harness_cpp), "-o", str(harness_exe)],
                check=True,
            )
            subprocess.run([str(harness_exe)], check=True)

    def test_patch_wires_xwayland_extent_and_swapchain_input_scale(self):
        patch = PATCH_0160.read_text()
        self.assertIn("surface_input_extent(", patch)
        self.assertIn("window_scale_sizes(", patch)
        self.assertIn("window_input_scale(", patch)
        self.assertIn("frameInfo->focusedWindowScale = { 1.0f / inputScaleRatio_x, 1.0f / inputScaleRatio_y };", patch)
        self.assertIn("w->xwayland().surface.width = ce->width;", patch)
        self.assertIn("new_win->xwayland().surface.width = new_win->xwayland().a.width;", patch)
        self.assertNotIn("surf->width = 0;", patch)
        self.assertNotIn("surf->height = 0;", patch)
        self.assertNotIn("wlserver_x11_surface_info_init(", patch.split("diff --git a/src/wlserver.cpp")[1])
        self.assertNotIn("wlserver_x11_surface_info_finish(", patch.split("diff --git a/src/wlserver.cpp")[1])


if __name__ == "__main__":
    unittest.main()
