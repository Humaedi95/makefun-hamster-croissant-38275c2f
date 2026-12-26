# Hamster vs Croissant: The Wordless Rescue

[![make.fun · u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f.svg)](https://make.fun/bounty/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)
[![rank](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/Humaedi95/makefun-hamster-croissant-38275c2f/rank.svg)](https://make.fun/bounty/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)
[![reward](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/Humaedi95/makefun-hamster-croissant-38275c2f/reward.svg)](https://make.fun/bounty/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)

A wordless comedy picture, painted entirely by code: a tiny, determined
hamster in a red headband strains to haul an enormous golden croissant
across a cozy kitchen counter by a rope tied around its tip. Squeezed-shut
eyes, puffed cheeks, flying sweat drops, braced sliding feet, a crumb
trail, and the empty plate it escaped from tell the whole story — no
captions, no speech, no lettering in the image.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (1024×768 PNG), falling back to `./entry.png`
if `/output` is not writable.

## How it works

`main.py` is a hand-written rasterizer using only the Python standard
library (`zlib`, `struct`, `math`, `random` with a fixed seed) — no Pillow,
no image assets. It draws the kitchen (tiled backsplash, sunny window,
wooden counter), builds the croissant from overlapping oriented segments
along a crescent spine with baked ridges and glossy highlights, and paints
the hamster with rotated ellipses, thick lines, and polygons. Output is
deterministic.
