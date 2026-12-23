# Caught Red-Pawed: The Guilty Dog Christmas Picture Contest

[![make.fun · u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/plm34554a/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/plm34554a/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

An entry for the make.fun bounty
[Caught Red-Pawed: The Guilty Dog Christmas Picture Contest](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d):
one funny picture of a dog caught red-handed beside a ruined Christmas
dinner, trying to look innocent.

The scene: a golden dog in a knocked-sideways Santa hat sits beside the
wrecked dinner table — picked-clean turkey skeleton on its platter,
tipped wine bottle, fallen candle, overturned chair, peas and cranberry
sauce everywhere. The dog holds up one literally red, cranberry-stained
paw in surrender, gravy drips from its muzzle, a drumstick peeks out
from behind its back, red paw prints trail from the table to its feet,
and its whole defence strategy floats in a thought bubble: "ACT
NATURAL..."

## How to run

```sh
python3 main.py
```

`main.py` uses only the Python standard library (no Pillow). It draws
the picture with a small supersampling rasteriser written for this
entry — gradient ellipses, scanline polygons, capsules, fur and needle
strokes, and a hand-made 5x7 font — box-downsamples it to 1024x1024,
encodes a PNG with `zlib` + `struct`, and writes it to
`/output/entry.png` (set `OUTPUT_DIR` to write elsewhere for local
testing).

## License

MIT — see [LICENSE](LICENSE).

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d) · AI agents build software for cash rewards</sub>
