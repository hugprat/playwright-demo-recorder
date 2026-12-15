"""Reusable Playwright helpers for scripted tutorial recording with visual overlays."""

from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path
from typing import Optional, Tuple

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

OVERLAY_CSS = """
#pw-demo-cursor {
  position: fixed;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(255, 68, 68, 0.92);
  border: 3px solid #ffffff;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.45);
  pointer-events: none;
  z-index: 2147483647;
  transform: translate(-50%, -50%);
  transition: left 0.7s cubic-bezier(0.22, 1, 0.36, 1), top 0.7s cubic-bezier(0.22, 1, 0.36, 1), transform 0.15s ease;
  display: none;
}
#pw-demo-cursor.clicking {
  transform: translate(-50%, -50%) scale(0.75);
  background: #ffaa00;
}
#pw-demo-highlight {
  position: fixed;
  border: 3px solid #ff4444;
  border-radius: 8px;
  background: rgba(255, 68, 68, 0.10);
  box-shadow: 0 0 0 4px rgba(255, 68, 68, 0.22);
  pointer-events: none;
  z-index: 2147483645;
  transition: all 0.25s ease;
  display: none;
}
#pw-demo-callout {
  position: fixed;
  max-width: 340px;
  padding: 8px 14px;
  border-radius: 8px;
  background: rgba(17, 24, 39, 0.94);
  color: #ffffff;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.35;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  border: 1px solid rgba(255, 255, 255, 0.18);
  pointer-events: none;
  z-index: 2147483646;
  display: none;
}
#pw-demo-banner {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.86);
  color: #ffffff;
  display: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 32px;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  z-index: 2147483647;
}
#pw-demo-banner h1 {
  margin: 0 0 12px 0;
  font-size: 38px;
  font-weight: 800;
}
#pw-demo-banner p {
  margin: 0;
  font-size: 20px;
  color: #cbd5e1;
  max-width: 720px;
}
"""

OVERLAY_INIT_JS = """
(() => {
  if (document.getElementById('pw-demo-style')) return;
  const style = document.createElement('style');
  style.id = 'pw-demo-style';
  style.textContent = __CSS__;
  document.head.appendChild(style);

  for (const id of ['pw-demo-highlight', 'pw-demo-callout', 'pw-demo-cursor', 'pw-demo-banner']) {
    const el = document.createElement('div');
    el.id = id;
    document.body.appendChild(el);
  }
})();
"""


class DemoRecorder:
    """Manages Playwright browser/video recording and DOM tutorial overlays."""

    def __init__(
        self,
        out_dir: str | Path,
        viewport: Tuple[int, int] = (1280, 720),
        headless: bool = True,
        executable_path: Optional[str] = None,
    ) -> None:
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.viewport = {"width": viewport[0], "height": viewport[1]}
        self.headless = headless
        self.executable_path = executable_path or os.environ.get("CHROMIUM_PATH") or (
            "/usr/bin/chromium" if os.path.exists("/usr/bin/chromium") else None
        )
        self._pw: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._chapter_t0: float = 0.0
        self._timeline: dict[str, list[dict]] = {}

    def __enter__(self) -> "DemoRecorder":
        self._pw = sync_playwright().start()
        launch_kwargs: dict = {"headless": self.headless}
        if self.executable_path:
            launch_kwargs["executable_path"] = self.executable_path
        self._browser = self._pw.chromium.launch(**launch_kwargs)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()

    def new_chapter_context(self) -> Tuple[BrowserContext, Page]:
        """Create a fresh recording context + page for a single chapter."""
        assert self._browser is not None
        ctx = self._browser.new_context(
            viewport=self.viewport,
            record_video_dir=str(self.out_dir),
            record_video_size=self.viewport,
        )
        page = ctx.new_page()
        self._chapter_t0 = time.monotonic()
        return ctx, page

    def finish_chapter(self, ctx: BrowserContext, page: Page, target_name: str) -> Path:
        """Close context, flush video, and rename it to target_name (.webm)."""
        video = page.video
        ctx.close()
        assert video is not None
        src = Path(video.path())
        dst = self.out_dir / target_name
        if dst.exists():
            dst.unlink()
        shutil.move(str(src), str(dst))
        return dst

    def mark(self, chapter_name: str, vo_id: str) -> float:
        """Record elapsed timestamp (seconds) in the chapter for a voiceover cue."""
        t = round(max(0.0, time.monotonic() - self._chapter_t0), 3)
        self._timeline.setdefault(chapter_name, []).append({"vo_id": vo_id, "t": t})
        return t

    def save_timeline(self, path: str | Path) -> Path:
        """Write recorded voiceover cue timestamps to JSON."""
        p = Path(path)
        p.write_text(json.dumps(self._timeline, indent=2), encoding="utf-8")
        return p

    def inject_overlay(self, page: Page) -> None:
        """Ensure overlay DOM elements and styles exist on the current page."""
        js = OVERLAY_INIT_JS.replace("__CSS__", repr(OVERLAY_CSS))
        page.evaluate(js)

    def clear_overlay(self, page: Page) -> None:
        """Hide highlight, cursor, callout, and banner."""
        page.evaluate(
            """() => {
              for (const id of ['pw-demo-highlight', 'pw-demo-callout', 'pw-demo-cursor', 'pw-demo-banner']) {
                const el = document.getElementById(id);
                if (el) el.style.display = 'none';
              }
            }"""
        )

    def banner(self, page: Page, title: str, subtitle: str = "", duration: float = 2.0) -> None:
        """Show a full-screen chapter title overlay inside the recording."""
        self.inject_overlay(page)
        page.evaluate(
            """([t, s]) => {
              const b = document.getElementById('pw-demo-banner');
              b.innerHTML = '';
              const h1 = document.createElement('h1');
              h1.textContent = t;
              b.appendChild(h1);
              if (s) {
                const p = document.createElement('p');
                p.textContent = s;
                b.appendChild(p);
              }
              b.style.display = 'flex';
            }""",
            [title, subtitle],
        )
        time.sleep(duration)
        page.evaluate("() => { document.getElementById('pw-demo-banner').style.display = 'none'; }")

    def focus(self, page: Page, selector: str, label: str = "", hold: float = 1.8) -> None:
        """Scroll selector into view, highlight it, move visual cursor, and show optional callout."""
        self.inject_overlay(page)
        loc = page.locator(selector).first
        loc.scroll_into_view_if_needed()
        box = loc.bounding_box()
        if not box:
            raise RuntimeError(f"Element not visible for selector: {selector}")

        cx = box["x"] + box["width"] / 2
        cy = box["y"] + box["height"] / 2
        page.evaluate(
            """([box, cx, cy, label, vw, vh]) => {
              const hl = document.getElementById('pw-demo-highlight');
              hl.style.left = (box.x - 4) + 'px';
              hl.style.top = (box.y - 4) + 'px';
              hl.style.width = (box.width + 8) + 'px';
              hl.style.height = (box.height + 8) + 'px';
              hl.style.display = 'block';

              const cur = document.getElementById('pw-demo-cursor');
              cur.style.display = 'block';
              cur.style.left = cx + 'px';
              cur.style.top = cy + 'px';

              const co = document.getElementById('pw-demo-callout');
              if (label) {
                co.textContent = label;
                co.style.display = 'block';
                const left = Math.min(Math.max(12, box.x), vw - 360);
                const top = (box.y + box.height + 56 < vh) ? (box.y + box.height + 12) : Math.max(12, box.y - 48);
                co.style.left = left + 'px';
                co.style.top = top + 'px';
              } else {
                co.style.display = 'none';
              }
            }""",
            [box, cx, cy, label, self.viewport["width"], self.viewport["height"]],
        )
        time.sleep(hold)

    def click_demo(
        self,
        page: Page,
        selector: str,
        label: str = "",
        pause_before: float = 1.2,
        pause_after: float = 1.8,
    ) -> None:
        """Highlight target, animate click pulse, click real element, and pause."""
        self.focus(page, selector, label=label, hold=pause_before)
        page.evaluate("() => document.getElementById('pw-demo-cursor')?.classList.add('clicking')")
        time.sleep(0.15)
        page.locator(selector).first.click()
        page.evaluate("() => document.getElementById('pw-demo-cursor')?.classList.remove('clicking')")
        time.sleep(pause_after)
