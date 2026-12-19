"""Рендер кадрів: python3 render.py frames A B out.mp4 | still T out.png  (як раніше)."""
import subprocess, sys
import skia
from .gfx import W, H


def render_range(draw_frame, f0, f1, out, fps=30):
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                          "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        draw_frame(cv, f / fps)
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close(); p.wait()


def main(draw_frame, fps=30):
    mode = sys.argv[1]
    if mode == "still":
        surf = skia.Surface(W, H)
        draw_frame(surf.getCanvas(), float(sys.argv[2]))
        surf.makeImageSnapshot().save(sys.argv[3], skia.kPNG)
    else:
        render_range(draw_frame, int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], fps)
