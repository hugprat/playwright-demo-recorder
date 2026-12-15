"""Minimal offline example recording a local HTML string via data: URL."""

from pathlib import Path

from demo_recorder import DemoRecorder

HTML = """<!doctype html>
<html>
<body style="font-family:sans-serif;padding:48px;">
  <h1>Product Demo</h1>
  <p>Automated Playwright tutorial recording with visual overlays.</p>
  <button id="cta" onclick="this.textContent='Clicked!'">Run Action</button>
</body>
</html>"""


def main() -> None:
    out = Path("./out")
    with DemoRecorder(out / "raw", viewport=(1280, 720)) as rec:
        ctx, page = rec.new_chapter_context()
        page.set_content(HTML)
        rec.banner(page, "Chapter 1", "Quick walkthrough", duration=1.0)
        rec.mark("chapter_01", "vo_intro")
        rec.focus(page, "h1", label="Page heading", hold=1.0)
        rec.mark("chapter_01", "vo_cta")
        rec.click_demo(page, "#cta", label="Trigger action", pause_before=0.8, pause_after=1.0)
        rec.clear_overlay(page)
        rec.finish_chapter(ctx, page, "chapter_01.webm")
        rec.save_timeline(out / "timeline.json")


if __name__ == "__main__":
    main()
