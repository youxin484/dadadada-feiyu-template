#!/usr/bin/env python -X utf8
# -*- coding: utf-8 -*-
"""Phase 6 shared geometry for the Codex-approved pray_rig v3 four-layer split.

The five native RGBA pieces (no Python cutting masks, no _prepared copies) are stacked
bottom -> top exactly as the director locked them:

    pray_rig_back_hair_v3.png            one whole back-hair mass          (bottom)
    pray_rig_body_v3.png                 lengthened neck + bodice + fins
    pray_rig_face_front_v3.png           face + front hair / cheek strands
    pray_rig_face_front_closed_v3.png    same, 8-frame blink (eye rows only)
    pray_rig_hands.png                   both praying hands                (top)

All rotation pivots are the director-locked neck root NECK_PIVOT=[986,654] (the hands use
HAND_PIVOT=[1007,1049]); back hair and face-front share ONE keyframe list so the head and
the whole hair mass can never separate.

This module is imported by tools/make_rig_v3_test.py (out/rig_v3_test.jpg) and by
tools/build_layout_v6.py (the hard zero-镂空 gate runs on exactly these poses).
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

W, H = 1920, 1080
NECK_PIVOT = (986.0, 654.0)      # 领口颈根（导演锁死）
HAND_PIVOT = (1007.0, 1049.0)    # 双手腕部锚点

SRC = dict(
    back_hair='assets/deepseek_full/pray_rig_back_hair_v3.png',
    body='assets/deepseek_full/pray_rig_body_v3.png',
    face='assets/deepseek_full/pray_rig_face_front_v3.png',
    face_closed='assets/deepseek_full/pray_rig_face_front_closed_v3.png',
    hands='assets/deepseek_full/pray_rig_hands.png',
)

# PRAY_RIG_COMP instance in the main comp (Phase 6 mandate)
RIG_SCALE = 103.0
RIG_STEADY_Y = 566.0
LB_TOP = 944                     # 05_LETTERBOX bottom white bar starts here (944..1079)

_head = {}

# --------------------------------------------------------------------------- asset io
def load(key):
    if key not in _head:
        im = Image.open(P(SRC[key])).convert('RGBA')
        assert im.size == (W, H), (key, im.size)
        _head[key] = im
    return _head[key]


# --------------------------------------------------------------------------- transforms
def warp(im, pivot, deg, dx=0.0, dy=0.0):
    """AE-style rotation about `pivot` (positive = clockwise on screen) + offset."""
    th = np.deg2rad(deg)
    c, s = np.cos(th), np.sin(th)
    px, py = pivot
    tx, ty = px + dx, py + dy
    a, b = c, s
    cc = px - tx * c - ty * s
    d, e = -s, c
    f = py + tx * s - ty * c
    pre = im.convert('RGBa')            # premultiplied -> no dark/white halo on edges
    out = pre.transform((W, H), Image.AFFINE, (a, b, cc, d, e, f), resample=Image.BICUBIC)
    return out.convert('RGBA')


def compose(pose):
    """pose = dict(head=(deg,dx,dy), body=deg, hands=(deg,dx,dy), closed=bool)."""
    hd, hx, hy = pose['head']
    gd, gx, gy = pose['hands']
    face = load('face_closed' if pose.get('closed') else 'face')
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    c = Image.alpha_composite(c, warp(load('back_hair'), NECK_PIVOT, hd, hx, hy))
    c = Image.alpha_composite(c, warp(load('body'), NECK_PIVOT, pose['body']))
    c = Image.alpha_composite(c, warp(face, NECK_PIVOT, hd, hx, hy))
    c = Image.alpha_composite(c, warp(load('hands'), HAND_PIVOT, gd, gx, gy))
    return c


def place(comp, scale=RIG_SCALE, pos=(960, RIG_STEADY_Y)):
    """Simulate the PRAY_RIG_COMP instance: 1920x1080 precomp scaled at `pos` in main."""
    sw, sh = int(round(W * scale / 100.0)), int(round(H * scale / 100.0))
    small = comp.convert('RGBa').resize((sw, sh), Image.BICUBIC).convert('RGBA')
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x0 = int(round(pos[0] - sw / 2.0))
    y0 = int(round(pos[1] - sh / 2.0))
    canvas.alpha_composite(small.crop((max(0, -x0), max(0, -y0),
                                       min(sw, W - x0), min(sh, H - y0))),
                           (max(0, x0), max(0, y0)))
    return canvas


def on_sky(comp, sky='plates/codex_clean/s3_sky_clean.png'):
    """Real shot stack for the sign-off sheet: sky plate, rig, 05_LETTERBOX white bars."""
    base = Image.open(P(sky)).convert('RGBA')
    base = Image.alpha_composite(base, place(comp))
    d = ImageDraw.Draw(base)
    d.rectangle([0, 0, W - 1, 135], fill=(255, 255, 255, 255))          # LB_top
    d.rectangle([0, LB_TOP, W - 1, H - 1], fill=(255, 255, 255, 255))    # LB_bot
    return base


# --------------------------------------------------------------------------- keyframes
def seg_keys(a, b):
    """The exact keyframe list of one rig segment (RIG1=(2061,2131), RIG2=(4626,4689))."""
    close0 = a + 44
    close1 = a + 51
    tilt0 = a + 52
    peak = min(tilt0 + 9, b - 3)
    rebound = min(peak + 3, b - 2)
    end = b - 2
    nx, ny = NECK_PIVOT
    k = dict(
        a=a, b=b, close0=close0, close1=close1, tilt0=tilt0,
        peak=peak, rebound=rebound, end=end,
        # back hair + face front: 100% identical lists (rigid head, zero crack)
        head_rot=[[a, 0], [tilt0, 0], [tilt0 + 2, -2.0], [peak, -12.0],
                  [rebound, -10.5], [end, -10.5]],
        head_pos=[[a, [nx, ny]], [tilt0, [nx, ny]], [peak, [nx - 4, ny - 2]],
                  [rebound, [nx - 3, ny - 1]], [end, [nx - 3, ny - 1]]],
        # closed-eye layer: same pivot, same 0 -> -2.0 起势
        closed_rot=[[close0, 0], [close1, -2.0]],
        closed_pos=[[close0, [nx, ny]], [close1, [nx - 1, ny - 1]]],
        # body: only a light follow-through
        body_rot=[[a, 0], [tilt0, 0], [peak, -2.0], [end, -1.6]],
        # hands: the opposite way
        hand_rot=[[a, 0], [tilt0, 0], [tilt0 + 2, 2.0], [peak, 14.0],
                  [rebound, 12.0], [end, 12.0]],
        hand_pos=[[a, [1007, 1049]], [tilt0, [1007, 1049]], [peak, [1023, 1055]],
                  [rebound, [1023, 1055]], [end, [1023, 1055]]],
    )
    return k


def interp(kfs, f):
    if f <= kfs[0][0]:
        return kfs[0][1]
    for i in range(len(kfs) - 1):
        f0, v0 = kfs[i]
        f1, v1 = kfs[i + 1]
        if f0 <= f <= f1:
            if f1 == f0:
                return v0
            t = (f - f0) / float(f1 - f0)
            if isinstance(v0, (list, tuple)):
                return [v0[j] + (v1[j] - v0[j]) * t for j in range(len(v0))]
            return v0 + (v1 - v0) * t
    return kfs[-1][1]


def pose_at(k, f):
    """Pose of the rig comp at (possibly fractional) frame f."""
    hr = interp(k['head_rot'], f)
    hp = interp(k['head_pos'], f)
    br = interp(k['body_rot'], f)
    gr = interp(k['hand_rot'], f)
    gp = interp(k['hand_pos'], f)
    closed = k['close0'] <= f <= k['close1']
    if closed:                              # closed layer owns its own small 起势
        hr = interp(k['closed_rot'], f)
        hp = interp(k['closed_pos'], f)
    return dict(head=(hr, hp[0] - NECK_PIVOT[0], hp[1] - NECK_PIVOT[1]),
                body=br, hands=(gr, gp[0] - HAND_PIVOT[0], gp[1] - HAND_PIVOT[1]),
                closed=closed, deg=hr)


def instance_pos(a, b, f):
    """Stepped HOLD rise 1200 -> 950 -> 720 -> 566 and the last-2-frame drop-out.

    The final value is 904 px below the steady position (= pos y 1470) instead of v5's 842:
    at 1470 the topmost artwork (local y=45) lands on screen y=960, i.e. fully below the
    y=944 letterbox line, so the very last rig frame is clean instead of leaving two hair
    arcs floating on the sky (the only frame where v5 still showed a leftover).
    """
    pos = [[a, [960, 1200]], [a + 7, [960, 950]], [a + 14, [960, 720]],
           [a + 28, [960, RIG_STEADY_Y]], [b - 2, [960, RIG_STEADY_Y]],
           [b - 1, [960, RIG_STEADY_Y + 262]], [b, [960, RIG_STEADY_Y + 904]]]
    v = pos[0][1]
    for f0, v0 in pos:
        if f0 <= f:
            v = v0
        else:
            break
    return v


# --------------------------------------------------------------------------- measurements
def widest_run(row):
    """(start, end, width) of the widest contiguous run of True."""
    xs = np.where(row)[0]
    if not len(xs):
        return (0, -1, 0)
    best = (int(xs[0]), int(xs[0]), 1)
    s0 = prev = int(xs[0])
    for x in xs[1:]:
        x = int(x)
        if x != prev + 1:
            if prev - s0 + 1 > best[2]:
                best = (s0, prev, prev - s0 + 1)
            s0 = x
        prev = x
    if prev - s0 + 1 > best[2]:
        best = (s0, prev, prev - s0 + 1)
    return best


def hole_stats(alpha, thr=60, y_zone=900):
    """Enclosed transparent components of the rig silhouette, head zone only.

    The approved artwork itself encloses 19 background loops between the curly hair strands
    (~33k px at rest) and the translucent fins legitimately read as "alpha < 128", so a bare
    "0 holes" gate would be meaningless: what must never happen is a *new thin sliver* in
    the head / hair / neck zone (a chin seam, a scalp line, a crack between the front hair
    and the back hair).  Components that start below y_zone belong to the fins / whale tail
    / hem and are not part of this contract.
    """
    from scipy import ndimage
    mask = alpha < thr
    lab, n = ndimage.label(mask)
    if n == 0:
        return dict(total=0, comps=0, thin=0, thin_px=0)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    border.discard(0)
    objs = ndimage.find_objects(lab)
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    total = comps = thin = thin_px = 0
    for i in range(1, n + 1):
        if i in border or sizes[i - 1] < 6:      # ignore 1-px anti-alias specks
            continue
        ys, xs = objs[i - 1]
        if ys.start >= y_zone:
            continue
        h, w = ys.stop - ys.start, xs.stop - xs.start
        total += int(sizes[i - 1])
        comps += 1
        # a crack / seam is long AND narrow; a curly-hair loop or a 10x8 art gap is neither
        if min(w, h) <= 6 and sizes[i - 1] >= 50:
            thin += 1
            thin_px += int(sizes[i - 1])
    return dict(total=total, comps=comps, thin=thin, thin_px=thin_px)


def bottom_metrics(screen):
    a = np.array(screen)[:, :, 3]
    solid = a > 200
    rows = np.arange(H)[:, None]
    last = np.where(solid, rows, -1).max(axis=0)
    r1 = widest_run(solid[LB_TOP - 1])          # last visible row 943
    r2 = widest_run(solid[LB_TOP + 56])         # 56 px inside the white bar
    return dict(run943=r1, run1000=r2, holes=hole_stats(a),
                mint_below_min=int(last[np.where(last >= 0)[0]].min()))


def neck_metrics(screen, box=(900, 1080, 580, 780)):
    """Neck seam guard in screen space: the throat box must be practically opaque."""
    a = np.array(screen)[:, :, 3]
    x0, x1, y0, y1 = box
    z = a[y0:y1, x0:x1]
    return dict(box=[x0, x1, y0, y1], min_alpha=int(z.min()),
                holes240=int((z < 240).sum()), holes200=int((z < 200).sum()))
