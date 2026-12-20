import ctypes
import json
import math
import os
import difflib
import queue
import re
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from tkinter import colorchooser
from collections import Counter
import mss
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageDraw, ImageFont
for _n in ('stdout', 'stderr'):
    if getattr(sys, _n) is None:
        setattr(sys, _n, open(os.devnull, 'w'))
try:
    import pystray
except Exception:
    pystray = None
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
    RES_DIR = getattr(sys, '_MEIPASS', APP_DIR)
else:
    APP_DIR = RES_DIR = os.path.dirname(os.path.abspath(__file__))
_last_err = ['']

def log_error(tag, text=None):
    try:
        import traceback
        tb = text or traceback.format_exc()
        if tag + tb == _last_err[0]:
            return
        _last_err[0] = tag + tb
        path = os.path.join(APP_DIR, 'gujaboss_error.log')
        if os.path.exists(path) and os.path.getsize(path) > 200000:
            os.remove(path)
        with open(path, 'a', encoding='utf-8') as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {tag}\n{tb}\n")
    except Exception:
        pass
CONFIG = os.path.join(APP_DIR, 'gujaboss_config.json')
LEGACY_CONFIG = os.path.join(APP_DIR, 'bossbar_config.json')
ICON = os.path.join(RES_DIR, 'icon.ico')
TEMPLATE_USER = os.path.join(APP_DIR, 'icon_template.png')
TEMPLATE_BUNDLED = os.path.join(RES_DIR, 'icon_template.png')
KOFI_IMG = os.path.join(RES_DIR, 'kofi.png')
TRANSPARENT = '#010101'
INTERVAL_MS = 50
PREVIEW_W = 200
CONFIRM_TICKS = 4
STOP_CONFIRM = 2.0
NAME_HOLD = 3.0
NAME_EVERY = 1.5
NAME_WAIT = 2.0
SAME_MAX = 8.0
NAME_BUF = 20.0
NAME_BACK = 10.0
HP_ZERO_MAX = 10.0
KOFI_URL = 'https://ko-fi.com/gujanig'
VERSION = '1.12'
OCR_DMG_EVERY = 1.0
OCR_TEAM_EVERY = 4.0
OCR_TEAM_IDLE = 10.0
DONE_READ = 4.0
FINALIZE_GRACE = 1.5
QUIT_WAIT = 0.5
DMG_STALE = 2.5
AMBIG_MARGIN = 0.08
ID_THR = 0.8
STALE_FG = '#8a8a8a'
STATUS_HOLD = 4.0
BOX_KEY = '#010101'
BG = '#0a0a0a'
PANEL = '#161616'
GOLD = '#d4af37'
GOLD_DIM = '#7a6522'
TEXT = '#e8d9a8'
DEFAULT = {'hp': None, 'qi': None, 'sens': 1.0, 'font_size': 14, 'hp_text': '#ff6b6b', 'qi_text': '#bfe9ff', 'icon': None, 'timer_on': False, 'pre_count': 1.7, 'stop_delay': 1.0, 'stop_zero_on': False, 'stop_at_zero': False, 'stop_gone_on': True, 'match_thr': 0.6, 'ocr_on': True, 'dps_open': True, 'dps_on': False, 'team_box_on': False, 'team_area': None, 'dmg_area': None, 'team_box_pos': None, 'team_size': 18, 'team_fg': '#ffffff', 'team_bg': '#0a0a0a', 'team_bg_on': True, 'show_hp_pct': True, 'show_qi_pct': True, 'hide_after': 5.0, 'auto_hide': True, 'reset_hotkey': 'F10', 'save_hotkey': '', 'hk_ver': 108, 'my_size': 14, 'my_fg': '#ffd966', 'my_bg': '#000000', 'my_bg_on': False, 'cfg_ver': 2, 'thr_ver': 1101}

def load_config():
    cfg = dict(DEFAULT)
    loaded = None
    for path in (CONFIG, LEGACY_CONFIG):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
            cfg.update(loaded)
            break
        except Exception:
            continue
    if loaded is not None and loaded.get('cfg_ver', 1) < 2:
        cfg['stop_at_zero'] = False
    if loaded is not None and 'auto_hide' not in loaded:
        cfg['auto_hide'] = not bool(loaded.get('hide_never', False))
    if loaded is not None and loaded.get('hk_ver', 0) < 108 and (loaded.get('reset_hotkey') == 'F12'):
        cfg['reset_hotkey'] = 'F10'
    cfg['hk_ver'] = 108
    if loaded is not None and loaded.get('thr_ver', 0) < 1101 and (abs(float(loaded.get('match_thr', 0.7)) - 0.7) < 1e-06):
        cfg['match_thr'] = 0.6
    cfg['thr_ver'] = 1101
    cfg.pop('hide_never', None)
    cfg['stop_zero_on'] = False
    cfg['stop_at_zero'] = False
    cfg['stop_gone_on'] = True
    cfg['cfg_ver'] = 2
    return cfg

def save_config(cfg):
    try:
        with open(CONFIG, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass

def make_click_through(win):
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        style |= 524288 | 32 | 128
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
    except Exception:
        pass

def row_slice(h):
    y0 = int(h * 0.2)
    return (y0, max(int(h * 0.8), y0 + 1))

def col_fraction(img, ref, tol):
    dist = np.abs(img[:, :, :3].astype(np.int32) - np.array(ref, dtype=np.int32)).sum(axis=2)
    return (dist <= tol).mean(axis=0)

def find_band(img):
    h, w = img.shape[:2]
    if h < 8 or w < 20:
        return None
    c0 = max(2, int(w * 0.01))
    c1 = max(c0 + 3, int(w * 0.03))
    rows = img[:, c0:c1, :3].astype(np.float32).mean(axis=1)
    chroma = rows.max(axis=1) - rows.min(axis=1)
    top = float(chroma.max())
    if top < 40:
        return None
    good = chroma >= max(35.0, 0.6 * top)
    i = int(np.argmax(chroma))
    a = b = i
    while a > 0 and good[a - 1]:
        a -= 1
    while b < h - 1 and good[b + 1]:
        b += 1
    if b - a + 1 < 3 or b - a + 1 >= h * 0.9:
        return None
    return [int(a), int(b + 1)]

def cut_band(img, r):
    band = r.get('band') if isinstance(r, dict) else None
    if band and 0 <= band[0] < band[1] <= img.shape[0]:
        return img[band[0]:band[1]]
    return img

def calibrate(img):
    band = find_band(img)
    if band:
        img = img[band[0]:band[1]]
    res = _calibrate(img)
    res['band'] = band
    return res

def _calibrate(img):
    h, w = img.shape[:2]
    y0, y1 = row_slice(h)
    c0 = max(2, int(w * 0.01))
    c1 = max(c0 + 3, int(w * 0.03))
    patch = img[y0:y1, c0:c1, :3].reshape(-1, 3).astype(np.int32)
    ref = np.median(patch, axis=0)
    dev = np.abs(patch - ref).sum(axis=1)
    tol = int(np.clip(np.percentile(dev, 95) * 1.2 + 30, 40, 130))
    ref = [int(v) for v in ref]
    frac = col_fraction(img, ref, tol)
    f0 = float(np.clip(np.median(frac[c0:c1]), 0.2, 1.0))
    ok = np.where(frac[:max(4, int(w * 0.2))] >= 0.5 * f0)[0]
    return {'ref': ref, 'tol': tol, 'f0': f0, 'start0': int(ok[0]) if len(ok) else 0}

def measure(img, r, sens=1.0):
    h, w = img.shape[:2]
    if w < 8:
        return (0.0, 0, 0.0)
    tol = r['tol'] * sens
    f0 = r['f0']
    frac = col_fraction(img, r['ref'], tol)
    m = (frac >= 0.5 * f0).astype(np.int32)
    cum = np.concatenate(([0], np.cumsum(m)))
    non_left = np.arange(w + 1) - cum
    score = cum + (int((1 - m).sum()) - non_left)
    k = int(np.argmax(score))
    white = (img[:, :, :3].min(axis=2) > 170).mean(axis=0)
    ext = 0
    while k < w and ext < 6 and (white[k] >= 0.4 * f0) and (m[k] == 0):
        k += 1
        ext += 1
    if k <= 0:
        return (0.0, 0, 0.0)
    purity = float(m[:k].mean())
    head = np.where(m[:max(4, int(w * 0.2))] == 1)[0]
    start = int(head[0]) if len(head) and head[0] < k else r['start0']
    length = max(w - r['start0'], 1)
    return (float(np.clip((k - start) / length * 100.0, 0, 100)), k, purity)

def region_look(img):
    h = img.shape[0]
    y0, y1 = row_slice(h)
    a = img[y0:y1, :, :3].astype(np.float32)
    luma = a[:, :, 2] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 0] * 0.114
    cl = np.median(luma, axis=0)
    med = float(np.median(cl))
    cstd = float(cl.std())
    vstd = float(np.median(luma.std(axis=0)))
    if med < 72 and cstd < 8 and (vstd < 14):
        return 'empty'
    if cstd >= 30 and med >= 90:
        return 'shield'
    return 'gone'

def skip_trail(img, r, k, y0, y1):
    w = img.shape[1]
    ref = np.array(r['ref'], dtype=np.float32)
    cols = np.median(img[y0:y1, :, :3].astype(np.float32), axis=0)
    fs = np.arange(0.3, 0.86, 0.05, dtype=np.float32)
    istrail = np.array([np.abs(c[None, :] - ref[None, :] * fs[:, None]).sum(axis=1).min() <= 45 for c in cols])
    i = k
    while i < w and i < k + 10 and (not istrail[i]):
        i += 1
    if i >= w or i >= k + 10:
        return k
    miss = 0
    last = i
    while i < w:
        if istrail[i]:
            last = i + 1
            miss = 0
        else:
            miss += 1
            if miss > 1:
                break
        i += 1
    return last

def bar_cand(img, r, sens):
    img = cut_band(img, r)
    raw, k, purity = measure(img, r, sens)
    h, w = img.shape[:2]
    if k >= 3 and purity >= 0.8:
        y0, y1 = row_slice(h)
        ok = True
        if k < w * 0.97:
            k2 = skip_trail(img, r, k, y0, y1)
            rest = img[y0:y1, min(k2 + 2, w - 1):, :3].astype(np.float32)
            rl = rest[:, :, 2] * 0.299 + rest[:, :, 1] * 0.587 + rest[:, :, 0] * 0.114
            cl = np.median(rl, axis=0)
            ok = float((cl < 72).mean()) >= 0.85 and float(np.median(rl.std(axis=0))) < 14
        if ok:
            return ('fill', raw, k)
    return (region_look(img), raw, k)
SCALES = [round(float(s), 2) for s in np.arange(0.5, 1.61, 0.1)]

def redness(arr_bgr):
    a = arr_bgr[:, :, :3].astype(np.float32)
    return np.clip((a[:, :, 2] - (a[:, :, 0] + a[:, :, 1]) / 2 - 25) / 80.0, 0, 1)

def icon_map(pil_img):
    im = pil_img.convert('RGBA')
    bg = Image.new('RGBA', im.size, (0, 0, 0, 255))
    rgb = np.asarray(Image.alpha_composite(bg, im).convert('RGB'))[:, :, ::-1]
    m = redness(rgb)
    wide = m.mean(axis=1) > 0.5
    m[wide] = 0
    ys, xs = np.where(m > 0.3)
    if len(ys) < 6:
        return None
    y0, y1, x0, x1 = (max(ys.min() - 1, 0), ys.max() + 2, max(xs.min() - 1, 0), xs.max() + 2)
    return m[y0:y1, x0:x1]

def make_templates(pil_img):
    base = icon_map(pil_img)
    if base is None:
        return []
    img = Image.fromarray((base * 255).astype(np.uint8))
    out = []
    for s in SCALES:
        w, h = (max(6, int(img.width * s)), max(6, int(img.height * s)))
        t = np.asarray(img.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0
        if t.sum() < 8:
            continue
        tz = t - t.mean()
        norm = float(np.sqrt((tz ** 2).sum()))
        if norm > 0.001:
            out.append((s, tz, norm))
    return out

def best_match(gray, templates, scales=None):
    best = (-1.0, None)
    H, W = gray.shape
    g2 = gray * gray
    for s, tz, norm in templates:
        if scales is not None and s not in scales:
            continue
        th, tw = tz.shape
        if th > H or tw > W:
            continue
        win = sliding_window_view(gray, (th, tw))
        win2 = sliding_window_view(g2, (th, tw))
        n = th * tw
        num = np.einsum('ijkl,kl->ij', win, tz)
        sw = win.sum(axis=(2, 3))
        sw2 = win2.sum(axis=(2, 3))
        var = np.maximum(sw2 - sw * sw / n, 0.001)
        ncc = num / (np.sqrt(var) * norm)
        sc = float(ncc.max())
        if sc > best[0]:
            best = (sc, s)
    return best

def same_picture(a, b):
    if a is None or b is None or a.shape != b.shape:
        return False
    ma = luma_img(a) > 150
    mb = luma_img(b) > 150
    n = int(max(ma.sum(), mb.sum()))
    if n < 12:
        return False
    return int((ma ^ mb).sum()) <= max(6, int(n * 0.04))

def luma_img(img):
    a = img[:, :, :3].astype(np.uint32)
    return ((a[:, :, 2] * 299 + a[:, :, 1] * 587 + a[:, :, 0] * 114) // 1000).astype(np.uint8)

def find_name_onset(buf, ts, box):
    if not buf:
        return None
    x0, y0, x1, y1 = box
    h, w = buf[0][1].shape
    x0, y0 = (max(int(x0) - 2, 0), max(int(y0) - 2, 0))
    x1, y1 = (min(int(x1) + 3, w), min(int(y1) + 3, h))
    if x1 <= x0 or y1 <= y0:
        return None
    i0 = min(range(len(buf)), key=lambda j: abs(buf[j][0] - ts))
    reg = buf[i0][1][y0:y1, x0:x1].astype(np.float32)
    lo = float(np.median(reg))
    hi = float(np.percentile(reg, 98))
    if hi - lo < 25:
        return None
    cut = lo + 0.5 * (hi - lo)
    recent = [(t, int((g[y0:y1, x0:x1] > cut).sum())) for t, g in buf if ts - NAME_BACK <= t <= ts + 0.3]
    if len(recent) < 4:
        return None
    near = [v for t, v in recent if ts - 0.3 <= t <= ts + 0.1] or [recent[-1][1]]
    top = float(np.median(near))
    if top < 10:
        return None
    base = float(np.percentile([v for _, v in recent], 10))
    if base > 0.5 * top:
        return None
    thr = base + 0.35 * (top - base)
    i = min(range(len(recent)), key=lambda j: abs(recent[j][0] - ts))
    onset = recent[i][0]
    for j in range(i - 1, -1, -1):
        t, v = recent[j]
        if onset - t > 0.35:
            return onset
        if v >= thr:
            onset = t
    return None

def fmt_time(t):
    t = max(t, 0.0)
    mins = int(t // 60)
    return f'{mins:02d}:{t - mins * 60:05.2f}'

def preview_image(img, k):
    h, w = img.shape[:2]
    xi = (np.arange(PREVIEW_W) * w / PREVIEW_W).astype(int)
    rows = min(h * 3, 30)
    yi = (np.arange(rows) * h / rows).astype(int)
    arr = img[yi][:, xi, :3][:, :, ::-1].copy()
    ex = min(PREVIEW_W - 1, int(k / w * PREVIEW_W))
    arr[:, ex] = (0, 255, 0)
    data = b'P6 %d %d 255\n' % (PREVIEW_W, rows) + arr.astype(np.uint8).tobytes()
    return tk.PhotoImage(data=data)
_CONF = str.maketrans({'j': 'l', 'i': 'l', '1': 'l', '|': 'l', '!': 'l', '0': 'o', 'q': 'o', 'g': 'c', '5': 's', '$': 's', '8': 'b', '2': 'z'})

def name_key(s):
    s = ''.join((ch for ch in (s or '').lower() if ch.isalnum()))
    return s.translate(_CONF)

def name_variants(key):
    v = {key}
    if len(key) >= 4:
        v.add(key[1:])
    return list(v)

def name_score(dkey, truncated, tkeys):
    best = 0.0
    for t in tkeys:
        if not dkey or not t:
            continue
        if truncated:
            n = len(dkey)
            cands = [t[:k] for k in (n - 1, n, n + 1) if k > 0]
            sc = max((difflib.SequenceMatcher(None, dkey, c).ratio() for c in cands))
        else:
            sc = difflib.SequenceMatcher(None, dkey, t).ratio()
        best = max(best, sc)
    return best

def id_score(a, a_trunc, b, b_trunc):
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    if a_trunc or b_trunc or (n >= 4 and (a.startswith(b) or b.startswith(a))):
        return difflib.SequenceMatcher(None, a[:n], b[:n]).ratio() if n >= 2 else 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()

def match_unique(sc, exact, thr):
    """Order-independent 1-to-1 match of rows to candidates.
    Stage 1 takes exact matches that are unique on both sides. Stage 2 takes a remaining row's best
    candidate only if it beats the row's next candidate and every rival row by AMBIG_MARGIN.
    Returns ({row: candidate}, rows left uncertain)."""
    n = len(sc)
    m = len(sc[0]) if n else 0
    out = {}
    for i in range(n):
        js = [j for j in range(m) if exact[i][j]]
        if len(js) == 1 and sum((exact[r][js[0]] for r in range(n))) == 1:
            out[i] = js[0]
    rows = [i for i in range(n) if i not in out]
    cols = [j for j in range(m) if j not in out.values()]
    best, unsure = ({}, set())
    for i in rows:
        ranked = sorted(((sc[i][j], j) for j in cols), reverse=True)
        if not ranked or ranked[0][0] < thr:
            continue
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < AMBIG_MARGIN:
            unsure.add(i)
        else:
            best[i] = ranked[0]
    vague = set(unsure)
    for i, (v, j) in best.items():
        rivals = [sc[r][j] for r in rows if r != i and r not in vague]
        if rivals and v - max(rivals) < AMBIG_MARGIN:
            unsure.add(i)
        else:
            out[i] = j
    return (out, unsure)

def parse_damage(text):
    t = (text or '').strip().replace(' ', '')
    if re.fullmatch('\\d{1,3}(?:[.,]\\d{3})+', t):
        return int(re.sub('[.,]', '', t))
    m = re.fullmatch('(\\d+(?:[.,]\\d+)?)([kKmMbB\\u4e07\\u4ebf])?', t)
    if not m:
        return None
    num = float(m.group(1).replace(',', '.'))
    mult = {'k': 1000.0, 'm': 1000000.0, 'b': 1000000000.0, '万': 10000.0, '亿': 100000000.0}.get((m.group(2) or '').lower(), 1)
    return int(num * mult)
_NUM_TAIL = re.compile('^(.*?[A-Za-z\\u4e00-\\u9fff\\u2026\\.])\\s*(\\d[\\d,\\.]*\\s*[kKmMbB\\u4e07\\u4ebf]?)\\s*$')
_HEADER_KEY = name_key('Total Damage')

def parse_damage_rows(lines):
    names, nums = ([], [])
    for ln in lines:
        t = ln['text'].strip()
        if not t:
            continue
        v = parse_damage(t)
        if v is not None:
            nums.append(dict(ln, value=v))
            continue
        m = _NUM_TAIL.match(t)
        if m and parse_damage(m.group(2)) is not None and (sum((c.isalpha() for c in m.group(1))) >= 2):
            names.append(dict(ln, text=m.group(1).strip()))
            nums.append(dict(ln, text=m.group(2), value=parse_damage(m.group(2)), x0=ln['x1'] - 1))
            continue
        if sum((ch.isalpha() for ch in t)) >= 2:
            names.append(ln)
    names = [n for n in names if difflib.SequenceMatcher(None, name_key(n['text']), _HEADER_KEY).ratio() < 0.8]
    rows, used = ([], set())
    for nm in sorted(nums, key=lambda d: d['y0'] + d['y1']):
        yc = (nm['y0'] + nm['y1']) / 2
        best, bd = (None, None)
        for i, n in enumerate(names):
            if i in used:
                continue
            dy = abs((n['y0'] + n['y1']) / 2 - yc)
            tol = max(n['y1'] - n['y0'], nm['y1'] - nm['y0']) * 0.9
            if dy <= tol and n['x0'] < nm['x0'] and (bd is None or dy < bd):
                best, bd = (i, dy)
        if best is None:
            continue
        used.add(best)
        raw = names[best]['text'].strip()
        rows.append({'raw': raw, 'key': name_key(raw), 'trunc': raw.endswith(('.', '…')), 'value': nm['value'], 'yc': yc})
    rows.sort(key=lambda r: r['yc'])
    return rows

def parse_team_rows(lines):
    rows = []
    for ln in lines:
        t = ln['text'].strip()
        if sum((ch.isalpha() for ch in t)) < 2 or ln['conf'] < 0.45:
            continue
        k = name_key(t)
        if len(k) < 2:
            continue
        rows.append({'text': t, 'key': k, 'x1': ln['x1'], 'yc': (ln['y0'] + ln['y1']) / 2})
    rows.sort(key=lambda r: r['yc'])
    return rows

def ocr_lines(engine, img):
    arr = np.ascontiguousarray(img[:, :, :3])
    h, w = arr.shape[:2]
    sc = 2 if max(h, w) * 2 <= 1800 else 1
    if sc > 1:
        arr = np.ascontiguousarray(np.asarray(Image.fromarray(arr).resize((w * sc, h * sc), Image.LANCZOS)))
    res, _ = engine(arr)
    out = []
    for box, txt, conf in res or []:
        xs = [pt[0] for pt in box]
        ys = [pt[1] for pt in box]
        out.append({'text': str(txt), 'conf': float(conf), 'x0': min(xs) / sc, 'x1': max(xs) / sc, 'y0': min(ys) / sc, 'y1': max(ys) / sc})
    return out
PALETTE = ['#ffd966', '#4dd0c8', '#f78fb3', '#8bd450', '#b39ddb', '#ff9f5a', '#6bb8ff', '#e0e0e0']
TEAM_COLOR = '#ffffff'

def fmt_mmss(t):
    t = max(float(t), 0.0)
    return f'{int(t // 60)}:{int(t % 60):02d}'

def time_ticks(final):
    for step in (5, 10, 15, 30, 60, 120, 300, 600, 1200, 3600):
        if final / step <= 10:
            return [i * step for i in range(int(final // step) + 1)]
    return [0]

def nice_ceiling(v):
    if v <= 0:
        return (100.0, 25.0)
    mag = 10 ** int(np.floor(np.log10(v)))
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= m * mag:
            top = m * mag
            break
    step = top / 4.0
    return (top, step)

def clean_name(text):
    t = re.sub('[\\u2026.]+$', '', str(text).strip())
    t = re.sub('^[^A-Za-z\\u00c0-\\u024f\\u4e00-\\u9fff\\u3040-\\u30ff\\uac00-\\ud7af]+', '', t).strip()
    return t

def round_dps(v):
    return None if v is None else int(math.floor(float(v) + 0.5))

def fmt_dps(v):
    r = round_dps(v)
    return '—' if r is None else f'{r:,}'

def freshness(rec, ref):
    """Players whose last accepted read is recent at time ref and who were not missing from a later live read."""
    st = rec.get('dmg_sample_t')
    ages = {k: ref - t for k, t in rec.get('dmg_t', {}).items()}
    fresh = [k for k, t in rec.get('dmg_t', {}).items() if ref - t <= DMG_STALE and not (st is not None and st > t and t < ref)]
    return (fresh, ages)

def build_fight_data(rec, final, hp_color, qi_color):
    final = max(float(final), 0.1)
    def dedup(rows):
        out = []
        for x in rows:
            rt = max(0.0, round(float(x[0]), 2))
            item = (rt,) + tuple(x[1:])
            if out and out[-1][0] == rt:
                out[-1] = item
            else:
                out.append(item)
        return out
    s = dedup(x for x in rec['s'] if x[0] <= final + 1e-06)
    fd = rec.get('final_dps')
    if fd is not None:
        d = dedup([x for x in rec['d'] if x[0] < final - 1e-06] + [(final, fd[1], dict(fd[2]))])
    else:
        d = dedup(x for x in rec['d'] if x[0] <= final + 1e-06)
    keys = []
    for _t, _team, per in d:
        for k in per:
            if k not in keys:
                keys.append(k)
    last = d[-1][2] if d else {}
    keys.sort(key=lambda k: -(last.get(k) if last.get(k) is not None else -1.0))
    used, members = (set(), [])
    for k in keys:
        name = rec['names'].get(k) or k
        base, n = (name, 2)
        while name in used:
            name = f'{base} ({n})'
            n += 1
        used.add(name)
        members.append({'name': name, 'dps': [round_dps(per.get(k)) for _t, _team, per in d], 'final': round_dps(last.get(k)) if k in last else None})
    snapshot = rec.get('final', final) is None
    fresh, ages = freshness(rec, rec.get('t0', 0.0) + final)
    stale = {rec['names'].get(k) or k: round(a, 1) for k, a in ages.items() if k not in fresh}
    notes = ['Mid-fight snapshot, not a confirmed final result'] if snapshot else []
    if stale:
        when = 'snapshot' if snapshot else 'end'
        notes.append('Uncertain: ' + ', '.join((f'{n} last read {a:.1f} s before the {when}' for n, a in stale.items())))
    return {'final': final, 'when': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(rec['wall'])), 't': [x[0] for x in s], 'hp': [x[1] for x in s], 'qi': [x[2] for x in s], 'dt': [x[0] for x in d], 'team': [round_dps(x[1]) for x in d], 'team_final': round_dps(d[-1][1]) if d else None, 'members': members, 'hp_color': hp_color, 'qi_color': qi_color, 'snapshot': snapshot, 'stale': stale, 'note': '; '.join(notes), 'team_partial': None if snapshot else rec.get('team_partial')}

def write_fight_csv(path, data):
    names = [m['name'] for m in data['members']]
    head = ['Time (s)', 'HP %', 'Qi %', 'Team DPS'] + [f'{n} DPS' for n in names]
    times = sorted(set(data['t']) | set(data['dt']))
    hp, qi = (dict(zip(data['t'], data['hp'])), dict(zip(data['t'], data['qi'])))
    dmap = {t: i for i, t in enumerate(data['dt'])}
    lines = [','.join(('"' + h.replace('"', '""') + '"' for h in head))]
    last_hp = last_qi = None
    for t in times:
        if t in hp:
            last_hp, last_qi = (hp[t], qi[t])
        row = [f'{t:.2f}', '' if last_hp is None else f'{last_hp:.1f}', '' if last_qi is None else f'{last_qi:.1f}']
        if t in dmap:
            i = dmap[t]
            row.append('' if data['team'][i] is None else str(round_dps(data['team'][i])))
            for m in data['members']:
                v = m['dps'][i]
                row.append('' if v is None else str(round_dps(v)))
        else:
            row += [''] * (1 + len(names))
        lines.append(','.join(row))
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        f.write('\r\n'.join(lines) + '\r\n')

def _font(size):
    for name in ('segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()

def render_fight_png(path, data):
    S, W, H = (2, 1500, 1000)
    img = Image.new('RGB', (W * S, H * S), '#0a0a0a')
    d = ImageDraw.Draw(img)
    L, R = (90, 320)
    pw = W - L - R
    final = data['final']

    def px(t):
        return (L + min(max(t / final, 0), 1) * pw) * S

    def text(x, y, s, size, fill, anchor='la'):
        d.text((x * S, y * S), s, font=_font(size * S), fill=fill, anchor=anchor)

    def panel(top, bottom, ymax, step, label, fmt):
        d.rectangle((L * S, top * S, (L + pw) * S, bottom * S), fill='#121212', outline='#5a4a1a', width=S)
        v = 0.0
        while v <= ymax + 1e-09:
            y = bottom - v / ymax * (bottom - top)
            d.line((L * S, y * S, (L + pw) * S, y * S), fill='#2a2a2a', width=S)
            text(L - 10, y, fmt(v), 15, '#b0a070', 'rm')
            v += step
        for t in time_ticks(final):
            x = px(t) / S
            d.line((x * S, top * S, x * S, bottom * S), fill='#1d1d1d', width=S)
            text(x, bottom + 8, fmt_mmss(t), 15, '#b0a070', 'ma')
        text(L, top - 26, label, 19, '#ffd966', 'la')
        return lambda t, val: (px(t), (bottom - val / ymax * (bottom - top)) * S)

    def line(pts, color, width):
        seg = []
        for p in pts + [None]:
            if p is None:
                if len(seg) > 1:
                    d.line(seg, fill=color, width=int(width * S), joint='curve')
                elif len(seg) == 1:
                    x, y = seg[0]
                    d.ellipse((x - width * S, y - width * S, x + width * S, y + width * S), fill=color)
                seg = []
            else:
                seg.append(p)
    text(L, 22, 'Gujaboss fight', 30, '#ffd966')
    tp = data.get('team_partial')
    team = f"Partial {fmt_dps(tp['dps'])} ({', '.join(tp['players'])})" if data['team_final'] is None and tp else fmt_dps(data['team_final'])
    text(L + 300, 32, f"{data['when']}   |   duration {fmt_mmss(final)}   |   team DPS {team}", 18, '#d8d8d8')
    if data.get('note'):
        text(L + 300, 72, data['note'], 15, '#ff9f5a')
    f1 = panel(110, 410, 100, 25, 'HP % and Qi %', lambda v: f'{v:.0f}%')
    for key, color, label in (('hp', data['hp_color'], 'HP %'), ('qi', data['qi_color'], 'Qi %')):
        pts = [f1(t, v) if v is not None else None for t, v in zip(data['t'], data[key])]
        line(pts, color, 2.2)
    ly = 120
    for color, label in ((data['hp_color'], 'HP %'), (data['qi_color'], 'Qi %')):
        x = L + pw + 24
        d.line((x * S, (ly + 8) * S, (x + 30) * S, (ly + 8) * S), fill=color, width=3 * S)
        text(x + 40, ly, label, 17, '#e8e8e8')
        ly += 26
    vals = [v for v in data['team'] if v] + [v for m in data['members'] for v in m['dps'] if v]
    ymax, step = nice_ceiling(max(vals) if vals else 0)
    f2 = panel(500, 930, ymax, step, 'DPS (damage so far / time)', lambda v: f'{v:,.0f}')
    series = [('Team', data['team'], TEAM_COLOR, 3.4, data['team_final'])]
    for i, m in enumerate(data['members']):
        series.append((m['name'], m['dps'], PALETTE[i % len(PALETTE)], 2.2, m['final']))
    for _n, vs, color, w, _f in reversed(series):
        line([f2(t, v) if v is not None else None for t, v in zip(data['dt'], vs)], color, w)
    ly = 505
    text(L + pw + 24, ly - 2, 'Final DPS', 15, '#b0a070')
    ly += 24
    for name, _vs, color, w, fin in series:
        x = L + pw + 24
        d.line((x * S, (ly + 9) * S, (x + 30) * S, (ly + 9) * S), fill=color, width=int(w * S))
        text(x + 40, ly, name if len(name) <= 16 else name[:15] + '…', 17, '#e8e8e8')
        text(x + 285, ly, fmt_dps(fin), 17, color, 'ra')
        ly += 28
    img = img.resize((W, H), Image.LANCZOS)
    img.save(path)
HTML_TEMPLATE = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Gujaboss fight</title>\n<style>\n:root{--bg:#0a0a0a;--card:#121212;--gold:#ffd966;--dim:#b0a070;--line:#2a2a2a;--text:#e8e8e8}\n*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.4 "Segoe UI",system-ui,sans-serif;padding:16px}\nh1{margin:0 0 4px;color:var(--gold);font-size:24px}h2{margin:0 0 8px;color:var(--gold);font-size:16px}\n.sub{color:#d8d8d8;margin-bottom:14px}.card{background:var(--card);border:1px solid #5a4a1a;border-radius:6px;padding:12px;margin-bottom:14px;position:relative}\n.leg{display:flex;flex-wrap:wrap;gap:6px 14px;margin-bottom:8px}.leg span{cursor:pointer;user-select:none;display:inline-flex;align-items:center;gap:6px}\n.leg i{display:inline-block;width:22px;height:4px;border-radius:2px}.leg .off{opacity:.35;text-decoration:line-through}.leg b{color:var(--dim);font-weight:400}\nsvg{width:100%;display:block}text{fill:var(--dim);font-size:12px}\n#tip{position:fixed;pointer-events:none;background:#000d;border:1px solid #5a4a1a;border-radius:4px;padding:6px 8px;font-size:12px;display:none;white-space:nowrap;z-index:9}\n</style></head><body>\n<h1>Gujaboss fight</h1><div class="sub" id="sub"></div>\n<div class="card"><h2>HP % and Qi %</h2><div class="leg" id="leg1"></div><svg id="c1"></svg></div>\n<div class="card"><h2>DPS (damage so far / time)</h2><div class="leg" id="leg2"></div><svg id="c2"></svg></div>\n<div id="tip"></div>\n<script>\nconst D=__DATA__;\nconst PAL=__PAL__;\nconst fm=t=>Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0");\nconst nf=v=>(v===null||v===undefined)?"\\u2014":Math.round(v).toLocaleString("en-US");\ndocument.getElementById("sub").textContent=D.when+"  |  duration "+fm(D.final)+"  |  team DPS "+(D.team_final==null&&D.team_partial?"Partial "+nf(D.team_partial.dps)+" ("+D.team_partial.players.join(", ")+")":nf(D.team_final))+(D.note?"  |  "+D.note:"");\nconst S1=[{n:"HP %",c:D.hp_color,v:D.hp,w:2.2,on:true},{n:"Qi %",c:D.qi_color,v:D.qi,w:2.2,on:true}];\nconst S2=[{n:"Team",c:"#ffffff",v:D.team,w:3.4,on:true,f:D.team_final}].concat(D.members.map((m,i)=>({n:m.name,c:PAL[i%PAL.length],v:m.dps,w:2.2,on:true,f:m.final})));\nconst charts=[{svg:"c1",leg:"leg1",x:D.t,S:S1,fixed:100,fmt:v=>v.toFixed(1)+"%",tick:v=>v+"%"},\n              {svg:"c2",leg:"leg2",x:D.dt,S:S2,fixed:0,fmt:nf,tick:nf}];\nfunction ticks(max){if(max===100)return[0,25,50,75,100];const o=[];const m=Math.pow(10,Math.floor(Math.log10(max)));let st=m;for(const k of [1,2,2.5,5,10]){if(max/(k*m)<=5){st=k*m;break}}for(let v=0;v<=max+1e-9;v+=st)o.push(v);return o}\nfunction ttick(f){for(const s of [5,10,15,30,60,120,300,600,1200,3600])if(f/s<=10){const o=[];for(let t=0;t<=f;t+=s)o.push(t);return o}return[0]}\nfunction draw(ch){\n  const svg=document.getElementById(ch.svg),W=Math.max(svg.parentNode.clientWidth-24,500),H=ch.fixed?280:340;\n  const m={l:70,r:16,t:10,b:28},pw=W-m.l-m.r,ph=H-m.t-m.b;\n  let ymax=ch.fixed;if(!ymax){let mx=0;ch.S.forEach(s=>{if(s.on)s.v.forEach(v=>{if(v>mx)mx=v})});ymax=Math.max(mx*1.08,1)}\n  const X=t=>m.l+Math.min(t/D.final,1)*pw,Y=v=>m.t+ph-(v/ymax)*ph;\n  let h=\'<rect x="\'+m.l+\'" y="\'+m.t+\'" width="\'+pw+\'" height="\'+ph+\'" fill="#121212" stroke="#2a2a2a"/>\';\n  ticks(ymax).forEach(v=>{h+=\'<line x1="\'+m.l+\'" x2="\'+(m.l+pw)+\'" y1="\'+Y(v)+\'" y2="\'+Y(v)+\'" stroke="#2a2a2a"/><text x="\'+(m.l-8)+\'" y="\'+(Y(v)+4)+\'" text-anchor="end">\'+ch.tick(v)+\'</text>\'});\n  ttick(D.final).forEach(t=>{h+=\'<line x1="\'+X(t)+\'" x2="\'+X(t)+\'" y1="\'+m.t+\'" y2="\'+(m.t+ph)+\'" stroke="#1d1d1d"/><text x="\'+X(t)+\'" y="\'+(H-8)+\'" text-anchor="middle">\'+fm(t)+\'</text>\'});\n  for(let i=ch.S.length-1;i>=0;i--){const s=ch.S[i];if(!s.on)continue;let d="",pen=false;\n    s.v.forEach((v,j)=>{if(v===null||v===undefined){pen=false;return}d+=(pen?"L":"M")+X(ch.x[j]).toFixed(1)+" "+Y(v).toFixed(1);pen=true});\n    h+=\'<path d="\'+d+\'" fill="none" stroke="\'+s.c+\'" stroke-width="\'+s.w+\'" stroke-linejoin="round"/>\'}\n  h+=\'<line id="cur_\'+ch.svg+\'" y1="\'+m.t+\'" y2="\'+(m.t+ph)+\'" stroke="#ffd966" stroke-opacity=".5" style="display:none"/>\';\n  svg.setAttribute("viewBox","0 0 "+W+" "+H);svg.setAttribute("height",H);svg.innerHTML=h;\n  svg.onmousemove=e=>{const r=svg.getBoundingClientRect(),x=(e.clientX-r.left)*(W/r.width);\n    if(x<m.l||x>m.l+pw){hide();return}const t=(x-m.l)/pw*D.final;\n    const cur=document.getElementById("cur_"+ch.svg);cur.setAttribute("x1",x);cur.setAttribute("x2",x);cur.style.display="";\n    let tip="<b>"+fm(t)+"</b>";\n    ch.S.forEach(s=>{if(!s.on)return;let bi=-1,bd=1e9;ch.x.forEach((tt,j)=>{const dd=Math.abs(tt-t);if(dd<bd&&s.v[j]!==null&&s.v[j]!==undefined){bd=dd;bi=j}});\n      if(bi>=0)tip+=\'<br><span style="color:\'+s.c+\'">&#9632;</span> \'+s.n+": "+ch.fmt(s.v[bi])});\n    const tp=document.getElementById("tip");tp.innerHTML=tip;tp.style.display="block";tp.style.left=Math.min(e.clientX+14,innerWidth-tp.offsetWidth-8)+"px";tp.style.top=(e.clientY+14)+"px"};\n  svg.onmouseleave=hide;\n}\nfunction hide(){document.getElementById("tip").style.display="none";document.querySelectorAll("line[id^=cur_]").forEach(l=>l.style.display="none")}\nfunction legend(ch){const el=document.getElementById(ch.leg);el.innerHTML="";\n  ch.S.forEach(s=>{const sp=document.createElement("span");if(!s.on)sp.className="off";\n    sp.innerHTML=\'<i style="background:\'+s.c+\'"></i>\'+s.n+(s.f!==undefined?\' <b>\'+nf(s.f)+\'</b>\':\'\');\n    sp.onclick=()=>{s.on=!s.on;legend(ch);draw(ch)};el.appendChild(sp)})}\nfunction all(){charts.forEach(c=>{legend(c);draw(c)})}\naddEventListener("resize",()=>charts.forEach(draw));all();\n</script></body></html>\n'

def write_fight_html(path, data):
    payload = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    html = HTML_TEMPLATE.replace('__DATA__', payload).replace('__PAL__', json.dumps(PALETTE))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
HK_NAMES = {'space': 32, 'Insert': 45, 'Delete': 46, 'Home': 36, 'End': 35, 'Prior': 33, 'Next': 34, 'Tab': 9, 'BackSpace': 8, 'Up': 38, 'Down': 40, 'Left': 37, 'Right': 39, 'Pause': 19, 'Scroll_Lock': 145}
HK_TEXT = {'space': 'Space', 'Prior': 'PageUp', 'Next': 'PageDown', 'BackSpace': 'Backspace', 'Scroll_Lock': 'ScrollLock'}
HK_MODS = {'Ctrl': 17, 'Shift': 16, 'Alt': 18}

def hk_vk(name):
    for k, v in HK_TEXT.items():
        if name == v:
            name = k
    if name in HK_NAMES:
        return HK_NAMES[name]
    m = re.fullmatch('F(\\d{1,2})', name)
    if m and 1 <= int(m.group(1)) <= 24:
        return 112 + int(m.group(1)) - 1
    m = re.fullmatch('KP_(\\d)', name)
    if m:
        return 96 + int(m.group(1))
    if len(name) == 1 and name.isalnum() and name.isascii():
        return ord(name.upper())
    return None

def hk_parse(text):
    parts = [p for p in str(text).split('+') if p]
    if not parts:
        return ([], None)
    mods = [p for p in parts[:-1] if p in HK_MODS]
    return (mods, hk_vk(parts[-1]))

def hk_from_event(keysym, state):
    if keysym in ('Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R', 'Meta_L', 'Meta_R', 'Caps_Lock', 'Num_Lock', 'Super_L', 'Super_R', 'ISO_Level3_Shift'):
        return None
    if hk_vk(keysym) is None:
        return None
    alt_bit = 131072 if os.name == 'nt' else 8
    mods = []
    if state & 4:
        mods.append('Ctrl')
    if state & alt_bit:
        mods.append('Alt')
    if state & 1:
        mods.append('Shift')
    key = HK_TEXT.get(keysym, keysym)
    if len(key) == 1:
        key = key.upper()
    return '+'.join(mods + [key])

def key_down(vk):
    try:
        return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 32768)
    except Exception:
        return False

class OcrWorker(threading.Thread):

    def __init__(self):
        super().__init__(daemon=True)
        self.jobs = queue.Queue(maxsize=3)
        self.out = queue.Queue()
        self.ready = False
        self.error = ''
        self.missing = False

    def submit(self, kind, img, ts, fid=None):
        try:
            self.jobs.put_nowait((kind, img, ts, fid))
            return True
        except queue.Full:
            return False

    def run(self):
        try:
            if os.name == 'nt':
                import ctypes
                k32 = ctypes.windll.kernel32
                k32.SetThreadPriority(k32.GetCurrentThread(), -2)
        except Exception:
            pass
        try:
            from rapidocr_onnxruntime import RapidOCR
            try:
                engine = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)
            except TypeError:
                engine = RapidOCR()
        except Exception as e:
            import traceback
            self.missing = isinstance(e, ModuleNotFoundError) and 'rapidocr' in str(e)
            self.error = f'{type(e).__name__}: {e}'[:160]
            log_error('text reader', traceback.format_exc())
            return
        self.ready = True
        while True:
            job = self.jobs.get()
            if job is None:
                return
            kind, img, ts, fid = job
            try:
                lines = ocr_lines(engine, img)
            except Exception:
                lines = []
            self.out.put((kind, ts, lines, fid))

class DragText:

    def __init__(self, app, key):
        self.app, self.key = (app, key)
        self.fonts = {}
        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.attributes('-topmost', True)
        self.win.configure(bg=TRANSPARENT)
        try:
            self.win.attributes('-transparentcolor', TRANSPARENT)
        except Exception:
            pass
        self.cv = tk.Canvas(self.win, bg=TRANSPARENT, highlightthickness=0, cursor='fleur')
        self.cv.pack()
        self.cv.bind('<ButtonPress-1>', self.press)
        self.cv.bind('<B1-Motion>', self.move)
        self.cv.bind('<ButtonRelease-1>', self.release)
        self.win.withdraw()
        self.shown = False
        self.sig = None
        self.drag = None
        self.cx = self.cy = 0
        self.w = self.h = 10

    def update(self, text, color, size, dx, dy, bold=True):
        if text is None:
            if self.shown and self.drag is None:
                self.win.withdraw()
                self.shown = False
            return
        font = ('Segoe UI', size, 'bold')
        f = self.fonts.get(size)
        if f is None:
            f = self.fonts[size] = tkfont.Font(family='Segoe UI', size=size, weight='bold')
        w, h = (f.measure(text) + 12, f.metrics('linespace') + 10)
        pos = self.app.cfg.get('pos_' + self.key)
        if self.drag is not None:
            cx, cy = (self.cx, self.cy)
        elif isinstance(pos, (list, tuple)) and len(pos) == 2:
            cx, cy = (int(pos[0]), int(pos[1]))
        else:
            cx, cy = (int(dx), int(dy))
        self.cx, self.cy, self.w, self.h = (cx, cy, w, h)
        sig = (text, color, size, w, h, cx, cy)
        if sig != self.sig:
            self.cv.configure(width=w, height=h)
            self.cv.delete('all')
            for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                self.cv.create_text(w // 2 + ox, h // 2 + oy, text=text, font=font, fill='black')
            self.cv.create_text(w // 2, h // 2, text=text, font=font, fill=color)
            m = self.app.mon
            self.win.geometry(f"{w}x{h}+{m['left'] + cx - w // 2}+{m['top'] + cy - h // 2}")
            self.sig = sig
        if not self.shown:
            self.win.deiconify()
            self.win.attributes('-topmost', True)
            self.shown = True

    def press(self, e):
        m = self.app.mon
        self.drag = (e.x_root - m['left'] - self.cx, e.y_root - m['top'] - self.cy)

    def move(self, e):
        if self.drag is None:
            return
        m = self.app.mon
        self.cx = min(max(e.x_root - m['left'] - self.drag[0], 0), m['width'])
        self.cy = min(max(e.y_root - m['top'] - self.drag[1], 0), m['height'])
        self.win.geometry(f"+{m['left'] + self.cx - self.w // 2}+{m['top'] + self.cy - self.h // 2}")

    def release(self, e):
        if self.drag is not None:
            self.app.setv('pos_' + self.key, [int(self.cx), int(self.cy)])
        self.drag = None
        self.sig = None

class App:

    def __init__(self):
        self.cfg = load_config()
        self.sct = mss.mss()
        self.mon = self.sct.monitors[1]
        self.frame_no = 0
        self.prev_imgs = {}
        self.hist = {}
        self.last_pct = {}
        self.save_job = None
        self.templates = []
        self.icon_scale = None
        self.icon_hits = 0
        self.icon_matched = False
        self.name_t = -99.0
        self.name_text = ''
        self.name_last_job = 0.0
        self.name_buf = []
        self.name_onset = None
        self.name_miss_since = None
        self.icon_first = 0.0
        self.icon_gone_since = None
        self.need_absent = False
        self.tstate = 'idle'
        self.t0 = 0.0
        self.final = 0.0
        self.hp_seen = False
        self.zero_since = None
        self.icon_last = 0.0
        self.hp_fill_last = 100.0
        self.bar_state = 'gone'
        self.gone_since = time.perf_counter()
        self.cand = None
        self.cand_n = 0
        self.cand_t = 0.0
        self.state_t = 0.0
        self.hidden = False
        self.q = queue.Queue()
        self.tray = None
        self.minimized = False
        self.qi_cand = None
        self.qi_data = None
        self.ocr = None
        self.ocr_enabled = bool(self.cfg.get('ocr_on', True))
        for k in ('dps_on', 'team_box_on'):
            if not self.ocr_enabled:
                if self.cfg.get(k):
                    self.cfg['saved_' + k] = True
                self.cfg[k] = False
            elif self.cfg.pop('saved_' + k, False):
                self.cfg[k] = True
        self.same = {}
        self.team_slots = []
        self.slot_seq = 0
        self.team_reads = 0
        self.fight_seq = 0
        self.pending_recs = {}
        self.status_until = 0.0
        self.rec = None
        self.prev_rec = None
        self.rec_last = 0.0
        self.done_at = 0.0
        self.run_started = 0.0
        self.last_dmg_job = 0.0
        self.last_team_job = 0.0
        self.dps_info = ''
        self.tbox = None
        self.tbox_shown = False
        self.tb_last = None
        self.load_templates()
        self.root = tk.Tk()
        self.root.title(f'Gujaboss {VERSION}')
        try:
            self.root.iconbitmap(ICON)
        except Exception:
            pass
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.configure(bg=GOLD)
        self.root.geometry('+40+40')
        self.status = tk.StringVar(value='Mark the HP and Qi bars.')
        self.show = tk.BooleanVar(value=True)
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(padx=1, pady=1)
        bar = tk.Frame(outer, bg=BG)
        bar.pack(fill='x')
        title = tk.Label(bar, text='GUJABOSS', bg=BG, fg=GOLD, font=('Segoe UI', 11, 'bold'), padx=10, pady=6)
        title.pack(side='left')
        tk.Label(bar, text=f'v{VERSION}', bg=BG, fg=GOLD_DIM, font=('Segoe UI', 8, 'bold')).pack(side='left')

        def tbtn(text, cmd, pad=12):
            b = tk.Label(bar, text=text, bg=BG, fg=GOLD, font=('Segoe UI', 11, 'bold'), padx=pad, pady=6, cursor='hand2')
            b.pack(side='right')
            b.bind('<Button-1>', lambda e: cmd())
            b.bind('<Enter>', lambda e: b.configure(bg=GOLD, fg=BG))
            b.bind('<Leave>', lambda e: b.configure(bg=BG, fg=GOLD))
        tbtn('✕', self.quit)
        if pystray is not None:
            tbtn('▾', self.hide_to_tray, 10)
        tbtn('—', self.minimize, 10)
        for w in (bar, title):
            w.bind('<ButtonPress-1>', self.drag_start)
            w.bind('<B1-Motion>', self.drag_move)
        tk.Frame(outer, bg=GOLD, height=1).pack(fill='x')
        body = tk.Frame(outer, bg=BG, padx=10, pady=8)
        body.pack()
        left = tk.Frame(body, bg=BG)
        left.grid(row=0, column=0, sticky='n')
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky='n', padx=(12, 0))
        self.btn(left, 'Mark HP bar', lambda: self.mark('hp'))
        self.btn(left, 'Mark Qi bar', lambda: self.mark('qi'))
        self.btn(left, 'Recalibrate colours', self.recalibrate)
        self.chk(left, 'Show overlay', self.show)
        self.show_hp_pct = tk.BooleanVar(value=bool(self.cfg['show_hp_pct']))
        self.chk(left, 'Show HP %', self.show_hp_pct, lambda: self.setv('show_hp_pct', bool(self.show_hp_pct.get())))
        self.show_qi_pct = tk.BooleanVar(value=bool(self.cfg['show_qi_pct']))
        self.chk(left, 'Show Qi %', self.show_qi_pct, lambda: self.setv('show_qi_pct', bool(self.show_qi_pct.get())))
        tk.Label(left, text='HP', bg=BG, fg=GOLD, font=('Segoe UI', 9, 'bold')).pack(anchor='w', pady=(6, 0))
        self.prev_hp = tk.Label(left, bg=PANEL, width=PREVIEW_W // 7)
        self.prev_hp.pack(pady=1)
        tk.Label(left, text='Qi', bg=BG, fg=GOLD, font=('Segoe UI', 9, 'bold')).pack(anchor='w')
        self.prev_qi = tk.Label(left, bg=PANEL, width=PREVIEW_W // 7)
        self.prev_qi.pack(pady=1)
        self.sens = self.scale(left, 'Sensitivity', 0.4, 3.0, 0.1, 180, 'sens', float)
        self.fs = self.scale(left, 'Font size', 8, 40, 1, 180, 'font_size', int)
        self.num_row(left, 'Auto-hide after (s)', 'hide_after', 0.5, 120, 0.5)
        self.auto_hide = tk.BooleanVar(value=bool(self.cfg['auto_hide']))
        self.chk(left, 'Auto hide', self.auto_hide, lambda: self.setv('auto_hide', bool(self.auto_hide.get())))
        self.ocr_on = tk.BooleanVar(value=bool(self.cfg.get('ocr_on', True)))
        self.chk(left, 'Text reader (restart to apply)', self.ocr_on, lambda: self.setv('ocr_on', bool(self.ocr_on.get())))
        tf = tk.LabelFrame(right, text=' Timer ', bg=BG, fg=GOLD, bd=0, highlightthickness=1, highlightbackground=GOLD_DIM, font=('Segoe UI', 9, 'bold'), padx=8, pady=6)
        tf.pack(fill='x')
        self.timer_on = tk.BooleanVar(value=bool(self.cfg['timer_on']))
        self.chk(tf, 'Enable timer', self.timer_on, self.on_timer_toggle)
        self.num_row(tf, 'Pre-count (s)', 'pre_count', 0, 30, 0.05)
        self.btn(tf, 'Mark icon area', lambda: self.mark('icon'))
        row = tk.Frame(tf, bg=BG)
        row.pack(fill='x', pady=2)
        bstyle = dict(bg=PANEL, fg=GOLD, activebackground=GOLD, activeforeground=BG, bd=0, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, cursor='hand2', font=('Segoe UI', 9, 'bold'), padx=6, pady=3)
        tk.Button(row, text='Reset timer', command=self.reset_timer, width=12, **bstyle).pack(side='left', fill='x', expand=True)
        self.hk_listening = False
        self.hk_down = False
        self.hk_btn = tk.Button(row, command=self.hk_listen, width=12, **bstyle)
        self.hk_btn.pack(side='left', padx=(4, 0))
        row2 = tk.Frame(tf, bg=BG)
        row2.pack(fill='x', pady=2)
        tk.Button(row2, text='Save fight', command=self.save_fight, width=12, **bstyle).pack(side='left', fill='x', expand=True)
        self.hk_target = 'reset_hotkey'
        self.sk_btn = tk.Button(row2, command=lambda: self.hk_listen('save_hotkey'), width=12, **bstyle)
        self.sk_btn.pack(side='left', padx=(4, 0))
        self.sk_btn.bind('<Button-3>', self.sk_clear)
        self.sk_down = False
        row3 = tk.Frame(tf, bg=BG)
        row3.pack(fill='x', pady=2)
        self.prev_btn = tk.Button(row3, command=self.save_previous, **bstyle)
        self.prev_btn.pack(side='left', fill='x', expand=True)
        self.prev_label()
        self.hk_label()
        self.thr = self.scale(tf, 'Icon match', 0.4, 0.95, 0.01, 180, 'match_thr', float)
        self.timer_var = tk.StringVar(value='')
        tk.Label(tf, textvariable=self.timer_var, bg=BG, fg=GOLD, font=('Consolas', 20, 'bold')).pack(pady=(4, 0))
        self.icon_var = tk.StringVar(value='')
        tk.Label(tf, textvariable=self.icon_var, bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack()
        dp = tk.Frame(body, bg=BG, highlightthickness=1, highlightbackground=GOLD_DIM)
        dp.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(8, 0))
        dhead = tk.Label(dp, text='', bg=BG, fg=GOLD, font=('Segoe UI', 9, 'bold'), cursor='hand2', anchor='w', padx=8, pady=3)
        dhead.pack(fill='x')
        dinner = tk.Frame(dp, bg=BG, padx=8, pady=4)

        def show_dps_panel():
            if self.cfg.get('dps_open', True):
                dhead.configure(text='▾  Team DPS')
                dinner.pack(fill='x')
            else:
                dhead.configure(text='▸  Team DPS')
                dinner.pack_forget()

        def toggle_dps_panel(_e=None):
            self.setv('dps_open', not self.cfg.get('dps_open', True))
            show_dps_panel()
        dhead.bind('<Button-1>', toggle_dps_panel)
        self.dps_on = tk.BooleanVar(value=bool(self.cfg['dps_on']))
        c_dps = self.chk(dinner, 'DPS', self.dps_on, self.on_dps_toggle)
        self.team_box_on = tk.BooleanVar(value=bool(self.cfg['team_box_on']))
        c_team = self.chk(dinner, 'Team DPS', self.team_box_on, self.on_dps_toggle)
        self.box_preview = tk.BooleanVar(value=False)
        c_show = self.chk(dinner, 'Show', self.box_preview)
        if not self.ocr_enabled:
            for c in (c_dps, c_team, c_show):
                c.configure(state='disabled', disabledforeground='#6b6b6b')
        drow = tk.Frame(dinner, bg=BG)
        drow.pack(fill='x')
        b1 = self.btn(drow, 'Mark team list area', lambda: self.mark('team_area'))
        b1.pack_configure(side='left', fill='x', expand=True, padx=(0, 3))
        b2 = self.btn(drow, 'Mark damage panel area', lambda: self.mark('dmg_area'))
        b2.pack_configure(side='left', fill='x', expand=True, padx=(3, 0))
        self.style_row(dinner, 'Team DPS', 'team_size', 'team_fg', 'team_bg', 'team_bg_on', self.apply_team_style)
        self.style_row(dinner, 'DPS', 'my_size', 'my_fg', 'my_bg', 'my_bg_on', None)
        self.dps_msg = tk.StringVar(value='')
        tk.Label(dinner, textvariable=self.dps_msg, bg=BG, fg=TEXT, font=('Segoe UI', 9), anchor='w', justify='left', wraplength=440).pack(fill='x', pady=(4, 0))
        show_dps_panel()
        tk.Label(outer, textvariable=self.status, bg=BG, fg=TEXT, font=('Segoe UI', 9), justify='left', wraplength=440, anchor='w').pack(fill='x', padx=10, pady=(0, 4))
        tk.Frame(outer, bg=GOLD_DIM, height=1).pack(fill='x', padx=10)
        sup = tk.Frame(outer, bg=BG, cursor='hand2')
        sup.pack(pady=(6, 8))
        self.kofi_img = None
        try:
            self.kofi_img = tk.PhotoImage(file=KOFI_IMG)
        except Exception:
            pass
        parts = []
        if self.kofi_img is not None:
            parts.append(tk.Label(sup, image=self.kofi_img, bg=BG, cursor='hand2'))
        link = tk.Label(sup, text='Show support', bg=BG, fg=GOLD, font=('Segoe UI', 10, 'bold'), cursor='hand2')
        parts.append(link)
        for i, w in enumerate(parts):
            w.pack(side='left', padx=(0 if i == 0 else 6, 0))
            w.bind('<Button-1>', lambda e: webbrowser.open(KOFI_URL))
            w.bind('<Enter>', lambda e: link.configure(font=('Segoe UI', 10, 'bold underline')))
            w.bind('<Leave>', lambda e: link.configure(font=('Segoe UI', 10, 'bold')))
        self.root.configure(highlightthickness=0)
        m = self.mon
        self.ov = tk.Toplevel(self.root)
        self.ov.overrideredirect(True)
        self.ov.attributes('-topmost', True)
        self.ov.attributes('-transparentcolor', TRANSPARENT)
        self.ov.configure(bg=TRANSPARENT)
        self.ov.geometry(f"{m['width']}x{m['height']}+{m['left']}+{m['top']}")
        self.canvas = tk.Canvas(self.ov, bg=TRANSPARENT, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        make_click_through(self.ov)
        self.build_team_box()
        self.dtext = {k: DragText(self, k) for k in ('hp', 'qi', 'timer')}
        self.root.lift()
        self.root.bind('<Map>', self.on_map)
        self.root.protocol('WM_DELETE_WINDOW', self.quit)
        self.root.after(400, self.taskbar_button)
        self.tick()
        self.hk_poll()

    def hwnd(self):
        return ctypes.windll.user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()

    def taskbar_button(self):
        try:
            user32 = ctypes.windll.user32
            hwnd = self.hwnd()
            style = user32.GetWindowLongW(hwnd, -20)
            style = style & ~128 | 262144
            user32.SetWindowLongW(hwnd, -20, style)
            if self.root.state() != 'withdrawn':
                self.root.withdraw()
                self.root.after(60, self.restore_after_style)
        except Exception:
            pass

    def restore_after_style(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes('-topmost', True)

    def minimize(self):
        try:
            ctypes.windll.user32.ShowWindow(self.hwnd(), 6)
            return
        except Exception:
            pass
        self.minimized = True
        self.root.update_idletasks()
        self.root.overrideredirect(False)
        self.root.update()
        self.root.iconify()

    def on_map(self, e):
        if e.widget is self.root and self.minimized:
            self.minimized = False
            self.root.overrideredirect(True)
        if e.widget is self.root:
            self.root.lift()
            self.root.attributes('-topmost', True)

    def hide_to_tray(self):
        if pystray is None:
            return
        try:
            if self.tray is None:
                try:
                    img = Image.open(ICON).convert('RGBA')
                except Exception:
                    img = Image.new('RGBA', (32, 32), (212, 175, 55, 255))
                menu = pystray.Menu(pystray.MenuItem('Show', lambda i, m: self.q.put('show'), default=True), pystray.MenuItem('Quit', lambda i, m: self.q.put('quit')))
                self.tray = pystray.Icon('Gujaboss', img, 'Gujaboss', menu)
                self.tray.run_detached()
            self.root.withdraw()
        except Exception:
            self.status.set('Tray not available.')

    def show_window(self):
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
            self.tray = None
        self.root.deiconify()
        self.root.lift()
        self.root.attributes('-topmost', True)
        try:
            ctypes.windll.user32.ShowWindow(self.hwnd(), 9)
        except Exception:
            pass

    def poll_tray(self):
        while True:
            try:
                msg = self.q.get_nowait()
            except queue.Empty:
                return False
            if msg == 'show':
                self.show_window()
            elif msg == 'quit':
                self.quit()
                return True

    def drag_start(self, e):
        self.drag_off = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def drag_move(self, e):
        self.root.geometry(f'+{e.x_root - self.drag_off[0]}+{e.y_root - self.drag_off[1]}')

    def btn(self, parent, text, cmd):
        b = tk.Button(parent, text=text, command=cmd, bg=PANEL, fg=GOLD, activebackground=GOLD, activeforeground=BG, bd=0, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, cursor='hand2', font=('Segoe UI', 9, 'bold'), padx=6, pady=3, width=24)
        b.pack(fill='x', pady=2)
        return b

    def valid_color(self, key):
        c = self.cfg.get(key)
        try:
            self.root.winfo_rgb(c)
            return c
        except Exception:
            return DEFAULT[key]

    def pick_color(self, key, btn, after):
        init = self.valid_color(key)
        try:
            rgb, hx = colorchooser.askcolor(color=init, parent=self.root, title='Choose color')
        except Exception:
            return
        if not hx:
            return
        self.setv(key, hx)
        self.paint_swatch(btn, hx)
        if after:
            after()

    def paint_swatch(self, btn, color):
        try:
            r, g, b = [v // 256 for v in self.root.winfo_rgb(color)]
        except Exception:
            r = g = b = 0
        fg = '#000000' if (r * 299 + g * 587 + b * 114) / 1000 > 140 else '#ffffff'
        btn.configure(bg=color, fg=fg, activebackground=color, activeforeground=fg)

    def style_row(self, parent, label, size_key, fg_key, bg_key, bg_on_key, after):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill='x', pady=(5, 0))
        tk.Label(row, text=label, bg=BG, fg=TEXT, font=('Segoe UI', 9), width=16, anchor='w').pack(side='left')
        tk.Label(row, text='Size', bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack(side='left')
        var = tk.StringVar(value=str(int(self.cfg[size_key])))

        def size_changed(*_):
            try:
                v = int(float(var.get()))
            except ValueError:
                var.set(str(int(self.cfg[size_key])))
                return
            v = max(8, min(60, v))
            var.set(str(v))
            self.setv(size_key, v)
            if after:
                after()
        sp = tk.Spinbox(row, from_=8, to=60, width=3, textvariable=var, command=size_changed, bg=PANEL, fg=TEXT, buttonbackground=PANEL, insertbackground=TEXT, bd=0, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, font=('Segoe UI', 9))
        sp.pack(side='left', padx=(3, 8))
        sp.bind('<Return>', size_changed)
        sp.bind('<FocusOut>', size_changed)
        for text, key in (('Text', fg_key), ('Background', bg_key)):
            b = tk.Button(row, text=text, bd=0, relief='flat', cursor='hand2', font=('Segoe UI', 8, 'bold'), padx=6, pady=1, highlightthickness=1, highlightbackground=GOLD_DIM)
            self.paint_swatch(b, self.valid_color(key))
            b.configure(command=lambda k=key, bb=b: self.pick_color(k, bb, after))
            b.pack(side='left', padx=2)
        if bg_on_key:
            v = tk.BooleanVar(value=bool(self.cfg[bg_on_key]))
            tk.Checkbutton(row, text='BG on', variable=v, bg=BG, fg=TEXT, activebackground=BG, activeforeground=GOLD, selectcolor=PANEL, highlightthickness=0, bd=0, font=('Segoe UI', 8), command=lambda: (self.setv(bg_on_key, bool(v.get())), after() if after else None)).pack(side='left', padx=(4, 0))

    def chk(self, parent, text, var, cmd=None):
        c = tk.Checkbutton(parent, text=text, variable=var, command=cmd, bg=BG, fg=TEXT, activebackground=BG, activeforeground=GOLD, selectcolor=PANEL, highlightthickness=0, bd=0, font=('Segoe UI', 9), anchor='w')
        c.pack(fill='x')
        return c

    def scale(self, parent, label, lo, hi, res, length, key, cast):
        s = tk.Scale(parent, from_=lo, to=hi, resolution=res, orient='horizontal', label=label, length=length, bg=BG, fg=TEXT, troughcolor=PANEL, activebackground=GOLD, highlightthickness=0, bd=0, sliderrelief='flat', font=('Segoe UI', 8), command=lambda v: self.setv(key, cast(float(v))))
        s.set(self.cfg[key])
        s.pack(fill='x')
        return s

    def num_row(self, parent, label, key, lo, hi, inc):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill='x', pady=1)
        tk.Label(row, text=label, bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack(side='left')
        var = tk.StringVar(value=f'{float(self.cfg[key]):.2f}')

        def upd(*_):
            try:
                self.setv(key, max(lo, min(hi, float(var.get()))))
            except ValueError:
                pass
        var.trace_add('write', upd)
        sb = tk.Spinbox(row, from_=lo, to=hi, increment=inc, width=6, textvariable=var, format='%.2f', bg=PANEL, fg=GOLD, insertbackground=GOLD, buttonbackground=PANEL, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, font=('Segoe UI', 9))
        sb.pack(side='right')
        sb.bind('<Button-1>', lambda e: e.widget.focus_force())

    def setv(self, key, val):
        self.cfg[key] = val
        self.touch()

    def touch(self):
        if self.save_job is not None:
            try:
                self.root.after_cancel(self.save_job)
            except Exception:
                pass
        self.save_job = self.root.after(300, lambda: save_config(self.cfg))

    def quit(self):
        recs = {}
        for rec in list(self.pending_recs.values()) + ([self.rec] if self.rec else []):
            if rec.get('pending_save'):
                recs[rec['id']] = rec
        self.ocr_drain()
        stop_at = time.monotonic() + QUIT_WAIT
        while isinstance(self.ocr, threading.Thread) and self.ocr.is_alive() and any((r['in_flight'] > 0 for r in recs.values())) and time.monotonic() < stop_at:
            time.sleep(0.02)
            self.ocr_drain()
        now = time.perf_counter()
        for rec in recs.values():
            rec['pending_save'] = False
            rec['stop_save_at'] = None
            rec['finalized'] = rec['final'] is not None
            self.pending_recs.pop(rec['id'], None)
            self.write_fight(rec, rec['final'] if rec['final'] is not None else max(now - rec['t0'], 0.1), now)
        save_config(self.cfg)
        if self.ocr is not None:
            try:
                self.ocr.jobs.put_nowait(None)
            except Exception:
                pass
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    def load_templates(self):
        self.templates = []
        for path in (TEMPLATE_USER, TEMPLATE_BUNDLED):
            if os.path.exists(path):
                try:
                    t = make_templates(Image.open(path))
                except Exception:
                    t = []
                if t:
                    self.templates = t
                    return

    def grab(self, r):
        box = {'left': self.mon['left'] + r['x'], 'top': self.mon['top'] + r['y'], 'width': r['w'], 'height': r['h']}
        return np.array(self.sct.grab(box))

    def capture_template(self):
        r = self.cfg.get('icon')
        if not r:
            self.status.set('Mark the icon area first.')
            return
        rgb = np.ascontiguousarray(self.grab(r)[:, :, :3][:, :, ::-1])
        pil = Image.fromarray(rgb)
        if icon_map(pil) is None:
            self.status.set('No icon found in the marked area.')
            return
        try:
            pil.save(TEMPLATE_USER)
        except Exception:
            self.status.set('Could not save the icon.')
            return
        self.load_templates()
        self.icon_scale = None
        self.status.set('Icon captured.')

    def hk_label(self):
        wait = 'Press a key... (Esc)'
        rt = wait if self.hk_listening and self.hk_target == 'reset_hotkey' else f"Hotkey: {self.cfg['reset_hotkey']}"
        self.hk_btn.configure(text=rt)
        sv = self.cfg.get('save_hotkey', '')
        st = wait if self.hk_listening and self.hk_target == 'save_hotkey' else f"Save key: {sv or 'none'}"
        self.sk_btn.configure(text=st)

    def sk_clear(self, e=None):
        if self.hk_listening:
            return
        self.setv('save_hotkey', '')
        self.sk_down = False
        self.hk_label()
        self.status.set('Save key cleared.')

    def hk_listen(self, target='reset_hotkey'):
        if self.hk_listening:
            return
        self.hk_target = target
        self.hk_listening = True
        self.hk_label()
        self.root.focus_force()
        self.root.bind('<KeyPress>', self.hk_key)

    def hk_key(self, e):
        if e.keysym == 'Escape':
            self.hk_end()
            return 'break'
        text = hk_from_event(e.keysym, e.state)
        if text is None:
            return 'break'
        other = 'save_hotkey' if self.hk_target == 'reset_hotkey' else 'reset_hotkey'
        if text == self.cfg.get(other, ''):
            self.status.set('That key is already used by the other hotkey.')
            self.hk_end()
            return 'break'
        self.setv(self.hk_target, text)
        self.hk_end()
        return 'break'

    def hk_end(self):
        self.root.unbind('<KeyPress>')
        self.hk_listening = False
        self.hk_down = True
        self.sk_down = True
        self.hk_label()

    def hk_poll(self):
        try:
            if not self.hk_listening:
                mods, vk = hk_parse(self.cfg.get('reset_hotkey', DEFAULT['reset_hotkey']))
                if vk is None:
                    mods, vk = hk_parse(DEFAULT['reset_hotkey'])
                down = key_down(vk) and all((key_down(HK_MODS[m]) for m in mods))
                if down and (not self.hk_down):
                    self.reset_timer()
                self.hk_down = bool(down)
                smods, svk = hk_parse(self.cfg.get('save_hotkey', ''))
                if svk is not None:
                    sdown = key_down(svk) and all((key_down(HK_MODS[m]) for m in smods))
                    if sdown and (not self.sk_down):
                        self.save_fight()
                    self.sk_down = bool(sdown)
        except Exception:
            log_error('hotkey')
        try:
            self.root.after(20, self.hk_poll)
        except Exception:
            pass

    def reset_timer(self, now=None, require_absent=True):
        self.close_rec(time.perf_counter() if now is None else now)
        self.tstate = 'idle'
        self.final = 0.0
        self.zero_since = None
        self.icon_hits = 0
        if require_absent:
            self.icon_gone_since = None
            self.need_absent = True

    def on_timer_toggle(self):
        self.setv('timer_on', bool(self.timer_on.get()))
        self.reset_timer()
        self.need_absent = False

    def scan_icon(self, now):
        r = self.cfg.get('icon')
        if not r:
            self.icon_var.set('Mark the icon area')
            return
        if not self.templates:
            self.icon_var.set('Icon not available')
            return
        raw_img = self.grab(r)
        g = redness(raw_img)
        if not self.name_buf or now - self.name_buf[-1][0] >= 0.08:
            self.name_buf.append((now, luma_img(raw_img)))
            while self.name_buf and now - self.name_buf[0][0] > NAME_BUF:
                self.name_buf.pop(0)
        thr = self.cfg['match_thr']
        scales = None
        if self.icon_scale is not None:
            scales = {round(self.icon_scale + d, 2) for d in (-0.1, 0.0, 0.1)}
        score, sc = best_match(g, self.templates, scales)
        if score < thr and scales is not None:
            score, sc = best_match(g, self.templates)
        self.icon_matched = score >= thr
        by_name = not self.icon_matched and self.name_ok(now)
        if self.icon_matched or by_name:
            if self.icon_matched:
                self.icon_scale = sc
            self.icon_hits += 1
            if self.icon_hits == 1:
                self.icon_first = now
                if by_name and self.name_onset is not None and (0 <= now - self.name_onset <= NAME_BACK):
                    self.icon_first = self.name_onset
            self.icon_gone_since = None
            self.icon_last = now
            if by_name:
                self.icon_var.set(f'Found by name: {self.name_text[:18]} (icon match {score:.2f})')
            else:
                self.icon_var.set(f'Icon found (match {score:.2f})')
        else:
            self.icon_hits = 0
            if self.icon_gone_since is None:
                self.icon_gone_since = now
            elif self.need_absent and now - self.icon_gone_since >= 1.0:
                self.need_absent = False
            self.icon_var.set(f'Icon not found (match {score:.2f}, needs {thr:.2f})')

    def name_ok(self, now):
        if now - self.name_t > NAME_HOLD:
            return False
        if self.cfg.get('hp') and self.bar_state == 'gone':
            return False
        return True

    def ocr_drain(self):
        w = self.ocr
        if w is None:
            return
        while True:
            try:
                kind, ts, lines, fid = w.out.get_nowait()
            except queue.Empty:
                break
            if kind == 'team':
                self.on_team(lines, ts)
            elif kind == 'icon':
                for ln in lines:
                    txt = ''.join((ch for ch in ln['text'] if ch.isalpha()))
                    if len(txt) >= 3 and ln['conf'] >= 0.6:
                        sm = self.same.get('icon')
                        if sm is not None:
                            self.same['icon'] = (sm[0], sm[1], True)
                        fresh = time.perf_counter() - self.name_t > NAME_HOLD
                        self.name_t = time.perf_counter()
                        self.name_text = ln['text'].strip()
                        if fresh:
                            try:
                                self.name_onset = find_name_onset(self.name_buf, ts, (ln['x0'], ln['y0'], ln['x1'], ln['y1']))
                            except Exception:
                                self.name_onset = None
                            if self.name_onset is None:
                                self.name_onset = ts
                        break
            else:
                if fid is not None:
                    target = self.find_rec(fid)
                    if target is not None:
                        target['in_flight'] = max(0, target['in_flight'] - 1)
                self.on_dmg(lines, ts, fid)

    def name_scan(self, now):
        if not self.ocr_enabled:
            return
        self.ocr_drain()
        r = self.cfg.get('icon')
        if not (self.cfg.get('timer_on') and r) or (self.tstate == 'run' and self.bar_state in ('fill', 'empty')):
            self.name_miss_since = None
            return
        if self.icon_matched or (self.cfg.get('hp') and self.bar_state == 'gone'):
            self.name_miss_since = None
            return
        if self.name_miss_since is None:
            self.name_miss_since = now
        if now - self.name_miss_since < NAME_WAIT and self.ocr is None:
            return
        if self.ocr is None:
            self.ocr = OcrWorker()
            self.ocr.start()
        w = self.ocr
        if w.error or not w.ready:
            return
        if now - self.name_last_job >= NAME_EVERY and w.jobs.qsize() < 2:
            img = self.grab(r)
            last = self.same.get('icon')
            if last is not None and now - last[1] < SAME_MAX and same_picture(img, last[0]):
                self.name_last_job = now
                if last[2]:
                    self.name_t = time.perf_counter()
            elif w.submit('icon', img, now):
                self.name_last_job = now
                self.same['icon'] = (img, now, False)

    def icon_ready(self):
        return bool(self.cfg.get('icon')) and bool(self.templates)

    def finish_timer(self, end, now=None):
        now = time.perf_counter() if now is None else now
        self.final = max(float(end) - self.t0, 0.0)
        self.done_at = now
        self.tstate = 'done'
        if self.icon_gone_since is not None and now - self.icon_gone_since >= 1.0:
            self.need_absent = False
        else:
            self.need_absent = True
            self.icon_gone_since = None
        self.icon_hits = 0
        self.zero_since = None
        rec = self.rec
        if rec is not None:
            rec['final'] = self.final
            rec['done_at'] = now
            rec['stop_save_at'] = None
            if len(rec['s']) >= 2:
                self.prev_rec = rec
                self.prev_label()
            self.freeze_dps(rec)
            if self.can_read_dmg() or rec['in_flight'] > 0:
                rec['read_until'] = now + DONE_READ if self.can_read_dmg() else now
                rec['wait_until'] = rec['read_until'] + FINALIZE_GRACE
                rec['finalized'] = False
                self.pending_recs[rec['id']] = rec
            else:
                rec['read_until'] = rec['wait_until'] = now
                rec['finalized'] = True
                if rec['pending_save']:
                    rec['pending_save'] = False
                    self.write_fight(rec, rec['final'], now)

    def timer_step(self, now):
        if not self.cfg['timer_on']:
            self.timer_var.set('')
            self.icon_var.set('')
            return None
        if self.tstate in ('idle', 'done'):
            if self.frame_no % 2 == 0:
                self.scan_icon(now)
            if not self.need_absent and self.icon_hits >= 2:
                self.close_rec(now)
                self.t0 = self.icon_first - float(self.cfg['pre_count'])
                self.tstate = 'run'
                self.hp_seen = False
                self.zero_since = None
                self.icon_last = now
                self.last_team_job = 0.0
                self.run_started = now
                self.rec_start(now)
        if self.tstate == 'run':
            st = self.bar_state
            if st in ('fill', 'empty'):
                self.icon_last = now
            elif self.frame_no % 2 == 0:
                self.scan_icon(now)
            if st == 'fill' and self.last_pct.get('hp', 0.0) > 1.0:
                self.hp_seen = True
                self.zero_since = None
            icon_absent = not self.icon_ready() or now - self.icon_last >= STOP_CONFIRM
            if self.hp_seen:
                if self.cfg['stop_gone_on'] and st == 'gone' and (self.gone_since is not None):
                    if now - self.gone_since >= STOP_CONFIRM and icon_absent:
                        self.finish_timer(self.gone_since, now)
                elif self.cfg['stop_zero_on'] and st == 'empty' and (self.hp_fill_last <= HP_ZERO_MAX):
                    if self.zero_since is None:
                        self.zero_since = self.state_t
                    if now - self.zero_since >= float(self.cfg['stop_delay']):
                        end = self.zero_since if self.cfg['stop_at_zero'] else now
                        self.finish_timer(end, now)
                elif st != 'empty':
                    self.zero_since = None
        if self.tstate == 'run':
            pending = self.hp_seen and self.cfg['stop_gone_on'] and (self.bar_state == 'gone') and (self.gone_since is not None) and self.icon_ready() and (now - self.icon_last >= 0.5)
            text = fmt_time((self.gone_since if pending else now) - self.t0)
        elif self.tstate == 'done':
            text = fmt_time(self.final)
        else:
            self.timer_var.set('')
            return None
        self.timer_var.set(text)
        return text

    def on_dps_toggle(self):
        if self.ocr is not None and self.ocr.error:
            self.ocr = None
        self.setv('dps_on', bool(self.dps_on.get()))
        self.setv('team_box_on', bool(self.team_box_on.get()))
        self.last_team_job = 0.0

    def build_team_box(self):
        m = self.mon
        self.tbox = tk.Toplevel(self.root)
        self.tbox.overrideredirect(True)
        self.tbox.attributes('-topmost', True)
        self.tbox.configure(bg=GOLD)
        inner = tk.Frame(self.tbox, bg=BG)
        inner.pack(padx=1, pady=1)
        t = tk.Label(inner, text='TEAM DPS', bg=BG, fg=GOLD, font=('Segoe UI', 8, 'bold'), padx=16, pady=3)
        t.pack()
        self.tb_val = tk.Label(inner, text='—', bg=BG, fg='#ffffff', font=('Consolas', 18, 'bold'), padx=16, pady=2)
        self.tb_val.pack()
        self.tb_inner, self.tb_title = (inner, t)
        self.apply_team_style()
        for w in (self.tbox, inner, t, self.tb_val):
            w.bind('<ButtonPress-1>', self.tb_press)
            w.bind('<B1-Motion>', self.tb_move)
            w.bind('<ButtonRelease-1>', self.tb_release)
            w.configure(cursor='fleur')
        pos = self.cfg.get('team_box_pos') or [max(m['width'] - 260, 0) + m['left'], 220 + m['top']]
        try:
            px = min(max(int(pos[0]), m['left']), m['left'] + m['width'] - 60)
            py = min(max(int(pos[1]), m['top']), m['top'] + m['height'] - 40)
        except Exception:
            px, py = (m['left'] + 100, m['top'] + 100)
        self.tbox.geometry(f'+{px}+{py}')
        self.tbox.withdraw()

    def apply_team_style(self):
        if self.tbox is None:
            return
        on = bool(self.cfg.get('team_bg_on', True))
        bg = self.valid_color('team_bg') if on else BOX_KEY
        fg = self.valid_color('team_fg')
        size = max(8, min(60, int(self.cfg.get('team_size', 18))))
        self.tbox.configure(bg=GOLD if on else BOX_KEY)
        try:
            self.tbox.attributes('-transparentcolor', '' if on else BOX_KEY)
        except Exception:
            pass
        self.tb_inner.configure(bg=bg)
        self.tb_title.configure(bg=bg, font=('Segoe UI', max(7, int(size / 2.2)), 'bold'))
        self.tb_val.configure(bg=bg, fg=fg, font=('Consolas', size, 'bold'))

    def tb_press(self, e):
        self.tb_off = (e.x_root - self.tbox.winfo_x(), e.y_root - self.tbox.winfo_y())

    def tb_move(self, e):
        m = self.mon
        x = min(max(e.x_root - self.tb_off[0], m['left']), m['left'] + m['width'] - 40)
        y = min(max(e.y_root - self.tb_off[1], m['top']), m['top'] + m['height'] - 30)
        self.tbox.geometry(f'+{x}+{y}')

    def tb_release(self, e):
        self.setv('team_box_pos', [self.tbox.winfo_x(), self.tbox.winfo_y()])

    def set_status(self, msg, now=None):
        self.status.set(msg)
        self.status_until = (time.perf_counter() if now is None else now) + STATUS_HOLD

    def can_read_dmg(self):
        return bool(self.ocr_enabled and (self.cfg.get('dps_on') or self.cfg.get('team_box_on')) and self.cfg.get('dmg_area') and not (self.ocr and self.ocr.error))

    def stop_pending(self):
        r = self.rec
        return (self.tstate == 'run' and r is not None and self.hp_seen and bool(self.cfg.get('stop_gone_on'))
                and self.bar_state == 'gone' and self.gone_since is not None and self.gone_since >= r['run_started'])

    def find_rec(self, fid):
        if fid is None or (self.rec is not None and self.rec['id'] == fid):
            return self.rec
        return self.pending_recs.get(fid)

    def freeze_dps(self, rec=None):
        rec = self.rec if rec is None else rec
        if rec is None:
            return
        dur = rec['final'] if rec['final'] is not None else self.final
        self.settle_dps(rec, float(dur))

    def settle_dps(self, rec, dur):
        if not rec['dmg']:
            return
        end = rec['t0'] + dur
        fresh, _ = freshness(rec, end)
        rec['dps'] = {k: self.player_dps(rec, k, end if k in fresh else None) for k in rec['dmg']}
        rec['team_dps'] = sum(rec['dps'].values())
        whole = len(fresh) == len(rec['dmg'])
        part = {'dps': round_dps(sum((rec['dps'][k] for k in fresh))), 'players': [self.display_name(rec, k) for k in fresh]}
        rec['team_partial'] = part if fresh and not whole else None
        self.rec_dps(dur, rec, True, fresh, whole)

    def player_dps(self, rec, key, end=None):
        t = rec['dmg_t'][key] if end is None else end
        return rec['dmg'][key] / max(t - rec['t0'], 1.0)

    def rec_freshness(self, rec, now):
        return freshness(rec, rec['t0'] + rec['final'] if rec['final'] is not None else now)

    def display_name(self, rec, key):
        sid = rec['key_slot'].get(key)
        for sl in rec['roster']:
            if sl['id'] == sid and sl['name']:
                return sl['name']
        return clean_name(rec['dmg_raw'].get(key, '')) or key

    def rec_start(self, now=None):
        now = time.perf_counter() if now is None else now
        self.fight_seq += 1
        self.rec = {
            'id': self.fight_seq, 'wall': time.time(), 't0': self.t0,
            'run_started': self.run_started or now,
            's': [], 'd': [], 'names': {}, 'final': None, 'final_dps': None,
            'done_at': None, 'read_until': None, 'wait_until': None,
            'finalized': False, 'pending_save': False, 'stop_save_at': None,
            'folder': None, 'in_flight': 0,
            'dmg': {}, 'dmg_rej': {}, 'dmg_t': {}, 'dmg_trunc': set(),
            'dmg_raw': {}, 'dps': {}, 'key_slot': {}, 'team_dps': None,
            'roster': self.team_roster(), 'unsure': [], 'dmg_sample_t': None, 'dmg_full': {},
        }
        self.rec_last = 0.0

    def rec_sample(self, now):
        if self.rec is None or self.tstate != 'run' or now - self.rec_last < 0.25:
            return
        if len(self.rec['s']) >= 40000:
            return
        self.rec_last = now
        hp = round(self.last_pct['hp'], 1) if self.cfg.get('hp') and 'hp' in self.last_pct else None
        qi = round(self.last_pct['qi'], 1) if self.cfg.get('qi') and 'qi' in self.last_pct else None
        self.rec['s'].append((max(0.0, float(now - self.t0)), hp, qi))

    def rec_dps(self, t, rec=None, is_final=False, keys=None, fresh=True):
        rec = self.rec if rec is None else rec
        if rec is None or not rec['dps']:
            return
        for k in rec['dps']:
            rec['names'][k] = self.display_name(rec, k)
        per = {k: float(v) for k, v in rec['dps'].items() if keys is None or k in keys}
        item = (max(0.0, float(t)), float(rec['team_dps'] or 0.0) if fresh else None, per)
        if is_final:
            rec['final_dps'] = item
            return
        d = rec['d']
        while d and d[-1][0] >= item[0]:
            d.pop()
        if len(d) < 40000:
            d.append(item)

    def close_rec(self, now):
        old = self.rec
        if old is None:
            return
        if old['final'] is None and self.tstate == 'run':
            ts = [x[0] for x in old['s']] + [x[0] for x in old['d']]
            old['final'] = max(ts) if ts else max(now - old['t0'], 0.0)
            old['done_at'] = now
            self.freeze_dps(old)
        old['read_until'] = min(old['read_until'], now) if old['read_until'] is not None else now
        if old['in_flight'] > 0 and not old['finalized']:
            old['wait_until'] = min(old['wait_until'], now + FINALIZE_GRACE) if old['wait_until'] is not None else now + FINALIZE_GRACE
            self.pending_recs[old['id']] = old
            return
        old['finalized'] = True
        self.pending_recs.pop(old['id'], None)
        if old['pending_save']:
            old['pending_save'] = False
            old['stop_save_at'] = None
            self.write_fight(old, old['final'], now)

    def write_fight(self, rec, final, now):
        root = os.path.join(APP_DIR, 'Fights')
        try:
            data = build_fight_data(rec, final, self.cfg['hp_text'], self.cfg['qi_text'])
            folder = rec.get('folder')
            if not folder:
                stamp = time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(rec['wall']))
                folder, n = (os.path.join(root, stamp), 2)
                while os.path.exists(folder):
                    folder, n = (os.path.join(root, f'{stamp}_{n}'), n + 1)
            os.makedirs(folder, exist_ok=True)
            base = os.path.join(folder, 'fight')
            write_fight_csv(base + '.csv', data)
            write_fight_html(base + '.html', data)
            render_fight_png(base + '.png', data)
            rec['folder'] = folder
            self.set_status(f'Saved to Fights/{os.path.basename(folder)} (png, html, csv)', now)
        except Exception as e:
            log_error('save fight')
            self.set_status(f'Could not save the fight: {str(e)[:60]}', now)

    def finalize_tick(self, now=None):
        now = time.perf_counter() if now is None else now
        cur = self.rec
        if cur is not None and cur['pending_save'] and cur['final'] is None:
            t_save = cur['stop_save_at']
            stuck = t_save is not None and ((self.icon_ready() and self.icon_last - t_save >= STOP_CONFIRM) or now - t_save >= STOP_CONFIRM * 2 + 0.5)
            if self.tstate != 'run' or not self.stop_pending() or stuck:
                cur['pending_save'] = False
                cur['stop_save_at'] = None
                self.write_fight(cur, max(now - cur['t0'], 0.1), now)
        for fid, rec in list(self.pending_recs.items()):
            if rec is self.rec and not self.can_read_dmg():
                rec['read_until'] = min(rec['read_until'], now) if rec['read_until'] is not None else now
                rec['wait_until'] = min(rec['wait_until'], now + FINALIZE_GRACE) if rec['wait_until'] is not None else now + FINALIZE_GRACE
            if (rec['read_until'] is not None and now > rec['read_until'] and rec['in_flight'] <= 0) or (rec['wait_until'] is not None and now >= rec['wait_until']):
                rec['finalized'] = True
                self.pending_recs.pop(fid, None)
                if rec['pending_save']:
                    rec['pending_save'] = False
                    rec['stop_save_at'] = None
                    self.write_fight(rec, rec['final'], now)

    def save_fight(self, now=None):
        now = time.perf_counter() if now is None else now
        rec = self.rec
        if rec is None or len(rec['s']) < 2:
            self.set_status('Nothing to save: no fight recorded yet (the timer has not started a fight).', now)
            return
        if rec['final'] is not None:
            self.save_done(rec, now)
            return
        elif self.tstate == 'run':
            if self.stop_pending() and self.can_read_dmg():
                rec['pending_save'] = True
                if rec['stop_save_at'] is None:
                    rec['stop_save_at'] = now
                self.status.set('Finalizing damage…')
                return
            final = max(now - rec['t0'], 0.1)
        else:
            final = rec['s'][-1][0]
        self.write_fight(rec, final, now)

    def save_done(self, rec, now):
        if not rec['finalized']:
            rec['pending_save'] = True
            self.pending_recs[rec['id']] = rec
            self.status.set('Finalizing damage…')
            self.finalize_tick(now)
            return
        self.write_fight(rec, rec['final'], now)

    def save_previous(self, now=None):
        now = time.perf_counter() if now is None else now
        prev = getattr(self, 'prev_rec', None)
        if prev is None or len(prev['s']) < 2:
            self.set_status('No previous fight to save yet.', now)
            return
        self.save_done(prev, now)

    def prev_label(self):
        btn = getattr(self, 'prev_btn', None)
        if btn is None:
            return
        r = getattr(self, 'prev_rec', None)
        if r is None:
            btn.configure(text='Save previous fight', state='disabled')
        else:
            btn.configure(text=f"Save previous fight ({time.strftime('%H:%M', time.localtime(r['wall']))}, {fmt_mmss(r['final'])})", state='normal')

    def team_roster(self):
        out = []
        for s in self.team_slots:
            if s['votes']:
                raws = [x for x in s.get('raws', []) if x]
                out.append({'id': s['id'], 'keys': name_variants(Counter(s['votes']).most_common(1)[0][0]), 'name': Counter(raws).most_common(1)[0][0] if raws else ''})
        return out

    def place_keys(self, rec):
        roster, keys = (rec['roster'], list(rec['dmg']))
        sc = [[name_score(rec['dmg_full'].get(k, k), k in rec['dmg_trunc'], s['keys']) for s in roster] for k in keys]
        ex = [[k not in rec['dmg_trunc'] and rec['dmg_full'].get(k, k) in s['keys'] for s in roster] for k in keys]
        pairs, _ = match_unique(sc, ex, 0.75)
        return {keys[i]: roster[j]['id'] for i, j in pairs.items()}

    def on_team(self, lines, ts):
        rows = parse_team_rows(lines)
        self.team_reads += 1
        if len(rows) >= 2:
            gaps = sorted((rows[i + 1]['yc'] - rows[i]['yc'] for i in range(len(rows) - 1)))
            tol = max(8.0, 0.4 * gaps[len(gaps) // 2])
        else:
            tol = 18.0
        for r in rows:
            slot = None
            for s in self.team_slots:
                if abs(s['y'] - r['yc']) <= tol:
                    slot = s
                    break
            if slot is not None and slot['votes']:
                cons = Counter(slot['votes']).most_common(1)[0][0]
                if name_score(r['key'], False, name_variants(cons)) < 0.6:
                    slot['miss'] = slot.get('miss', 0) + 1
                    if slot['miss'] < 2:
                        continue
                    slot['votes'] = []
                    slot['raws'] = []
                    slot['miss'] = 0
                else:
                    slot['miss'] = 0
            if slot is None:
                self.slot_seq += 1
                slot = {'id': self.slot_seq, 'y': r['yc'], 'x1': r['x1'], 'votes': [], 'seen': 0}
                self.team_slots.append(slot)
            else:
                slot['y'] = slot['y'] * 0.7 + r['yc'] * 0.3
                slot['x1'] = slot['x1'] * 0.7 + r['x1'] * 0.3
            slot['votes'].append(r['key'])
            del slot['votes'][:-6]
            slot.setdefault('raws', []).append(clean_name(r['text']))
            del slot['raws'][:-8]
            slot['seen'] = self.team_reads
        self.team_slots = [s for s in self.team_slots if self.team_reads - s['seen'] <= 3]
        self.team_slots.sort(key=lambda s: s['y'])
        self.dps_info = f'Names read: {len(self.team_slots)}'

    def accept_damage(self, rec, key, val, ts, is_final=False):
        dmg, dmg_t, dmg_rej = (rec['dmg'], rec['dmg_t'], rec['dmg_rej'])
        prev = dmg.get(key)
        if prev is None:
            dmg[key] = val
            dmg_t[key] = ts
            return True
        if is_final and val < prev:
            return False
        dt = min(max(ts - dmg_t.get(key, ts), 1.0), 2.0)
        cap = prev + max(prev * 0.6, 80000) * dt
        if prev <= val <= cap:
            dmg[key] = val
            dmg_t[key] = ts
            dmg_rej.pop(key, None)
            return True
        pend = dmg_rej.get(key, [])
        if pend and pend[-1] <= val <= pend[-1] + max(pend[-1] * 0.6, 80000) * 3:
            pend = pend + [val]
        else:
            pend = [val]
        dmg_rej[key] = pend
        if len(pend) >= 3:
            dmg[key] = val
            dmg_t[key] = ts
            dmg_rej.pop(key, None)
            return True
        return False

    def on_dmg(self, lines, ts, fight_id=None):
        rec = self.find_rec(fight_id)
        if rec is None or ts < rec['run_started']:
            return
        if rec['final'] is not None:
            if rec['finalized'] or rec['read_until'] is None or ts > rec['read_until']:
                return
            is_final = True
        else:
            if rec is not self.rec or self.tstate != 'run':
                return
            is_final = False
        if rec is self.rec:
            rec['roster'] = self.team_roster()
        rows = parse_damage_rows(lines)
        keys, trunc, full = (list(rec['dmg']), rec['dmg_trunc'], rec['dmg_full'])
        sc = [[id_score(r['key'], r['trunc'], full.get(k, k), k in trunc) for k in keys] for r in rows]
        ex = [[r['key'] == full.get(k, k) and r['trunc'] == (k in trunc) for k in keys] for r in rows]
        assign, unsure = match_unique(sc, ex, ID_THR)
        new_keys = [r['key'] for i, r in enumerate(rows) if i not in assign and max(sc[i], default=0.0) < ID_THR]
        got = set()
        for i, r in enumerate(rows):
            if i in assign:
                k = keys[assign[i]]
                if not r['trunc'] and k in trunc:
                    full[k] = r['key']
                    trunc.discard(k)
            elif i in unsure or max(sc[i], default=0.0) >= ID_THR or new_keys.count(r['key']) > 1:
                unsure.add(i)
                continue
            else:
                k = r['key']
                if r['trunc']:
                    trunc.add(k)
            if not r['trunc'] or k not in rec['dmg_raw']:
                rec['dmg_raw'][k] = r['raw']
            if self.accept_damage(rec, k, r['value'], ts, is_final):
                got.add(k)
        rec['unsure'] = [rows[i]['raw'] for i in sorted(unsure)]
        rec['key_slot'] = self.place_keys(rec)
        if is_final:
            self.settle_dps(rec, rec['final'])
        else:
            rec['dmg_sample_t'] = ts
            if got:
                rec['dps'] = {k: self.player_dps(rec, k) for k in rec['dmg']}
                rec['team_dps'] = sum(rec['dps'].values())
            if rec['dmg'] and ts - rec['t0'] >= 1.0:
                self.rec_dps(ts - rec['t0'], rec, False, got, len(got) == len(rec['dmg']))
        if rec is self.rec:
            self.dps_info = f'Damage rows: {len(rows)}, matched: {len(got)}' + (f', uncertain: {len(unsure)}' if unsure else '')

    def dps_tick(self, now):
        self.ocr_drain()
        self.finalize_tick(now)
        want_box = bool(self.cfg.get('team_box_on')) and (not self.hidden or self.box_preview.get())
        if want_box != self.tbox_shown:
            self.tbox_shown = want_box
            if want_box:
                self.tbox.deiconify()
                self.tbox.attributes('-topmost', True)
                self.tbox.lift()
            else:
                self.tbox.withdraw()
        val, title = ('—', 'TEAM DPS')
        rec = self.rec
        if rec is not None and self.tstate in ('run', 'done'):
            fresh, ages = self.rec_freshness(rec, now)
            if not fresh:
                title = 'TEAM DPS · Unavailable'
            else:
                val = fmt_dps(sum((rec['dps'][k] for k in fresh)))
                if len(fresh) < len(ages):
                    title = 'TEAM DPS · Partial (' + ', '.join((rec['names'].get(k) or k for k in fresh)) + ')'
        if val != self.tb_last:
            self.tb_val.configure(text=val)
            self.tb_last = val
        tt = getattr(self, 'tb_title', None)
        if tt is not None and title != getattr(self, 'tb_title_last', None):
            tt.configure(text=title)
            self.tb_title_last = title
        if not (self.cfg.get('dps_on') or self.cfg.get('team_box_on')):
            if self.dps_msg.get():
                self.dps_msg.set('')
            return
        if not self.ocr_enabled:
            msg = "Text reader is off. Tick 'Text reader' and restart to use DPS"
            if msg != self.dps_msg.get():
                self.dps_msg.set(msg)
            return
        if self.ocr is None:
            self.ocr = OcrWorker()
            self.ocr.start()
        w = self.ocr
        if w.error:
            if w.missing:
                msg = 'Text reader not installed. Tick a DPS option again to retry'
            else:
                msg = 'Text reader failed to load: ' + w.error + ' (see gujaboss_error.log)'
        elif not w.ready:
            msg = 'Starting text reader...'
        elif not self.cfg.get('timer_on'):
            msg = 'Turn on the timer to calculate DPS'
        elif not self.cfg.get('dmg_area'):
            msg = 'Mark the damage panel area'
        elif self.cfg.get('dps_on') and (not self.cfg.get('team_area')):
            msg = 'Mark the team list area'
        else:
            msg = self.dps_info
        if msg != self.dps_msg.get():
            self.dps_msg.set(msg)
        if not w.ready:
            return
        running = self.tstate == 'run'
        reading = running or (self.tstate == 'done' and self.rec is not None and (not self.rec['finalized']) and (self.rec['read_until'] is not None) and (now <= self.rec['read_until']))
        if reading and self.rec is not None and self.cfg.get('dmg_area') and (now - self.last_dmg_job >= OCR_DMG_EVERY) and (w.jobs.qsize() < 2):
            if w.submit('dmg', self.grab(self.cfg['dmg_area']), now, self.rec['id']):
                self.rec['in_flight'] += 1
                self.last_dmg_job = now
        if self.cfg.get('dps_on') and self.cfg.get('team_area'):
            every = OCR_TEAM_EVERY if running else OCR_TEAM_IDLE
            if now - self.last_team_job >= every and w.jobs.qsize() < 2:
                img = self.grab(self.cfg['team_area'])
                last = self.same.get('team')
                if last is not None and now - last[1] < SAME_MAX and same_picture(img, last[0]):
                    self.last_team_job = now
                elif w.submit('team', img, now):
                    self.last_team_job = now
                    self.same['team'] = (img, now, False)
        self.ocr_drain()
        self.finalize_tick(now)

    def draw_dps(self, now=None):
        if not (self.cfg.get('dps_on') and self.show.get() and (not self.hidden) and (self.tstate in ('run', 'done'))):
            return
        ta = self.cfg.get('team_area')
        rec = self.rec
        if not ta or rec is None or not rec['dps']:
            return
        fresh, ages = self.rec_freshness(rec, time.perf_counter() if now is None else now)
        by_slot = {sid: k for k, sid in rec['key_slot'].items() if k in rec['dps']}
        for s in self.team_slots:
            k = by_slot.get(s['id'])
            if k is None:
                continue
            x, y, text = (ta['x'] + s['x1'] + 12, ta['y'] + s['y'], fmt_dps(rec['dps'][k]))
            if k in fresh:
                self.draw_dps_text(x, y, text)
            else:
                self.draw_dps_text(x, y, f'{text} · {ages[k]:.0f}s', STALE_FG)

    def draw_dps_text(self, x, y, text, fg=None):
        size = max(8, min(60, int(self.cfg.get('my_size', 14))))
        fg = fg or self.valid_color('my_fg')
        font = ('Segoe UI', size, 'bold')
        if self.cfg.get('my_bg_on'):
            tid = self.canvas.create_text(x, y, text=text, font=font, fill=fg, anchor='w')
            x0, y0, x1, y1 = self.canvas.bbox(tid)
            rid = self.canvas.create_rectangle(x0 - 5, y0 - 2, x1 + 5, y1 + 2, fill=self.valid_color('my_bg'), outline='')
            self.canvas.tag_lower(rid, tid)
        else:
            self.draw_at(x, y, text, fg, size, 'w')

    def recalibrate(self):
        for k in ('hp', 'qi'):
            r = self.cfg[k]
            if r:
                r.update(calibrate(self.grab(r)))
        self.touch()
        self.status.set('Colours recalibrated.')

    def mark(self, key):
        self.ov.withdraw()
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes('-topmost', True)
        win.attributes('-alpha', 0.3)
        win.configure(bg='black')
        m = self.mon
        win.geometry(f"{m['width']}x{m['height']}+{m['left']}+{m['top']}")
        c = tk.Canvas(win, bg='black', highlightthickness=0, cursor='crosshair')
        c.pack(fill='both', expand=True)
        prompt = {'icon': 'Drag a box around the boss icon. Esc to cancel', 'team_area': 'Drag a box around your teammate list (the names). Esc to cancel', 'dmg_area': 'Drag a box around the Total Damage list (names and numbers). Esc to cancel'}.get(key, f'Drag a box from the left end to the right end of the {key.upper()} bar. Esc to cancel')
        c.create_text(m['width'] // 2, 40, fill='white', font=('Segoe UI', 16), text=prompt)
        st = {'x': 0, 'y': 0, 'rect': None}

        def finish():
            win.destroy()
            self.ov.deiconify()
            make_click_through(self.ov)

        def down(e):
            st['x'], st['y'] = (e.x, e.y)
            st['rect'] = c.create_rectangle(e.x, e.y, e.x, e.y, outline='#00ff66', width=2)

        def move(e):
            if st['rect']:
                c.coords(st['rect'], st['x'], st['y'], e.x, e.y)

        def up(e):
            x0, x1 = sorted((st['x'], e.x))
            y0, y1 = sorted((st['y'], e.y))
            finish()
            if x1 - x0 < 10 or y1 - y0 < 2:
                self.status.set('Area too small.')
                return
            r = {'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0}
            if key in ('hp', 'qi'):
                r.update(calibrate(self.grab(r)))
            elif key == 'icon':
                self.icon_scale = None
            elif key == 'team_area':
                self.team_slots = []
                self.last_team_job = 0.0
            self.cfg[key] = r
            self.touch()
            label = {'icon': 'Icon', 'team_area': 'Team list', 'dmg_area': 'Damage panel'}.get(key, key.upper())
            self.status.set(f'{label} area saved.')
        c.bind('<ButtonPress-1>', down)
        c.bind('<B1-Motion>', move)
        c.bind('<ButtonRelease-1>', up)
        win.bind('<Escape>', lambda e: finish())
        win.focus_force()

    def draw_at(self, cx, cy, text, color, size, anchor='center'):
        font = ('Segoe UI', size, 'bold')
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            self.canvas.create_text(cx + dx, cy + dy, text=text, font=font, fill='black', anchor=anchor)
        self.canvas.create_text(cx, cy, text=text, font=font, fill=color, anchor=anchor)

    def push(self, key, value):
        hist = self.hist.setdefault(key, [])
        hist.append(value)
        del hist[:-5]
        self.last_pct[key] = float(np.median(hist))

    def vote(self, cand, now):
        if cand == self.cand:
            self.cand_n += 1
        else:
            self.cand, self.cand_n, self.cand_t = (cand, 1, now)
        if cand != self.bar_state and self.cand_n >= CONFIRM_TICKS:
            self.bar_state = cand
            self.state_t = self.cand_t
            self.gone_since = self.cand_t if cand == 'gone' else None

    def update_hp(self, now):
        r = self.cfg.get('hp')
        if not r or 'f0' not in r:
            return False
        img = self.grab(r)
        cand, raw, k = bar_cand(img, r, self.cfg['sens'])
        if cand == 'gone' and self.qi_cand not in (None, 'gone'):
            cand = 'shield'
        self.vote(cand, now)
        if cand == self.bar_state:
            if cand == 'fill':
                self.push('hp', raw)
                self.hp_fill_last = self.last_pct['hp']
            elif cand == 'empty' and self.hp_fill_last <= HP_ZERO_MAX:
                self.hist['hp'] = [0.0]
                self.last_pct['hp'] = 0.0
        if self.frame_no % 4 == 0:
            self.prev_imgs['hp'] = preview_image(img, k)
            self.prev_hp.configure(image=self.prev_imgs['hp'], width=PREVIEW_W)
        return True

    def probe_qi(self):
        self.qi_cand = None
        self.qi_data = None
        r = self.cfg.get('qi')
        if not r or 'f0' not in r:
            return
        img = self.grab(r)
        self.qi_cand, raw, k = bar_cand(img, r, self.cfg['sens'])
        self.qi_data = (img, raw, k)

    def update_qi(self, has_hp):
        if self.qi_data is None:
            return
        if has_hp and (self.bar_state not in ('fill', 'empty') or self.cand not in ('fill', 'empty')):
            return
        img, raw, k = self.qi_data
        self.push('qi', raw)
        if self.frame_no % 4 == 0:
            self.prev_imgs['qi'] = preview_image(img, k)
            self.prev_qi.configure(image=self.prev_imgs['qi'], width=PREVIEW_W)

    def tick(self):
        stop = False
        try:
            stop = self.tick_inner()
        except Exception:
            log_error('tick')
        if not stop:
            try:
                self.root.after(INTERVAL_MS, self.tick)
            except Exception:
                pass

    def tick_inner(self):
        now = time.perf_counter()
        self.frame_no += 1
        self.canvas.delete('all')
        if self.poll_tray():
            return True
        try:
            self.probe_qi()
            has_hp = self.update_hp(now)
            self.update_qi(has_hp)
        except Exception:
            has_hp = False
        try:
            self.name_scan(now)
        except Exception:
            log_error('name scan')
        text = self.timer_step(now)
        try:
            self.rec_sample(now)
        except Exception:
            log_error('record')
        finalizing = self.rec is not None and self.tstate == 'done' and (not self.rec['finalized'])
        hide = self.cfg.get('auto_hide', True) and has_hp and (self.bar_state == 'gone') and (self.gone_since is not None) and (now - self.gone_since >= float(self.cfg.get('hide_after', 5.0))) and (not finalizing)
        if hide and (not self.hidden) and (self.tstate == 'done'):
            self.reset_timer(now, require_absent=False)
            text = None
        self.hidden = hide
        parts = []
        for key, color in (('hp', self.cfg['hp_text']), ('qi', self.cfg['qi_text'])):
            r = self.cfg.get(key)
            if not r or key not in self.last_pct:
                self.dtext[key].update(None, color, 0, 0, 0)
                continue
            pct = self.last_pct[key]
            parts.append(f'{key.upper()} {pct:.1f}%')
            if self.show.get() and (not self.hidden) and self.cfg.get(f'show_{key}_pct', True):
                self.dtext[key].update(f'{pct:.1f}%', color, self.cfg['font_size'], r['x'] + r['w'] // 2, r['y'] + r['h'] // 2)
            else:
                self.dtext[key].update(None, color, 0, 0, 0)
        if text and self.show.get() and (not self.hidden):
            regs = [self.cfg[k] for k in ('hp', 'qi') if self.cfg.get(k)]
            if regs:
                cx = regs[0]['x'] + regs[0]['w'] // 2
                cy = max((r['y'] + r['h'] for r in regs)) + self.cfg['font_size'] * 2
            else:
                cx, cy = (self.mon['width'] // 2, 80)
            self.dtext['timer'].update(text, '#ffffff', self.cfg['font_size'] + 6, cx, cy)
        else:
            self.dtext['timer'].update(None, '#ffffff', 0, 0, 0)
        try:
            self.dps_tick(now)
            self.draw_dps(now)
        except Exception:
            log_error('dps')
            self.dps_msg.set('DPS error (see gujaboss_error.log)')
        if (self.rec and self.rec['pending_save']) or any(r['pending_save'] for r in self.pending_recs.values()):
            self.status.set('Finalizing damage…')
        elif parts and now >= self.status_until:
            note = {'shield': '  (shield phase)', 'gone': '  (bar not visible)'}.get(self.bar_state, '') if has_hp else ''
            self.status.set('  |  '.join(parts) + note)
        return False

    def run(self):
        self.root.mainloop()
if __name__ == '__main__':
    App().run()