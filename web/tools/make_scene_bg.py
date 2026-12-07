"""Viewer stopgap: the approved style-board scene without Mortimer, as the world background.

Takes build_scene() from design/tools/make_style_board.py (Art owns it) and stops it just
before Mortimer and his bubble are drawn, so the Viewer can animate its own Mortimer on top.
Nothing in design/ is changed. Replace with Art's own background export when it lands
(change request in web/README.md).

Run from the repo root:  py web/tools/make_scene_bg.py
"""
import inspect
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "design", "tools"))
import make_style_board as sb  # noqa: E402

src = inspect.getsource(sb.build_scene)
cut = src.index("    # Mortimer, with a cast shadow")
src = src[:cut] + "    return cv\n"
src = src.replace("def build_scene():", "def build_scene_bg():")
ns = dict(vars(sb))
exec(src, ns)
cv = ns["build_scene_bg"]()
out = os.path.join(ROOT, "web", "assets", "scene-bg.png")
cv.to_image(1).save(out)
print(f"Wrote {out} ({sb.W}x{sb.H})")
