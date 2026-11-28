# Mag Wheel Medic: website

A single-page site for Mag Wheel Medic, an alloy wheel repair and CNC diamond-cutting workshop in Edmondson Park, Sydney. Built by Aigentic Campaign.

| Folder | What it is |
|---|---|
| `site/` | **Source.** One `index.html` (inline CSS and JS, plus a three.js module for the 3D wheel) and `assets/`. |
| `dist/` | **Production build. This is what Vercel serves.** Self-hosted fonts, minified three.js and the binary meshopt GLB. No third-party requests. |
| `model/` | `wheel-meshopt.glb` (1.1 MB, production) and `wheel-quantized.glb` (1.7 MB, source of the preview's base64 copy). |
| `tools/` | `build.py` builds `dist/` from `site/`. `audit.py`, `qa.py` and `qa_scroll.py` are the Playwright QA harnesses. |

## Change → build → deploy
```bash
npm i three@0.160.0 @fontsource-variable/archivo @fontsource/ibm-plex-sans @fontsource/ibm-plex-mono   # once
# edit site/index.html
python3 tools/build.py        # rebuilds dist/  (set MWM_NODE_MODULES / MWM_DIST to override paths)
git add -A && git commit -m "…" && git push   # Vercel redeploys dist/ on push
```
Vercel has no build step (`vercel.json` sets `outputDirectory: dist`), so **always rebuild `dist/` before you commit.**

## Notes
- `*.vercel.app` URLs send `X-Robots-Tag: noindex`, so the preview domain isn't indexed. Canonical, OG and sitemap URLs assume `https://www.magwheelmedic.com.au/`. If the final domain is different, change them in `site/index.html` and `DOMAIN` in `tools/build.py`.
- The claude.ai artifact preview needs `site/assets/wheel.glb.b64.txt`, which is gitignored. Regenerate it with `base64 -w0 model/wheel-quantized.glb > site/assets/wheel.glb.b64.txt`.
- QA hooks: `?p=0..1` pins the 3D stage; `window.__setP(v)`; `window.__mwm.state()`.
