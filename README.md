# playwright-demo-recorder

Scripted browser tutorial and product demo recorder built on **Playwright** with injected DOM visual overlays (smooth animated cursor, highlight bounding box, floating callouts, full-screen chapter banners) and exact audio/voiceover cue timestamps (`timeline.json`).

## Why this exists

Recording product demos by hand or stepping through a live agent browser produces jerky pacing and audio/video drift:
- **Zero-token recording:** Write a deterministic Python script once; Playwright records `.webm` chapters locally at `1280x720` (`720p`).
- **Clear visual guidance:** Smooth cubic-bezier cursor movement, click pulse animation, element highlight box, and adaptive callout positioning.
- **Exact voiceover sync (`timeline.json`):** Call `rec.mark(chapter, cue_id)` right as each visual highlight starts so downstream video/TTS pipelines (`MoviePy`, `ffmpeg`) align voice clips to the exact frame without manual guessing.

## Quick Start

```bash
git clone https://github.com/hugprat/playwright-demo-recorder.git
cd playwright-demo-recorder
pip install playwright
playwright install chromium

python3 examples/record_example.py
```

## Core API (`demo_recorder.py`)

```python
from demo_recorder import DemoRecorder

with DemoRecorder("./out/raw", viewport=(1280, 720)) as rec:
    ctx, page = rec.new_chapter_context()
    page.goto("https://example.com", wait_until="domcontentloaded")

    rec.banner(page, "Chapter 1", "Key workflow overview", duration=1.8)
    rec.mark("chapter_01", "vo_01")
    rec.focus(page, "h1", label="Main heading", hold=2.0)

    rec.mark("chapter_01", "vo_02")
    rec.click_demo(page, "a", label="Open details", pause_before=1.2, pause_after=1.8)

    rec.clear_overlay(page)
    rec.finish_chapter(ctx, page, "chapter_01.webm")
    rec.save_timeline("./out/timeline.json")
```

## License

MIT — Copyright (c) 2026 Hugo Prat
