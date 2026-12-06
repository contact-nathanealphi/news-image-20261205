# Saturday 5 December 2026 — the day's world news in one image

[![make.fun bounty](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/contact-nathanealphi/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/contact-nathanealphi/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205)

Entry for the make.fun bounty [news-image-20261205](https://make.fun/bounty/news-image-20261205):
one 1024×1024 image summing up the world news of Saturday 5 December 2026.

![entry](entry.png)

## How it works

`main.py` (Python + Pillow, standard drawing only — no network, no clock,
fixed seeds) draws the whole front page with vector shapes and text:

- 39 numbered, dated stories across six continents: 3 lead scenes
  (Gambia's marble-vote election, the Kyiv/Kaniv strikes, the Fort Hood
  execution), 10 drawn cards, a pin map, and 26 sourced briefs. Every
  story carries a printed source and a status label (OFFICIAL /
  CONFIRMED / REPORTED / TODAY / FRI→SAT).
- A numbers strip and a UTC timeline of the day.
- A date-check footer naming the stories left out because they were
  not 5 December news, so the page's dating can be audited at a glance.
- The Gambia count is printed as reported (Alkamba Times live feed,
  32.1% in at 07:59 GMT) with no winner declared; the IEC result was
  due Sunday night.

The render is quantized to at most 100,000 bytes (99,783 bytes). If
Pillow or the bundled DejaVu fonts are unavailable, the program
validates and copies the bundled `entry.png` instead, byte for byte.

Run it with:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT (see LICENSE). Bundled DejaVu fonts under the DejaVu Fonts License.
