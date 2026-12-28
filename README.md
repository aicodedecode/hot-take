# Hot Take

A made-up lipstick brand. Scroll and the lipstick paints the page: it draws through the headline, melts, gets poured into a mold, sets in the cold, and smears across the screen. All of it is 3D, rendered with Blender's Cycles and composited into a static page. No build step, no backend.

The three shade buttons repaint the page.

Live at https://aicodedecode.github.io/hot-take/

## Build it yourself

```bash
python3 -m pip install bpy==5.0.1 opencv-python-headless numpy pillow playwright
python3 -m playwright install chromium
python3 scripts/render_all.py --draft   # quick preview, around half an hour
python3 scripts/render_all.py           # full quality, about an hour on an M2
```

The finished page lands in `work/web`. Serve it with any static server. The font is Instrument Sans, under the SIL Open Font License (see `assets/fonts/instrument-sans-LICENSE.txt`).

Every push to `main` runs the draft render on GitHub Actions and deploys the result to Pages.
