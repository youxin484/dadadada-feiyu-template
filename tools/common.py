#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Shared helpers for Phase-2 asset/plate/overlay pipeline."""
import os, json, subprocess
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, TOTAL = 1920, 1080, 24, 5246
SRC = os.path.join(ROOT, 'source', 'dadadada_tenshi_orig_h264.mp4')


def p(*a):
    return os.path.join(ROOT, *a)


def rel(path):
    return os.path.relpath(path, ROOT).replace('\\', '/')


def ensure_dir(d):
    os.makedirs(d, exist_ok=True)
    return d


def load_rgb(path):
    return np.array(Image.open(path).convert('RGB'))


def load_rgba(path):
    return np.array(Image.open(path).convert('RGBA'))


def save_rgba(arr, path):
    ensure_dir(os.path.dirname(path))
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr, 'RGBA' if arr.shape[2] == 4 else 'RGB').save(path)


def save_rgb(arr, path):
    ensure_dir(os.path.dirname(path))
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(path)


def read_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json(obj, path):
    ensure_dir(os.path.dirname(path))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def checkerboard(w, h, s=16):
    y, x = np.mgrid[0:h, 0:w]
    m = (((y // s) + (x // s)) % 2).astype(bool)
    a = np.zeros((h, w, 3), np.uint8)
    a[m] = 208
    a[~m] = 168
    return a


def over(bg_rgb, rgba, pos=(0, 0)):
    """alpha-composite rgba onto bg_rgb at integer pos; returns new array."""
    x, y = int(round(pos[0])), int(round(pos[1]))
    h, w = rgba.shape[:2]
    bh, bw = bg_rgb.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(bw, x + w), min(bh, y + h)
    if x1 <= x0 or y1 <= y0:
        return bg_rgb
    sx0, sy0 = x0 - x, y0 - y
    patch = rgba[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    a = patch[..., 3:4].astype(np.float32) / 255.0
    dst = bg_rgb[y0:y1, x0:x1].astype(np.float32)
    bg_rgb[y0:y1, x0:x1] = np.clip(patch[..., :3] * a + dst * (1 - a), 0, 255).astype(np.uint8)
    return bg_rgb


class VideoReader:
    """Sequential + random-access frame reader (cached small window)."""

    def __init__(self, path=SRC):
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            raise RuntimeError('cannot open ' + path)
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))

    def frame(self, idx):
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = self.cap.read()
        if not ok:
            raise RuntimeError('frame %d failed' % idx)
        return cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)

    def gray(self, idx):
        return cv2.cvtColor(self.frame(idx), cv2.COLOR_RGB2GRAY)

    def close(self):
        self.cap.release()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def iter_frames(start, end, path=SRC, step=1):
    """Yield (idx, rgb) SEQUENTIALLY over [start, end] (fast: no per-frame seek)."""
    cap = cv2.VideoCapture(path)
    idx = 0
    while idx < start:
        if not cap.grab():
            cap.release(); return
        idx += 1
    while idx <= end:
        ok, fr = cap.read()
        if not ok:
            break
        if (idx - start) % step == 0:
            yield idx, cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        idx += 1
    cap.release()


def iter_frames_at(indices, path=SRC):
    """Yield (idx, rgb) for a sorted index list, still decoding sequentially."""
    indices = sorted(set(int(i) for i in indices))
    if not indices:
        return
    cap = cv2.VideoCapture(path)
    idx = 0
    want = 0
    while want < len(indices):
        ok, fr = cap.read()
        if not ok:
            break
        if idx == indices[want]:
            yield idx, cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
            want += 1
        elif idx > indices[want]:
            want += 1
            continue
        idx += 1
    cap.release()


def morph_round(mask, r):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)


def feather(alpha, sigma):
    if sigma <= 0:
        return alpha
    return cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), sigma)


def to_alpha_uint8(a):
    return np.clip(a, 0, 255).astype(np.uint8)


def fit_linear(x, y, trim=3.0, iters=4):
    """robust per-channel (x->y) linear fit, x,y float arrays (N,3)."""
    res = []
    keep = np.ones(len(x), bool)
    for c in range(3):
        xv, yv = x[:, c], y[:, c]
        k = keep.copy()
        a, b = 1.0, 0.0
        for _ in range(iters):
            if k.sum() < 100:
                break
            A = np.stack([xv[k], np.ones(k.sum())], 1)
            sol, *_ = np.linalg.lstsq(A, yv[k], rcond=None)
            a, b = float(sol[0]), float(sol[1])
            r = np.abs(a * xv + b - yv)
            s = np.median(r[k]) * 1.4826 + 1e-3
            k = r < max(trim * s, 6.0)
        res.append((a, b))
    return res
