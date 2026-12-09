#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Phase 5A - room TV set v5 (Stage 5A only).

Builds two alpha (qtrle / argb) QuickTime movies for the old room TV:

  plates/tv_screen/tv_screen_b1_v5.mov   447 f, origin f=977   (DeepSeek maid "not a sin" loop)
  plates/tv_screen/tv_screen_b2_v5.mov   450 f, origin f=3026  (original Claude "not a sin" loop)

plus two clean cropped intermediate clips (clip_deepseek_sin.mp4 / clip_claude_sin.mp4),
the manifest plates/tv_screen/tv_screen_v5_manifest.json and the contact sheet
out/tv_v5_check.jpg.

Everything is scripted (no Premiere / AE UI): the source letterbox is measured per frame,
a stable black-bar free crop window is derived, cover-fit into the CRT glass mask, graded to
the old-TV look (38% saturation, cool grey-blue, per-frame grain, scanlines, vignette),
then the tube-collapse power-off beat and the pure-black switched-off glass.

usage:
  python tools/build_tv_v5.py --test      # look-dev frames only -> scratch_p5/tv_v5_look*.jpg
  python tools/build_tv_v5.py             # full build + verification + contact sheet
"""
import os, sys, json, math, shutil, subprocess, argparse
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, ensure_dir, load_rgba, save_rgb, save_rgba, write_json, over  # noqa

P = lambda *a: os.path.join(ROOT, *a)
SRC = P('source', 'not_a_sin_multi.mp4')
TVDIR = P('plates', 'tv_screen')
SCRATCH = P('scratch_p5')

FFMPEG = shutil.which('ffmpeg') or os.environ.get('FFMPEG_PATH', 'ffmpeg')
FFPROBE = shutil.which('ffprobe') or os.environ.get('FFPROBE_PATH', 'ffprobe')

FPS = 24
LOOP_FRAMES = 222
SEGMENTS = {                     # source frame ranges, inclusive
    'claude':   (0, 221),        # original Claude (stand collar, orange/cream dress)
    'deepseek': (222, 443),      # DeepSeek maid
    # 444..665 = maid-Claude, explicitly forbidden
}

# glass bbox measured in tools/build_tv.py on the codex_clean plates
GLASS = {
    'b1': dict(bbox=(1409, 498, 1831, 848), plate_bright='plates/codex_clean/room_b1_bg_bright.png',
               plate_dark='plates/room_b1_bg_dark_v2.png', mask='plates/tv_screen/tv_mask_b1.png',
               light_on=1224),
    'b2': dict(bbox=(1477, 451, 1920, 847), plate_bright='plates/codex_clean/room_b2_bg.png',
               plate_dark='plates/room_b2_bg_dark_v2.png', mask='plates/tv_screen/tv_mask_b2.png',
               light_on=3275),
}

SPEC = {
    'b1': dict(start=977, frames=447, play_end=1216, loop='deepseek',
               effects={1217: ('squash', 0.62, 1.25, False),
                        1218: ('squash', 0.26, 1.55, True),
                        1219: ('line', 8, 0.90, 1.00),
                        1220: ('line', 3, 0.58, 0.80),
                        1221: ('dot', 1.00),
                        1222: ('dot', 0.35),
                        1223: ('dot', 0.10)},
               blank_from=1224, clip='clip_deepseek_sin.mp4', loop_seg='deepseek'),
    'b2': dict(start=3026, frames=450, play_end=3269, loop='claude',
               effects={3270: ('squash', 0.42, 1.35, False),
                        3271: ('line', 6, 0.88, 1.00),
                        3272: ('line', 2, 0.45, 0.70),
                        3273: ('dot', 0.45),
                        3274: ('dot', 0.12)},
               blank_from=3275, clip='clip_claude_sin.mp4', loop_seg='claude'),
}

SAT = 0.38
BRIGHT = 0.78
COOL = np.array([0.92, 0.95, 1.04], np.float32)
LIFT = np.array([1.5, 2.0, 4.0], np.float32)
NOISE_SIGMA = 16.0
LUMA = np.array([0.299, 0.587, 0.114], np.float32)
GLASS_BLACK = np.array([7, 7, 10], np.float32)      # #07070A
OFF_BLACK = np.array([6, 6, 8], np.float32)         # #060608 (letterbox of the collapse)


# ----------------------------------------------------------------------------- source probe
def scan_content_rects(path=SRC, last=665):
    """per-frame picture band (y0, y1, x0, x1).

    The source is a horizontally drifting/zooming card: the real picture band is the run of
    rows where at least 25% of the columns are lit (a 2% threshold is fooled by the sparse
    white speed-line streaks that stick out above the band, which must be allowed to be cropped).
    """
    cap = cv2.VideoCapture(path)
    rects = {}
    i = 0
    while i <= last:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        rows = np.where((g > 30).mean(axis=1) > 0.25)[0]
        cols = np.where((g > 30).mean(axis=0) > 0.10)[0]
        if len(rows) == 0:
            rects[i] = (0, g.shape[0], 0, g.shape[1])
        else:
            rects[i] = (int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1)
        i += 1
    cap.release()
    return rects


def crop_window(rects, seg, margin=2):
    """intersection of every picture band in the segment -> guaranteed bar-free window."""
    a, b = SEGMENTS[seg]
    rs = [rects[i] for i in range(a, b + 1) if i in rects]
    y0 = max(r[0] for r in rs) + margin
    y1 = min(r[1] for r in rs) - margin
    x0 = min(r[2] for r in rs)
    x1 = max(r[3] for r in rs)
    return dict(y0=y0, y1=y1, x0=x0, x1=x1)


def cover_fit(rgb, W, H):
    sh, sw = rgb.shape[:2]
    sc = max(W / float(sw), H / float(sh))
    nw, nh = max(W, int(round(sw * sc))), max(H, int(round(sh * sc)))
    interp = cv2.INTER_AREA if sc < 1.0 else cv2.INTER_CUBIC
    r = cv2.resize(rgb, (nw, nh), interpolation=interp)
    ox, oy = (nw - W) // 2, (nh - H) // 2
    return r[oy:oy + H, ox:ox + W]


def crop_meta(rects, seg, margin=2):
    a, b = SEGMENTS[seg]
    win = crop_window(rects, seg, margin=margin)
    hs = [rects[i][1] - rects[i][0] for i in range(a, b + 1) if i in rects]
    return dict(window=win, window_height=win['y1'] - win['y0'], inset_px=margin,
                band_height_range=[int(min(hs)), int(max(hs))],
                band_y_range=[int(min(rects[i][0] for i in range(a, b + 1))),
                              int(max(rects[i][1] for i in range(a, b + 1)))])


def build_clean_loop(seg, rects, W, H, margin=2):
    """222 cover-fit RGB frames (uint8) of a source segment with the dynamic letterbox gone.

    The source artwork is a tilted, drifting, zooming card: its picture band is bounded by the
    black corner wedges of the rotation, so the only window that is *provably* bar free in every
    frame is the intersection of all per-frame bands. Taking the tightest band (max top / min
    bottom over the 222 frames) and then cover-fitting it horizontally means the glass can never
    show a black bar or a black rotation corner, at the price of a slightly tighter portrait on
    the frames where the edit zooms in. A 2 px inset is kept on both edges as a safety margin.
    """
    a, b = SEGMENTS[seg]
    win = crop_window(rects, seg, margin=margin)
    hs = [rects[i][1] - rects[i][0] for i in range(a, b + 1) if i in rects]
    cap = cv2.VideoCapture(SRC)
    idx = 0
    frames = []
    while idx <= b:
        ok, fr = cap.read()
        if not ok:
            break
        if idx >= a:
            rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)[win['y0']:win['y1'], win['x0']:win['x1']]
            frames.append(cover_fit(rgb, W, H))
        idx += 1
    cap.release()
    assert len(frames) == LOOP_FRAMES, (seg, len(frames))
    return frames, crop_meta(rects, seg, margin=margin)


# ----------------------------------------------------------------------------- CRT look
def vignette_map(H, W, strength=0.55, power=2.2, floor=0.18):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - (W - 1) / 2.0) / (W / 2.0)
    dy = (yy - (H - 1) / 2.0) / (H / 2.0)
    r = np.sqrt((dx * dx + dy * dy) / 2.0)
    v = np.clip(1.0 - strength * r ** power, floor, 1.0)
    return v[..., None].astype(np.float32)


def crt_grade(rgb, rng, vig):
    f = rgb.astype(np.float32)
    g = f @ LUMA
    out = g[..., None] * (1.0 - SAT) + f * SAT          # 38 % saturation
    out *= BRIGHT                                       # 0.78
    out *= COOL                                         # cool grey-blue
    out += LIFT
    out += rng.normal(0.0, NOISE_SIGMA, out.shape[:2])[..., None] * np.array([0.9, 1.0, 1.15], np.float32)
    sp = rng.random(out.shape[:2])
    out[sp < 0.0007] = 236.0                            # sparse white snow
    out[sp > 0.9993] = 5.0                              # sparse black snow
    out[::3] *= 0.86                                    # CRT scanlines (every 3rd row, -14 %)
    out *= vig                                          # elliptical glass vignette
    return np.clip(out, 0.0, 255.0)


def squash_frame(rgb, ratio, boost, glow, W, H):
    f = np.clip(rgb.astype(np.float32) * boost, 0.0, 255.0)
    band = max(2, int(round(H * ratio)))
    small = cv2.resize(f, (W, band), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((H, W, 3), np.float32)
    canvas[:] = OFF_BLACK
    y0 = (H - band) // 2
    canvas[y0:y0 + band] = small
    if glow:
        g = np.zeros((H, W), np.float32)
        g[y0:y0 + band] = 1.0
        g = cv2.GaussianBlur(g, (0, 0), sigmaX=10.0, sigmaY=3.0)
        canvas += g[..., None] * np.array([70, 90, 110], np.float32)
    return np.clip(canvas, 0.0, 255.0)


def line_frame(thickness, width_frac, level, W, H):
    canvas = np.zeros((H, W, 3), np.float32)
    canvas[:] = OFF_BLACK
    w = max(2, int(round(W * width_frac)))
    x0 = (W - w) // 2
    y0 = (H - thickness) // 2
    core = np.array([225, 248, 255], np.float32)
    canvas[y0:y0 + thickness, x0:x0 + w] = core * level
    g = np.zeros((H, W), np.float32)
    g[max(0, y0 - 1):y0 + thickness + 1, x0:x0 + w] = 1.0
    gy = cv2.GaussianBlur(g, (0, 0), sigmaX=2.0, sigmaY=max(3.0, thickness * 1.9))
    gx = cv2.GaussianBlur(g, (0, 0), sigmaX=max(6.0, W * 0.03), sigmaY=1.2)
    canvas += (0.55 * gy + 0.28 * gx)[..., None] * np.array([120, 190, 210], np.float32) * level
    # centre white hot spot
    dx = np.arange(W, dtype=np.float32)[None, :] - (W - 1) / 2.0
    dy = np.arange(H, dtype=np.float32)[:, None] - (H - 1) / 2.0
    d2 = (dx / 10.0) ** 2 + (dy / 10.0) ** 2
    canvas += np.exp(-d2)[..., None] * np.array([150, 160, 150], np.float32) * level
    return np.clip(canvas, 0.0, 255.0)


def dot_frame(level, W, H):
    canvas = np.zeros((H, W, 3), np.float32)
    canvas[:] = OFF_BLACK
    dx = np.arange(W, dtype=np.float32)[None, :] - (W - 1) / 2.0
    dy = np.arange(H, dtype=np.float32)[:, None] - (H - 1) / 2.0
    d2 = dx * dx + dy * dy
    core = np.exp(-d2 / (2 * 6.0 ** 2))
    halo = np.exp(-d2 / (2 * 16.0 ** 2))
    canvas += (core[..., None] * np.array([235, 255, 240], np.float32)
               + halo[..., None] * np.array([90, 150, 120], np.float32)) * level
    return np.clip(canvas, 0.0, 255.0)


def blank_glass(W, H):
    """switched-off CRT: #07070A + one very faint glass reflection arc, no picture, no grain."""
    canvas = np.zeros((H, W, 3), np.float32)
    canvas[:] = GLASS_BLACK
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / (W - 1.0)
    v = yy / (H - 1.0)
    arc_y = 0.20 + 0.16 * ((u - 0.5) * 2.0) ** 2
    band = np.exp(-((v - arc_y) / 0.055) ** 2) * np.exp(-((u - 0.46) / 0.34) ** 2)
    canvas += band[..., None] * np.array([7.5, 8.5, 11.0], np.float32)
    return np.clip(canvas, 0.0, 255.0)


# ----------------------------------------------------------------------------- movie build
def render_frames(key, loop_frames, W, H):
    spec = SPEC[key]
    start, n = spec['start'], spec['frames']
    vig = vignette_map(H, W)
    alpha = load_rgba(P(GLASS[key]['mask'].replace('/', os.sep)))[..., 3]
    assert alpha.shape == (H, W), (alpha.shape, (H, W))
    out = []
    for i in range(n):
        f = start + i
        rng = np.random.default_rng((f * 7919 + (0 if key == 'b1' else 104729)) & 0x7FFFFFFF)
        if f in spec['effects']:
            ev = spec['effects'][f]
            base = crt_grade(loop_frames[(f - start) % LOOP_FRAMES], rng, vig)
            if ev[0] == 'squash':
                img = squash_frame(base, ev[1], ev[2], ev[3], W, H)
            elif ev[0] == 'line':
                img = line_frame(ev[1], ev[2], ev[3], W, H)
            else:
                img = dot_frame(ev[1], W, H)
        elif f >= spec['blank_from']:
            img = blank_glass(W, H)
        else:
            img = crt_grade(loop_frames[(f - start) % LOOP_FRAMES], rng, vig)
        rgba = np.dstack([img, alpha]).astype(np.uint8)
        out.append(rgba)
    return out


def encode_qtrle(frames, mov_path):
    tmp = ensure_dir(os.path.join(TVDIR, '_tmp_' + os.path.splitext(os.path.basename(mov_path))[0]))
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    for i, rgba in enumerate(frames):
        Image.fromarray(rgba, 'RGBA').save(os.path.join(tmp, 'f%04d.png' % i), compress_level=1)
    shutil.copy(os.path.join(tmp, 'f0000.png'), os.path.join(tmp, '_first.png'))
    shutil.copy(os.path.join(tmp, 'f%04d.png' % (len(frames) - 1)), os.path.join(tmp, '_last.png'))
    cmd = [FFMPEG, '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, 'f%04d.png'),
           '-c:v', 'qtrle', '-pix_fmt', 'argb', '-r', str(FPS), mov_path]
    subprocess.run(cmd, check=True)
    return tmp


def encode_clean_clip(frames, path):
    """reference clip of the clean cropped source (no CRT grade) - even width for yuv420p."""
    H, W = frames[0].shape[:2]
    W2 = W - (W % 2)
    H2 = H - (H % 2)
    tmp = ensure_dir(os.path.join(TVDIR, '_tmp_' + os.path.splitext(os.path.basename(path))[0]))
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    for i, rgb in enumerate(frames):
        Image.fromarray(rgb[:H2, :W2]).save(os.path.join(tmp, 'f%04d.png' % i), compress_level=1)
    cmd = [FFMPEG, '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, 'f%04d.png'),
           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'medium',
           '-movflags', '+faststart', path]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)


def probe(path):
    cmd = [FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-count_frames',
           '-show_entries', 'stream=codec_name,pix_fmt,width,height,nb_read_frames,r_frame_rate,duration',
           '-of', 'json', path]
    d = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
    return d['streams'][0]


# ----------------------------------------------------------------------------- check sheet
FONT_CANDIDATES = [r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\msyhbd.ttc',
                   r'C:\Windows\Fonts\simhei.ttf', r'C:\Windows\Fonts\arial.ttf']


def get_font(size, bold=False):
    order = FONT_CANDIDATES[1:] + FONT_CANDIDATES[:1] if bold else FONT_CANDIDATES
    for p in order:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def extract_frames(mov, idxs, dst_dir, tag):
    """decode specific frame indices out of the delivered movie (PNG, alpha preserved)."""
    ensure_dir(dst_dir)
    for f in os.listdir(dst_dir):
        if f.startswith(tag):
            os.remove(os.path.join(dst_dir, f))
    sel = '+'.join("eq(n\\,%d)" % i for i in sorted(idxs))
    vf = "select='%s'" % sel
    cmd = [FFMPEG, '-y', '-v', 'error', '-i', mov, '-vf', vf, '-fps_mode', 'passthrough', '-c:v', 'png',
           os.path.join(dst_dir, tag + '_%02d.png')]
    subprocess.run(cmd, check=True)
    outs = sorted(f for f in os.listdir(dst_dir) if f.startswith(tag) and f.endswith('.png'))
    assert len(outs) == len(idxs), (len(outs), len(idxs))
    return [np.array(Image.open(os.path.join(dst_dir, o)).convert('RGBA')) for o in outs]


def make_check_sheet(movies, glass_info, out_path):
    """composite delivered frames onto the matching room plates, tile a labelled contact sheet."""
    cells_b1 = [(1040, 'B1 DeepSeek 播放+噪点', 'dark'), (1140, 'B1 DeepSeek 播放+噪点', 'dark'),
                (1217, 'B1 关机 压扁62%', 'dark'), (1218, 'B1 关机 压扁26%', 'dark'),
                (1219, 'B1 关机 8px亮线', 'dark'), (1221, 'B1 关机 白绿亮点', 'dark'),
                (1230, 'B1 亮灯后 纯黑屏', 'bright'), (1320, 'B1 亮灯后 纯黑屏', 'bright')]
    cells_b2 = [(3060, 'B2 原版Claude 播放+噪点', 'bright'), (3120, 'B2 原版Claude 播放+噪点', 'bright'),
                (3230, 'B2 原版Claude 播放+噪点', 'bright'), (3270, 'B2 关机 压扁42%', 'bright'),
                (3271, 'B2 关机 6px亮线', 'bright'), (3273, 'B2 关机 余辉亮点', 'bright'),
                (3285, 'B2 纯黑屏', 'bright'), (3360, 'B2 纯黑屏', 'bright')]
    ctx = [(1140, 'b1', '整画幅落位 f=1140'), (3230, 'b2', '整画幅落位 f=3230')]

    tmp = ensure_dir(os.path.join(SCRATCH, '_tv5_check'))
    start = {'b1': SPEC['b1']['start'], 'b2': SPEC['b2']['start']}
    order = {'b1': sorted({c[0] for c in cells_b1}),
             'b2': sorted({c[0] for c in cells_b2} | {c[0] for c in ctx if c[1] == 'b2'})}
    got = {}
    for key in ('b1', 'b2'):
        frames = extract_frames(movies[key], [f - start[key] for f in order[key]], tmp, key)
        got[key] = dict(zip(order[key], frames))

    plates = {}
    def plate(key, which):
        if (key, which) not in plates:
            plates[(key, which)] = np.array(Image.open(P(GLASS[key]['plate_' + which].replace('/', os.sep))).convert('RGB'))
        return plates[(key, which)].copy()

    f_cell = get_font(21, bold=True)
    f_small = get_font(18)
    COLS = 4
    CW, CH, LBL = 462, 448, 34
    PAD = 8
    SHEET_W = CW * COLS

    def glass_cell(key, f, text, which):
        comp = over(plate(key, which), got[key][f], (GLASS[key]['bbox'][0], GLASS[key]['bbox'][1]))
        x0, y0, x1, y1 = GLASS[key]['bbox']
        m = 14
        crop = comp[max(0, y0 - m):min(1080, y1 + m), max(0, x0 - m):min(1920, x1 + m)]
        cell = Image.new('RGB', (CW, CH), (14, 14, 18))
        im = Image.fromarray(crop)
        ox = (CW - im.width) // 2
        oy = LBL + (CH - LBL - im.height) // 2
        cell.paste(im, (ox, oy))
        d = ImageDraw.Draw(cell)
        d.rectangle([0, 0, CW, LBL], fill=(26, 26, 34))
        d.text((8, 6), text, font=f_cell, fill=(255, 222, 120))
        return cell

    def header(text, w, h=46):
        for size in (30, 28, 26, 24, 22, 20):
            f = get_font(size, bold=True)
            if f.getlength(text) <= w - 24:
                break
        im = Image.new('RGB', (w, h), (40, 34, 70))
        d = ImageDraw.Draw(im)
        d.text((10, 7), text, font=f, fill=(255, 236, 160))
        return im

    def ctx_row():
        tiles = []
        tw = SHEET_W // 2 - 24
        th = int(round(tw * 9 / 16.0))
        for f, key, text in ctx:
            comp = over(plate(key, 'dark' if (key == 'b1' and f < 1224) else 'bright'),
                        got[key][f], (GLASS[key]['bbox'][0], GLASS[key]['bbox'][1]))
            im = Image.fromarray(comp).resize((tw, th), Image.LANCZOS)
            cell = Image.new('RGB', (SHEET_W // 2, th + LBL), (14, 14, 18))
            cell.paste(im, ((SHEET_W // 2 - tw) // 2, LBL))
            d = ImageDraw.Draw(cell)
            d.rectangle([0, 0, SHEET_W // 2, LBL], fill=(26, 26, 34))
            d.text((8, 6), text, font=f_cell, fill=(150, 220, 255))
            tiles.append(cell)
        row = Image.new('RGB', (SHEET_W, th + LBL), (10, 10, 14))
        for i, t in enumerate(tiles):
            row.paste(t, (i * (SHEET_W // 2), 0))
        return row

    rows = []
    hdr_b1 = 'B1   tv_screen_b1_v5.mov   447f @24fps   origin f=977   glass 422x350 @ (1409,498)   DeepSeek 娘《不是罪过》循环'
    hdr_b2 = 'B2   tv_screen_b2_v5.mov   450f @24fps   origin f=3026  glass 443x396 @ (1477,451)   原版 Claude 娘《不是罪过》(非女仆版)'
    rows.append(header(hdr_b1, SHEET_W))
    for i in range(0, len(cells_b1), COLS):
        row = Image.new('RGB', (SHEET_W, CH), (10, 10, 14))
        for j, (f, text, which) in enumerate(cells_b1[i:i + COLS]):
            row.paste(glass_cell('b1', f, 'f=%d  %s' % (f, text), which), (j * CW, 0))
        rows.append(row)
    rows.append(header(hdr_b2, SHEET_W))
    for i in range(0, len(cells_b2), COLS):
        row = Image.new('RGB', (SHEET_W, CH), (10, 10, 14))
        for j, (f, text, which) in enumerate(cells_b2[i:i + COLS]):
            row.paste(glass_cell('b2', f, 'f=%d  %s' % (f, text), which), (j * CW, 0))
        rows.append(row)
    rows.append(ctx_row())

    FOOT = 84
    Hc = sum(r.height for r in rows) + PAD * (len(rows) + 1) + FOOT
    sheet = Image.new('RGB', (SHEET_W, Hc), (8, 8, 10))
    y = PAD
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + PAD
    d = ImageDraw.Draw(sheet)
    d.text((12, Hc - FOOT + 12), 'CRT playing: 38% saturation / brightness x0.78 / cool grey-blue (R.92 G.95 B1.04)',
           font=f_small, fill=(190, 190, 200))
    d.text((12, Hc - FOOT + 36), 'per-frame grain sigma 16 / 3-row scanlines -14% / elliptical glass vignette / rounded feathered alpha mask (alpha = tv_mask_*, 0 diff)',
           font=f_small, fill=(190, 190, 200))
    d.text((12, Hc - FOOT + 60), 'switched off: tube collapse (squash -> bright line -> glow dot -> afterglow) then flat #07070A glass with a faint reflection arc, zero picture / zero grain',
           font=f_small, fill=(190, 190, 200))
    ensure_dir(os.path.dirname(out_path))
    sheet.save(out_path, quality=91, subsampling=1)
    return sheet.size


# ----------------------------------------------------------------------------- main
def check_no_black_bars(loop, key):
    """hard gate: no frame of the clean loop may start/end with a dark letterbox row/column."""
    rows = [(float(fr[r].mean()), r) for fr in loop for r in (0, 1, -2, -1)]
    cols = [(float(fr[:, c].mean()), c) for fr in loop for c in (0, 1, -2, -1)]
    worst = min(v for v, _ in rows)
    worst_col = min(v for v, _ in cols)
    print('   bar check %s: edge-row mean min=%.1f, edge-col mean min=%.1f (window %dx%d)'
          % (key, worst, worst_col, loop[0].shape[1], loop[0].shape[0]))
    assert worst > 12.0, 'letterbox leaked into the glass for %s (edge row mean %.1f)' % (key, worst)
    assert worst_col > 12.0, 'dark rotation corner leaked into the glass for %s (col mean %.1f)' % (key, worst_col)
    return min(worst, worst_col)


def look_dev(win, sizes):
    """quick visual check of the grade before the full encode."""
    loop = {}
    for k, seg in (('b1', 'deepseek'), ('b2', 'claude')):
        loop[k], meta = build_clean_loop(seg, win['_rects'], *sizes[k])
        print('   band meta %s: %s' % (k, meta))
    ext = {'b1': [('squash', 0.62, 1.25, False), ('squash', 0.26, 1.55, True),
                  ('line', 8, 0.90, 1.0), ('line', 3, 0.58, 0.8), ('dot', 1.0), ('dot', 0.35)],
           'b2': [('squash', 0.42, 1.35, False), ('line', 6, 0.88, 1.0), ('line', 2, 0.45, 0.7),
                  ('dot', 0.45), ('dot', 0.12)]}
    row_sets = {}
    for key in ('b1', 'b2'):
        W, H = sizes[key]
        vig = vignette_map(H, W)
        check_no_black_bars(loop[key], key)
        row_sets[key] = []
        for i in (0, 55, 110, 165, 221):
            row_sets[key].append(crt_grade(loop[key][i], np.random.default_rng(1000 + i), vig))
        row_sets[key + '_off'] = []
        base = crt_grade(loop[key][60], np.random.default_rng(7), vig)
        for ev in ext[key]:
            if ev[0] == 'squash':
                row_sets[key + '_off'].append(squash_frame(base, ev[1], ev[2], ev[3], W, H))
            elif ev[0] == 'line':
                row_sets[key + '_off'].append(line_frame(ev[1], ev[2], ev[3], W, H))
            else:
                row_sets[key + '_off'].append(dot_frame(ev[1], W, H))
        row_sets[key + '_off'].append(blank_glass(W, H))

    cw, ch = 300, 250
    canvas = Image.new('RGB', (cw * 8 + 10, ch * 4 + 60), (20, 20, 24))
    d = ImageDraw.Draw(canvas)
    for ri, name in enumerate(['b1', 'b1_off', 'b2', 'b2_off']):
        for ci, im in enumerate(row_sets[name]):
            t = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
            t.thumbnail((cw - 20, ch - 40), Image.LANCZOS)
            x, y = 5 + ci * cw, 30 + ri * ch
            canvas.paste(t, (x, y))
            d.text((x, y - 24), '%s #%d' % (name, ci), fill=(255, 230, 120), font=get_font(18))
    out = os.path.join(SCRATCH, 'tv_v5_look.jpg')
    canvas.save(out, quality=92)
    print('look-dev ->', out, canvas.size)


def verify_movies(movies):
    """read the delivered quicktimes back and prove alpha / letterbox / black-out in numbers."""
    tmp = ensure_dir(os.path.join(SCRATCH, '_tv5_verify'))
    out = {}
    for key in ('b1', 'b2'):
        spec = SPEC[key]
        start, n = spec['start'], spec['frames']
        mask = load_rgba(P(GLASS[key]['mask'].replace('/', os.sep)))[..., 3]
        idxs = [0, 60, spec['blank_from'] - start, n - 1]
        fr = extract_frames(movies[key], idxs, tmp, 'v' + key)
        alpha_ok = all(int(np.abs(f[..., 3].astype(int) - mask.astype(int)).max()) == 0 for f in fr)
        play = [f[..., :3].astype(np.float32) for f in fr[:2]]
        blk = np.concatenate([f[..., :3].astype(np.float32).reshape(-1, 3) for f in fr[2:]], 0)
        out[key] = dict(
            frames_decoded=len(fr),
            alpha_equals_mask=bool(alpha_ok),
            play_frame_mean=round(float(np.mean([p.mean() for p in play])), 1),
            play_top_row_mean=round(min(float(p[0].mean()) for p in play), 1),
            play_bottom_row_mean=round(min(float(p[-1].mean()) for p in play), 1),
            black_frame_mean_rgb=[round(float(v), 2) for v in blk.mean(axis=0)],
            black_frame_max=round(float(blk.max()), 1),
            black_frame_std=round(float(blk.std()), 2),
        )
        print('   verify %s: %s' % (key, out[key]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--test', action='store_true')
    ap.add_argument('--skip-clips', action='store_true')
    ap.add_argument('--sheet-only', action='store_true', help='reuse existing movies: sheet + manifest only')
    args = ap.parse_args()

    print('scanning source letterbox ...')
    rects = scan_content_rects()
    win = {seg: crop_window(rects, seg) for seg in SEGMENTS}
    win['_rects'] = rects
    sizes = {}
    for key in ('b1', 'b2'):
        x0, y0, x1, y1 = GLASS[key]['bbox']
        sizes[key] = (x1 - x0, y1 - y0)
    for seg in SEGMENTS:
        w = win[seg]
        print('  %-8s crop y=%d..%d (h=%d) x=%d..%d  aspect=%.3f'
              % (seg, w['y0'], w['y1'], w['y1'] - w['y0'], w['x0'], w['x1'],
                 (w['x1'] - w['x0']) / float(w['y1'] - w['y0'])))
    if args.test:
        look_dev(win, sizes)
        return

    tvm = json.load(open(P('plates', 'tv_screen', 'tv_screen_manifest.json'), encoding='utf-8'))
    report = {}
    movies = {}
    for key in ('b1', 'b2'):
        spec = SPEC[key]
        W, H = sizes[key]
        glass = tvm[key]['glass_bbox']
        assert list(glass) == list(GLASS[key]['bbox']), (glass, GLASS[key]['bbox'])
        mov = P('plates', 'tv_screen', 'tv_screen_%s_v5.mov' % key)
        movies[key] = mov
        meta = crop_meta(win['_rects'], spec['loop_seg'])
        if not args.sheet_only:
            print('[%s] clean loop %s %dx%d from source %s ..'
                  % (key, spec['loop'], W, H, SEGMENTS[spec['loop_seg']]))
            loop, meta = build_clean_loop(spec['loop_seg'], win['_rects'], W, H)
            print('   band meta:', meta)
            check_no_black_bars(loop, key)
            clip = P('plates', 'tv_screen', spec['clip'])
            if not args.skip_clips:
                encode_clean_clip(loop, clip)
                print('   clean clip ->', spec['clip'], probe(clip))
            print('[%s] rendering %d frames ...' % (key, spec['frames']))
            frames = render_frames(key, loop, W, H)
            tmp = encode_qtrle(frames, mov)
            shutil.rmtree(tmp, ignore_errors=True)
        info = probe(mov)
        print('   movie ->', os.path.basename(mov), info, '%.1f MB' % (os.path.getsize(mov) / 1e6))
        report[key] = dict(
            movie='plates/tv_screen/tv_screen_%s_v5.mov' % key,
            mask=GLASS[key]['mask'],
            size=[W, H], glass_bbox=GLASS[key]['bbox'],
            start_frame=spec['start'], frames=spec['frames'],
            segment_frames=[spec['start'], spec['start'] + spec['frames'] - 1],
            fps=FPS, codec=info['codec_name'], pix_fmt=info['pix_fmt'],
            nb_read_frames=int(info['nb_read_frames']),
            duration_s=round(spec['frames'] / float(FPS), 3),
            size_mb=round(os.path.getsize(mov) / 1e6, 2),
            loop=dict(source='source/not_a_sin_multi.mp4',
                      source_frames=list(SEGMENTS[spec['loop_seg']]), loop_frames=LOOP_FRAMES,
                      clean_clip='plates/tv_screen/' + spec['clip'],
                      crop=meta),
            play_range=[spec['start'], spec['play_end']],
            tv_off_effect_frames={str(f): list(v) for f, v in spec['effects'].items()},
            black_glass_frames=[spec['blank_from'], spec['start'] + spec['frames'] - 1],
        )

    print('[check] compositing contact sheet ...')
    size = make_check_sheet(movies, GLASS, P('out', 'tv_v5_check.jpg'))
    print('   sheet -> out/tv_v5_check.jpg', size)

    ver = verify_movies(movies)
    clips = {}
    for key in ('b1', 'b2'):
        cp = P('plates', 'tv_screen', SPEC[key]['clip'])
        if os.path.exists(cp):
            ci = probe(cp)
            clips[key] = dict(file='plates/tv_screen/' + SPEC[key]['clip'],
                              width=int(ci['width']), height=int(ci['height']),
                              frames=int(ci['nb_read_frames']),
                              duration_s=round(float(ci['duration']), 3),
                              note='clean cover-fit crop, no CRT grade (reference only)')
    for key in ('b1', 'b2'):
        report[key]['verification'] = ver[key]

    write_json(dict(
        version='v5-phase5a',
        description='old room TV CRT insets: per-frame letterbox-free crop of source/not_a_sin_multi.mp4, '
                    '38% saturation cool grey-blue grade, per-frame grain, scanlines, vignette, '
                    'frame-exact tube collapse power-off, then pure black switched-off glass.',
        fps=FPS, size=[1920, 1080], stage='5A (movies only, layout v5 = Phase 5B)',
        layout_note='Phase 5B: point TV[b1].start=977 / TV[b2].start=3026 at these movies (zero frame offset).',
        b1=report['b1'], b2=report['b2'], clips=clips,
    ), P('plates', 'tv_screen', 'tv_screen_v5_manifest.json'))
    print('manifest -> plates/tv_screen/tv_screen_v5_manifest.json')


if __name__ == '__main__':
    main()
