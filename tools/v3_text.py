#!/usr/bin/env python -X utf8
# -*- coding: utf-8 -*-
"""Phase 3.2 vector text renderer — 简体中文爆梗版.

Renders every piece of type in the film as a pristine 1920x1080 RGBA plate:
  * vector_lyrics / staff / title / chorus bar / S3 proportional-section type / SFX / outro
  * curated_bubbles  (35 manga balloons rebuilt from scratch, 中文竖排)
  * cheer_runs call words (left+right skewed variants)

Source of truth: timeline/EXACT_TIMELINE_SPEC.json
Font (Phase 3.2): spec['meta']['jp_font'] = NotoSansSC-VF.ttf, pinned to the Black 900
instance via set_variation_by_axes([900]).  Every glyph is resolved per character:
kana -> NotoSansJP-VF (900) so 寺田てら / ナナヲアカリ keep their Japanese shapes; any codepoint
the SC instance does not carry -> JP -> msyhbd.  A hard coverage audit runs before rendering,
so a □ tofu box can never reach a plate.
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
OUT = P('plates', 'v3_text')
W, H = 1920, 1080

SPEC = json.load(open(P('timeline', 'EXACT_TIMELINE_SPEC.json'), encoding='utf-8'))
META = SPEC.get('meta', {})

FONT_SC = META.get('jp_font') or r'C:\Windows\Fonts\NotoSansSC-VF.ttf'
FONT_JP = r'C:\Windows\Fonts\NotoSansJP-VF.ttf'
FONT_HEI = META.get('jp_font_fallback') or r'C:\Windows\Fonts\msyhbd.ttc'
WEIGHT = 900

PINK = '#FF4298'
WHITE = '#FFFFFF'
BLACK = '#141418'
TEAL = '#0B5C6B'

# --- Phase 3.2 Fix 2: giant type -------------------------------------------------
BIG_W = 1820.0          # ink width the background lyrics must reach
TITLE_W = 1860.0
TITLE_H = 980.0
BIG_CAP = {'TOP1': 400, 'TOP_LEFT': 400, 'LEFT1': 360, 'MID1': 440, 'BIG2': 410,
           'BIG3': 400, 'S3_TOP': 400, 'S3_MID': 440, 'S3_BIG2': 420,
           'S3_PINK': 280, 'CHORUS_BAR': 168, 'STAFF': 124, 'OUTRO_THX': 116}
GAP = 0.30              # centre-split breathing gap, in em, for 2..5 char words
GAP_MAX = 0.95          # ... grown by up to this much so short words reach both wings
SHORT_MAX = 5

# Phase 3.2 Fix 4: call words are squeezed into the wing safe zone between the frame
# edge and the lead's hair; never wider than CALL_MAX_W of ink, centred on CALL_CX.
CALL_BASE = 112.0 * 0.80
CALL_MAX_W = 452.0
CALL_CY = 486
CALL_CX = {'L': 292, 'R': 1628}

_PATH = {'sc': FONT_SC, 'jp': FONT_JP, 'hei': FONT_HEI}
_CMAPS = {}
_FONTS = {}
_FAM = {}


def _load_cmap(path, idx=0):
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(path, fontNumber=idx, lazy=True)
        cm = f.getBestCmap()
        return set(cm.keys())
    except Exception:
        return None


def cmap_of(fam):
    if fam not in _CMAPS:
        _CMAPS[fam] = _load_cmap(_PATH[fam])
    return _CMAPS[fam]


def fam_for(ch):
    """per-character font family: SC first, JP for kana, msyhbd as the last resort."""
    fam = _FAM.get(ch)
    if fam:
        return fam
    o = ord(ch)
    kana = (0x3040 <= o <= 0x30FF) or (0x31F0 <= o <= 0x31FF) or (0xFF66 <= o <= 0xFF9F)
    order = ('jp', 'sc', 'hei') if kana else ('sc', 'jp', 'hei')
    fam = 'sc'
    for k in order:
        cm = cmap_of(k)
        if cm is None or o in cm:      # cm None -> fontTools unavailable, trust the order
            fam = k
            break
    _FAM[ch] = fam
    return fam


def font(fam, size):
    ikey = max(1, int(round(size)))
    key = (fam, ikey)
    f = _FONTS.get(key)
    if f is not None:
        return f
    try:
        f = ImageFont.truetype(_PATH[fam], ikey)
        try:
            f.set_variation_by_axes([WEIGHT])
        except Exception:
            pass
    except Exception:
        f = ImageFont.truetype(FONT_HEI, ikey)
        try:
            f.set_variation_by_axes([WEIGHT])
        except Exception:
            pass
    _FONTS[key] = f
    return f


def advance(ch, size):
    """horizontal advance for one glyph, using that glyph's own font family."""
    if ch == ' ':
        return size * 0.30
    if ch == '\u3000':
        return size * 1.0
    return font(fam_for(ch), size).getlength(ch) or size * 0.5


def line_width(text, size, space_factor=1.0):
    w = 0.0
    for ch in text:
        a = advance(ch, size)
        if ch == '\u3000':
            a *= space_factor
        w += a
    return w


def draw_glyph(im, ch, cx, cy, size, fill, stroke_w=0, stroke_fill=None, rot=0.0):
    """draw one glyph centred at (cx,cy); optional rotation (degrees, CCW)."""
    if ch == ' ':
        return
    pad = int(size * 0.55 + stroke_w * 2)
    tile = Image.new('RGBA', (pad * 2, pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    kw = dict(font=font(fam_for(ch), size), fill=fill, anchor='mm')
    if stroke_w > 0:
        kw['stroke_width'] = int(stroke_w)
        kw['stroke_fill'] = stroke_fill or fill
    d.text((pad, pad), ch, **kw)
    if rot:
        tile = tile.rotate(rot, resample=Image.BICUBIC, expand=False)
    im.alpha_composite(tile, (int(round(cx - pad)), int(round(cy - pad))))


def fit_size(text, base, max_w, space_factor=1.0, min_size=24):
    s = float(base)
    while s > min_size and line_width(text, s, space_factor) > max_w:
        s -= max(1.0, s * 0.02)
    return s


def line_advances(text, size, space_factor=1.0, gap=0.0):
    """per-glyph advances; `gap` opens a breath in the exact middle of a short word so the
    two halves clear the character that stands in the centre of the frame."""
    advs = [advance(ch, size) * (space_factor if ch == '\u3000' else 1.0) for ch in text]
    if gap > 0 and 2 <= len(text) <= SHORT_MAX and ' ' not in text and '\u3000' not in text:
        g = gap * size
        n = len(text)
        if n % 2 == 0:
            advs[n // 2 - 1] += g
        else:
            advs[n // 2] += g / 2.0
            advs[n // 2 - 1] += g / 2.0
    return advs


def _mask_line(advs, size, chars=None):
    total = sum(advs)
    pad = int(size) + 16
    im = Image.new('L', (int(total) + pad * 2, int(size * 1.9) + pad * 2), 0)
    d = ImageDraw.Draw(im)
    x, cy = float(pad), im.height / 2.0
    for ch, a in zip(chars, advs):
        if ch not in ' \u3000':
            d.text((x + a / 2.0, cy), ch, font=font(fam_for(ch), size), fill=255, anchor='mm')
        x += a
    return im


def measure_line(text, size, space_factor=1.0, gap=0.0):
    """ink bounding size (w, h) of one centred line."""
    advs = line_advances(text, size, space_factor, gap)
    im = _mask_line(advs, size, text)
    bb = im.getbbox()
    if not bb:
        return 0.0, 0.0
    return float(bb[2] - bb[0]), float(bb[3] - bb[1])


def fit_size_ink(text, cap, max_w, max_h, space_factor=1.0, gap=0.0, min_size=24):
    """largest size <= cap whose INK fits max_w x max_h (so short words really fill the frame)."""
    cap = float(cap)
    probe = min(cap, 120.0)
    w0, h0 = measure_line(text, probe, space_factor, gap)
    if w0 <= 0 or h0 <= 0:
        return cap
    s = min(cap, probe * max_w / w0, probe * max_h / h0)
    for _ in range(4):
        s = max(min_size, s)
        w1, h1 = measure_line(text, s, space_factor, gap)
        if w1 <= 0 or h1 <= 0:
            break
        ns = min(cap, max(min_size, s * min(max_w / w1, max_h / h1)))
        if abs(ns - s) < 0.5:
            s = ns
            break
        s = ns
    return s


def compose_line(im, text, advs, size, fill, stroke_w=0, stroke_fill=None, shadow=None):
    """draw one line on a scratch strip, then paste it so its INK (not its advance box) is
    centred -- full-width ！/… carry lopsided side bearings that would otherwise push a
    1820px row straight off the frame."""
    total = sum(advs)
    sw = int(total + size * 1.6 + stroke_w * 4)
    sh = int(size * 1.95 + stroke_w * 4)
    strip = Image.new('RGBA', (max(8, sw), max(8, sh)), (0, 0, 0, 0))
    x = (strip.width - total) / 2.0
    for ch, a in zip(text, advs):
        if ch not in ' \u3000':
            if shadow:
                draw_glyph(strip, ch, x + a / 2.0, strip.height / 2.0 + shadow[1], size,
                           shadow[0], stroke_w, stroke_fill)
            draw_glyph(strip, ch, x + a / 2.0, strip.height / 2.0, size, fill,
                       stroke_w, stroke_fill)
        x += a
    bb = strip.split()[3].getbbox()
    if not bb:
        return None
    strip = strip.crop(bb)
    return strip


def hline(im, text, size, center_x, y, fill, stroke_w=0, stroke_fill=None,
          space_factor=1.0, max_w=None, max_h=None, gap=0.0, shadow=None, skew=0.0,
          justify=False):
    """centred horizontal line; optionally skewed (shear, degrees) for comic impact type.
    max_w/max_h are INK limits: the line is grown/shrunk until its glyphs fill that box.
    justify=True locks the height, then widens the ideographic spaces until the row also
    spans max_w -- the original「ダダ　ダダ / 天　　使」wall of type."""
    if max_w or max_h:
        if justify and max_w and max_h and '\u3000' in text:
            size = fit_size_ink(text, size, 1e9, max_h, space_factor, gap)
            natural = sum(line_advances(text, size, space_factor, gap))
            nsp = text.count('\u3000')
            extra = max_w - natural
            if extra > 0 and nsp:
                space_factor += extra / (nsp * size)
            elif extra < 0:
                size = fit_size_ink(text, size, max_w, max_h, space_factor, gap)
        else:
            size = fit_size_ink(text, size, max_w or 1e9, max_h or 1e9, space_factor, gap)
    advs = line_advances(text, size, space_factor, gap)
    total = sum(advs)
    if skew:
        # render on a scratch strip then shear it around its own centre
        tw = int(total + size * 1.4 + stroke_w * 4)
        th = int(size * 1.9 + stroke_w * 4)
        strip = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
        x = (tw - total) / 2.0
        for ch, a in zip(text, advs):
            draw_glyph(strip, ch, x + a / 2.0, th / 2.0, size, fill, stroke_w, stroke_fill)
            x += a
        shear = math.tan(math.radians(skew))
        strip = strip.transform(strip.size, Image.AFFINE,
                                (1, shear, -shear * th / 2.0, 0, 1, 0), resample=Image.BICUBIC)
        im.alpha_composite(strip, (int(center_x - tw / 2), int(y - th / 2)))
        return
    strip = compose_line(im, text, advs, size, fill, stroke_w, stroke_fill, shadow)
    if strip is None:
        return
    im.alpha_composite(strip, (int(round(center_x - strip.width / 2.0)),
                               int(round(y - strip.height / 2.0))))


def hbig(im, text, cap, center_x, y, fill, max_w=BIG_W, max_h=420.0, stroke_w=0,
         stroke_fill=None, space_factor=1.0, shadow=None):
    """Phase 3.2 background lyric: fit the ink to the frame, then for 2..5 character words
    grow the centre gap so the two halves press against the left and right wings instead of
    hiding behind the character in the middle of the frame."""
    size = fit_size_ink(text, cap, max_w, max_h, space_factor, GAP)
    advs = line_advances(text, size, space_factor, GAP)
    total = sum(advs)
    if '\u3000' in text:
        # rows that already carry an ideographic space just stretch that space out to the wings
        nsp = text.count('\u3000')
        extra = max_w - total
        if extra > 0:
            add = min(extra / nsp, 1.25 * size)
            advs = [a + add if ch == '\u3000' else a for ch, a in zip(text, advs)]
    elif 2 <= len(text) <= SHORT_MAX and ' ' not in text:
        extra = max_w - total
        gmax = 1.30 if len(text) <= 3 else 0.95
        if extra > 0:
            gap = min(gmax, GAP + extra / size)
            advs = line_advances(text, size, space_factor, gap)
    strip = compose_line(im, text, advs, size, fill, stroke_w, stroke_fill, shadow)
    if strip is not None:
        im.alpha_composite(strip, (int(round(center_x - strip.width / 2.0)),
                                   int(round(y - strip.height / 2.0))))
    return size


# ---------------------------------------------------------------- vertical text
VERT_ROT = {'ー': 90, '―': 90, '—': 90, '‥': 90, '…': 90, '（': 90, '）': 90}
# (dx, dy) in em.  Noto Sans SC parks 、。，． in the lower-left of the em box (they are drawn
# for horizontal setting); in a vertical column they belong in the upper-right of their cell.
# ！？ stay upright but their ink sits 0.25em left of the box centre, so they get nudged back.
VERT_SHIFT = {'、': (0.47, -0.44), '。': (0.47, -0.44), '，': (0.47, -0.44), '．': (0.47, -0.44),
              '！': (0.25, 0.0), '？': (0.25, 0.0),
              '」': (0.06, -0.06), '「': (0.06, -0.06)}


def vcolumn(im, text, cx, top, size, fill, adv_scale=1.02):
    y = top
    for ch in text:
        rot = VERT_ROT.get(ch, 0)
        dx = dy = 0.0
        if ch in VERT_SHIFT:
            dx, dy = VERT_SHIFT[ch]
            dx *= size
            dy *= size
        draw_glyph(im, ch, cx + dx, y + size * 0.5 + dy, size, fill, rot=rot)
        y += size * adv_scale
    return y - top


def draw_vertical_block(im, lines, cx, cy, size, fill, col_gap=1.10, line_gap=1.02):
    """lines[0] is the RIGHT-most column (Japanese/Chinese vertical reading order)."""
    ncol = len(lines)
    total_w = (ncol - 1) * size * col_gap
    x0 = cx + total_w / 2.0                      # right-most column centre
    for i, ln in enumerate(lines):
        col_h = len(ln) * size * line_gap
        vcolumn(im, ln, x0 - i * size * col_gap, cy - col_h / 2.0, size, fill, line_gap)


def bubble_font_size(lines, w, h, override=None, pad_x=1.0):
    if override:
        return float(override)
    ncol = len(lines)
    maxlen = max(len(l) for l in lines)
    by_w = (w * pad_x) / (ncol * 1.10 + 0.25)
    by_h = (h * 0.80) / (maxlen * 1.02 + 0.45)
    return max(16.0, min(by_w, by_h, 96.0))


# ---------------------------------------------------------------- shapes
def ellipse_bubble(size, outline, fill=WHITE, ow=7):
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([ow // 2, ow // 2, size[0] - 1 - ow // 2, size[1] - 1 - ow // 2],
              fill=fill, outline=outline, width=ow)
    return im


def rect_bubble(size, outline, fill=WHITE, ow=6, radius=10):
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([ow // 2, ow // 2, size[0] - 1 - ow // 2, size[1] - 1 - ow // 2],
                        radius=radius, fill=fill, outline=outline, width=ow)
    return im


def paste_tail(im, box, toward, outline, fill=WHITE, ow=6, base=0.34, length=52):
    """manga balloon tail: triangle from the balloon rim pointing at `toward`."""
    cx, cy = box[0] + box[2] / 2.0, box[1] + box[3] / 2.0
    dx, dy = toward[0] - cx, toward[1] - cy
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    rx, ry = box[2] / 2.0, box[3] / 2.0
    t = 1.0 / math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
    ax, ay = cx + dx * t, cy + dy * t
    px, py = -dy, dx
    b1 = (ax + px * base * box[2] * 0.5 * 0.6, ay + py * base * box[3] * 0.5 * 0.6)
    b2 = (ax - px * base * box[2] * 0.5 * 0.6, ay - py * base * box[3] * 0.5 * 0.6)
    tip = (ax + dx * length, ay + dy * length)
    d = ImageDraw.Draw(im)
    d.polygon([b1, b2, tip], fill=fill, outline=outline, width=ow)


# ---------------------------------------------------------------- styles
def render_title(im, lines, color, sub):
    """Phase 3.2 Fix 2: 「哒哒　哒哒 / 大肥　鱼！」 as a 1860 x 980 wall of type.
    Each row solves its own size so that glyphs + one ideographic space = 1860px, then the
    three bands (row1 / row2 / sub) are distributed over exactly TITLE_H pixels."""
    gap_em = 0.24
    sizes = []
    for ln in lines:
        nsp = ln.count('\u3000')
        glyph_em = sum(advance(c, 100.0) for c in ln if c != '\u3000') / 100.0
        em = glyph_em + nsp * gap_em
        s = min(440.0, TITLE_W / em)
        sizes.append(s)
    rows = []
    for ln, s in zip(lines, sizes):
        nsp = ln.count('\u3000')
        advs = [advance(c, s) if c != '\u3000' else gap_em * s for c in ln]
        # fine-tune so the row is exactly TITLE_W wide
        for _ in range(3):
            tot = sum(advs)
            if nsp and abs(tot - TITLE_W) > 0.5:
                k = (TITLE_W - (tot - nsp * gap_em * s)) / float(nsp)
                advs = [advance(c, s) if c != '\u3000' else k for c in ln]
            tot = sum(advs)
            if tot > 0 and abs(tot - TITLE_W) > 2:
                s *= TITLE_W / tot
                advs = [advance(c, s) if c != '\u3000' else gap_em * s for c in ln]
        rows.append((ln, s, advs))

    # nail the ink width (advance boxes carry side bearings, ink is ~1.5% narrower)
    fixed = []
    for ln, s, advs in rows:
        bb = _mask_line(advs, s, ln).getbbox()
        iw = float(bb[2] - bb[0]) if bb else TITLE_W
        k = TITLE_W / iw if 0 < abs(iw) < 1e9 else 1.0
        k = min(k, 1.15)
        fixed.append((ln, s * k, [a * k for a in advs]))
    rows = fixed

    heights = []
    for ln, s, advs in rows:
        mask = _mask_line(advs, s, ln)
        bb = mask.getbbox()
        heights.append(float(bb[3] - bb[1]) if bb else s * 0.7)
    sub_h = 0.0
    sub_size = 0.0
    if sub:
        sub_size = fit_size_ink(sub, 54.0, 1520.0, 80.0)
        m = _mask_line([advance(c, sub_size) for c in sub], sub_size, sub)
        bb = m.getbbox()
        sub_h = float(bb[3] - bb[1]) if bb else sub_size * 0.7

    used = sum(heights) + sub_h
    extra = max(0.0, TITLE_H - used)
    gy = extra * 0.35          # two row gaps + one sub gap share the slack
    gs = extra * 0.30
    y = (H - TITLE_H) / 2.0
    for (ln, s, advs), hh in zip(rows, heights):
        cy = y + hh / 2.0
        strip = compose_line(im, ln, advs, s, color)
        if strip is not None:
            im.alpha_composite(strip, (int(round(960 - strip.width / 2.0)),
                                       int(round(cy - strip.height / 2.0))))
        y += hh + gy
    if sub:
        hline(im, sub, sub_size, 960, y + gs + sub_h / 2.0, color)
    return (H - TITLE_H) / 2.0 + TITLE_H


def render_lyric(entry, idx):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    style = entry['style']
    lines = entry['lines']
    color = entry.get('color', WHITE)
    color2 = entry.get('color2', color)

    if style == 'TITLE':
        render_title(im, lines, color, entry.get('sub'))
    elif style == 'STAFF':
        hline(im, lines[0], BIG_CAP['STAFF'], 960, 536, color, stroke_w=7, stroke_fill=WHITE,
              max_w=1830, max_h=150)
    elif style == 'TOP1':
        hbig(im, lines[0], BIG_CAP['TOP1'], 960, 196, color, max_h=330)
    elif style == 'TOP_LEFT':
        hbig(im, lines[0], BIG_CAP['TOP_LEFT'], 470, 192, color, max_w=920, max_h=330)
    elif style == 'MID1':
        hbig(im, lines[0], BIG_CAP['MID1'], 960, 540, color, max_h=620)
    elif style == 'LEFT1':
        hbig(im, lines[0], BIG_CAP['LEFT1'], 430, 430, color, max_w=800, max_h=330)
    elif style == 'BIG2':
        hbig(im, lines[0], BIG_CAP['BIG2'], 960, 285, color, max_h=420)
        hbig(im, lines[1], BIG_CAP['BIG2'], 960, 745, color, max_h=420)
    elif style == 'BIG3':
        # three rows evenly sharing a 960px tall block (centres 210 / 540 / 870)
        for i, ln in enumerate(lines):
            hbig(im, ln, BIG_CAP['BIG3'], 960, [210, 540, 870][i], color, max_h=310)
    elif style == 'CHORUS_BAR':
        # Fix 2: bright pink #FF4298, 7px white rim, ~1780px across, stamped on the chest
        hline(im, lines[0], BIG_CAP['CHORUS_BAR'], 960, 552, color, stroke_w=7, stroke_fill=WHITE,
              max_w=1780, max_h=220, shadow=(PINK, 6))
    elif style in ('S3_TOP', 'S3_MID', 'S3_PINK', 'S3_BIG2'):
        # widescreen content band y=150..930 (white bars cover 0..136 and 944..1080)
        if style == 'S3_TOP':
            hbig(im, lines[0], BIG_CAP['S3_TOP'], 960, 540, color, max_h=740)
        elif style == 'S3_MID':
            hbig(im, lines[0], BIG_CAP['S3_MID'], 960, 540, color, max_h=700)
        elif style == 'S3_PINK':
            hline(im, lines[0], BIG_CAP['S3_PINK'], 960, 552, color, stroke_w=7, stroke_fill=WHITE,
                  max_w=1740, max_h=230)
        else:
            # keep both rows clear of the 136px widescreen bars (content band 136..944)
            hbig(im, lines[0], BIG_CAP['S3_BIG2'], 960, 352, color, max_h=360)
            hbig(im, lines[1], BIG_CAP['S3_BIG2'], 960, 738, color2, max_h=360)
    elif style == 'SFX_DOYA':
        # vertical hand-lettered impact column, leaning -14deg (manga SFX)
        txt = lines[0]
        size = 252
        col_h = len(txt) * size * 1.02
        cx, cy = 360, 552
        top = cy - col_h / 2.0
        for i, ch in enumerate(txt):
            draw_glyph(im, ch, cx + (8 if i % 2 else -6), top + size * 0.52 + i * size * 1.02,
                       size, WHITE, 16, '#000000',
                       rot=(-14 + (3 if i % 2 else 0)) + VERT_ROT.get(ch, 0))
    elif style == 'SFX_DOYA_DOUBLE':
        txt = lines[0]
        size = 214
        top = 548 - len(txt) * size * 0.51
        for i, ch in enumerate(txt):
            draw_glyph(im, ch, 330 + (7 if i % 2 else -5), top + size * 0.52 + i * size * 1.02,
                       size, WHITE, 16, '#000000',
                       rot=(-14 + (3 if i % 2 else 0)) + VERT_ROT.get(ch, 0))
        txt2 = lines[1]
        size2 = 168
        top2 = 470 - len(txt2) * size2 * 0.51
        for i, ch in enumerate(txt2):
            draw_glyph(im, ch, 1566, top2 + size2 * 0.52 + i * size2 * 1.02, size2, WHITE, 14,
                       '#000000', rot=12 + VERT_ROT.get(ch, 0))
    elif style == 'OUTRO_THX':
        hline(im, lines[0], BIG_CAP['OUTRO_THX'], 960, 600, color, stroke_w=7, stroke_fill=TEAL,
              max_w=1740, max_h=180)
    else:
        raise SystemExit('unknown lyric style ' + style)
    return im


def render_bubble(b):
    """vector manga balloon: WHITE_OVAL / WHITE_BOX / BLACK_BOX with 竖排 text."""
    kind = b['kind']
    w, h = int(b['w']), int(b['h'])
    pad = 90
    im = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    box = (pad, pad, w, h)
    toward = (pad + w * 0.5 + (960 - b['x']), pad + h * 0.5 + (540 - b['y']) * 0.35)
    if kind == 'WHITE_OVAL':
        paste_tail(im, box, toward, '#000000', WHITE, 7, base=0.30, length=46)
        shape = ellipse_bubble((w, h), '#000000', WHITE, 7)
        im.alpha_composite(shape, (pad, pad))
        txt_fill = BLACK
        fs = bubble_font_size(b['text'], w, h, b.get('font_size'), pad_x=1.34)
        draw_vertical_block(im, b['text'], pad + w / 2.0, pad + h / 2.0, fs, txt_fill, col_gap=1.12)
    elif kind == 'WHITE_BOX':
        paste_tail(im, box, toward, '#000000', WHITE, 6, base=0.26, length=40)
        shape = rect_bubble((w, h), '#000000', WHITE, 6, radius=6)
        im.alpha_composite(shape, (pad, pad))
        fs = bubble_font_size(b['text'], w, h, b.get('font_size'), pad_x=1.20)
        draw_vertical_block(im, b['text'], pad + w / 2.0, pad + h / 2.0, fs, BLACK, col_gap=1.14)
    elif kind == 'BLACK_BOX':
        shape = rect_bubble((w, h), '#000000', BLACK, 6, radius=4)
        im.alpha_composite(shape, (pad, pad))
        fs = bubble_font_size(b['text'], w, h, b.get('font_size'), pad_x=1.22)
        draw_vertical_block(im, b['text'], pad + w / 2.0, pad + h / 2.0, fs, WHITE, col_gap=1.14)
    else:
        raise SystemExit('unknown bubble kind ' + kind)
    # trim to content, remember how far the balloon centre moved inside the crop
    bb = im.split()[3].getbbox()
    im = im.crop(bb)
    off = ((bb[0] + bb[2]) / 2.0 - (w / 2.0 + pad), (bb[1] + bb[3]) / 2.0 - (h / 2.0 + pad))
    return im, off


def _call_strip(inner, size, side):
    """one skewed cheer word with hand-drawn edge slashes (all geometry scales with size)."""
    k = size / 112.0
    tw = int(line_width(inner, size) + size * 2.6)
    th = int(size * 2.2)
    strip = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    lx0 = (tw - line_width(inner, size)) / 2.0
    rx0 = tw - lx0
    x = lx0
    for ch in inner:
        a = advance(ch, size)
        draw_glyph(strip, ch, x + a / 2.0, th / 2.0, size, WHITE, 9 * k, '#101014')
        x += a
    d = ImageDraw.Draw(strip)
    lw = max(3, int(round(11 * k)))
    if side == 'L':
        d.line([(lx0 - 62 * k, th / 2 + size * 0.52), (lx0 - 18 * k, th / 2 - size * 0.56)],
               fill='#101014', width=lw)
        d.line([(rx0 + 18 * k, th / 2 + size * 0.52), (rx0 + 62 * k, th / 2 - size * 0.56)],
               fill='#101014', width=lw)
    else:
        d.line([(lx0 - 62 * k, th / 2 - size * 0.52), (lx0 - 18 * k, th / 2 + size * 0.56)],
               fill='#101014', width=lw)
        d.line([(rx0 + 18 * k, th / 2 - size * 0.52), (rx0 + 62 * k, th / 2 + size * 0.56)],
               fill='#101014', width=lw)
    shear = math.tan(math.radians(-8 if side == 'L' else 8))
    return strip.transform(strip.size, Image.AFFINE, (1, shear, -shear * th / 2.0, 0, 1, 0),
                           resample=Image.BICUBIC)


def render_call(text, side):
    """Phase 3.2 Fix 4: Chinese call words are hard-fitted into the wing safe zone so they
    can never clip the frame edge or cover the lead's hair."""
    inner = text.strip('\\/')
    size = CALL_BASE
    bb = None
    strip = None
    for _ in range(6):
        strip = _call_strip(inner, size, side)
        bb = strip.split()[3].getbbox()
        if not bb:
            break
        w = bb[2] - bb[0]
        if w <= CALL_MAX_W or size <= 30:
            break
        size *= (CALL_MAX_W / float(w)) * 0.995
    strip = strip.crop(bb) if bb else strip
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    im.alpha_composite(strip, (int(CALL_CX[side] - strip.width / 2.0),
                               int(CALL_CY - strip.height / 2.0)))
    return im.crop(im.split()[3].getbbox())


def slug(text):
    t = text.strip('\\/')
    return {'再来一碗！': 'onemore', '加米！': 'jiarice', '大肥鱼！': 'fatfish',
            '烧火！': 'fire', '鱼灾！': 'fishflood'}.get(t, 'call')


def composite_qa(items, cols, cell, path, bg=(104, 108, 118)):
    from PIL import Image as I
    cw, ch = cell
    rows = (len(items) + cols - 1) // cols
    sheet = I.new('RGB', (cols * cw, rows * (ch + 22)), bg)
    d = ImageDraw.Draw(sheet)
    for i, (label, img) in enumerate(items):
        t = img.copy()
        scale = min(cw / float(t.width), ch / float(t.height))   # keep the plate's own aspect
        t = t.resize((max(1, int(t.width * scale)), max(1, int(t.height * scale))), I.LANCZOS)
        x = (i % cols) * cw + (cw - t.width) // 2
        y = (i // cols) * (ch + 22) + (ch - t.height) // 2
        sheet.paste(t, (x, y), t)
        d.text(((i % cols) * cw + 6, (i // cols) * (ch + 22) + ch + 4), label, fill=(255, 255, 255))
    sheet.save(path, quality=90)
    return sheet.size


def audit_chars(spec):
    chars = set()
    for e in spec['vector_lyrics']:
        for l in e['lines']:
            chars |= set(l)
        if e.get('sub'):
            chars |= set(e['sub'])
    for b in spec['curated_bubbles']:
        chars |= set(''.join(b['text']))
    for r in spec['cheer_runs']:
        chars |= set(r.get('call') or '')
    bad = []
    fams = {}
    for c in sorted(chars):
        if c in ' \u3000':
            continue
        f = fam_for(c)
        cm = cmap_of(f)
        fams[f] = fams.get(f, 0) + 1
        if cm is not None and ord(c) not in cm:
            bad.append(c)
    if bad:
        raise SystemExit('MISSING GLYPHS (would be tofu): ' + ''.join(bad))
    print('font audit ok: %d unique chars, families %s' % (len(chars), fams))


def main():
    os.makedirs(OUT, exist_ok=True)
    spec = SPEC
    audit_chars(spec)
    man = {'lyrics': [], 'bubbles': [], 'calls': []}

    lyric_sheet = []
    warn = []
    for i, e in enumerate(spec['vector_lyrics']):
        im = render_lyric(e, i)
        name = 'v3l_%03d_%s_%d.png' % (i, e['style'].lower(), e['in'])
        im.save(P(OUT, name))
        bb = im.split()[3].getbbox() or (0, 0, W, H)
        if bb[0] <= 1 or bb[1] <= 1 or bb[2] >= W - 1 or bb[3] >= H - 1:
            warn.append('%s f%d bbox=%s' % (e['style'], e['in'], bb))
        man['lyrics'].append(dict(file='plates/v3_text/' + name, style=e['style'], layer=e['layer'],
                                  in_=e['in'], out=e['out'], bbox=list(bb), lines=e['lines']))
        lyric_sheet.append(('%d %s f%d' % (i, e['style'], e['in']), im))

    bub_sheet = []
    for b in spec['curated_bubbles']:
        im, off = render_bubble(b)
        name = 'v3b_%s.png' % b['id']
        im.save(P(OUT, name))
        man['bubbles'].append(dict(file='plates/v3_text/' + name, id=b['id'], kind=b['kind'],
                                   in_=b['in'], out=b['out'], x=b['x'], y=b['y'],
                                   pos=[round(b['x'] + off[0], 1), round(b['y'] + off[1], 1)],
                                   size=[im.width, im.height], text=b['text']))
        bub_sheet.append((b['id'], im))

    calls = {}
    for run in spec['cheer_runs']:
        c = run.get('call') or ''
        if not c:
            continue
        for side in ('L', 'R'):
            if (c, side) in calls:
                continue
            im = render_call(c, side)
            nm = 'v3c_%s_%s.png' % (slug(c), side)
            im.save(P(OUT, nm))
            calls[(c, side)] = dict(file='plates/v3_text/' + nm, size=[im.width, im.height])
    for (c, side), v in calls.items():
        man['calls'].append(dict(call=c, side=side, **v))
        bub_sheet.append(('%s %s %dx%d' % (slug(c), side, v['size'][0], v['size'][1]),
                          Image.open(P(v['file'].replace('/', os.sep)))))

    json.dump(man, open(P(OUT, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(composite_qa(lyric_sheet, 5, (420, 236), P('out', 'v3_text_zh_qa.jpg')))
    print(composite_qa(lyric_sheet, 5, (420, 236), P('out', 'v3_text_qa.jpg')))
    print(composite_qa(bub_sheet, 4, (520, 520), P('out', 'v3_bubbles_zh_qa.jpg')))
    print(composite_qa(bub_sheet[35:], 5, (600, 338), P('out', 'v3_calls_qa.jpg')))
    if warn:
        print('EDGE WARN (ink touches frame):')
        for w in warn:
            print('  ', w)
    print('plates', len(man['lyrics']), 'bubbles', len(man['bubbles']), 'calls', len(man['calls']))


if __name__ == '__main__':
    main()
