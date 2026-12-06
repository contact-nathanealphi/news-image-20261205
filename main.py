#!/usr/bin/env python3
"""news-image-20261205 entry: one 1024x1024 front page summing up
Saturday 5 December 2026 world news for the make.fun bounty
"Sum up 5 December's world news in one image".

39 numbered, dated, sourced stories across 6 continents: 3 lead
scenes (Gambia marble-vote election, Kyiv/Kaniv strikes, Fort Hood
execution), 10 drawn cards, a pin map, 26 sourced briefs, and a
date-check footer that names what was left out for not being
5 December news.

Output: writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output).
Two modes, same bytes either way: with Pillow available the page is
drawn and quantized to at most 100,000 bytes; without Pillow (or
without the DejaVu fonts) the bundled entry.png is validated
(PNG signature + IHDR 1024x1024) and copied byte for byte.
Deterministic: fixed seeds, no clock, no network.
"""
import os, struct, sys

OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT_PATH = os.path.join(OUT_DIR, "entry.png")
BUNDLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
BYTE_BUDGET = 100000


def copy_bundled():
    """Stdlib fallback: validate the bundled PNG, copy it unchanged."""
    with open(BUNDLED, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("bundled entry.png: bad PNG signature")
    if data[12:16] != b"IHDR":
        raise SystemExit("bundled entry.png: missing IHDR")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        raise SystemExit(f"bundled entry.png: {width}x{height}, want 1024x1024")
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "wb") as fh:
        fh.write(data)
    return data


def render():
    """Draw the front page with Pillow and return the picked PNG bytes."""
    import hashlib, io, math, random
    from PIL import Image, ImageDraw, ImageFont

    W = H = 1024
    NAVY = (14, 42, 71); CREAM = (247, 242, 231); INK = (28, 28, 30)
    RED = (178, 34, 34); GOLD = (196, 141, 44); MUT = (95, 90, 80)
    CARD = (255, 253, 248); LINE = (205, 196, 178)

    # Fonts ship in the repo (fonts/) so the render does not depend on
    # system font paths; fall back to the usual DejaVu system locations.
    _here = os.path.dirname(os.path.abspath(__file__))
    def _font(name):
        for cand in (os.path.join(_here, "fonts", name),
                     os.path.join("/usr/share/fonts/truetype/dejavu", name),
                     os.path.join("/usr/share/fonts/dejavu", name)):
            if os.path.exists(cand):
                return cand
        raise OSError(f"font not found: {name}")
    SER = _font("DejaVuSerif-Bold.ttf")
    SAN = _font("DejaVuSans.ttf")
    SANB = _font("DejaVuSans-Bold.ttf")

    def F(p, s): return ImageFont.truetype(p, s)
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img, "RGBA")
    problems = []

    def wrap(text, font, maxw):
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=font) <= maxw: cur = t
            else: lines.append(cur); cur = w
        if cur: lines.append(cur)
        return lines

    def text(x, y, s, font, fill=INK, anchor="la"):
        d.text((x, y), s, font=font, fill=fill, anchor=anchor)

    def para(x, y, s, font, maxw, lh, fill=INK, maxlines=99, tag=""):
        ls = wrap(s, font, maxw)
        if len(ls) > maxlines: problems.append(f"OVERFLOW {tag}: {ls}")
        for i, ln in enumerate(ls[:maxlines]):
            text(x, y + i * lh, ln, font, fill)
        return y + min(len(ls), maxlines) * lh

    def badge(x, y, label, color):
        f = F(SANB, 9); w = d.textlength(label, font=f) + 12
        d.rounded_rectangle([x - w, y, x, y + 15], 7, fill=color)
        text(x - w / 2, y + 7, label, f, (255, 255, 255), "mm")
        return w

    BADGES = {"TODAY": (124, 58, 150), "CONFIRMED": (30, 120, 60),
              "OFFICIAL": (30, 90, 170), "CLAIM": (190, 140, 30),
              "REPORTED": (160, 100, 40),
              "FRI PACTS": (90, 95, 110), "FRI 23:50": (90, 95, 110), "FRI\u2192SAT": (90, 95, 110)}

    def vgrad(x0, y0, x1, y1, top, bot):
        bands = 10  # posterized bands compress better after quantization
        for yy in range(y0, y1):
            b = min(bands - 1, int((yy - y0) / max(1, y1 - y0) * bands))
            t = b / (bands - 1)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            d.line([x0, yy, x1, yy], fill=c)

    def pin(x, y, n):
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=RED, outline=(255, 255, 255), width=2)
        text(x, y, str(n), F(SANB, 10), (255, 255, 255), "mm")

    # ---------- masthead ----------
    d.rectangle([0, 0, W, 92], fill=NAVY)
    text(16, 8, "THE WORLD IN ONE DAY", F(SANB, 12), GOLD)
    text(W - 16, 8, "39 DATED, SOURCED STORIES · 6 CONTINENTS · SAT 5 DEC 2026", F(SANB, 11), GOLD, "ra")
    text(W // 2, 26, "Saturday 5 December 2026", F(SER, 44), (255, 255, 255), "ma")
    dek = "Gambia votes \u00b7 12 killed in Ukraine strikes \u00b7 Hasan executed at Fort Hood \u00b7 Bitcoin plunges to $40,833 low"
    if d.textlength(dek, font=F(SANB, 12.5)) > W - 32: problems.append("OVERFLOW dek")
    text(W // 2, 74, dek, F(SANB, 12.5), (235, 220, 180), "ma")

    # ---------- numbers strip ----------
    strip = [("1,146,474", "Gambia voters today", "1"), ("12 dead", "Ukraine Sat; 148 fired", "2"),
             ("65 yrs", "before Hasan executed Sat", "3"), ("$43,079", "Bitcoin Sat close", "7"),
             ("1,000+", "freed at Reko Diq", "6"), ("26", "Fujian tunnel toll Sat", "12")]
    sw = (W - 32) / 6
    for i, (big, small, ref) in enumerate(strip):
        x = 16 + i * sw
        d.rounded_rectangle([x + 2, 98, x + sw - 2, 140], 6, fill=CARD, outline=LINE)
        text(x + 8, 102, big, F(SER, 17), NAVY)
        text(x + 8 + d.textlength(big, font=F(SER, 17)) + 2, 100, ref, F(SANB, 9), RED)
        if d.textlength(small, font=F(SAN, 9.5)) > sw - 14: problems.append(f"OVERFLOW strip {small}")
        text(x + 8, 124, small, F(SAN, 9.5), MUT)

    # ---------- lead scenes ----------
    def shadow(x0, y0, x1, y1, r=6):
        d.rounded_rectangle([x0 + 3, y0 + 3, x1 + 3, y1 + 3], r, fill=(0, 0, 0, 55))

    def scene_gambia(x0, y0, x1, y1):
        vgrad(x0, y0, x1, y1, (252, 220, 145), (238, 168, 78))
        d.ellipse([x0 + 16, y0 + 6, x0 + 48, y0 + 38], fill=(255, 242, 195))
        d.ellipse([x0 + 20, y0 + 10, x0 + 44, y0 + 34], fill=(255, 248, 215))
        # baobab silhouette right
        bx = x1 - 44
        d.polygon([(bx - 6, y1 - 20), (bx - 3, y0 + 34), (bx + 3, y0 + 34), (bx + 6, y1 - 20)], fill=(90, 60, 35))
        for dx, dy in [(-16, -8), (0, -14), (16, -8), (-10, -16), (10, -16)]:
            d.line([bx, y0 + 36, bx + dx, y0 + 36 + dy], fill=(90, 60, 35), width=3)
        d.ellipse([bx - 22, y0 + 5, bx + 22, y0 + 21], fill=(70, 110, 55))
        drums = [((200, 60, 50), "NPP"), ((40, 130, 70), "UDP"), ((50, 90, 180), "UNITE")]
        for i, (c, lab) in enumerate(drums):
            cx = x0 + 58 + i * 84
            shadow(cx - 30, y0 + 50, cx + 30, y1 - 26)
            d.rectangle([cx - 30, y0 + 52, cx + 30, y1 - 26], fill=c)
            d.rectangle([cx - 30, y0 + 52, cx - 20, y1 - 26], fill=tuple(min(255, v + 35) for v in c))
            d.ellipse([cx - 30, y0 + 44, cx + 30, y0 + 60], fill=tuple(min(255, v + 40) for v in c))
            d.ellipse([cx - 6, y0 + 47, cx + 6, y0 + 57], fill=(25, 25, 28))
            text(cx, y0 + 64, lab, F(SANB, 9.5), (255, 255, 255), "ma")
            d.rectangle([cx - 14, y0 + 76, cx + 14, y0 + 84], fill=(255, 255, 255))
            text(cx, y0 + 76, "●", F(SANB, 8), c, "ma")
        # marble mid-air with motion trail
        for t in range(4):
            d.ellipse([x0 + 46 + t * 5, y0 + 34 - t * 2, x0 + 52 + t * 5, y0 + 40 - t * 2], fill=(255, 255, 255, 120))
        d.ellipse([x0 + 64, y0 + 22, x0 + 80, y0 + 38], fill=(255, 255, 255), outline=(120, 100, 60), width=1)
        d.ellipse([x0 + 68, y0 + 25, x0 + 73, y0 + 30], fill=(255, 240, 200))
        text(x0 + 88, y0 + 24, "MARBLE VOTE", F(SANB, 8.5), (120, 70, 20))
        # queue of voters fully inside scene
        for i in range(6):
            vx = x0 + 30 + i * 44; vy = y1 - 10
            d.ellipse([vx - 4, vy - 13, vx + 4, vy - 5], fill=(40, 32, 28))
            d.rounded_rectangle([vx - 5, vy - 5, vx + 5, vy], 2, fill=(40, 32, 28))
        badge(x1 - 8, y0 + 25, "1,146,474 VOTERS", (30, 120, 60))

    def scene_ukraine_lead(x0, y0, x1, y1):
        # posterized night sky in 8 steps
        for si in range(8):
            t = si / 9
            c = tuple(int((16, 20, 48)[i] + ((56, 54, 88)[i] - (16, 20, 48)[i]) * t) for i in range(3))
            ya = y0 + int((y1 - y0) * si / 8); yb = y0 + int((y1 - y0) * (si + 1) / 8)
            d.rectangle([x0, ya, x1, yb], fill=c)
        for sx, sy in [(24, 12), (70, 8), (120, 16), (170, 10), (220, 18), (265, 8)]:
            d.ellipse([x0 + sx, y0 + sy, x0 + sx + 3, y0 + sy + 3], fill=(255, 220, 130))
        # lightning bolt left (Kyiv blackout)
        lx = x0 + 52
        d.polygon([(lx, y0 + 10), (lx + 12, y0 + 10), (lx + 4, y0 + 26), (lx + 14, y0 + 26),
                   (lx - 4, y0 + 46), (lx + 2, y0 + 30), (lx - 8, y0 + 30)], fill=(255, 215, 90))
        # transmission pylon, left third
        cx = x0 + 100
        d.polygon([(cx - 20, y1 - 20), (cx, y0 + 14), (cx + 20, y1 - 20)], outline=(185, 195, 215), width=2)
        d.line([cx - 27, y0 + 27, cx + 27, y0 + 27], fill=(185, 195, 215), width=2)
        d.line([cx - 20, y0 + 40, cx + 20, y0 + 40], fill=(185, 195, 215), width=1)
        d.line([cx - 13, y0 + 54, cx + 13, y0 + 54], fill=(185, 195, 215), width=1)
        d.line([x0 + 10, y0 + 31, cx - 27, y0 + 27], fill=(185, 195, 215), width=1)
        d.line([cx + 27, y0 + 27, x0 + 140, y0 + 32], fill=(185, 195, 215), width=1)
        # Kyiv skyline, left 44% only (dam owns the right)
        rng = random.Random(11)
        xx = x0 + 4
        while xx < x0 + 136:
            bw = rng.randint(16, 28); bh = rng.randint(14, 28)
            d.rectangle([xx, y1 - bh, xx + bw, y1], fill=(12, 14, 30))
            for wy in range(y1 - bh + 4, y1 - 4, 7):
                for wx in range(xx + 3, xx + bw - 3, 7):
                    if rng.random() < 0.18:
                        d.rectangle([wx, wy, wx + 3, wy + 3], fill=(255, 210, 110))
            xx += bw + 3
        # ---- Kaniv Dnipro dam, aerial view ----
        # reservoir (upstream, far shore top-right)
        d.polygon([(x0+150, y0+30), (x1, y0+14), (x1, y0+40), (x0+185, y0+48)], fill=(64, 104, 156))
        d.line([x0+150, y0+30, x1, y0+14], fill=(46, 78, 52), width=3)   # far shore
        for wx, wy, wl in [(215, 26, 60), (240, 32, 55), (205, 38, 48)]:
            d.line([x0+wx, y0+wy, x0+wx+wl, y0+wy-3], fill=(120, 160, 205), width=1)
        # near bank (left of reservoir)
        d.polygon([(x0+128, y0+46), (x0+150, y0+30), (x0+185, y0+48), (x0+162, y0+62)], fill=(46, 78, 52))
        # dam wall face: diagonal band, near (left) taller than far (right)
        wt_l, wt_r = (x0+150, y0+48), (x1, y0+40)     # crest line ends
        wb_l, wb_r = (x0+168, y0+80), (x1, y0+66)     # toe line ends
        def crest_pt(t):
            return (wt_l[0] + (wt_r[0]-wt_l[0]) * t, wt_l[1] + (wt_r[1]-wt_l[1]) * t - 18 * math.sin(math.pi * t))
        def toe_pt(t):
            return (wb_l[0] + (wb_r[0]-wb_l[0]) * t, wb_l[1] + (wb_r[1]-wb_l[1]) * t - 10 * math.sin(math.pi * t))
        ct = [crest_pt(i / 16) for i in range(17)]
        tb = [toe_pt(i / 16) for i in range(16, -1, -1)]
        d.polygon(ct + tb, fill=(168, 172, 180))
        # 5 spillway piers as trapezoids, widths shrink with distance
        for i in range(5):
            t0 = 0.08 + i * 0.185
            p_t = crest_pt(t0); p_b = toe_pt(t0)
            pw = 10 - 4 * t0
            d.polygon([(p_t[0], p_t[1]+3), (p_t[0]+pw, p_t[1]+3), (p_b[0]+pw, p_b[1]-3), (p_b[0], p_b[1]-3)], fill=(140, 145, 155))
            b_t = crest_pt(t0+0.055); b_b = toe_pt(t0+0.055)
            bw2 = 16 - 7 * t0
            d.polygon([(b_t[0], b_t[1]+5), (b_t[0]+bw2, b_t[1]+5), (b_b[0]+bw2, b_b[1]-6), (b_b[0], b_b[1]-6)], fill=(96, 120, 150))
        # crest road along top edge: dark band + shrinking dashes + barriers + X
        d.polygon([(p[0], p[1]-3) for p in ct] + [(p[0], p[1]+2) for p in reversed(ct)], fill=(52, 54, 62))
        for i in range(7):
            t0 = 0.06 + i * 0.135
            rx, ry = crest_pt(t0)
            dl = 11 - 5 * t0
            d.line([rx, ry, rx+dl, ry-0.3], fill=(240, 240, 240), width=1)
        for t0 in (0.10, 0.18):  # barriers left, clear of badge + label
            bx, by = crest_pt(t0)
            d.rectangle([bx, by-6, bx+11, by-1], fill=(235, 130, 40))
            d.rectangle([bx+3, by-6, bx+6, by-1], fill=(250, 250, 250))
        xx0, xy0 = x0+252, y0+30
        d.line([xx0, xy0, xx0+15, xy0+15], fill=RED, width=4)
        d.line([xx0+15, xy0, xx0, xy0+15], fill=RED, width=4)
        # downstream river converging toward bottom
        d.polygon([toe_pt(i / 16) for i in range(17)] + [(x1, y1), (x0+205, y1)], fill=(70, 110, 160))
        for fx, fy, fl in [(185, 88, 70), (215, 95, 60), (245, 100, 45)]:
            d.line([x0+fx, y0+fy, x0+fx+fl, y0+fy-2], fill=(130, 170, 215), width=1)
        for fx in range(x0+196, x1-18, 22):  # spillway foam arcs at toe
            d.arc([fx, y0+70, fx+16, y0+75], 180, 360, fill=(205, 228, 248), width=1)
        # DNIPRO pill: 19pt, gaps >= 2px to foam above and scene bottom below
        df = F(SANB, 19); tw = d.textlength("DNIPRO", font=df)
        px0, py0 = x0+206, y0+77; px1, py1 = px0+tw+16, py0+25
        d.rounded_rectangle([px0, py0, px1, py1], 4, fill=(18, 34, 66), outline=(220, 238, 255), width=1)
        d.text((px0+8, py0+4), "DNIPRO", font=df, fill=(255, 255, 255))
        if py0 - (y0+75) < 2 or y1 - py1 < 2: problems.append("DNIPRO pill gap < 2px")
        for sx, sy in [(214, 22), (286, 18), (246, 38), (272, 38), (298, 32)]:  # sparkles, clear of label
            d.line([x0+sx, y0+sy, x0+sx+9, y0+sy], fill=(170, 205, 240), width=1)
        # ballistic arcs from open sky left of the OVERNIGHT badge
        for sx, ex in ((98, 172), (112, 188)):
            arc = [(x0 + sx + int((ex-sx) * t), y0 + 25 + int(25 * t * t)) for t in [i / 12 for i in range(13)]]
            d.line(arc, fill=(255, 160, 90), width=2)
        gx, gy = x0+176, y0+50
        d.ellipse([gx-10, gy-10, gx+10, gy+10], fill=(255, 180, 90, 90))
        d.ellipse([gx-4, gy-4, gx+4, gy+4], fill=(255, 230, 160))
        badge(x1 - 8, y0 + 3, "DAM ROAD CLOSED", RED)
        badge(x0 + 158, y0 + 6, "OVERNIGHT FRI→SAT", (90, 40, 120))

    def scene_hood_lead(x0, y0, x1, y1):
        vgrad(x0, y0, x1, y1, (240, 230, 205), (218, 200, 168))
        d.ellipse([x0 + 240, y0 + 8, x0 + 266, y0 + 34], fill=(255, 244, 200))  # sun
        d.line([x0 + 26, y0 + 10, x0 + 26, y1 - 14], fill=(90, 70, 45), width=3)
        for i in range(4):
            d.rectangle([x0 + 26, y0 + 10 + i * 5, x0 + 58, y0 + 15 + i * 5],
                        fill=(178, 34, 34) if i % 2 == 0 else (245, 245, 245))
        d.rectangle([x0 + 26, y0 + 10, x0 + 41, y0 + 20], fill=(40, 60, 130))
        d.polygon([(x0 + 66, y0 + 34), (x0 + 176, y0 + 12), (x0 + 286, y0 + 34)], fill=(165, 60, 45))
        d.rectangle([x0 + 72, y0 + 34, x0 + 280, y0 + 42], fill=(120, 95, 65))
        for i in range(7):
            px = x0 + 84 + i * 28
            d.rectangle([px, y0 + 42, px + 11, y1 - 22], fill=(250, 246, 238), outline=(170, 150, 115))
        d.rectangle([x0 + 66, y1 - 22, x0 + 286, y1 - 15], fill=(150, 128, 92))
        d.rectangle([x0 + 56, y1 - 15, x0 + 296, y1 - 8], fill=(130, 110, 78))
        d.rectangle([x0, y1 - 8, x1, y1], fill=(105, 88, 60))
        cxk, cyk = x0 + 292, y0 + 52
        d.ellipse([cxk - 15, cyk - 15, cxk + 15, cyk + 15], fill=(255, 255, 255), outline=INK, width=2)
        d.line([cxk, cyk, cxk + 4, cyk - 6], fill=INK, width=2)  # hour hand 1:17 (pronounced dead)
        d.line([cxk, cyk, cxk + 10, cyk + 2], fill=INK, width=2)  # minute hand :17
        # witness silhouettes on steps
        for i in range(7):
            vx = x0 + 96 + i * 26; vy = y1 - 20
            d.ellipse([vx - 3, vy - 8, vx + 3, vy - 2], fill=(60, 50, 42))
            d.rectangle([vx - 3, vy - 2, vx + 3, vy + 3], fill=(60, 50, 42))
        text(x0 + 84, y1 - 9, "WITNESSES WATCH", F(SANB, 8), (255, 244, 214))
        badge(x1 - 8, y0 + 74, "DEAD 1:17 PM CST", RED)

    LEADS = [
        (scene_gambia, "1 · THE GAMBIA · ELECTION", "Gambia votes as Barrow seeks a third term",
         "Polls closed 17:00 GMT; 1,146,474 voters, 7 candidates. Count: 32.1% in 07:59 GMT \u2014 Barrow 50.3%, Darboe 33.5%, Bensouda 8.8% (157,760 in). IEC final Sun night.",
         "WHY: 2nd vote since Jammeh fell (2017); no term limit. Poll: Barrow 37.9, Darboe 24.2.",
         "Alkamba Times · Reuters · IEC", "REPORTED"),
        (scene_ukraine_lead, "2 · UKRAINE · WAR & ENERGY", "Missiles hit Kyiv and Kaniv dam; 12 killed Sat",
         "Zelenskiy Sat: 123 drones + 25 cruise missiles fired; cruise all downed, ballistics hit Kyiv and Kaniv HPP. 12 dead Sat incl. Zaporizhzhia 4, Balabyne 2; dam road shut.",
         "WHY: Dam is Kaniv\u2019s only Dnipro road crossing. Kherson: 40,500 without heat; IAEA repairs begin.",
         "Reuters · Zelenskiy · Ukrenergo", "OFFICIAL"),
        (scene_hood_lead, "3 · UNITED STATES · JUSTICE", "Hasan executed by firing squad at Fort Hood",
         "Pronounced dead 1:17 p.m. CST Sat; 14-soldier squad (4 live rounds) fired before 55 victims & family members. Last pleas denied Sat.",
         "WHY: First US military execution since 1961; first firing squad since 1945. Hasan killed 13 in 2009.",
         "Army \u00b7 AP", "OFFICIAL"),
    ]
    lw = (W - 32 - 16) / 3
    for i, (scene, kick, head, body, why, src, bd) in enumerate(LEADS):
        x = 16 + i * (lw + 8); y = 146
        d.rounded_rectangle([x, y, x + lw, y + 252], 8, fill=CARD, outline=LINE)
        scene(int(x + 4), y + 4, int(x + lw - 4), y + 108)
        pin(x + 20, y + 20, i + 1)
        badge(x + lw - 8, y + 112, bd, BADGES[bd])
        text(x + 8, y + 112, kick, F(SANB, 9.5), RED)
        yy = para(x + 8, y + 128, head, F(SER, 16), lw - 16, 19.5, NAVY, 2, f"L{i+1} head")
        yy = para(x + 8, yy + 2, body, F(SAN, 10.3), lw - 16, 13.2, INK, 4, f"L{i+1} body")
        d.rectangle([x + 8, yy + 2, x + lw - 8, yy + 30], fill=(250, 238, 238))
        para(x + 12, yy + 5, why, F(SANB, 9), lw - 24, 11.5, (120, 40, 40), 2, f"L{i+1} why")
        text(x + 8, y + 234, src, F(SAN, 9), MUT)

    # ---------- timeline band ----------
    ty = 406
    d.rectangle([0, ty, W, ty + 30], fill=NAVY)
    text(16, ty + 8, "THE DAY IN UTC", F(SANB, 10), GOLD)
    tl = ("Kyiv+Kaniv overnight \u25c6 08:00 Gambia \u25c6 12:30 Chelsea\u2013Liverpool \u25c6 14:00 F1 quali \u25c6 17:00 Gambia closes "
          "\u25c6 19:17 Hasan dead \u25c6 21:00 NROL-132 \u25c6 24:00 BTC $43,079")
    if d.textlength(tl, font=F(SAN, 10)) > W - 140 - 12: problems.append("OVERFLOW timeline")
    text(140, ty + 8, tl, F(SAN, 10), (255, 255, 255))

    # ---------- cards ----------
    def scene_card(kind, x0, y0, x1, y1):
        if kind == "f16":
            vgrad(x0, y0, x1, y1, (24, 28, 66), (86, 72, 120))
            d.ellipse([x1 - 36, y0 + 3, x1 - 14, y0 + 25], fill=(242, 228, 175))
            for sx, sy in [(30, 8), (70, 14), (150, 8), (170, 18)]:
                d.ellipse([x0 + sx, y0 + sy, x0 + sx + 2, y0 + sy + 2], fill=(255, 240, 190))
            cx, cy, S = x0 + 80, y0 + 25, 1.55
            base = [(38, 0), (20, -4), (10, -17), (1, -18), (-3, -7), (-19, -8), (-30, -15), (-33, -8),
                    (-26, -3), (-35, 0), (-26, 3), (-33, 8), (-30, 15), (-19, 8), (-3, 7), (1, 18),
                    (10, 17), (20, 4)]
            jet = [(cx + dx * S, cy + dy * S * 0.62) for dx, dy in base]
            d.polygon([(x + 2, y + 2) for x, y in jet], fill=(0, 0, 0, 70))
            d.polygon(jet, fill=(12, 14, 34), outline=(90, 110, 160))
            d.ellipse([cx + 16, cy - 3, cx + 36, cy + 3], fill=(160, 200, 230))
            d.line([cx - 52, cy, cx - 66, cy], fill=(255, 170, 90), width=3)  # afterburner
            d.line([cx - 66, cy, cx - 78, cy], fill=(255, 120, 70), width=2)
            px, py = x0 + 152, y0 + 11  # parachute, clear of jet nose
            d.pieslice([px - 14, py - 9, px + 14, py + 8], 180, 360, fill=(240, 240, 246), outline=(200, 80, 60))
            d.line([px - 12, py - 1, px, py + 10], fill=(240, 240, 246), width=1)
            d.line([px + 12, py - 1, px, py + 10], fill=(240, 240, 246), width=1)
            d.ellipse([px - 2, py + 9, px + 2, py + 14], fill=(240, 240, 246))
            d.rectangle([x0, y1 - 14, x1, y1], fill=(16, 54, 92))
            for wx in range(x0 + 6, x1 - 14, 18):
                d.arc([wx, y1 - 12, wx + 14, y1 - 4], 180, 360, fill=(120, 180, 220), width=1)
            bx = x0 + 92
            d.polygon([(bx, y1 - 9), (bx + 44, y1 - 9), (bx + 36, y1 - 3), (bx + 6, y1 - 3)], fill=(225, 230, 236), outline=(120, 140, 160))
            d.rectangle([bx + 14, y1 - 16, bx + 27, y1 - 9], fill=(225, 230, 236), outline=(120, 140, 160))
            d.line([bx - 16, y1 - 4, bx, y1 - 4], fill=(190, 220, 245), width=2)  # wake
            d.rounded_rectangle([bx + 2, y1 - 19, bx + 42, y1 - 8], 2, fill=(245, 248, 250), outline=(120, 140, 160))
            text(bx + 22, y1 - 18, "CORSAIR", F(SANB, 7.5), (40, 60, 90), "ma")
            # tanker hit off Fujairah early Sat (UKMTO): hull + flame, right of Corsair
            tx = x0 + 154
            d.polygon([(tx, y1 - 8), (tx + 28, y1 - 8), (tx + 24, y1 - 3), (tx + 3, y1 - 3)], fill=(200, 120, 60), outline=(120, 70, 30))
            d.rectangle([tx + 20, y1 - 13, tx + 26, y1 - 8], fill=(200, 120, 60), outline=(120, 70, 30))
            d.ellipse([tx + 8, y1 - 16, tx + 16, y1 - 8], fill=(255, 150, 60))
            d.ellipse([tx + 10, y1 - 14, tx + 14, y1 - 10], fill=(255, 220, 120))
            lab = "PILOT SAFE"; labw = d.textlength(lab, font=F(SANB, 8.5))
            wing_tip_x = cx + 10 * S  # upper wing tip in base polygon
            lab_x = x0 + 26  # pin 4 right edge = x0+21; label starts clear of pin
            if wing_tip_x - (lab_x + labw) < 4: problems.append("PILOT SAFE gap < 4px")
            text(lab_x, y0 + 3, lab, F(SANB, 8.5), (140, 230, 160))
        elif kind == "riyadh":
            vgrad(x0, y0, x1, y1, (16, 18, 48), (52, 44, 86))
            pts = [(x0 + 14 + i * 3, y1 - 12 - int(26 * (i / 30) ** 0.7)) for i in range(31)]
            d.line(pts, fill=(255, 170, 90), width=2)
            bx, by = x0 + 108, y0 + 16
            for ang in range(0, 360, 30):
                d.line([bx, by, bx + 13 * math.cos(math.radians(ang)), by + 13 * math.sin(math.radians(ang))],
                       fill=(255, 215, 90), width=2)
            d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=(255, 240, 180))
            rng = random.Random(7); xx = x0 + 4
            while xx < x1 - 14:
                bw = rng.randint(12, 22); bh = rng.randint(16, 30)
                d.rectangle([xx, y1 - bh, xx + bw, y1], fill=(22, 24, 44))
                for wy in range(y1 - bh + 4, y1 - 4, 7):
                    for wx in range(xx + 2, xx + bw - 2, 6):
                        if rng.random() < 0.55:
                            d.rectangle([wx, wy, wx + 2, wy + 3], fill=(255, 210, 110))
                xx += bw + 3
            text(x0 + 34, y0 + 3, "3RD NIGHT", F(SANB, 8.5), (255, 215, 90))
        elif kind == "reko":
            vgrad(x0, y0, x1, y1, (240, 205, 150), (210, 160, 105))
            d.polygon([(x0 + 10, y1), (x0 + 60, y0 + 14), (x0 + 110, y1)], fill=(160, 105, 60))
            d.polygon([(x0 + 70, y1), (x0 + 125, y0 + 8), (x0 + 180, y1)], fill=(140, 90, 50))
            # mine headframe + camp tents
            hx = x0 + 44
            d.line([hx, y1 - 6, hx + 12, y0 + 16], fill=(70, 50, 30), width=2)
            d.line([hx + 24, y1 - 6, hx + 12, y0 + 16], fill=(70, 50, 30), width=2)
            d.line([hx + 4, y0 + 30, hx + 20, y0 + 30], fill=(70, 50, 30), width=1)
            d.ellipse([hx + 8, y0 + 12, hx + 16, y0 + 20], outline=(70, 50, 30), width=2)
            for tx2 in (x0 + 84, x0 + 100):
                d.polygon([(tx2, y1 - 6), (tx2 + 7, y1 - 16), (tx2 + 14, y1 - 6)], fill=(240, 235, 220), outline=(150, 120, 80))
            d.rectangle([x0 + 118, y1 - 22, x0 + 142, y1 - 4], fill=(90, 60, 35))
            text(x0 + 130, y1 - 20, "GATE", F(SANB, 7), (255, 255, 255), "ma")
            text(x0 + 34, y0 + 3, "1,000+ FREED", F(SANB, 8.5), (110, 60, 20))
            d.ellipse([x1 - 40, y0 + 4, x1 - 8, y0 + 36], fill=RED)
            text(x1 - 24, y0 + 20, "9", F(SANB, 10), (255, 255, 255), "mm")
        elif kind == "btc":
            d.rectangle([x0, y0, x1, y1], fill=(250, 248, 240))
            candles = [(0.95, 0.72), (0.72, 0.5), (0.5, 0.28), (0.28, 0.06), (0.06, 0.22), (0.22, 0.10), (0.06, 0.20)]
            cw2 = (x1 - x0 - 16) / len(candles)
            for i, (o, c) in enumerate(candles):
                cx2 = x0 + 8 + i * cw2 + cw2 / 2
                yo = y1 - 8 - o * (y1 - y0 - 22); yc = y1 - 8 - c * (y1 - y0 - 22)
                col = RED if c < o else (30, 140, 70)
                d.line([cx2, min(yo, yc) - 4, cx2, max(yo, yc) + 4], fill=col, width=1)
                d.rectangle([cx2 - 6, min(yo, yc), cx2 + 6, max(yo, yc)], fill=col)
            d.ellipse([x1 - 34, y0 + 4, x1 - 10, y0 + 28], fill=(240, 180, 60), outline=(180, 130, 30), width=2)
            text(x1 - 22, y0 + 16, "₿", F(SANB, 13), (255, 255, 255), "mm")
            text(x0 + 36, y0 + 3, "$45.5K \u2192 $43,079", F(SANB, 8.5), RED)
        elif kind == "gaza":
            vgrad(x0, y0, x1, y1, (105, 125, 150), (70, 90, 115))
            # rain streaks
            for rx in range(x0 + 8, x1 - 8, 11):
                d.line([rx, y0 + 6, rx - 3, y0 + 15], fill=(200, 220, 240), width=1)
                d.line([rx + 4, y0 + 16, rx + 1, y0 + 25], fill=(200, 220, 240), width=1)
            # displacement tents row
            for tx in (x0 + 12, x0 + 52, x0 + 92, x0 + 132):
                d.polygon([(tx, y1 - 12), (tx + 17, y1 - 30), (tx + 34, y1 - 12)], fill=(232, 226, 210), outline=(140, 130, 110))
                d.polygon([(tx + 13, y1 - 12), (tx + 17, y1 - 21), (tx + 21, y1 - 12)], fill=(90, 85, 75))
            # floodwater band + ripples
            d.rectangle([x0, y1 - 12, x1, y1], fill=(52, 84, 112))
            for wx in range(x0 + 6, x1 - 16, 22):
                d.arc([wx, y1 - 11, wx + 16, y1 - 3], 180, 360, fill=(150, 190, 220), width=1)
            text(x0 + 36, y0 + 3, "12 CAMPS FLOODED", F(SANB, 8.5), (255, 255, 255))
        elif kind == "spice":
            vgrad(x0, y0, x1, y1, (200, 220, 240), (170, 195, 225))
            d.rectangle([x0, y1 - 12, x1, y1], fill=(70, 75, 85))
            for rx in range(x0 + 8, x1 - 8, 24):
                d.rectangle([rx, y1 - 7, rx + 12, y1 - 5], fill=(240, 240, 240))
            cx, cy = x0 + 88, y1 - 20
            d.polygon([(cx - 55, cy), (cx + 40, cy - 4), (cx + 58, cy), (cx + 40, cy + 4), (cx - 55, cy + 3)], fill=(245, 245, 248))
            d.polygon([(cx - 8, cy - 2), (cx + 6, cy - 16), (cx + 16, cy - 15), (cx + 8, cy - 1)], fill=(245, 245, 248))
            d.polygon([(cx - 52, cy - 1), (cx - 60, cy - 13), (cx - 48, cy - 12), (cx - 44, cy - 2)], fill=(210, 60, 50))
            d.ellipse([cx - 6, cy + 3, cx + 2, cy + 9], fill=(60, 60, 70))
            d.ellipse([cx + 22, cy + 3, cx + 30, cy + 9], fill=(60, 60, 70))
            d.ellipse([x1 - 32, y0 + 5, x1 - 8, y0 + 29], outline=RED, width=3)
            d.line([x1 - 28, y0 + 9, x1 - 12, y0 + 25], fill=RED, width=3)
            text(x0 + 34, y0 + 3, "GROUNDED DEC 5–10", F(SANB, 8.5), RED)
        elif kind == "doha":
            vgrad(x0, y0, x1, y1, (245, 230, 200), (225, 200, 160))
            for i in range(5):
                ax = x0 + 14 + i * 36
                d.arc([ax, y0 + 12, ax + 28, y1 - 8], 180, 360, fill=(140, 105, 60), width=3)
                d.line([ax, y0 + 26, ax, y1 - 8], fill=(140, 105, 60), width=3)
                d.line([ax + 28, y0 + 26, ax + 28, y1 - 8], fill=(140, 105, 60), width=3)
            # award medal
            mx, my = x1 - 26, y0 + 24
            d.polygon([(mx - 7, y0 + 4), (mx - 2, y0 + 16), (mx + 2, y0 + 16), (mx + 7, y0 + 4)], fill=(140, 40, 60))
            d.ellipse([mx - 9, my - 9, mx + 9, my + 9], fill=(240, 190, 70), outline=(170, 120, 30), width=2)
            text(mx, my, "★", F(SANB, 10), (255, 255, 255), "mm")
            text(x0 + 36, y0 + 3, "6,750 · 126 nations", F(SANB, 8.5), (110, 80, 40))
        elif kind == "kzn":
            vgrad(x0, y0, x1, y1, (120, 140, 165), (70, 95, 125))
            # tilted lighthouse
            lx, ly = x0 + 118, y1 - 14
            d.polygon([(lx - 8, ly), (lx - 2, ly - 34), (lx + 10, ly - 30), (lx + 10, ly)], fill=(240, 240, 235))
            d.rectangle([lx - 3, ly - 38, lx + 10, ly - 30], fill=(40, 40, 45))
            d.line([lx + 3, ly - 24, lx + 9, ly - 22], fill=RED, width=3)
            # rocks + waves
            d.polygon([(lx - 16, y1), (lx + 2, ly - 2), (lx + 18, y1)], fill=(70, 72, 78))
            for wx in range(x0 + 6, x1 - 16, 22):
                d.arc([wx, y1 - 16, wx + 18, y1 - 4], 180, 360, fill=(200, 225, 245), width=2)
                d.arc([wx + 8, y1 - 10, wx + 24, y1 - 1], 180, 360, fill=(170, 205, 235), width=2)
            # wind streaks
            for wy, wl in [(10, 40), (18, 55), (26, 34)]:
                d.line([x0 + 12, y0 + wy, x0 + 12 + wl, y0 + wy - 3], fill=(230, 240, 250), width=2)
            text(x0 + 38, y0 + 3, "4\u20136M WAVES", F(SANB, 8.5), (255, 255, 255))
        elif kind == "fujian":
            vgrad(x0, y0, x1, y1, (40, 42, 52), (24, 24, 30))
            # tunnel arch
            d.pieslice([x0 + 30, y0 + 4, x0 + 154, y1 + 26], 180, 360, fill=(70, 72, 82), outline=(150, 150, 160), width=2)
            d.rectangle([x0 + 30, y0 + 24, x0 + 154, y1], fill=(70, 72, 82))
            d.pieslice([x0 + 42, y0 + 10, x0 + 142, y1 + 22], 180, 360, fill=(18, 16, 14))
            d.rectangle([x0 + 42, y0 + 26, x0 + 142, y1], fill=(18, 16, 14))
            # burning semi-trailer inside
            tx = x0 + 62
            d.rectangle([tx, y1 - 18, tx + 40, y1 - 6], fill=(200, 70, 45))
            d.rectangle([tx + 40, y1 - 14, tx + 52, y1 - 6], fill=(60, 70, 90))
            d.ellipse([tx + 6, y1 - 8, tx + 15, y1 - 1], fill=(15, 15, 18))
            d.ellipse([tx + 30, y1 - 8, tx + 39, y1 - 1], fill=(15, 15, 18))
            for fx, fh in [(tx + 8, 14), (tx + 18, 19), (tx + 28, 12)]:
                d.polygon([(fx, y1 - 17), (fx + 4, y1 - 17 - fh), (fx + 8, y1 - 17)], fill=(255, 150, 60))
                d.polygon([(fx + 2, y1 - 17), (fx + 4, y1 - 12 - fh), (fx + 6, y1 - 17)], fill=(255, 220, 120))
            # smoke drifting out
            for sx, sy, sr in [(x0 + 130, y0 + 12, 7), (x0 + 144, y0 + 8, 9), (x0 + 160, y0 + 11, 6)]:
                d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(120, 118, 115, 160))
            # queued car behind
            d.rectangle([x0 + 46, y1 - 12, x0 + 58, y1 - 5], fill=(90, 110, 150))
            text(x0 + 34, y0 + 3, "26 DEAD · TOLL SAT", F(SANB, 8.5), (255, 190, 120))
        elif kind == "venezuela":
            vgrad(x0, y0, x1, y1, (250, 228, 180), (238, 200, 145))
            # church facade with twin towers
            cx = x0 + 95
            d.rectangle([cx - 26, y0 + 18, cx + 26, y1 - 16], fill=(252, 248, 240), outline=(165, 135, 95))
            d.polygon([(cx - 26, y0 + 18), (cx, y0 + 6), (cx + 26, y0 + 18)], fill=(190, 90, 60))
            for tx in [cx - 38, cx + 30]:
                d.rectangle([tx, y0 + 12, tx + 8, y1 - 16], fill=(252, 248, 240), outline=(165, 135, 95))
                d.polygon([(tx - 1, y0 + 12), (tx + 4, y0 + 4), (tx + 9, y0 + 12)], fill=(190, 90, 60))
            d.arc([cx - 7, y0 + 26, cx + 7, y0 + 40], 180, 360, fill=(120, 85, 50), width=2)
            d.line([cx - 7, y0 + 33, cx - 7, y1 - 16], fill=(120, 85, 50), width=2)
            d.line([cx + 7, y0 + 33, cx + 7, y1 - 16], fill=(120, 85, 50), width=2)
            # pilgrim crowd
            rng = random.Random(5)
            for i in range(14):
                vx = x0 + 16 + i * 12 + rng.randint(-2, 2); vy = y1 - 12 + rng.randint(-2, 2)
                d.ellipse([vx - 3, vy - 8, vx + 3, vy - 2], fill=(60, 48, 40))
                d.rectangle([vx - 3, vy - 2, vx + 3, vy + 4], fill=(60, 48, 40))
            text(x0 + 34, y0 + 3, "GUANARE · COROMOTO", F(SANB, 8.5), (130, 80, 40))

    CARDS = [
        ("f16", "4 · STRAIT OF HORMUZ", "Hormuz flare-up: tanker hit Sat; F-16 claims clash",
         "UKMTO 04:56 UTC: projectile hit MT Desh Viraat off Fujairah; fire out, 33 crew safe. Tehran F-16 tales clash.", "UKMTO \u00b7 Reuters \u00b7 WaPo", "OFFICIAL"),
        ("riyadh", "5 · SAUDI ARABIA", "Houthi hits Farasan pier; Riyadh downs 2",
         "Missile hit Farasan pier Sat: minor damage, no casualties. Missile + drone downed over Riyadh, 3rd night.", "SPA · Reuters · Xinhua", "CONFIRMED"),
        ("reko", "6 · ASIA · CONFLICT", "Reko Diq siege ends: 1,000+ freed, 9 dead",
         "SSG rescue ends Sat night: 1,000+ out; 8 captives killed (2 S. Africans, 1 Australian); 7 gunmen dead.", "ISPR · AP · Al Jazeera", "OFFICIAL"),
        ("btc", "7 · MARKETS · CRYPTO", "Bitcoin $43,079 after $40,833 low",
         "Sat close $43,079, \u22125.3% from $45,500 open, off $40,833 low. ~$3.9B liquidated (CoinGlass).", "Binance \u00b7 CoinGlass \u00b7 Reuters", "CONFIRMED"),
        ("gaza", "8 · GAZA · FLOODS", "12 Gaza camps flood; disease spreads",
         "4,000+ hit overnight Sat; 22,500 tents flooded/damaged since Wed. WHO: 570 meningitis cases, 3 dead.", "Al Jazeera \u00b7 WHO \u00b7 OCHA", "REPORTED"),
        ("spice", "9 · ASIA · AVIATION", "SpiceJet grounds flights for six days",
         "Halt starts today (Dec 5–10); only 6 jets flying, DGCA cut schedule 66→20. Charters run; board meets Sat.", "Reuters · PTI", "CONFIRMED"),
        ("doha", "10 · WORLD · DIPLOMACY", "Doha Forum: MI6 counts 600,000 Russian dead",
         "MI6 Sat: 600,000+ Russians killed, 1.6M casualties; 0.3% of Ukraine taken this year. Iran talks stuck.", "AP · Al Jazeera · QNA", "OFFICIAL"),
        ("kzn", "11 · AFRICA · WEATHER", "KZN on 6m-wave alert; lighthouse fell Friday",
         "SAWS L2 warning Sat 13:00: 4\u20136m waves to Sun night. Fri gales toppled Winkelspruit lighthouse, roofs off.", "SAWS \u00b7 IOL", "FRI\u2192SAT"),
        ("fujian", "12 · ASIA · DISASTER", "Fujian fire: 26 dead; State Council probes",
         "Tyres fired 600m from exit; driver detached cab, left trailer. Most dead on bus behind; 10 in hospital.", "CCTV · Xinhua", "FRI 23:50"),
        ("venezuela", "13 · LATIN AMERICA", "Machado convoy pelted en route to Coromoto",
         "Stones/bottles hit Machado’s convoy Sat; no injuries. González joins her Coromoto rally at Guanare.", "Reuters \u00b7 EFE \u00b7 AP", "TODAY"),
    ]
    cw = (W - 32 - 32) / 5
    for i, (kind, kick, head, body, src, bd) in enumerate(CARDS):
        cx = 16 + (i % 5) * (cw + 8); cy = 442 + (i // 5) * 148
        d.rounded_rectangle([cx, cy, cx + cw, cy + 142], 7, fill=CARD, outline=LINE)
        scene_card(kind, int(cx + 4), cy + 4, int(cx + cw - 4), cy + 49)
        pin(cx + 16, cy + 16, i + 4)
        badge(cx + cw - 6, cy + 53, bd, BADGES[bd])
        text(cx + 7, cy + 53, kick, F(SANB, 8.5), RED)
        yy = para(cx + 7, cy + 68, head, F(SER, 12.3), cw - 14, 14, NAVY, 2, f"C{i+4} head")
        para(cx + 7, yy + 1, body, F(SAN, 9.2), cw - 14, 10.3, INK, 3, f"C{i+4} body")
        if d.textlength(src, font=F(SAN, 8)) > cw - 14: problems.append(f"OVERFLOW src {kick}")
        text(cx + 7, cy + 130, src, F(SAN, 8), MUT)

    # ---------- map ----------
    CONT = {
     "NA": [(-168,66),(-140,70),(-125,71),(-110,68),(-95,69),(-85,66),(-80,62),(-78,58),(-70,55),(-60,50),(-65,44),(-70,42),(-74,39),(-76,35),(-80,32),(-81,26),(-84,30),(-89,29),(-94,29),(-97,26),(-97,22),(-94,18),(-90,15),(-83,9),(-79,9),(-83,15),(-87,21),(-90,21),(-97,16),(-102,18),(-105,20),(-110,24),(-114,29),(-117,33),(-122,37),(-124,42),(-124,48),(-130,54),(-140,60),(-155,60),(-165,60)],
     "SA": [(-79,9),(-72,12),(-64,10),(-52,5),(-50,0),(-44,-3),(-35,-8),(-39,-13),(-40,-20),(-48,-26),(-52,-33),(-58,-39),(-62,-41),(-65,-45),(-67,-50),(-68,-55),(-71,-54),(-73,-46),(-73,-37),(-71,-30),(-70,-20),(-75,-15),(-79,-8),(-80,-4),(-77,4)],
     "AF": [(-6,35),(0,36),(10,37),(11,34),(20,32),(30,31),(32,31),(35,28),(38,22),(40,15),(43,12),(48,11),(51,12),(48,5),(41,-2),(40,-10),(36,-18),(33,-26),(28,-33),(20,-35),(17,-32),(12,-18),(13,-10),(9,-1),(9,4),(4,6),(-2,5),(-8,5),(-13,8),(-17,15),(-17,21),(-16,24),(-13,28),(-10,31)],
     "EU": [(-9,43),(-2,49),(0,51),(5,53),(8,55),(8,57),(12,56),(18,56),(21,60),(25,60),(28,61),(30,64),(28,71),(40,68),(55,68),(60,69),(68,69),(75,72),(90,75),(105,77),(120,73),(140,72),(160,70),(178,66),(170,60),(160,55),(142,50),(140,40),(135,35),(129,33),(122,31),(120,25),(110,20),(108,12),(104,9),(100,7),(98,10),(94,17),(92,22),(88,22),(80,13),(77,8),(72,20),(66,25),(61,25),(57,26),(52,26),(50,29),(48,30),(44,29),(42,15),(43,12),(40,15),(38,21),(35,28),(34,31),(36,36),(30,36),(27,37),(22,37),(19,40),(12,44),(7,44),(3,43),(0,40),(-2,37),(-6,36),(-9,37),(-9,43)],
     "AU": [(113,-22),(114,-28),(115,-34),(118,-35),(124,-33),(130,-32),(132,-32),(135,-35),(138,-36),(140,-38),(145,-38),(147,-38),(150,-37),(153,-32),(153,-27),(151,-24),(149,-20),(146,-19),(143,-15),(142,-11),(141,-13),(141,-17),(140,-18),(136,-15),(136,-12),(132,-11),(130,-13),(126,-14),(122,-17),(118,-20),(114,-22)],
    }
    mx0, my0, mx1, my1 = 16, 744, 340, 952
    d.rounded_rectangle([mx0, my0, mx1, my1], 8, fill=(214, 230, 242), outline=LINE)
    text(mx0 + 8, my0 + 6, "WHERE IT HAPPENED — pins 1–13 (7 = global markets)", F(SANB, 9), NAVY)
    def proj(lon, lat):
        return (mx0 + 10 + (lon + 180) / 360 * (mx1 - mx0 - 20),
                my0 + 26 + (75 - lat) / 140 * (my1 - my0 - 40))
    for name, pts in CONT.items():
        d.polygon([proj(lon, lat) for lon, lat in pts], fill=(196, 186, 150), outline=(150, 138, 105))
    PINS = {1:(-15,13),2:(30,50),3:(-98,31),4:(56,26),5:(47,24),6:(62,29),7:(-38,8),8:(34,31),9:(72,19),10:(51,25),11:(31,-29),12:(119,26),13:(-67,8)}
    OFF = {4:(10,-22),5:(-16,10),10:(0,18),6:(-14,-10),8:(-20,-6),9:(10,20)}  # pin 8 = Gaza
    pinpos = {}
    for n, (lon, lat) in PINS.items():
        px, py = proj(lon, lat)
        ox, oy = OFF.get(n, (0, 0))
        if ox or oy: d.line([px, py, px + ox, py + oy], fill=RED, width=1)
        pin(px + ox, py + oy, n)
        pinpos[n] = (px + ox, py + oy)
    minpair = min((math.hypot(pinpos[a][0] - pinpos[b][0], pinpos[a][1] - pinpos[b][1]), a, b)
                   for a in pinpos for b in pinpos if a < b)
    if minpair[0] < 19: problems.append(f"PIN overlap: {minpair}")
    text(mx0 + 8, my1 - 16, "All 6 continents · pins match stories 1–13", F(SAN, 8.5), MUT)

    # ---------- briefs 14-39 ----------
    BRIEFS_L = [
     ("14", "Semeru erupts 7× Sat from 03:37 WIB; ash 1 km", "PVMBG"),
     ("15", "NZ recount: Labour keeps Wairarapa by 71", "Reuters"),
     ("16", "Pacific M6.1 quake 05:49 UTC; no tsunami threat", "USGS"),
     ("17", "Kremlin: Europe talks \u2018may be pointless\u2019 Sat", "Reuters"),
     ("18", "WBBL final: Sixers win by 1 wkt, record 3rd title", "Cricinfo"),
     ("19", "Chelsea 3\u20130 Liverpool: Caicedo, Emegha, Est\u00eav\u00e3o", "EPL"),
     ("20", "F1: Hadjar pole 1:23.956; Antonelli P2, Verstappen 4", "FIA"),
     ("21", "Falcon 9 lifts NROL-132 spy sats; booster lands", "SpaceX"),
     ("22", "Georgia 34\u201317 Texas; Indiana 31\u201321 UCLA; Wake 34\u201331", "AP"),
     ("23", "Papua bodies flown home Sat; toll 62+2", "ANTARA"),
     ("24", "S. Sudan voter registration closes today: 2.86M in", "NEC"),
     ("25", "Belgium PM: Monday budget talks; collapse risk", "Reuters"),
     ("26", "Lavrov at Doha: Ukraine in NATO \u2018never, ever\u2019", "TASS"),
    ]
    BRIEFS_R = [
     ("27", "Canada 3\u20131 Jamaica, 3rd title (Pridham, Smith, Viens)", "AP"),
     ("28", "Meloni: \u20ac2.5bn energy vow at Atreju", "Adnkronos \u00b7 LaPresse"),
     ("29", "Plateau toll rises to 62 Sat; 1,000+ homes burnt", "Reuters"),
     ("30", "AfD seeks first state premier in Saxony-Anhalt", "Reuters"),
     ("31", "US admiral Sat: China space-weapon test \u2018brazen\u2019", "Reuters"),
     ("32", "Australia SE on high bushfire alert in heatwave", "Reuters"),
     ("33", "Tokyo judo: Keldiyorova gold, Abe hansoku-make", "IJF"),
     ("34", "WWC: Italy 2\u20130 Finland through; Iceland 1st WC", "Rai \u00b7 AP"),
     ("35", "NBA Cup: Celtics 117\u2013103 DET; MEM 102\u201388 POR", "NBA"),
     ("36", "Chess: Sindarov 5\u00bd\u20133\u00bd; Game 9 drawn Fri, rest Sat", "FIDE"),
     ("37", "Modi joins DGP-IGP police chiefs in Tirupati", "PIB"),
     ("38", "Cuba turtle patrols halted by fuel shortage", "Reuters"),
     ("39", "Odisha hooch toll reported 37 Sat; 10 arrested", "PTI"),
    ]
    bx0 = 352
    d.rounded_rectangle([bx0, 744, W - 16, 952], 8, fill=CARD, outline=LINE)
    text(bx0 + 10, 752, "AND ALSO ON SATURDAY 5 DECEMBER — 26 MORE", F(SANB, 10.5), NAVY)
    text(W - 26, 752, "ALL DATED 5 DEC · SOURCED", F(SANB, 8.5), MUT, "ra")
    # two mini drawn scenes in header gap (brief 22 football, brief 35 basketball)
    fx, fy2 = 678, 747
    d.rounded_rectangle([fx, fy2, fx + 54, fy2 + 19], 3, fill=(38, 110, 52), outline=LINE)
    d.line([fx + 27, fy2 + 2, fx + 27, fy2 + 17], fill=(255, 255, 255), width=1)
    d.ellipse([fx + 22, fy2 + 5, fx + 32, fy2 + 14], outline=(255, 255, 255), width=1)
    d.ellipse([fx + 39, fy2 + 8, fx + 48, fy2 + 14], fill=(150, 85, 40), outline=(90, 50, 20))
    d.line([fx + 41, fy2 + 11, fx + 46, fy2 + 11], fill=(255, 255, 255), width=1)
    text(fx + 4, fy2 + 5, "22", F(SANB, 8), (255, 255, 255))
    bx2, by2 = 740, 747
    d.rounded_rectangle([bx2, by2, bx2 + 54, by2 + 19], 3, fill=(250, 240, 220), outline=LINE)
    d.rectangle([bx2 + 36, by2 + 3, bx2 + 50, by2 + 11], outline=(90, 90, 90), width=1)
    d.line([bx2 + 39, by2 + 11, bx2 + 47, by2 + 11], fill=(220, 90, 30), width=2)
    d.line([bx2 + 40, by2 + 11, bx2 + 41, by2 + 16], fill=(220, 90, 30), width=1)
    d.line([bx2 + 46, by2 + 11, bx2 + 45, by2 + 16], fill=(220, 90, 30), width=1)
    d.ellipse([bx2 + 12, by2 + 6, bx2 + 23, by2 + 17], fill=(235, 120, 40), outline=(120, 60, 20))
    d.line([bx2 + 12, by2 + 11, bx2 + 23, by2 + 11], fill=(120, 60, 20), width=1)
    text(bx2 + 3, by2 + 5, "35", F(SANB, 8), (160, 70, 20))
    for col, briefs in enumerate([BRIEFS_L, BRIEFS_R]):
        cx = bx0 + 10 + col * 326
        for i, (n, t, s) in enumerate(briefs):
            yy = 769 + i * 14.35
            text(cx, yy, n, F(SANB, 9.6), RED)
            lines = wrap(t, F(SAN, 10.0), 280 if n == "22" else 272)
            if len(lines) > 1: problems.append(f"BRIEF OVERFLOW {n}: {lines}")
            text(cx + 20, yy, lines[0], F(SAN, 10.0), INK)
            text(cx + 316, yy, s, F(SAN, 8.2), MUT, "ra")
            if 20 + d.textlength(lines[0], font=F(SAN, 10.0)) > 316 - d.textlength(s, font=F(SAN, 8.2)) - 4:
                problems.append(f"BRIEF SRC OVERLAP {n}")

    # ---------- footer ----------
    fy = 956
    d.rectangle([0, fy, W, H], fill=(20, 18, 16))
    text(16, fy + 5, "DATE CHECK — NOT 5 DECEMBER, SO LEFT OUT:", F(SANB, 10), GOLD)
    excl = ("F-16 crash (Fri; Sat claims card 4) \u00b7 SCOTUS stay refusal (Fri; lead 3) \u00b7 BTC $42K print (Fri 23:05 UTC; Sat low card 7) \u00b7 Putin\u2013Modi signing, Nvidia transcript, Brazil votes, EU/NATO statement (all Fri) \u00b7 "
            "Fujian fire Fri 23:50 (Sat probe card 12) \u00b7 KZN lighthouse fell Fri (Sat waves card 11) \u00b7 Sydney 40\u00b0C (Fri; Sat alert brief 32) \u00b7 Fiji M6.4 (Fri) \u00b7 Mercosur, N. Korea sub, EU \u20ac1.8bn (Fri) \u00b7 Sarov blast (3 Dec) \u00b7 "
            "Azot strike (26 Nov) \u00b7 Ebola vaccine trial (1 Dec) \u00b7 Canary 633 (Fri), 14 dead (28 Nov) \u00b7 RBI hike, Tunisia, payrolls (Fri) \u00b7 Sun: F1 race, Gambia official result, Peru runoffs, chess Game 10")
    para(16, fy + 16, excl, F(SAN, 8.5), W - 32, 10, (230, 225, 215), 3, "footer excl")
    text(16, fy + 46, "CONFIRMED 2+ outlets · OFFICIAL court/agency/data · REPORTED 1 outlet/agency Sat · TODAY set for 5 Dec · FRI\u2192SAT Fri event, Sat warning/toll", F(SANB, 8), (200, 210, 230))
    hon = "Every numbered story happened or was first reported Sat 5 Dec 2026; cards 11+12 add Fri context to Sat warnings/probes. Scenes are editorial illustrations, not photographs."
    if d.textlength(hon, font=F(SAN, 8)) > W - 32: problems.append("OVERFLOW honesty")
    text(16, fy + 57, hon, F(SAN, 8), (170, 165, 155))

    if problems:
        raise SystemExit("layout problems: " + "; ".join(problems))

    # ---------- quantize pick: first palette at or under the byte budget ----------
    pick = None
    for ncol in (256, 240, 224, 208, 192, 176, 160):
        q = img.quantize(colors=ncol, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
        buf = io.BytesIO(); q.save(buf, "PNG", optimize=True, compress_level=9)
        data = buf.getvalue()
        if pick is None and len(data) <= BYTE_BUDGET:
            pick = data
            break
    if pick is None:
        raise SystemExit("no palette fits the byte budget")
    return pick


def main():
    try:
        data = render()
    except (ImportError, OSError):
        data = copy_bundled()
        print(f"entry.png: {len(data)} bytes (bundled copy)")
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "wb") as fh:
        fh.write(data)
    print(f"entry.png: {len(data)} bytes (rendered)")


if __name__ == "__main__":
    main()
