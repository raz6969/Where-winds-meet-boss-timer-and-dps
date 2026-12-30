import ctypes
import json
import math
import os
import difflib
import queue
import re
import sys
import tempfile
import subprocess
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from tkinter import colorchooser
from collections import Counter, deque
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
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
    import cv2
    try:
        cv2.setNumThreads(1)
    except Exception:
        pass
except Exception:
    cv2 = None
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
SHIELD_ICON_WINDOW = 0.6
SHIELD_STOP_AFTER = 3.0
FILL_LOST_STOP = 20.0
HP_START_LAG = 0.1
TGT_LAG = 1.5
GONE_BACK = 0.3
EDGE_LAG = 0.1
EDGE_STATIC = 1.0
EDGE_SUSTAIN = 3
EDGE_AHEAD = 4.0
EDGE_EXPIRE = 12.0
EDGE_MAX_DROP = 0.1
EDGE_UNDO = 4
TGT_HITS = 6
TGT_THR = 0.42
TGT_REFINE_WINDOW = 8.0
TGT_REFINE_MAX = 2.0
PANEL_LAG = 0.89
PANEL_HOLD = 0.6
PANEL_WINDOW = 8.0
HP_DIP_PANEL = 0.4
HP_DIP_BEGIN = 0.9
HP_DIP_RECOVER = 0.6
HP_DIP_DONE = 2.0
HP_GONE_RESET = 6.0
HP_DIP_WINDOW = 12.0
NAME_HOLD = 3.0
NAME_EVERY = 1.5
NAME_WAIT = 2.0
SAME_MAX = 8.0
NAME_BUF = 20.0
NAME_BACK = 10.0
HP_ZERO_MAX = 10.0
KOFI_URL = 'https://ko-fi.com/gujanig'
VERSION = '2.1'
OCR_DMG_EVERY = 1.0
OCR_TEAM_EVERY = 4.0
OCR_TEAM_IDLE = 10.0
DONE_READ = 4.0
DONE_DELAY = 1.5
FINALIZE_GRACE = 1.5
QUIT_WAIT = 0.5
CLIENT_POLL_EVERY = 0.25
DMG_STALE = 2.5
AMBIG_MARGIN = 0.08
ID_THR = 0.8
STALE_FG = '#8a8a8a'
BAR_FILL = '#5e93bb'
BAR_STALE = '#4a5a68'
BAR_TRACK = '#1c2024'
STATUS_HOLD = 4.0
BOX_KEY = '#010101'
BG = '#111315'
PANEL = '#1b1e22'
GOLD = '#e3cf94'
GOLD_DIM = '#4b5058'
TEXT = '#e6e6e6'
DEFAULT = {'hp': None, 'qi': None, 'sens': 1.0, 'font_size': 8, 'hp_text': '#ff6b6b', 'qi_text': '#bfe9ff', 'icon': None, 'timer_on': True, 'stop_delay': 1.0, 'stop_zero_on': False, 'stop_at_zero': False, 'stop_gone_on': True, 'match_thr': 0.6, 'ocr_on': True, 'dps_open': True, 'dps_on': False, 'team_box_on': False, 'dps_inline': False, 'team_area': None, 'dmg_area': None, 'team_box_pos': None, 'team_size': 18, 'team_fg': '#ffffff', 'team_bg': '#111315', 'team_bg_on': False, 'show_hp_pct': True, 'show_qi_pct': True, 'hide_after': 10.0, 'auto_hide': True, 'auto_hud': True, 'auto_profiles': {}, 'capture_target': None, 'manual_backup': {}, 'layout_pos': {}, 'diamond_confirmed': False, 'diamond_encounters': 0, 'reset_hotkey': 'F10', 'save_hotkey': '', 'line_on': False, 'lines': [{'on': True, 'pct': 50.0, 'color': '#ffffff', 'len': 0, 'h': 4, 'w': 2}], 'hk_ver': 108, 'my_size': 14, 'my_fg': '#e3cf94', 'my_bg': '#000000', 'my_bg_on': False, 'cfg_ver': 2, 'thr_ver': 1101}

LINE_DEFAULT = {'on': True, 'pct': 50.0, 'color': '#ffffff', 'len': 0, 'h': 4, 'w': 2}

def norm_line(d):
    out = dict(LINE_DEFAULT)
    if isinstance(d, dict):
        for k in out:
            if k in d:
                out[k] = d[k]
    try:
        out['pct'] = round(max(0.0, min(100.0, float(out['pct']))), 1)
        out['len'] = max(0, min(600, int(float(out['len']))))
        out['h'] = max(0, min(300, int(float(out['h']))))
        out['w'] = max(1, min(30, int(float(out['w']))))
    except (TypeError, ValueError):
        return dict(LINE_DEFAULT)
    out['on'] = bool(out['on'])
    out['color'] = str(out['color'])
    return out

def load_config():
    cfg = dict(DEFAULT)
    cfg['auto_profiles'] = {}
    cfg['manual_backup'] = {}
    cfg['layout_pos'] = {}
    loaded = None
    for path in (CONFIG, LEGACY_CONFIG):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                continue
            loaded = raw
            cfg.update(loaded)
            break
        except Exception:
            continue
    def _finite(v):
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            return None
        try:
            f = float(v)
        except OverflowError:
            return None
        return f if math.isfinite(f) else None

    for k, dv in DEFAULT.items():
        v = cfg.get(k)
        if isinstance(dv, bool):
            cfg[k] = bool(v) if isinstance(v, (bool, int)) else dv
        elif isinstance(dv, int):
            cfg[k] = v if isinstance(v, int) and not isinstance(v, bool) else dv
        elif isinstance(dv, float):
            f = _finite(v)
            cfg[k] = dv if f is None else f
        elif isinstance(dv, str):
            cfg[k] = v if isinstance(v, str) else dv
        elif isinstance(dv, dict):
            cfg[k] = v if isinstance(v, dict) else {}
    for k in ('hp', 'qi', 'icon', 'team_area', 'dmg_area', 'capture_target'):
        if cfg.get(k) is not None and not isinstance(cfg.get(k), dict):
            cfg[k] = None
    if cfg.get('team_box_pos') is not None:
        p = cfg['team_box_pos']
        if not (isinstance(p, (list, tuple)) and len(p) == 2 and all((_finite(x) is not None for x in p))):
            cfg['team_box_pos'] = None
    if loaded is not None:
        for k in ('hp', 'qi', 'icon', 'team_area', 'dmg_area'):
            if isinstance(cfg.get(k), dict) and 'source' not in cfg[k]:
                cfg[k] = dict(cfg[k], source='manual')
                cfg['manual_backup'][k] = dict(cfg[k])
    if isinstance(cfg.get('capture_target'), dict):
        cfg['capture_target'].pop('hwnd', None)

    def _ver(key, default):
        f = _finite(loaded.get(key, default))
        return default if f is None else f

    if loaded is not None and _ver('cfg_ver', 1) < 2:
        cfg['stop_at_zero'] = False
    if loaded is not None and 'auto_hide' not in loaded:
        cfg['auto_hide'] = not bool(loaded.get('hide_never', False))
    if loaded is not None and _ver('hk_ver', 0) < 108 and (loaded.get('reset_hotkey') == 'F12'):
        cfg['reset_hotkey'] = 'F10'
    cfg['hk_ver'] = 108
    if loaded is not None and _ver('thr_ver', 0) < 1101 and (abs(_ver('match_thr', 0.7) - 0.7) < 1e-06):
        cfg['match_thr'] = 0.6
    cfg['thr_ver'] = 1101
    cfg.pop('hide_never', None)
    cfg['stop_zero_on'] = False
    cfg['stop_at_zero'] = False
    cfg['stop_gone_on'] = True
    cfg['cfg_ver'] = 2
    lines = cfg.get('lines')
    cfg['lines'] = [norm_line(x) for x in lines] if isinstance(lines, list) else [dict(LINE_DEFAULT)]
    return cfg

def wait_parent_exit():
    pid = os.environ.pop('GUJABOSS_RESTART_PID', None)
    if not pid:
        return
    try:
        h = ctypes.windll.kernel32.OpenProcess(1048576, False, int(pid))
        if h:
            ctypes.windll.kernel32.WaitForSingleObject(h, 8000)
            ctypes.windll.kernel32.CloseHandle(h)
    except Exception:
        time.sleep(1.5)

def save_config(cfg):
    tmp_path = None
    try:
        parent = os.path.dirname(os.path.abspath(CONFIG)) or '.'
        os.makedirs(parent, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix='.cfg_', suffix='.tmp', dir=parent)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, CONFIG)
        tmp_path = None
        return True
    except Exception:
        log_error('save config')
        if tmp_path:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return False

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

def hide_own_text(img, r, sens, spans):
    w = img.shape[1]
    out = None
    for a, b in spans:
        a, b = (max(int(a), 0), min(int(b), w))
        if b - a < 2 or a < 8 or b > w - 8:
            continue
        if out is None:
            out = img.copy()
        side = 6
        ref = np.array(r['ref'], dtype=np.uint8)
        band = cut_band(img, r)
        white = (band[:, :, :3].min(axis=2) > 170).mean(axis=0) >= 0.4 * r['f0']
        ok = (col_fraction(band, r['ref'], r['tol'] * sens) >= 0.5 * r['f0']) | white
        left = float(ok[a - side:a].mean()) >= 0.5
        right = float(ok[b:b + side].mean()) >= 0.5 or bool(ok[b])
        if left and right:
            cut = b
        elif left:
            cut = (a + b) // 2
        else:
            cut = a
        out[:, a:cut, :3] = ref
        if cut < b:
            out[:, cut:b] = img[:, min(b + 2, w - 1)][:, None]
    return img if out is None else out

def bar_shaded(img, r, k):
    band = cut_band(img, r)[:, :, :3].astype(np.float32)
    w = band.shape[1]
    if k < 0.2 * w or w - k < max(8, 0.015 * w):
        return False
    part = np.median(band, axis=0) / np.maximum(np.array(r['ref'], dtype=np.float32), 1.0)
    inside, outside = (part[max(k - 14, 0):k - 3], part[min(k + 4, w - 4):k + 16])
    if len(inside) == 0 or len(outside) == 0 or float(outside.mean()) < 0.75 * float(inside.mean()):
        return False
    rest = part[k:]
    red = rest[:, 2] >= 0.6 * rest[:, :2].max(axis=1)
    return bool((red & (rest[:, 2] > 0.2)).mean() >= 0.7)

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

def fill_strength(img, r, sens):
    img = cut_band(img, r)
    raw, k, purity = measure(img, r, sens)
    return (k, purity, img.shape[1])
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
    if cv2 is not None:
        if float(gray.std()) < 0.005:
            return best
        g = np.ascontiguousarray(gray, dtype=np.float32)
        for s, tz, _norm in templates:
            if scales is not None and s not in scales:
                continue
            th, tw = tz.shape
            if th > H or tw > W:
                continue
            res = cv2.matchTemplate(g, tz, cv2.TM_CCOEFF_NORMED)
            _, sc, _, (x, y) = cv2.minMaxLoc(res)
            if not math.isfinite(sc) or sc <= best[0]:
                continue
            if float(g[y:y + th, x:x + tw].std()) < 0.005:
                continue
            best = (float(sc), s)
        return best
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

def has_name(s):
    alpha = [ch for ch in s or '' if ch.isalpha()]
    return len(alpha) >= 2 or any((ord(ch) >= 0x2E80 for ch in alpha))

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
    if a_trunc or b_trunc:
        return difflib.SequenceMatcher(None, a[:n], b[:n]).ratio() if n >= 2 else 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()

def match_unique(sc, exact, thr):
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
    for i, (v, j) in best.items():
        rivals = [sc[r][j] for r in rows if r != i]
        if rivals and v - max(rivals) < AMBIG_MARGIN:
            unsure.add(i)
        else:
            out[i] = j
    return (out, unsure)

_DMG_MULT = {'k': 1000, 'm': 1000000, 'b': 1000000000, '万': 10000, '亿': 100000000, '萬': 10000, '億': 100000000}

def parse_damage(text):
    t = (text or '').strip().replace(' ', '')
    if re.fullmatch('\\d{1,3}(?:[.,]\\d{3})+', t):
        return int(re.sub('[.,]', '', t))
    m = re.fullmatch('(\\d+(?:[.,]\\d+)?)([kKmMbB\\u4e07\\u4ebf\\u842c\\u5104])?', t)
    if not m:
        return None
    try:
        num = Decimal(m.group(1).replace(',', '.'))
    except InvalidOperation:
        return None
    mult = _DMG_MULT.get((m.group(2) or '').lower(), 1)
    return int((num * mult).to_integral_value(rounding=ROUND_HALF_UP))
_HEADER_EXACT = ('totaldamage', '伤害总量', '傷害總量')
_NUM_SPACE_TAIL = re.compile('^(.+)\\s+(\\d[\\d,\\.]*\\s*[kKmMbB\\u4e07\\u4ebf\\u842c\\u5104]?)\\s*$')
_NUM_ELLIPSIS_TAIL = re.compile('^(.*?(?:\\u2026|\\.\\.\\.))(\\d[\\d,\\.]*[kKmMbB\\u4e07\\u4ebf\\u842c\\u5104]?)\\s*$')
_NUM_GLUED_TAIL = re.compile('^(.*?[A-Za-z\\u4e00-\\u9fff\\u2026\\.])(\\d{1,3}(?:,\\d{3})+|\\d+(?:[.,]\\d+)?[kKmMbB\\u4e07\\u4ebf\\u842c\\u5104])\\s*$')

def _is_exact_header(text):
    return re.sub('[\\W_]+', '', (text or '').lower()) in _HEADER_EXACT

def _is_fuzzy_header(text):
    if _is_exact_header(text):
        return True
    parts = [p for p in re.split('\\s+', (text or '').strip()) if p]
    if len(parts) == 2:
        a = re.sub('[\\W_]+', '', parts[0].lower())
        b = re.sub('[\\W_]+', '', parts[1].lower())
        if a and b and difflib.SequenceMatcher(None, a, 'total').ratio() >= 0.8 and difflib.SequenceMatcher(None, b, 'damage').ratio() >= 0.8:
            return True
    k = re.sub('[\\W_]+', '', (text or '').lower())
    return any((difflib.SequenceMatcher(None, k, hk).ratio() >= 0.75 for hk in ('伤害总量', '傷害總量')))

def _split_joined_damage(text):
    t = (text or '').strip()
    for pat in (_NUM_SPACE_TAIL, _NUM_ELLIPSIS_TAIL, _NUM_GLUED_TAIL):
        m = pat.match(t)
        if m:
            name, num_txt = (m.group(1).strip(), m.group(2).strip())
            val = parse_damage(num_txt)
            if val is not None and has_name(name) and (not _is_exact_header(name)):
                return (name, num_txt, val)
    return None

def parse_damage_rows(lines):
    nums, other = ([], [])
    for ln in lines:
        t = ln['text'].strip()
        if not t or _is_exact_header(t):
            continue
        v = parse_damage(t)
        if v is not None:
            nums.append(dict(ln, value=v))
        else:
            other.append(ln)
    rows, used = ([], set())
    for nm in sorted(nums, key=lambda d: d['y0'] + d['y1']):
        yc = (nm['y0'] + nm['y1']) / 2
        best, bd = (None, None)
        for i, n in enumerate(other):
            t = n['text'].strip()
            if i in used or not has_name(t) or n['x0'] >= nm['x0']:
                continue
            h = max(n['y1'] - n['y0'], nm['y1'] - nm['y0'])
            dy = abs((n['y0'] + n['y1']) / 2 - yc)
            if dy > h * 0.9 or (dy > h * 0.45 and _is_fuzzy_header(t)):
                continue
            if bd is None or dy < bd:
                best, bd = (i, dy)
        if best is None:
            continue
        used.add(best)
        raw = other[best]['text'].strip()
        rows.append({'raw': raw, 'key': name_key(raw), 'trunc': raw.endswith(('.', '…')), 'value': nm['value'], 'yc': yc, 'nx0': other[best]['x0'], 'nx1': nm['x1']})
    for i, ln in enumerate(other):
        if i in used:
            continue
        sp = _split_joined_damage(ln['text'])
        if sp is None:
            continue
        raw = sp[0]
        rows.append({'raw': raw, 'key': name_key(raw), 'trunc': raw.endswith(('.', '…')), 'value': sp[2], 'yc': (ln['y0'] + ln['y1']) / 2, 'nx0': ln['x0'], 'nx1': ln['x1']})
    rows.sort(key=lambda r: r['yc'])
    return drop_stray_rows(rows)

def drop_stray_rows(rows):
    if len(rows) < 3:
        return rows
    xs0 = sorted((r['nx0'] for r in rows))
    xs1 = sorted((r['nx1'] for r in rows))
    m0, m1 = (xs0[len(xs0) // 2], xs1[len(xs1) // 2])
    tol = max(10.0, 0.06 * (m1 - m0))
    keep = [r for r in rows if abs(r['nx0'] - m0) <= tol and abs(r['nx1'] - m1) <= tol]
    return keep if len(keep) * 2 > len(rows) else rows

def parse_team_rows(lines):
    rows = []
    for ln in lines:
        t = ln['text'].strip()
        if not has_name(t) or ln['conf'] < 0.45:
            continue
        k = name_key(t)
        if not has_name(k):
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
    st = rec.get('dmg_sample_t')
    ages = {k: ref - t for k, t in rec.get('dmg_t', {}).items()}
    fresh = [k for k, t in rec.get('dmg_t', {}).items() if ref - t <= DMG_STALE and not (st is not None and st <= ref and st > t and t < ref)]
    return (fresh, ages)

def build_fight_data(rec, final, hp_color, qi_color, stale_ref=None):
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
    ref = rec.get('t0', 0.0) + final if stale_ref is None else float(stale_ref)
    fresh, ages = freshness(rec, ref)
    fresh_set = set(fresh)
    stale = {rec['names'].get(k) or k: round(a, 1) for k, a in ages.items() if k not in fresh_set}
    if snapshot and stale:
        team_final = None
        fresh_keys = [k for k in keys if k in fresh_set and last.get(k) is not None]
        for k, m in zip(keys, members):
            if k not in fresh_set:
                m['final'] = None
        team_partial = (
            {'dps': round_dps(sum((last[k] for k in fresh_keys))),
             'players': [m['name'] for k, m in zip(keys, members) if k in fresh_set and last.get(k) is not None]}
            if fresh_keys else None
        )
    else:
        team_final = round_dps(d[-1][1]) if d else None
        team_partial = None if snapshot else rec.get('team_partial')
    notes = ['Mid-fight snapshot, not a confirmed final result'] if snapshot else []
    if stale:
        when = 'snapshot' if snapshot else 'end'
        notes.append('Uncertain: ' + ', '.join((f'{n} last read {a:.1f} s before the {when}' for n, a in stale.items())))
    return {'final': final, 'when': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(rec['wall'])), 't': [x[0] for x in s], 'hp': [x[1] for x in s], 'qi': [x[2] for x in s], 'dt': [x[0] for x in d], 'team': [round_dps(x[1]) for x in d], 'team_final': team_final, 'members': members, 'hp_color': hp_color, 'qi_color': qi_color, 'snapshot': snapshot, 'stale': stale, 'note': '; '.join(notes), 'team_partial': team_partial, 'gaps': sorted({round(float(g), 2) for g in (rec.get('gaps') or ()) if float(g) <= final + 1e-06})}

def write_fight_csv(path, data):
    names = [m['name'] for m in data['members']]
    head = ['Time (s)', 'HP %', 'Qi %', 'Team DPS'] + [f'{n} DPS' for n in names]
    times = sorted(set(data['t']) | set(data['dt']))
    hp, qi = (dict(zip(data['t'], data['hp'])), dict(zip(data['t'], data['qi'])))
    dmap = {t: i for i, t in enumerate(data['dt'])}
    lines = [','.join(('"' + h.replace('"', '""') + '"' for h in head))]
    gaps = sorted(data.get('gaps') or ())
    gi = 0
    last_hp = last_qi = None
    for t in times:
        while gi < len(gaps) and gaps[gi] < t - 1e-09:
            last_hp = last_qi = None
            gi += 1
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
    gaps = data.get('gaps') or ()
    for key, color, label in (('hp', data['hp_color'], 'HP %'), ('qi', data['qi_color'], 'Qi %')):
        pts = []
        prev_t = None
        for t, v in zip(data['t'], data[key]):
            if prev_t is not None and any((prev_t - 1e-09 <= g < t - 1e-09 for g in gaps)):
                pts.append(None)
            pts.append(f1(t, v) if v is not None else None)
            prev_t = t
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
HTML_TEMPLATE = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Gujaboss fight</title>\n<style>\n:root{--bg:#0a0a0a;--card:#121212;--gold:#ffd966;--dim:#b0a070;--line:#2a2a2a;--text:#e8e8e8}\n*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.4 "Segoe UI",system-ui,sans-serif;padding:16px}\nh1{margin:0 0 4px;color:var(--gold);font-size:24px}h2{margin:0 0 8px;color:var(--gold);font-size:16px}\n.sub{color:#d8d8d8;margin-bottom:14px}.card{background:var(--card);border:1px solid #5a4a1a;border-radius:6px;padding:12px;margin-bottom:14px;position:relative}\n.leg{display:flex;flex-wrap:wrap;gap:6px 14px;margin-bottom:8px}.leg span{cursor:pointer;user-select:none;display:inline-flex;align-items:center;gap:6px}\n.leg i{display:inline-block;width:22px;height:4px;border-radius:2px}.leg .off{opacity:.35;text-decoration:line-through}.leg b{color:var(--dim);font-weight:400}\nsvg{width:100%;display:block}text{fill:var(--dim);font-size:12px}\n#tip{position:fixed;pointer-events:none;background:#000d;border:1px solid #5a4a1a;border-radius:4px;padding:6px 8px;font-size:12px;display:none;white-space:nowrap;z-index:9}\n</style></head><body>\n<h1>Gujaboss fight</h1><div class="sub" id="sub"></div>\n<div class="card"><h2>HP % and Qi %</h2><div class="leg" id="leg1"></div><svg id="c1"></svg></div>\n<div class="card"><h2>DPS (damage so far / time)</h2><div class="leg" id="leg2"></div><svg id="c2"></svg></div>\n<div id="tip"></div>\n<script>\nconst D=__DATA__;\nconst PAL=__PAL__;\nconst fm=t=>Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0");\nconst nf=v=>(v===null||v===undefined)?"\\u2014":Math.round(v).toLocaleString("en-US");\ndocument.getElementById("sub").textContent=D.when+"  |  duration "+fm(D.final)+"  |  team DPS "+(D.team_final==null&&D.team_partial?"Partial "+nf(D.team_partial.dps)+" ("+D.team_partial.players.join(", ")+")":nf(D.team_final))+(D.note?"  |  "+D.note:"");\nconst S1=[{n:"HP %",c:D.hp_color,v:D.hp,w:2.2,on:true},{n:"Qi %",c:D.qi_color,v:D.qi,w:2.2,on:true}];\nconst S2=[{n:"Team",c:"#ffffff",v:D.team,w:3.4,on:true,f:D.team_final}].concat(D.members.map((m,i)=>({n:m.name,c:PAL[i%PAL.length],v:m.dps,w:2.2,on:true,f:m.final})));\nconst charts=[{svg:"c1",leg:"leg1",x:D.t,S:S1,fixed:100,fmt:v=>v.toFixed(1)+"%",tick:v=>v+"%"},\n              {svg:"c2",leg:"leg2",x:D.dt,S:S2,fixed:0,fmt:nf,tick:nf}];\nfunction ticks(max){if(max===100)return[0,25,50,75,100];const o=[];const m=Math.pow(10,Math.floor(Math.log10(max)));let st=m;for(const k of [1,2,2.5,5,10]){if(max/(k*m)<=5){st=k*m;break}}for(let v=0;v<=max+1e-9;v+=st)o.push(v);return o}\nfunction ttick(f){for(const s of [5,10,15,30,60,120,300,600,1200,3600])if(f/s<=10){const o=[];for(let t=0;t<=f;t+=s)o.push(t);return o}return[0]}\nfunction draw(ch){\n  const svg=document.getElementById(ch.svg),W=Math.max(svg.parentNode.clientWidth-24,500),H=ch.fixed?280:340;\n  const m={l:70,r:16,t:10,b:28},pw=W-m.l-m.r,ph=H-m.t-m.b;\n  let ymax=ch.fixed;if(!ymax){let mx=0;ch.S.forEach(s=>{if(s.on)s.v.forEach(v=>{if(v>mx)mx=v})});ymax=Math.max(mx*1.08,1)}\n  const X=t=>m.l+Math.min(t/D.final,1)*pw,Y=v=>m.t+ph-(v/ymax)*ph;\n  let h=\'<rect x="\'+m.l+\'" y="\'+m.t+\'" width="\'+pw+\'" height="\'+ph+\'" fill="#121212" stroke="#2a2a2a"/>\';\n  ticks(ymax).forEach(v=>{h+=\'<line x1="\'+m.l+\'" x2="\'+(m.l+pw)+\'" y1="\'+Y(v)+\'" y2="\'+Y(v)+\'" stroke="#2a2a2a"/><text x="\'+(m.l-8)+\'" y="\'+(Y(v)+4)+\'" text-anchor="end">\'+ch.tick(v)+\'</text>\'});\n  ttick(D.final).forEach(t=>{h+=\'<line x1="\'+X(t)+\'" x2="\'+X(t)+\'" y1="\'+m.t+\'" y2="\'+(m.t+ph)+\'" stroke="#1d1d1d"/><text x="\'+X(t)+\'" y="\'+(H-8)+\'" text-anchor="middle">\'+fm(t)+\'</text>\'});\n  for(let i=ch.S.length-1;i>=0;i--){const s=ch.S[i];if(!s.on)continue;let d="",pen=false;\n    s.v.forEach((v,j)=>{if(ch.fixed&&j>0&&(D.gaps||[]).some(g=>ch.x[j-1]-1e-9<=g&&g<ch.x[j]-1e-9))pen=false;if(v===null||v===undefined){pen=false;return}d+=(pen?"L":"M")+X(ch.x[j]).toFixed(1)+" "+Y(v).toFixed(1);pen=true});\n    h+=\'<path d="\'+d+\'" fill="none" stroke="\'+s.c+\'" stroke-width="\'+s.w+\'" stroke-linejoin="round"/>\'}\n  h+=\'<line id="cur_\'+ch.svg+\'" y1="\'+m.t+\'" y2="\'+(m.t+ph)+\'" stroke="#ffd966" stroke-opacity=".5" style="display:none"/>\';\n  svg.setAttribute("viewBox","0 0 "+W+" "+H);svg.setAttribute("height",H);svg.innerHTML=h;\n  svg.onmousemove=e=>{const r=svg.getBoundingClientRect(),x=(e.clientX-r.left)*(W/r.width);\n    if(x<m.l||x>m.l+pw){hide();return}const t=(x-m.l)/pw*D.final;\n    const cur=document.getElementById("cur_"+ch.svg);cur.setAttribute("x1",x);cur.setAttribute("x2",x);cur.style.display="";\n    let tip="<b>"+fm(t)+"</b>";\n    ch.S.forEach(s=>{if(!s.on)return;let bi=-1,bd=1e9;ch.x.forEach((tt,j)=>{const dd=Math.abs(tt-t);if(dd<bd&&s.v[j]!==null&&s.v[j]!==undefined){bd=dd;bi=j}});\n      if(bi>=0)tip+=\'<br><span style="color:\'+s.c+\'">&#9632;</span> \'+s.n+": "+ch.fmt(s.v[bi])});\n    const tp=document.getElementById("tip");tp.innerHTML=tip;tp.style.display="block";tp.style.left=Math.min(e.clientX+14,innerWidth-tp.offsetWidth-8)+"px";tp.style.top=(e.clientY+14)+"px"};\n  svg.onmouseleave=hide;\n}\nfunction hide(){document.getElementById("tip").style.display="none";document.querySelectorAll("line[id^=cur_]").forEach(l=>l.style.display="none")}\nfunction legend(ch){const el=document.getElementById(ch.leg);el.innerHTML="";\n  ch.S.forEach(s=>{const sp=document.createElement("span");if(!s.on)sp.className="off";\n    sp.innerHTML=\'<i style="background:\'+s.c+\'"></i>\'+s.n+(s.f!==undefined?\' <b>\'+nf(s.f)+\'</b>\':\'\');\n    sp.onclick=()=>{s.on=!s.on;legend(ch);draw(ch)};el.appendChild(sp)})}\nfunction all(){charts.forEach(c=>{legend(c);draw(c)})}\naddEventListener("resize",()=>charts.forEach(draw));all();\n</script></body></html>\n'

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

_SKIP_CLASSES = {'Progman', 'WorkerW', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd'}
_NON_GAME_EXES = {'chrome.exe', 'msedge.exe', 'firefox.exe', 'brave.exe', 'opera.exe', 'discord.exe', 'code.exe', 'explorer.exe', 'notepad.exe', 'notepad++.exe', 'wordpad.exe', 'winword.exe', 'obsidian.exe', 'sublime_text.exe', 'wt.exe', 'cmd.exe', 'powershell.exe', 'pwsh.exe', 'vlc.exe', 'mpv.exe', 'obs64.exe', 'mspaint.exe', 'msedgewebview2.exe'}
_NON_GAME_CLASSES = {'Chrome_WidgetWin_1', 'MozillaWindowClass', 'Notepad', 'Notepad++', 'CabinetWClass', 'ApplicationFrameWindow', 'ConsoleWindowClass', 'CASCADIA_HOSTING_WINDOW_CLASS'}
_NON_GAME_STEM_TAGS = ('launcher', 'updater', 'patcher', 'installer', 'setup', 'uninstall', 'crash', 'report', 'helper', 'anticheat')
_GAME_EXE_TAGS = ('wwm', 'wherewindsmeet', 'where_winds_meet')
_GAME_TITLE_TAGS = ('where winds meet', '燕雲十六聲', '燕云十六声')

def region_fits(r, mon):
    if not isinstance(r, dict) or not isinstance(mon, dict):
        return False
    try:
        x, y, w, h = (int(r['x']), int(r['y']), int(r['w']), int(r['h']))
        mw, mh = (int(mon['width']), int(mon['height']))
    except (KeyError, TypeError, ValueError):
        return False
    return w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= mw and y + h <= mh

def hud_scale(frame):
    h, w = frame.shape[:2]
    return min(h, w * 9 / 16)

def hud_rect(frame, left, top, right, bottom):
    h, w = frame.shape[:2]
    x, y = (max(0, round(left)), max(0, round(top)))
    return [x, y, max(0, min(w, round(right)) - x), max(0, min(h, round(bottom)) - y)]

def _in_any_rect(cx, cy, rects):
    for rx, ry, rw, rh in rects:
        if rx <= cx <= rx + rw and ry <= cy <= ry + rh:
            return True
    return False

def _rects_overlap(a, b):
    return not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])

def trim_letterbox(frame):
    h, w = frame.shape[:2]
    if h < 180 or w < 320:
        return (0, 0, w, h)
    dark = frame[:, :, :3].max(axis=2) <= 10
    row_dark = dark.mean(axis=1) >= 0.99
    col_dark = dark.mean(axis=0) >= 0.99
    max_y, max_x = (h // 3, w // 3)
    top = bot = left = right = 0
    while top < max_y and row_dark[top]:
        top += 1
    while bot < max_y and row_dark[h - 1 - bot]:
        bot += 1
    while left < max_x and col_dark[left]:
        left += 1
    while right < max_x and col_dark[w - 1 - right]:
        right += 1
    if abs(top - bot) > max(4, int(0.01 * h)):
        top = bot = 0
    if abs(left - right) > max(4, int(0.01 * w)):
        left = right = 0
    nw, nh = (w - left - right, h - top - bot)
    if nw < max(320, int(0.5 * w)) or nh < max(180, int(0.5 * h)):
        return (0, 0, w, h)
    return (left, top, nw, nh)

def is_game_window(win):
    exe = (win.get('exe') or '').strip().lower()
    cls = (win.get('cls') or '').strip()
    title = (win.get('title') or '').strip().lower()
    if exe in _NON_GAME_EXES or cls in _NON_GAME_CLASSES:
        return False
    stem = os.path.splitext(exe)[0]
    if stem and any((bad in stem for bad in _NON_GAME_STEM_TAGS)):
        return False
    if stem and any((tag in stem for tag in _GAME_EXE_TAGS)):
        return True
    return title in _GAME_TITLE_TAGS

def _valid_client(win, own_pid):
    if not win.get('visible') or win.get('iconic') or win.get('cloaked'):
        return None
    if win.get('pid') == own_pid or win.get('cls') in _SKIP_CLASSES:
        return None
    w, h = (int(win.get('width', 0)), int(win.get('height', 0)))
    if w < 640 or h < 360 or not (1.0 <= w / h <= 4.0):
        return None
    return {'left': int(win['left']), 'top': int(win['top']), 'width': w, 'height': h, 'hwnd': win.get('hwnd'), 'pid': win.get('pid'), 'cls': win.get('cls') or '', 'title': win.get('title') or '', 'exe': (win.get('exe') or '').lower()}

_WIN32_ENUM_CB = None

def _init_win32_api():
    global _WIN32_ENUM_CB
    if os.name != 'nt':
        return (None, None)
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    dwm = getattr(ctypes.windll, 'dwmapi', None)
    if _WIN32_ENUM_CB is None:
        _WIN32_ENUM_CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u32.GetForegroundWindow.argtypes = []
        u32.GetForegroundWindow.restype = wintypes.HWND
        u32.IsWindowVisible.argtypes = [wintypes.HWND]
        u32.IsWindowVisible.restype = wintypes.BOOL
        u32.IsIconic.argtypes = [wintypes.HWND]
        u32.IsIconic.restype = wintypes.BOOL
        u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u32.GetWindowThreadProcessId.restype = wintypes.DWORD
        u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u32.GetClassNameW.restype = ctypes.c_int
        u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u32.GetWindowTextW.restype = ctypes.c_int
        u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.GetWindowLongW.restype = ctypes.c_long
        u32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u32.GetClientRect.restype = wintypes.BOOL
        u32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        u32.ClientToScreen.restype = wintypes.BOOL
        u32.EnumWindows.argtypes = [_WIN32_ENUM_CB, wintypes.LPARAM]
        u32.EnumWindows.restype = wintypes.BOOL
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        k32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.CloseHandle.restype = wintypes.BOOL
        if dwm is not None:
            dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            dwm.DwmGetWindowAttribute.restype = ctypes.c_long
    return (u32, dwm)

def _enum_win32_windows():
    if os.name != 'nt':
        return (None, [])
    from ctypes import wintypes
    u32, dwm = _init_win32_api()
    k32 = ctypes.windll.kernel32
    fg = u32.GetForegroundWindow()
    out = []
    pid_exe = {}

    def get_exe(pid_val):
        if pid_val in pid_exe:
            return pid_exe[pid_val]
        exe = ''
        if pid_val:
            h = k32.OpenProcess(0x1000, False, pid_val)
            if h:
                try:
                    pbuf = ctypes.create_unicode_buffer(512)
                    plen = wintypes.DWORD(512)
                    if k32.QueryFullProcessImageNameW(h, 0, pbuf, ctypes.byref(plen)):
                        exe = os.path.basename(pbuf.value).lower()
                finally:
                    k32.CloseHandle(h)
        pid_exe[pid_val] = exe
        return exe

    def inspect(hwnd):
        if not hwnd or not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd):
            return
        pid = wintypes.DWORD(0)
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        buf = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(hwnd, buf, 64)
        tbuf = ctypes.create_unicode_buffer(256)
        u32.GetWindowTextW(hwnd, tbuf, 256)
        cloaked = ctypes.c_int(0)
        if dwm is not None:
            try:
                dwm.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
            except Exception:
                pass
        rc = wintypes.RECT()
        pt = wintypes.POINT(0, 0)
        if not u32.GetClientRect(hwnd, ctypes.byref(rc)) or not u32.ClientToScreen(hwnd, ctypes.byref(pt)):
            return
        exstyle = int(u32.GetWindowLongW(hwnd, -20))
        out.append({'hwnd': int(hwnd), 'pid': int(pid.value), 'cls': buf.value, 'title': tbuf.value, 'exe': get_exe(int(pid.value)), 'exstyle': exstyle, 'visible': True, 'iconic': False, 'cloaked': int(cloaked.value), 'left': int(pt.x), 'top': int(pt.y), 'width': int(rc.right - rc.left), 'height': int(rc.bottom - rc.top)})

    def cb(hwnd, _lp):
        try:
            inspect(hwnd)
        except Exception:
            pass
        return True

    u32.EnumWindows(_WIN32_ENUM_CB(cb), 0)
    return (int(fg) if fg else None, out)

def _foreground_hwnd():
    if os.name != 'nt':
        return None
    try:
        u32, _dwm = _init_win32_api()
        fg = u32.GetForegroundWindow()
        return int(fg) if fg else None
    except Exception:
        return None

def _target_match_rank(win, target):
    texe = (target.get('exe') or '').strip().lower()
    tcls = (target.get('cls') or '').strip()
    ttitle = (target.get('title') or '').strip().lower()
    if texe and win['exe'] != texe:
        return 0
    if tcls and win['cls'] != tcls:
        return 0
    if not texe and not tcls:
        return 2 if ttitle and win['title'].strip().lower() == ttitle else 0
    if ttitle and win['title'].strip().lower() == ttitle:
        return 2
    return 1

def find_game_client(own_pid, monitors, last_hwnd=None, windows=None, fg_hwnd=None, target=None):
    if windows is None:
        try:
            fg_hwnd, windows = _enum_win32_windows()
        except Exception:
            fg_hwnd, windows = (None, [])
    all_valid = {}
    for w in windows:
        r = _valid_client(w, own_pid)
        if r is not None and r['hwnd'] is not None:
            all_valid[r['hwnd']] = r
    if isinstance(target, dict) and any((target.get(k) for k in ('exe', 'cls', 'title'))):
        matched = {h: (rk, r) for h, r in all_valid.items() for rk in (_target_match_rank(r, target),) if rk > 0}
        if not matched:
            return None
        thwnd = target.get('hwnd')
        if thwnd is not None and thwnd in matched:
            return matched[thwnd][1]
        best_rk = max((rk for rk, _ in matched.values()))
        top = {h: r for h, (rk, r) in matched.items() if rk == best_rk}
        if last_hwnd in top:
            return top[last_hwnd]
        if fg_hwnd in top:
            return top[fg_hwnd]
        return max(top.values(), key=lambda r: r['width'] * r['height'])
    valid = {h: r for h, r in all_valid.items() if is_game_window(r)}
    if fg_hwnd in valid:
        return valid[fg_hwnd]
    if last_hwnd in valid:
        return valid[last_hwnd]
    if valid:
        return max(valid.values(), key=lambda r: r['width'] * r['height'])
    return None

def _obscures_client(w, client, own_pid, c_rect):
    if not w or not w.get('visible') or w.get('iconic') or w.get('cloaked'):
        return False
    if w.get('cls') in _SKIP_CLASSES:
        return False
    if (int(w.get('exstyle', 0)) & 0x80020) == 0x80020:
        return False
    if w.get('hwnd') == client.get('hwnd'):
        return False
    wpid = w.get('pid')
    if wpid == own_pid or (client.get('pid') is not None and wpid == client.get('pid')):
        return False
    ww, wh = (int(w.get('width', 0)), int(w.get('height', 0)))
    if ww <= 0 or wh <= 0:
        return False
    return _rects_overlap(c_rect, (int(w['left']), int(w['top']), ww, wh))

def is_client_obscured(client, fg_hwnd, own_pid, windows=None):
    if not client:
        return False
    if windows is None:
        try:
            fg2, windows = _enum_win32_windows()
            if fg_hwnd is None:
                fg_hwnd = fg2
        except Exception:
            return False
    c_rect = (int(client['left']), int(client['top']), int(client['width']), int(client['height']))
    ch = client.get('hwnd')
    idx = next((i for i, w in enumerate(windows) if w.get('hwnd') == ch), None)
    if idx is not None:
        for w in windows[:idx]:
            if _obscures_client(w, client, own_pid, c_rect):
                return True
    if fg_hwnd and fg_hwnd != ch:
        fg = next((w for w in windows if w.get('hwnd') == fg_hwnd), None)
        if fg is not None and _obscures_client(fg, client, own_pid, c_rect):
            return True
    return False

def has_right_empty_track(frame, box, paired_box=None):
    x, y, w, h = box
    H, W = frame.shape[:2]
    r0 = x + w
    gap = (paired_box[0] + paired_box[2]) - r0 if paired_box is not None else 0
    pad_after = max(10, round(0.020 * w)) + 4
    scan_w = max(8, round(0.35 * w), gap + pad_after if gap >= 2 else 0)
    r_max = min(W, r0 + scan_w)
    if r_max - r0 < 3 or h <= 0 or y < 0 or y + h > H:
        return False
    y0, y1 = (0, h) if h < 3 else row_slice(h)
    a = frame[y + y0:y + y1, r0:r_max, :3].astype(np.float32)
    luma = a[:, :, 2] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 0] * 0.114
    col_med = np.median(luma, axis=0)
    col_std = luma.std(axis=0)
    dark = (col_med < 72.0) & (col_std < 14.0)
    if gap >= 2 and len(dark) >= gap and bool(dark[:gap].all()) and float(np.ptp(col_med[:gap])) <= 20.0:
        return True
    if dark[0]:
        start = 0
    elif len(dark) > 1 and dark[1] and col_med[0] < 90.0 and col_med[0] - col_med[1] < 25.0:
        start = 1
    else:
        return False
    end = start
    while end < len(dark) and dark[end]:
        end += 1
    run = end - start
    min_run = 2 if gap >= 2 else 4
    max_run = gap + 3 if gap >= 2 else max(10, round(0.12 * w))
    if run < min_run or run > max_run or end >= len(col_med):
        return False
    seg = col_med[start:end]
    if float(seg.std()) >= 8.0 or float(np.ptp(seg)) > 20.0:
        return False
    track_luma = float(np.median(seg))
    cap_peak = float(col_med[end:min(len(col_med), end + 3)].max())
    if cap_peak - track_luma < 25.0:
        return False
    a0 = end + max(4, round(0.008 * w))
    a1 = min(len(col_med), end + max(10, round(0.020 * w)))
    if a1 - a0 >= 3 and float(np.median(col_med[a0:a1])) > cap_peak - 15.0:
        return False
    lx0 = max(0, x - 3)
    if x <= lx0:
        return False
    la = frame[y + y0:y + y1, lx0:x, :3].astype(np.float32)
    ll = la[:, :, 2] * 0.299 + la[:, :, 1] * 0.587 + la[:, :, 0] * 0.114
    return float(np.median(ll, axis=0).max()) - track_luma >= 25.0

def hud_bar_strips(mask, scale):
    if cv2 is None:
        return
    def horizontal(mask8, op, fraction):
        return cv2.morphologyEx(mask8, op, np.ones((1, max(3, round(scale * fraction) | 1)), np.uint8))
    mask8 = mask.astype(np.uint8)
    mask8 = horizontal(mask8, cv2.MORPH_OPEN, 0.022)
    mask8 = horizontal(mask8, cv2.MORPH_CLOSE, 0.020)
    mask8 = horizontal(mask8, cv2.MORPH_OPEN, 0.22)
    for y in np.flatnonzero(mask8.any(axis=1)):
        edges = np.flatnonzero(np.diff(np.pad(mask8[y], 1)))
        for x, right in edges.reshape(-1, 2):
            if abs((x + right) / 2 - mask.shape[1] / 2) > max(4, 0.013 * (right - x)):
                mask8[y, x:right] = 0
    stats = cv2.connectedComponentsWithStats(mask8, connectivity=8)[2]
    for x, y, w, h, area in stats[1:].tolist():
        if not (0.27 * scale < w < 1.2 * scale and 2 <= h < 0.045 * scale):
            continue
        if x < 2 or x + w >= mask.shape[1] - 1 or area < 0.75 * w * h:
            continue
        rows = mask8[y:y + h, x:x + w]
        left = int(np.median(np.argmax(rows, axis=1)))
        right = int(np.median(np.argmax(rows[:, ::-1], axis=1)))
        x, w = (x + left, w - left - right)
        if abs(x + w / 2 - mask.shape[1] / 2) > 0.025 * w:
            continue
        if mask[y:y + h, x:x + w].mean() >= 0.78:
            yield (x, y, w, h)

HUD_GAINS = (1.4, 2.0, 2.8)

def hud_locate_bars(frame):
    if cv2 is None or frame is None or frame.size == 0:
        return None
    found = _hud_locate_bars(frame, True)
    if found is not None:
        return found
    height, width = frame.shape[:2]
    half = int(0.25 * min(height, width * 9 / 16))
    quick = frame[:round(0.32 * height):2, max(0, width // 2 - half):width // 2 + half:6, :3].astype(np.int16)
    weak = (quick[:, :, 2] > 50) & (quick[:, :, 2] - quick[:, :, 1] > 17) & (quick[:, :, 2] - quick[:, :, 0] > 15)
    if quick.size == 0 or float(weak.mean(axis=1).max()) < 0.7 or float((weak & (quick[:, :, 2] > 185)).mean(axis=1).max()) >= 0.7:
        return None
    for gain in HUD_GAINS:
        found = _hud_locate_bars(frame, False, gain)
        if found is not None and found[0][3] >= 0.008 * found[0][2]:
            return found
    return None

def _hud_locate_bars(frame, allow_hp_only, gain=1.0):
    height, width = frame.shape[:2]
    if gain != 1.0:
        frame = cv2.convertScaleAbs(frame[:round(0.32 * height), :, :3], alpha=gain)
        top = frame
    else:
        top = frame[:round(0.32 * height), :, :3]
    scale = min(height, width * 9 / 16)
    b, g, r = cv2.split(top.astype(np.int16))
    hp = list(hud_bar_strips((r > 140) & (r - g > 48) & (r - b > 42), scale))
    if not hp:
        return None
    qi = list(hud_bar_strips((b > 145) & (g > 120) & (b - r > 9) & (g - r > 0), scale))
    pairs = []
    for x, y, w, h in hp:
        for u, v, t, k in qi:
            if not 0 <= v - y - h <= max(4, 0.018 * w):
                continue
            tolerance = max(3, round(0.006 * w))
            if max(abs(x - u), abs(x + w - u - t)) > tolerance:
                wide = max(10, round(0.035 * w))
                if not (u <= x + tolerance and u + t >= x + w - tolerance and x - u <= wide and u + t - x - w <= wide):
                    continue
                u, t = (x, w)
            if abs(x + w / 2 - width / 2) > max(2, w * 0.005):
                continue
            hb, qb = ((x, y, w, h), (u, v, t, k))
            if has_right_empty_track(frame, hb, qb) or has_right_empty_track(frame, qb, hb):
                continue
            pairs.append((hb, (x, v, w, k)))
    if len(pairs) > 1 and len(hp) == 1:
        x, y, w, h = hp[0]
        want = y + h + max(3, round(0.0073 * w))
        ranked = sorted(pairs, key=lambda p: abs(p[1][1] - want))
        near = abs(ranked[0][1][1] - want)
        if near <= 1 and abs(ranked[1][1][1] - want) >= near + 2:
            pairs = [ranked[0]]
    if allow_hp_only and not pairs and len(hp) == 1:
        x, y, w, h = hp[0]
        gap = max(3, round(0.0073 * w))
        hb = (x, y, w, h)
        qb = (x, y + h + gap, w, gap)
        if qb[1] + qb[3] < frame.shape[0] and not has_right_empty_track(frame, hb, None):
            pairs.append((hb, qb))
    return pairs[0] if len(pairs) == 1 else None

class BarAcquisition:

    def __init__(self):
        self.proposals = deque(maxlen=5)

    def reset(self):
        self.proposals.clear()

    def observe(self, frame):
        pair = hud_locate_bars(frame)
        self.proposals.append(pair)
        if len(self.proposals) < 5 or pair is None:
            return None
        points = np.asarray([p for p in self.proposals if p is not None])
        center = np.median(points, axis=0)
        agreeing = points[np.max(np.abs(points - center), axis=(1, 2)) <= 3]
        if len(agreeing) >= 4:
            return np.rint(np.median(agreeing, axis=0)).astype(int).tolist()
        return None

def hud_red_mask(bgr):
    a = bgr[:, :, :3].astype(np.float32)
    return np.clip((a[:, :, 2] - np.maximum(a[:, :, 0], a[:, :, 1]) - 20.0) / 110.0, 0.0, 1.0)

def hud_diamond_pattern(d):
    yy, xx = np.indices((d, d))
    dist = np.abs(yy - (d - 1) / 2.0) + np.abs(xx - (d - 1) / 2.0)
    return np.exp(-((dist - 0.433 * d) / max(0.85, d * 0.055)) ** 2).astype(np.float32)

TIP_THR = 0.70

def hud_diamond_tips(lum, d):
    h, w = lum.shape[:2]
    k, a = (max(3, round(0.23 * d)), round(0.2 * d))
    if d < 12 or h < d or w < d:
        return None
    pat = hud_diamond_pattern(d)
    up = cv2.matchTemplate(lum[:h - d + k, a:w - a], pat[:k, a:d - a], cv2.TM_CCOEFF_NORMED)
    dn = cv2.matchTemplate(lum[d - k:, a:w - a], pat[d - k:, a:d - a], cv2.TM_CCOEFF_NORMED)
    return np.nan_to_num(np.minimum(up, dn))

def hud_match_diamond(bgr):
    if cv2 is None or bgr is None or bgr.size == 0:
        return (0.0, None)
    h, w = bgr.shape[:2]
    if min(h, w) < 8:
        return (0.0, None)
    lum = cv2.cvtColor(bgr[:, :, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    contrast = float(lum.std())
    if contrast < 6.0:
        return (0.0, None)
    d_max = min(h, w)
    d_min = max(8, round(d_max * 0.55))
    step = 1 if d_max - d_min <= 24 else 2
    best = (0.0, None)
    for d in range(d_min, d_max + 1, step) if contrast >= 19.0 else ():
        pat = hud_diamond_pattern(d)
        if float(pat.std()) < 0.01:
            continue
        scores = cv2.matchTemplate(lum, pat, cv2.TM_CCOEFF_NORMED)
        _, sc, _, (i, j) = cv2.minMaxLoc(scores)
        if sc > best[0] and float(lum[j:j + d, i:i + d].std()) >= 19.0:
            best = (float(sc), d)
    if best[0] < 0.40:
        for d in range(max(12, d_min), d_max + 1, step):
            tips = hud_diamond_tips(lum, d)
            if tips is not None and float(tips.max()) >= TIP_THR:
                return (float(tips.max()), d)
    return best

def hud_find_icon(frame, bars, red_template=None):
    if cv2 is None or not bars:
        return None
    (x, y, bw, _), (_, qy, _, qh) = bars
    cy = (y + qy + qh) / 2.0
    cx = x - 0.035 * bw
    l, t, w, h = hud_rect(frame, cx - 0.05 * bw, cy - 0.05 * bw, x, cy + 0.05 * bw)
    if min(w, h) < 8:
        return None
    tile = frame[t:t + h, l:l + w, :3]
    lum = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY).astype(np.float32)
    red = hud_red_mask(tile)
    best = None
    for d in range(max(8, round(0.036 * bw)), min(w, h, round(0.077 * bw)) + 1):
        diamond = hud_diamond_pattern(d)
        variants = [('diamond', lum, diamond, 0.40)]
        if red_template is not None:
            variants.append(('red', red, cv2.resize(red_template, (d, d)), 0.63))
        for kind, channel, pattern, threshold in variants:
            if float(pattern.std()) < 0.01:
                continue
            scores = cv2.matchTemplate(channel, pattern, cv2.TM_CCOEFF_NORMED)
            _, score, _, (i, j) = cv2.minMaxLoc(scores)
            if score < threshold or (best and score <= best[0]):
                continue
            if abs(l + i + d / 2.0 - cx) > 0.016 * bw or abs(t + j + d / 2.0 - cy) > 0.014 * bw:
                continue
            if float(channel[j:j + d, i:i + d].std()) < (19.0 if kind == 'diamond' else 0.09):
                continue
            best = (float(score), kind, hud_rect(frame, l + i - 2, t + j - 2, l + i + d + 2, t + j + d + 2))
    if best is None:
        for d in range(max(12, round(0.045 * bw)), min(w, h, round(0.077 * bw)) + 1):
            tips = hud_diamond_tips(lum, d)
            if tips is None:
                continue
            _, score, _, (i, j) = cv2.minMaxLoc(tips)
            if score < TIP_THR or (best and score <= best[0]):
                continue
            if abs(l + i + d / 2.0 - cx) > 0.016 * bw or abs(t + j + d / 2.0 - cy) > 0.014 * bw:
                continue
            best = (float(score), 'diamond', hud_rect(frame, l + i - 2, t + j - 2, l + i + d + 2, t + j + d + 2))
    return {'type': best[1], 'box': best[2]} if best else None

def hud_find_team(frame):
    if cv2 is None or frame is None or frame.size == 0:
        return None
    h, w = frame.shape[:2]
    s = hud_scale(frame)
    left = frame[:, :round(0.45 * w), :3]
    low = left.min(axis=2)
    peak = float(np.percentile(low[::2, ::2], 99.5))
    white = (low > (153 if peak >= 180 else max(60.0, 0.71 * peak))).astype(np.uint8)
    kernel = np.ones((1, max(3, round(0.028 * s) | 1)), np.uint8)
    clean = cv2.morphologyEx(white, cv2.MORPH_OPEN, kernel)
    stats = cv2.connectedComponentsWithStats(clean)[2][1:].tolist()
    lines = sorted(((y, x, width) for x, y, width, height, area in stats if 0.030 * s <= width <= 0.42 * s and 0.002 * s <= height <= 0.016 * s and area > 0.75 * width * height and x < 0.30 * w))
    proposals = {}
    for i, (top, x, _) in enumerate(lines):
        for y, u, _ in lines[i + 1:]:
            step = y - top
            if not 0.028 * s <= step <= 0.093 * s or abs(u - x) > 0.008 * s:
                continue
            group = []
            for row in range(10):
                near = [p for p in lines if abs(p[1] - x) < 0.008 * s and abs(p[0] - top - row * step) < max(2, 0.14 * step)]
                if not near:
                    break
                group.append(near[0])
            if len(group) < 2:
                continue
            pitch = (group[-1][0] - top) / (len(group) - 1)
            max_w = max((p[2] for p in group))
            if not 0.7 <= max_w / pitch < 6.0:
                continue
            right_edge = (x + max(max_w, min(0.42 * s, 4.4 * pitch)) + 0.1 * pitch) if max_w / pitch < 2.2 else (max((p[1] + p[2] for p in group)) + 0.1 * pitch)
            box = hud_rect(frame, x - 0.1 * pitch, top - 0.85 * pitch, right_edge, group[-1][0] + 0.2 * pitch)
            proposals[tuple(group)] = {'box': box, 'rows': len(group), 'pitch': float(pitch), 'bar_ys': [float(p[0] - box[1]) for p in group], 'needs_ocr': len(group) < 3 or max_w / pitch < 2.2}
    if proposals:
        longest = max((p['rows'] for p in proposals.values()))
        top = [p for p in proposals.values() if p['rows'] == longest]
        return top[0] if len(top) == 1 else None
    solo = [(y, x, width) for y, x, width in lines if 0.08 * s <= width <= 0.35 * s and 0.15 * h <= y <= 0.85 * h and x < 0.25 * w]
    if len(solo) == 1:
        y, x, width = solo[0]
        pitch = width / 4.4
        box = hud_rect(frame, x - 0.1 * pitch, y - 0.85 * pitch, x + width + 0.1 * pitch, y + 0.25 * pitch)
        return {'box': box, 'rows': 1, 'pitch': float(pitch), 'bar_ys': [float(y - box[1])], 'needs_ocr': True}
    return None

def hud_damage_geometry(frame, words, team_count=None, excl=()):
    s = hud_scale(frame)
    headers, numbers, name_tokens, other = ([], [], [], [])
    for x0, y0, x1, y1, text, conf in words:
        if conf < 0.55:
            continue
        cx, cy = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        if excl and _in_any_rect(cx, cy, excl):
            continue
        key = re.sub(r'\s', '', text).casefold()
        if any((tag in key for tag in ('totaldamage', '伤害总量', '傷害總量'))):
            headers.append((x0, cy))
            continue
        if parse_damage(text) is not None:
            numbers.append((x1, cy, x0))
            continue
        other.append((x0, y0, x1, y1, cy, text))
    for x0, y0, x1, y1, cy, text in other:
        named = has_name(text)
        if any((abs(ny - cy) <= max(6.0, 0.9 * (y1 - y0)) and x0 < nleft for _nr, ny, nleft in numbers)):
            if named:
                name_tokens.append((x0, cy, x1))
            continue
        if _split_joined_damage(text) is not None:
            name_tokens.append((x0, cy, x1 - 1))
            numbers.append((x1, cy, x1 - 1))
        elif named:
            name_tokens.append((x0, cy, x1))
    if len(headers) != 1:
        return None
    hx, hy = headers[0]

    def has_left_name(row_y, num_left, pitch):
        return any((abs(ny - row_y) <= max(6.0, 0.35 * pitch) and hx - 0.5 * pitch <= nx0 < num_left for nx0, ny, _nx1 in name_tokens))

    candidates = sorted(((y, right, left) for right, y, left in numbers if 0.08 * s < right - hx < 0.39 * s and 0.02 * s < y - hy < 0.56 * s))
    for y0, r, _l0 in candidates:
        step = y0 - hy
        if not 0.024 * s < step < 0.070 * s:
            continue
        rows = [(y, right, left) for y, right, left in candidates if abs(right - r) < 0.013 * s]
        if len(rows) >= 3:
            if team_count and len(rows) == team_count - 1 and len(rows) >= 4:
                pitch = (rows[-1][0] - hy) / team_count
                slots = [round((y - hy) / pitch) for y, _, _ in rows]
                if 0.024 * s < pitch < 0.070 * s and slots[0] == 1 and slots[-1] == team_count and len(set(slots)) == len(rows) and all((abs(y - hy - n * pitch) < 0.20 * pitch for n, (y, _, _) in zip(slots, rows))):
                    return {'rows': team_count, 'geometry_only': True, 'box': hud_rect(frame, min(hx - 0.25 * pitch, r - 5.65 * pitch), hy + 0.48 * pitch, max((v for _, v, _ in rows)) + 0.32 * pitch, rows[-1][0] + 0.5 * pitch)}
            if team_count and len(rows) < team_count:
                continue
            pitch = float(np.median(np.diff([hy] + [y for y, _, _ in rows])))
            if not 0.024 * s < pitch < 0.070 * s or abs(step - pitch) > 0.26 * pitch:
                continue
            if any((abs(y - hy - n * pitch) > 0.35 * pitch for n, (y, _, _) in enumerate(rows, 1))):
                continue
            return {'rows': len(rows), 'box': hud_rect(frame, min(hx - 0.25 * pitch, r - 5.65 * pitch), hy + 0.48 * pitch, max((v for _, v, _ in rows)) + 0.32 * pitch, rows[-1][0] + 0.5 * pitch)}
        if len(rows) == 2:
            if team_count and team_count > 2:
                continue
            pitch = float(np.median(np.diff([hy] + [y for y, _, _ in rows])))
            if not 0.024 * s < pitch < 0.070 * s or abs(step - pitch) > 0.26 * pitch:
                continue
            if any((abs(y - hy - n * pitch) > 0.35 * pitch for n, (y, _, _) in enumerate(rows, 1))):
                continue
            if not all((has_left_name(y, left, pitch) for y, _, left in rows)):
                continue
            return {'rows': 2, 'box': hud_rect(frame, min(hx - 0.25 * pitch, r - 5.65 * pitch), hy + 0.48 * pitch, max((v for _, v, _ in rows)) + 0.32 * pitch, rows[-1][0] + 0.5 * pitch)}
        if len(rows) == 1:
            if team_count is not None and team_count != 1:
                continue
            pitch = step
            if not has_left_name(rows[0][0], rows[0][2], pitch):
                continue
            return {'rows': 1, 'box': hud_rect(frame, min(hx - 0.25 * pitch, r - 5.65 * pitch), hy + 0.48 * pitch, rows[0][1] + 0.32 * pitch, rows[0][0] + 0.5 * pitch)}
    if cv2 is not None and team_count and 1 <= team_count <= 10:
        x, y, w, h = hud_rect(frame, hx + 0.115 * s, hy + 0.016 * s, hx + 0.34 * s, hy + 0.56 * s)
        region = frame[y:y + h, x:x + w, :3]
        if region.size == 0:
            return None
        mask = (region.min(axis=2) > 92).astype(np.uint8)
        comps = cv2.connectedComponentsWithStats(mask)[2][1:].tolist()
        markers = []
        for i, j, gw, gh, _ in comps:
            if not (0.007 * s <= gw <= 0.023 * s and 0.009 * s <= gh <= 0.024 * s):
                continue
            if excl and _in_any_rect(x + i + gw / 2.0, y + j + gh / 2.0, excl):
                continue
            markers.append((x + i + gw, y + j + gh / 2.0, x + i))
        solutions = []
        for right, last, mleft in markers:
            pitch = (last - hy) / team_count
            if not 0.026 * s <= pitch <= 0.062 * s or not 3.5 * pitch < right - hx < 6.6 * pitch:
                continue
            if not all((any((abs(rx - right) < 0.13 * pitch and abs(ry - hy - n * pitch) < 0.16 * pitch for rx, ry, _ in markers)) for n in range(1, team_count + 1))):
                continue
            if team_count in (1, 2):
                if sum((1 for n in range(1, team_count + 1) if has_left_name(hy + n * pitch, mleft, pitch))) < team_count:
                    continue
            solutions.append(hud_rect(frame, min(hx - 0.25 * pitch, right - 5.65 * pitch), hy + 0.48 * pitch, right + 0.32 * pitch, last + 0.5 * pitch))
        if len(solutions) == 1:
            return {'rows': team_count, 'box': solutions[0], 'geometry_only': True}
    return None

def icon_preview_photo(arr_rgb, size=36):
    im = Image.fromarray(np.ascontiguousarray(arr_rgb, dtype=np.uint8)).resize((size, size), Image.BILINEAR)
    return tk.PhotoImage(data=b'P6 %d %d 255\n' % (size, size) + im.tobytes())

class HudWorker(threading.Thread):

    def __init__(self, get_state, out_q):
        super().__init__(daemon=True)
        self.get_state = get_state
        self.out = out_q
        self.wake_ev = threading.Event()
        self.stop_ev = threading.Event()
        self._reset = False
        self.bar_acq = BarAcquisition()
        self.icon_hist = deque(maxlen=5)
        self.team_hist = deque(maxlen=5)

    def wake(self, reset=False):
        if reset:
            self._reset = True
        self.wake_ev.set()

    def stop(self):
        self.stop_ev.set()
        self.wake_ev.set()

    def _put(self, kind, data):
        try:
            self.out.put_nowait((kind, data))
        except queue.Full:
            try:
                self.out.get_nowait()
                self.out.put_nowait((kind, data))
            except Exception:
                pass

    def _stable(self, hist, field, scale):
        items = list(hist)
        tol = max(4, 0.01 * scale)
        for cur in reversed(items[-2:]):
            if not cur:
                continue
            close = [i for i in items if i and i[field] == cur[field] and max((abs(a - b) for a, b in zip(i['box'], cur['box']))) <= tol]
            if len(close) >= 3:
                return cur
        return None

    def process_frame(self, frame, st):
        ox, oy, aw, ah = trim_letterbox(frame)
        active = frame[oy:oy + ah, ox:ox + aw]
        s = hud_scale(active)
        need = st['need']
        gen = st.get('gen')
        res = (frame.shape[1], frame.shape[0])
        mon = st.get('mon')
        mon_t = (int(mon['left']), int(mon['top']), int(mon['width']), int(mon['height'])) if isinstance(mon, dict) else None
        excl_client = st.get('excl') or ()
        excl_active = tuple((ex - ox, ey - oy, ew, eh) for ex, ey, ew, eh in excl_client)
        bars_active = None
        bars_auto = st.get('bars_auto') or (False, False)
        want_bars = 'hp' in need or 'qi' in need
        reval_bars = bool(not want_bars and st.get('bars') and any(bars_auto) and st.get('idle'))
        if (want_bars or reval_bars) and not st.get('bar_ov_overlap'):
            locked = self.bar_acq.observe(active)
            last_prop = self.bar_acq.proposals[-1] if self.bar_acq.proposals else None
            if locked is not None:
                bars_active = [tuple(locked[0]), tuple(locked[1])]
                hb = [locked[0][0] + ox, locked[0][1] + oy, locked[0][2], locked[0][3]]
                qb = [locked[1][0] + ox, locked[1][1] + oy, locked[1][2], locked[1][3]]
                payload = {'hp': hb, 'qi': qb, 'hp_img': frame[hb[1]:hb[1] + hb[3], hb[0]:hb[0] + hb[2]].copy(), 'qi_img': frame[qb[1]:qb[1] + qb[3], qb[0]:qb[0] + qb[2]].copy(), 'res': res, 'mon': mon_t, 'gen': gen}
                if want_bars:
                    self._put('bars', payload)
                else:
                    cur_hb, cur_qb = st['bars']
                    tol = max(4, round(0.01 * s))
                    shifted = (bars_auto[0] and max((abs(a - b) for a, b in zip(hb, cur_hb))) > tol) or (bars_auto[1] and max((abs(a - b) for a, b in zip(qb, cur_qb))) > tol)
                    if shifted:
                        payload['reval'] = True
                        self._put('bars', payload)
                        self.bar_acq.reset()
                        self.icon_hist.clear()
            elif last_prop is not None:
                bars_active = last_prop
        if bars_active is None and st.get('bars'):
            hb, qb = st['bars']
            bars_active = ((hb[0] - ox, hb[1] - oy, hb[2], hb[3]), (qb[0] - ox, qb[1] - oy, qb[2], qb[3]))
        if 'icon' not in need:
            self.icon_hist.clear()
        elif bars_active is not None:
            ic = hud_find_icon(active, bars_active, st.get('template_red'))
            self.icon_hist.append(ic)
            st_ic = self._stable(self.icon_hist, 'type', s)
            if st_ic is not None:
                bx, by, bw, bh = st_ic['box']
                self._put('icon', {'type': st_ic['type'], 'box': [bx + ox, by + oy, bw, bh], 'res': res, 'mon': mon_t, 'gen': gen})
        if 'team_area' in need:
            tm = hud_find_team(active)
            self.team_hist.append(tm)
            if tm is not None:
                bx, by, bw, bh = tm['box']
                box = [bx + ox, by + oy, bw, bh]
                stable3 = self._stable(self.team_hist, 'rows', s) is not None
                crop = frame[box[1]:box[1] + box[3], box[0]:box[0] + box[2]].copy()
                if crop.size:
                    self._put('team_prop', {'box': box, 'rows': tm['rows'], 'pitch': tm['pitch'], 'bar_ys': tm['bar_ys'], 'needs_ocr': tm['needs_ocr'], 'stable3': stable3, 'crop': crop, 'scale': s, 'excl': excl_client, 'res': res, 'mon': mon_t, 'gen': gen})
        else:
            self.team_hist.clear()
        if 'dmg_area' in need and st.get('ocr_ready'):
            px, py = (max(0, aw - round(0.463 * s)), round(0.07 * s))
            patch = active[py:min(ah, round(0.613 * s)), px:, :3].copy()
            if patch.size:
                self._put('dmg_patch', {'patch': patch, 'frame': active.copy(), 'ox': ox, 'oy': oy, 'px': px, 'py': py, 'scale': s, 'team_count': st.get('team_count'), 'excl': excl_active, 'res': res, 'mon': mon_t, 'gen': gen})

    def run(self):
        if cv2 is None:
            return
        sct = None
        try:
            sct = mss.mss()
            while not self.stop_ev.is_set():
                if self._reset:
                    self._reset = False
                    self.bar_acq.reset()
                    self.icon_hist.clear()
                    self.team_hist.clear()
                self.wake_ev.clear()
                st = self.get_state()
                if self.stop_ev.is_set():
                    break
                if not st or st.get('paused'):
                    self.wake_ev.wait()
                    continue
                periodic = bool(not st['need'] and st.get('bars') and any(st.get('bars_auto') or ()) and st.get('idle') and not st.get('bar_ov_overlap'))
                if not st['need'] and not periodic:
                    self.wake_ev.wait()
                    continue
                mon = st.get('mon')
                if not mon or mon['width'] < 320 or mon['height'] < 180:
                    self.wake_ev.wait(0.30)
                    continue
                try:
                    frame = np.array(sct.grab(mon))[:, :, :3]
                except Exception:
                    self.wake_ev.wait(0.30)
                    continue
                try:
                    self.process_frame(frame, st)
                except Exception:
                    log_error('hud_worker')
                busy = st['need'] or any((p is not None for p in self.bar_acq.proposals))
                self.wake_ev.wait(0.30 if busy else 2.0)
        except Exception:
            log_error('hud worker')
        finally:
            if sct is not None:
                try:
                    sct.close()
                except Exception:
                    pass

def clamp_widget_center(cx, cy, w, h, mon):
    mw, mh = (int(mon['width']), int(mon['height']))
    hw, hh = (int(w) // 2, int(h) // 2)
    cx = min(max(int(cx), hw), max(hw, mw - (int(w) - hw)))
    cy = min(max(int(cy), hh), max(hh, mh - (int(h) - hh)))
    return (cx, cy)

def clamp_box_origin(x, y, w, h, mon):
    left, top = (int(mon['left']), int(mon['top']))
    mw, mh = (int(mon['width']), int(mon['height']))
    x = min(max(int(x), left), max(left, left + mw - int(w)))
    y = min(max(int(y), top), max(top, top + mh - int(h)))
    return (x, y)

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
        m = self.app.mon
        res = f"{int(m['width'])}x{int(m['height'])}"
        lp = self.app.cfg.get('layout_pos')
        lpos = lp.get(res) if isinstance(lp, dict) else None
        if self.drag is not None:
            cx, cy = (self.cx, self.cy)
        else:
            cx, cy = (int(dx), int(dy))
            for cand in (lpos.get('pos_' + self.key) if isinstance(lpos, dict) else None, self.app.cfg.get('pos_' + self.key)):
                if isinstance(cand, (list, tuple)) and len(cand) == 2:
                    try:
                        cx, cy = (int(cand[0]), int(cand[1]))
                        break
                    except (TypeError, ValueError):
                        pass
        cx, cy = clamp_widget_center(cx, cy, w, h, m)
        self.cx, self.cy, self.w, self.h = (cx, cy, w, h)
        sig = (text, color, size, w, h, cx, cy, m['left'], m['top'])
        if sig != self.sig:
            self.cv.configure(width=w, height=h)
            self.cv.delete('all')
            for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                self.cv.create_text(w // 2 + ox, h // 2 + oy, text=text, font=font, fill='black')
            self.cv.create_text(w // 2, h // 2, text=text, font=font, fill=color)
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
        self.cx, self.cy = clamp_widget_center(e.x_root - m['left'] - self.drag[0], e.y_root - m['top'] - self.drag[1], self.w, self.h, m)
        self.win.geometry(f"+{m['left'] + self.cx - self.w // 2}+{m['top'] + self.cy - self.h // 2}")

    def release(self, e):
        if self.drag is not None:
            m = self.app.mon
            pos = [int(self.cx), int(self.cy)]
            if m:
                res = f"{int(m['width'])}x{int(m['height'])}"
                lp = self.app.cfg.get('layout_pos')
                if not isinstance(lp, dict):
                    lp = self.app.cfg['layout_pos'] = {}
                lp.setdefault(res, {})['pos_' + self.key] = list(pos)
            self.app.setv('pos_' + self.key, pos)
        self.drag = None
        self.sig = None

class App:
    template_base = None
    template_red = None
    template_pil = None
    diamond_encounters = 0
    diamond_confirmed = False
    diamond_in_enc = False
    diamond_miss_since = None
    last_game_hwnd = None
    last_client_check = 0.0
    client_found = True
    client_paused = False
    client_pause_reason = ''
    profile_pending = False
    pause_revalidate = False
    resume_at = None
    pct_stale = None
    icon_gen = 0
    hud_gen = 0
    last_fg_hwnd = None
    dmg_short_reads = 0
    hud_worker = None
    hud_q = None
    hud_state = None
    hud_team_ocr = None
    hud_dmg_ocr = None
    hud_team_count = None
    hud_team_job_t = 0.0
    hud_dmg_job_t = 0.0
    hud_reval = None
    icon_prev_exp = None
    icon_prev_live = None

    def __init__(self):
        self.cfg = load_config()
        self.sct = mss.mss()
        m1 = self.sct.monitors[1] if len(self.sct.monitors) > 1 else self.sct.monitors[0]
        self.mon = {'left': int(m1['left']), 'top': int(m1['top']), 'width': int(m1['width']), 'height': int(m1['height'])}
        self.diamond_confirmed = bool(self.cfg.get('diamond_confirmed', False))
        self.diamond_encounters = int(self.cfg.get('diamond_encounters', 0))
        self.hud_q = queue.Queue(maxsize=16)
        self.hud_reval = set()
        self.frame_no = 0
        self.prev_imgs = {}
        self.hist = {}
        self.last_pct = {}
        self.save_job = None
        self.templates = []
        self.icon_scale = None
        self.icon_hits = 0
        self.icon_matched = False
        self.hp_start_t = None
        self.panel_t = None
        self.panel_hist = []
        self.panel_cand = None
        self.hpt_pts = []
        self.hpt_base = None
        self.hpt_first = None
        self.hpt_n = 0
        self.hpt_t2 = None
        self.name_t = -99.0
        self.name_text = ''
        self.name_last_job = 0.0
        self.name_buf = []
        self.name_onset = None
        self.name_miss_since = None
        self.icon_first = 0.0
        self.tgt_hits = 0
        self.tgt_first = 0.0
        self.stop_reason = ''
        self.stop_gap = 0.0
        self.edge_hist = []
        self.edge_base = None
        self.edge_t = None
        self.edge_cnt = 0
        self.edge_first = None
        self.log_edge_t0 = None
        self.tgt_tpl = (None, [])
        self.tgt_done = True
        self.start_src = ''
        self.log_hp_t0 = None
        self.log_tgt_t0 = None
        self.icon_gone_since = None
        self.need_absent = False
        self.tstate = 'idle'
        self.t0 = 0.0
        self.final = 0.0
        self.hp_seen = False
        self.fill_last = 0.0
        self.nofill_since = None
        self.zero_since = None
        self.icon_last = 0.0
        self.hp_fill_last = 100.0
        self.hp_k_last = 0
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
        self.qi_zero_n = 0
        self.hp_now = None
        self.hp_shaded = False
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
        self.line_win = None
        self.line_ui = []
        self._line_lock = False
        self.client_found = True
        self.client_paused = False
        self.client_pause_reason = ''
        self.profile_pending = False
        self.pause_revalidate = False
        self.resume_at = None
        self.pct_stale = set()
        self.icon_gen = 0
        self.hud_gen = 0
        self.last_fg_hwnd = None
        self.dmg_short_reads = 0
        cv2_disabled_auto = False
        if cv2 is None and self.cfg.get('auto_hud', True):
            self.cfg['auto_hud'] = False
            cv2_disabled_auto = True
        if self.can_switch_client():
            try:
                fg_h, wins = _enum_win32_windows()
            except Exception:
                fg_h, wins = (None, [])
            client = find_game_client(os.getpid(), self.sct.monitors, windows=wins, fg_hwnd=fg_h, target=self.cfg.get('capture_target'))
            if client is not None:
                self.mon = {'left': client['left'], 'top': client['top'], 'width': client['width'], 'height': client['height']}
                self.last_game_hwnd = client.get('hwnd')
                if is_client_obscured(client, fg_h, os.getpid(), windows=wins):
                    self.client_paused = True
                    self.client_pause_reason = 'Game window obscured (paused)'
            else:
                self.client_found = False
                self.client_paused = True
                self.client_pause_reason = 'Waiting for game window'
                self.profile_pending = True
            self.last_client_check = time.perf_counter()
        self.load_templates()
        self.root = tk.Tk()
        self.root.title(f'Gujaboss {VERSION}')
        try:
            self.root.iconbitmap(ICON)
        except Exception:
            pass
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', False)
        self.root.configure(bg=GOLD)
        self.root.geometry('+40+40')
        if cv2_disabled_auto:
            init_status = 'Auto-detect needs OpenCV (cv2). Use Mark buttons for manual setup.'
        elif self.client_paused and self.client_pause_reason:
            init_status = self.client_pause_reason
        elif self.all_enabled_manual():
            init_status = 'All regions are manual. Click Use auto (all) to use auto-detect.'
        elif self.cfg.get('auto_hud', True):
            init_status = 'Waiting for clear boss bars'
        else:
            init_status = 'Mark the HP and Qi bars.'
        self.status = tk.StringVar(value=init_status)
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
        self.auto_hud = tk.BooleanVar(value=bool(self.cfg.get('auto_hud', True)))
        self.chk(left, 'Auto-detect HUD', self.auto_hud, self.on_auto_hud_toggle)
        self.btn(left, 'Auto capture (all)', self.auto_capture_all)
        hrow1 = tk.Frame(left, bg=BG)
        hrow1.pack(fill='x')
        b_redet = self.btn(hrow1, 'Re-detect HUD', self.redetect_hud)
        b_redet.configure(width=11, padx=4)
        b_redet.pack_configure(side='left', fill='x', expand=True, padx=(0, 2))
        b_win = self.btn(hrow1, 'Select window', self.select_window)
        b_win.configure(width=11, padx=4)
        b_win.pack_configure(side='left', fill='x', expand=True, padx=(2, 0))
        hrow2 = tk.Frame(left, bg=BG)
        hrow2.pack(fill='x')
        b_auto = self.btn(hrow2, 'Use auto (all)', self.use_auto_detection)
        b_auto.configure(width=11, padx=4)
        b_auto.pack_configure(side='left', fill='x', expand=True, padx=(0, 2))
        b_rest = self.btn(hrow2, 'Restore manual', self.restore_manual_regions)
        b_rest.configure(width=11, padx=4)
        b_rest.pack_configure(side='left', fill='x', expand=True, padx=(2, 0))
        b_hp = self.btn(left, 'Mark HP bar', lambda: self.mark('hp'))
        b_hp.bind('<Button-3>', lambda _e: self.use_auto_detection(['hp']))
        b_qi = self.btn(left, 'Mark Qi bar', lambda: self.mark('qi'))
        b_qi.bind('<Button-3>', lambda _e: self.use_auto_detection(['qi']))
        self.btn(left, 'Recalibrate colours', self.recalibrate)
        c_ov = self.chk(left, 'Show overlay', self.show)
        c_ov.bind('<Button-3>', lambda _e: self.reset_overlay_positions())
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
        self.line_on = tk.BooleanVar(value=bool(self.cfg['line_on']))
        self.chk(left, 'Show lines', self.line_on, lambda: self.setv('line_on', bool(self.line_on.get())))
        self.btn(left, 'HP threshold', self.open_line_win)
        self.ocr_on = tk.BooleanVar(value=bool(self.cfg.get('ocr_on', True)))
        self.chk(left, 'Text reader', self.ocr_on, self.on_ocr_toggle)
        tf = tk.LabelFrame(right, text=' Timer ', bg=BG, fg=GOLD, bd=0, highlightthickness=1, highlightbackground=GOLD_DIM, font=('Segoe UI', 9, 'bold'), padx=8, pady=6)
        tf.pack(fill='x')
        self.timer_on = tk.BooleanVar(value=bool(self.cfg['timer_on']))
        self.chk(tf, 'Enable timer', self.timer_on, self.on_timer_toggle)
        b_ic = self.btn(tf, 'Mark icon area', lambda: self.mark('icon'))
        b_ic.bind('<Button-3>', lambda _e: self.use_auto_detection(['icon']))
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
        ip = tk.Frame(tf, bg=BG)
        ip.pack(pady=(2, 2))
        blank = icon_preview_photo(np.full((36, 36, 3), 22, dtype=np.uint8), 36)
        self.prev_imgs['icon_exp'] = blank
        self.prev_imgs['icon_live'] = blank
        for side_lbl, attr in (('Expected', 'icon_prev_exp'), ('Live', 'icon_prev_live')):
            col = tk.Frame(ip, bg=BG)
            col.pack(side='left', padx=6)
            tk.Label(col, text=side_lbl, bg=BG, fg=GOLD_DIM, font=('Segoe UI', 8)).pack()
            lbl = tk.Label(col, image=blank, bg=PANEL, width=36, height=36)
            lbl.pack()
            setattr(self, attr, lbl)
        self.update_icon_preview()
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
        self.dps_inline = tk.BooleanVar(value=bool(self.cfg.get('dps_inline', False)))
        c_inl = self.chk(dinner, 'Show DPS beside names', self.dps_inline, lambda: self.setv('dps_inline', bool(self.dps_inline.get())))
        self.box_preview = tk.BooleanVar(value=False)
        c_show = self.chk(dinner, 'Show', self.box_preview)
        if not self.ocr_enabled:
            for c in (c_dps, c_team, c_inl, c_show):
                c.configure(state='disabled', disabledforeground='#6b6b6b')
        drow = tk.Frame(dinner, bg=BG)
        drow.pack(fill='x')
        b1 = self.btn(drow, 'Mark team list area', lambda: self.mark('team_area'))
        b1.pack_configure(side='left', fill='x', expand=True, padx=(0, 3))
        b1.bind('<Button-3>', lambda _e: self.use_auto_detection(['team_area']))
        b2 = self.btn(drow, 'Mark damage panel area', lambda: self.mark('dmg_area'))
        b2.pack_configure(side='left', fill='x', expand=True, padx=(3, 0))
        b2.bind('<Button-3>', lambda _e: self.use_auto_detection(['dmg_area']))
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
        if not self.profile_pending:
            self.restore_auto_profile(self.mon['width'], self.mon['height'])
        if isinstance(self.cfg.get('hp'), dict):
            self.ensure_icon_templates(round(0.055 * self.cfg['hp']['w']))
        if isinstance(self.cfg.get('icon'), dict):
            self.ensure_icon_templates(max(self.cfg['icon']['w'], self.cfg['icon']['h']) - 4)
        self.hud_update_state()
        if cv2 is not None:
            self.hud_worker = HudWorker(lambda: self.hud_state, self.hud_q)
            self.hud_worker.start()
        self.center_window()
        self.tick()
        self.hk_poll()

    def center_window(self):
        try:
            self.root.update_idletasks()
            w, h = (self.root.winfo_reqwidth(), self.root.winfo_reqheight())
            sw, sh = (self.root.winfo_screenwidth(), self.root.winfo_screenheight())
            self.root.geometry(f'+{max((sw - w) // 2, 0)}+{max((sh - h) // 2, 0)}')
        except Exception:
            pass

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
        self.root.attributes('-topmost', False)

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
            self.root.attributes('-topmost', False)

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
        self.root.attributes('-topmost', False)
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

    def line_color_ok(self, c):
        try:
            self.root.winfo_rgb(c)
            return c
        except Exception:
            return LINE_DEFAULT['color']

    def set_line(self, i, key, val):
        self.cfg['lines'][i][key] = val
        self.touch()

    def pick_line_color(self, i, btn):
        try:
            rgb, hx = colorchooser.askcolor(color=self.line_color_ok(self.cfg['lines'][i]['color']), parent=self.line_win or self.root, title='Choose line colour')
        except Exception:
            return
        if not hx:
            return
        self.set_line(i, 'color', hx)
        self.paint_swatch(btn, hx)

    def set_line_pct(self, i, value, src):
        if self._line_lock or i >= len(self.line_ui) or 'pct_var' not in self.line_ui[i]:
            return
        ui = self.line_ui[i]
        try:
            v = max(0.0, min(100.0, float(value)))
        except ValueError:
            if src == 'entry':
                ui['pct_var'].set(f"{self.cfg['lines'][i]['pct']:.1f}")
            return
        v = round(v, 1)
        self._line_lock = True
        try:
            self.set_line(i, 'pct', v)
            if src != 'scale':
                ui['scale'].set(v)
            if src != 'entry' or float(ui['pct_var'].get() or 0) != v:
                ui['pct_var'].set(f'{v:.1f}')
        finally:
            self._line_lock = False

    def add_line(self):
        self.cfg['lines'].append(dict(LINE_DEFAULT))
        self.touch()
        if self.line_win is not None:
            self.build_line_box(len(self.cfg['lines']) - 1)
            self.fit_line_win(True)

    def remove_line(self, i):
        if not 0 <= i < len(self.cfg['lines']):
            return
        del self.cfg['lines'][i]
        self.touch()
        if self.line_win is not None:
            self.rebuild_line_boxes()

    def rebuild_line_boxes(self):
        pos = self.line_canvas.yview()[0]
        for ch in self.line_inner.winfo_children():
            ch.destroy()
        self.line_ui = []
        for j in range(len(self.cfg['lines'])):
            self.build_line_box(j)
        self.fit_line_win()
        self.line_canvas.yview_moveto(pos)

    def build_line_box(self, i):
        cfgl = self.cfg['lines'][i]
        box = tk.LabelFrame(self.line_inner, text=f' Line {i + 1} ', bg=BG, fg=GOLD, bd=0, highlightthickness=1, highlightbackground=GOLD_DIM, font=('Segoe UI', 9, 'bold'), padx=8, pady=6)
        box.pack(fill='x', pady=(0, 8), padx=(0, 4))
        ui = {'box': box}
        self.line_ui.append(ui)
        on = tk.BooleanVar(value=bool(cfgl['on']))
        ui['on'] = on
        head = tk.Frame(box, bg=BG)
        head.pack(fill='x')
        self.chk(head, 'Show this line', on, lambda i=i, v=on: self.set_line(i, 'on', bool(v.get()))).pack_configure(side='left', fill='none')
        tk.Button(head, text='\u2715 Delete line', command=lambda i=i: self.remove_line(i), bg=PANEL, fg=GOLD, activebackground=GOLD, activeforeground=BG, bd=0, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, cursor='hand2', font=('Segoe UI', 8, 'bold'), padx=6, pady=1).pack(side='right')
        tk.Label(box, text='HP %', bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack(anchor='w', pady=(4, 0))
        row = tk.Frame(box, bg=BG)
        row.pack(fill='x')
        ui['scale'] = tk.Scale(row, from_=0, to=100, resolution=0.1, orient='horizontal', length=200, showvalue=False, bg=BG, fg=TEXT, troughcolor=PANEL, activebackground=GOLD, highlightthickness=0, bd=0, sliderrelief='flat', command=lambda v, i=i: self.set_line_pct(i, v, 'scale'))
        ui['scale'].set(float(cfgl['pct']))
        ui['scale'].pack(side='left')
        ui['pct_var'] = tk.StringVar(value=f"{float(cfgl['pct']):.1f}")
        ent = tk.Entry(row, textvariable=ui['pct_var'], width=6, bg=PANEL, fg=GOLD, insertbackground=GOLD, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, font=('Segoe UI', 9))
        ent.pack(side='left', padx=(8, 2))
        tk.Label(row, text='%', bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack(side='left')
        ent.bind('<Return>', lambda e, i=i: self.set_line_pct(i, self.line_ui[i]['pct_var'].get(), 'entry'))
        ent.bind('<FocusOut>', lambda e, i=i: self.set_line_pct(i, self.line_ui[i]['pct_var'].get(), 'entry'))
        crow = tk.Frame(box, bg=BG)
        crow.pack(fill='x', pady=(6, 0))
        tk.Label(crow, text='Colour', bg=BG, fg=TEXT, font=('Segoe UI', 9), width=16, anchor='w').pack(side='left')
        sw = tk.Button(crow, text='Pick', bd=0, relief='flat', cursor='hand2', font=('Segoe UI', 8, 'bold'), padx=10, pady=1, highlightthickness=1, highlightbackground=GOLD_DIM)
        self.paint_swatch(sw, self.line_color_ok(cfgl['color']))
        sw.configure(command=lambda i=i, b=sw: self.pick_line_color(i, b))
        sw.pack(side='left')

        def int_row(label, key, lo, hi):
            r = tk.Frame(box, bg=BG)
            r.pack(fill='x', pady=(4, 0))
            tk.Label(r, text=label, bg=BG, fg=TEXT, font=('Segoe UI', 9), width=16, anchor='w').pack(side='left')
            var = tk.StringVar(value=str(int(cfgl[key])))

            def changed(*_):
                try:
                    v = max(lo, min(hi, int(float(var.get()))))
                except ValueError:
                    var.set(str(int(self.cfg['lines'][i][key])))
                    return
                var.set(str(v))
                self.set_line(i, key, v)
            sp = tk.Spinbox(r, from_=lo, to=hi, width=5, textvariable=var, command=changed, bg=PANEL, fg=GOLD, buttonbackground=PANEL, insertbackground=GOLD, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, font=('Segoe UI', 9))
            sp.pack(side='left')
            sp.bind('<Return>', changed)
            sp.bind('<FocusOut>', changed)
        int_row('Length', 'len', 0, 600)
        int_row('Height', 'h', 0, 300)
        int_row('Width', 'w', 1, 30)

    def fit_line_win(self, to_end=False):
        self.line_inner.update_idletasks()
        h = self.line_inner.winfo_reqheight()
        self.line_canvas.configure(scrollregion=(0, 0, self.line_inner.winfo_reqwidth(), h), height=min(h, 380), width=self.line_inner.winfo_reqwidth())
        if to_end:
            self.line_canvas.yview_moveto(1.0)

    def open_line_win(self):
        if self.line_win is not None:
            try:
                self.line_win.deiconify()
                self.line_win.lift()
                return
            except Exception:
                self.line_win = None
        win = tk.Toplevel(self.root)
        self.line_win = win
        win.title('HP threshold lines')
        try:
            win.iconbitmap(ICON)
        except Exception:
            pass
        win.configure(bg=GOLD)
        win.attributes('-topmost', True)
        win.resizable(False, False)
        win.geometry(f'+{self.root.winfo_x() + 40}+{self.root.winfo_y() + 60}')

        def close():
            self.line_win = None
            self.line_ui = []
            win.destroy()
        win.protocol('WM_DELETE_WINDOW', close)
        outer = tk.Frame(win, bg=BG, padx=12, pady=10)
        outer.pack(padx=1, pady=1)
        top = tk.Frame(outer, bg=BG)
        top.pack(fill='x', pady=(0, 8))
        self.chk(top, 'Show HP lines', self.line_on, lambda: self.setv('line_on', bool(self.line_on.get()))).pack_configure(side='left', fill='none')
        add = tk.Button(top, text='+', command=self.add_line, bg=PANEL, fg=GOLD, activebackground=GOLD, activeforeground=BG, bd=0, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, highlightcolor=GOLD, cursor='hand2', font=('Segoe UI', 11, 'bold'), width=3)
        add.pack(side='right')
        tk.Label(top, text='Add line', bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack(side='right', padx=(0, 6))
        body = tk.Frame(outer, bg=BG)
        body.pack()
        self.line_canvas = tk.Canvas(body, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(body, orient='vertical', command=self.line_canvas.yview)
        self.line_canvas.configure(yscrollcommand=sb.set)
        self.line_canvas.pack(side='left')
        sb.pack(side='left', fill='y')
        self.line_inner = tk.Frame(self.line_canvas, bg=BG)
        self.line_canvas.create_window((0, 0), window=self.line_inner, anchor='nw')

        def wheel(e):
            self.line_canvas.yview_scroll(int(-e.delta / 120), 'units')
        win.bind('<MouseWheel>', wheel)
        self.line_ui = []
        for i in range(len(self.cfg['lines'])):
            self.build_line_box(i)

        tk.Label(outer, text='freakyboy x puppy boy', bg=BG, fg=GOLD_DIM, font=('Segoe UI', 8), justify='left').pack(anchor='w', pady=(8, 0))
        self.fit_line_win()
    def draw_line(self):
        if not (self.cfg.get('line_on') and self.show.get() and (not self.hidden)):
            return
        r = self.cfg.get('hp')
        if not r or 'start0' not in r or not region_fits(r, self.mon):
            return
        band = r.get('band')
        if band and 0 <= band[0] < band[1] <= r['h']:
            top, bh = (r['y'] + band[0], band[1] - band[0])
        else:
            top, bh = (r['y'], r['h'])
        cy = top + bh / 2
        span = max(r['w'] - r['start0'], 1)
        for ln in self.cfg.get('lines', []):
            if not ln.get('on', True):
                continue
            length = int(ln.get('len', 0)) or bh
            half = length / 2 + int(ln.get('h', 0))
            x = r['x'] + r['start0'] + float(ln.get('pct', 50.0)) / 100.0 * span
            w = max(1, int(ln.get('w', 2)))
            x0 = int(round(x - w / 2.0))
            self.canvas.create_rectangle(x0, int(round(cy - half)), x0 + w, int(round(cy + half)), fill=self.line_color_ok(ln.get('color')), outline='')

    def setv(self, key, val):
        self.cfg[key] = val
        self.touch()

    def _flush_config(self):
        if not save_config(self.cfg):
            self.set_status('Could not save settings (see gujaboss_error.log)')

    def touch(self):
        root = getattr(self, 'root', None)
        if root is None:
            return
        if self.save_job is not None:
            try:
                root.after_cancel(self.save_job)
            except Exception:
                pass
        self.save_job = root.after(300, self._flush_config)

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
        if self.hud_worker is not None:
            try:
                self.hud_worker.stop()
            except Exception:
                pass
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
        self.template_base = None
        self.template_red = None
        self.template_pil = None
        for path in (TEMPLATE_BUNDLED, TEMPLATE_USER):
            if os.path.exists(path):
                try:
                    pil = Image.open(path).convert('RGBA')
                    base = icon_map(pil)
                    t = make_templates(pil)
                except Exception:
                    pil = base = None
                    t = []
                if t and base is not None:
                    self.templates = t
                    self.template_base = base
                    self.template_pil = pil
                    bg = Image.new('RGBA', pil.size, (0, 0, 0, 255))
                    bgr = np.asarray(Image.alpha_composite(bg, pil).convert('RGB'))[:, :, ::-1]
                    self.template_red = hud_red_mask(bgr)
                    self.update_icon_preview()
                    return

    def ensure_icon_templates(self, target_d):
        base = self.template_base
        if base is None or not target_d or target_d <= 0:
            return
        s_est = float(target_d) / max(base.shape) * 0.83
        lo = max(0.3, round(s_est * 0.7, 1))
        hi = min(5.5, round(s_est * 1.35, 1))
        have = {round(float(s), 2) for s, _, _ in self.templates}
        img = Image.fromarray((base * 255).astype(np.uint8))
        cur = lo
        while cur <= hi + 1e-06:
            s = round(cur, 1)
            if s not in have:
                w, h = (max(6, int(img.width * s)), max(6, int(img.height * s)))
                t = np.asarray(img.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0
                if t.sum() >= 8:
                    tz = t - t.mean()
                    norm = float(np.sqrt((tz ** 2).sum()))
                    if norm > 0.001:
                        self.templates.append((s, tz, norm))
                        have.add(s)
            cur = round(cur + 0.1, 2)

    def update_icon_preview(self, raw_img=None, kind=None):
        if self.icon_prev_exp is not None:
            if kind is None:
                r = self.cfg.get('icon')
                kind = r.get('kind') if isinstance(r, dict) else None
            try:
                if kind == 'diamond':
                    pat = hud_diamond_pattern(36)
                    v = np.clip(22 + pat * 225, 0, 255).astype(np.uint8)
                    rgb = np.stack((v, v, v), axis=2)
                    ph = icon_preview_photo(rgb, 36)
                elif self.template_pil is not None:
                    bg = Image.new('RGBA', self.template_pil.size, (22, 22, 22, 255))
                    rgb = np.asarray(Image.alpha_composite(bg, self.template_pil).convert('RGB'))
                    ph = icon_preview_photo(rgb, 36)
                else:
                    ph = None
                if ph is not None:
                    self.prev_imgs['icon_exp'] = ph
                    self.icon_prev_exp.configure(image=ph, width=36, height=36)
            except Exception:
                pass
        if raw_img is not None and self.icon_prev_live is not None:
            try:
                rgb = np.ascontiguousarray(raw_img[:, :, :3][:, :, ::-1])
                ph = icon_preview_photo(rgb, 36)
                self.prev_imgs['icon_live'] = ph
                self.icon_prev_live.configure(image=ph, width=36, height=36)
            except Exception:
                pass

    def save_auto_profile(self):
        m = self.mon
        if not m:
            return
        res = f"{m['width']}x{m['height']}"
        profs = self.cfg.setdefault('auto_profiles', {})
        prof = dict(profs.get(res) or {})
        for k in ('hp', 'qi', 'icon', 'team_area', 'dmg_area'):
            r = self.cfg.get(k)
            if isinstance(r, dict) and r.get('source') == 'auto':
                prof[k] = dict(r)
        if self.diamond_confirmed:
            prof['diamond_confirmed'] = True
            prof['diamond_encounters'] = max(2, self.diamond_encounters)
        profs[res] = prof

    def restore_auto_profile(self, w, h, clear_missing=True):
        if not self.cfg.get('auto_hud', True):
            return
        prof = (self.cfg.get('auto_profiles') or {}).get(f'{w}x{h}')
        bounds = {'width': w, 'height': h}
        if self.hud_reval is None:
            self.hud_reval = set()
        for k in ('hp', 'qi', 'icon', 'team_area', 'dmg_area'):
            cur = self.cfg.get(k)
            if isinstance(cur, dict) and cur.get('source') == 'manual':
                continue
            entry = prof.get(k) if isinstance(prof, dict) else None
            if isinstance(entry, dict) and region_fits(entry, bounds):
                self.cfg[k] = dict(entry, source='auto')
                if k in ('hp', 'qi'):
                    self.hud_reval.add(k)
            elif clear_missing:
                self.cfg[k] = None
                self.hud_reval.discard(k)
        if isinstance(prof, dict) and prof.get('diamond_confirmed'):
            self.diamond_confirmed = True
            self.diamond_encounters = max(2, int(prof.get('diamond_encounters', 2)))
        if isinstance(self.cfg.get('hp'), dict):
            self.ensure_icon_templates(round(0.055 * self.cfg['hp']['w']))
        if isinstance(self.cfg.get('icon'), dict):
            self.ensure_icon_templates(max(self.cfg['icon']['w'], self.cfg['icon']['h']) - 4)
        self.update_icon_preview()

    def enabled_hud_keys(self):
        keys = ['hp', 'qi']
        if self.cfg.get('timer_on'):
            keys.append('icon')
        if self.cfg.get('dps_on'):
            keys.append('team_area')
        if self.cfg.get('dps_on') or self.cfg.get('team_box_on'):
            keys.append('dmg_area')
        return keys

    def all_enabled_manual(self):
        if not self.cfg.get('auto_hud', True) or self.hud_need():
            return False
        return all((isinstance(self.cfg.get(k), dict) and self.cfg[k].get('source') == 'manual' for k in self.enabled_hud_keys()))

    def can_switch_client(self):
        if not self.cfg.get('auto_hud', True) or self.all_enabled_manual():
            return False
        if self.tstate == 'run':
            return False
        if self.pending_recs or (self.rec is not None and self.tstate == 'done' and not self.rec['finalized']):
            return False
        return True

    def set_client_rect(self, rect):
        if not rect or not self.can_switch_client():
            return False
        old = self.mon
        same = (old and old.get('left') == rect['left'] and old.get('top') == rect['top']
                and old.get('width') == rect['width'] and old.get('height') == rect['height'])
        size_changed = old is None or old.get('width') != rect['width'] or old.get('height') != rect['height']
        was_pending = bool(self.profile_pending)
        if was_pending:
            self.profile_pending = False
        hwnd_changed = self.last_game_hwnd is not None and rect.get('hwnd') is not None and rect['hwnd'] != self.last_game_hwnd
        self.mon = {'left': int(rect['left']), 'top': int(rect['top']), 'width': int(rect['width']), 'height': int(rect['height'])}
        if rect.get('hwnd') is not None:
            self.last_game_hwnd = rect['hwnd']
        if not same or size_changed or was_pending or hwnd_changed:
            self.discard_stale_hud_work()
            self.clear_name_state()
        m = self.mon
        if not same:
            ov = getattr(self, 'ov', None)
            if ov is not None:
                try:
                    ov.geometry(f"{m['width']}x{m['height']}+{m['left']}+{m['top']}")
                except Exception:
                    pass
            self._place_tbox()
        if size_changed or was_pending:
            self.hud_team_ocr = None
            self.hud_dmg_ocr = None
            self.restore_auto_profile(m['width'], m['height'], clear_missing=True)
            self.hud_update_state()
            if self.hud_worker is not None:
                self.hud_worker.wake(reset=True)
        elif hwnd_changed:
            if self.hud_reval is None:
                self.hud_reval = set()
            for k in ('hp', 'qi'):
                r = self.cfg.get(k)
                if isinstance(r, dict) and r.get('source') == 'auto':
                    self.hud_reval.add(k)
            self.hud_update_state()
            if self.hud_worker is not None:
                self.hud_worker.wake(reset=True)
        elif not same:
            self.hud_update_state()
        return (not same) or was_pending or hwnd_changed

    def capture_paused(self):
        return bool((not self.client_found or self.client_paused) and self.cfg.get('auto_hud', True) and not self.all_enabled_manual())

    def discard_stale_hud_work(self):
        self.hud_gen += 1
        q = self.hud_q
        if q is not None:
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break
        self.hud_team_ocr = None
        self.hud_dmg_ocr = None
        if self.hud_worker is not None:
            self.hud_worker._reset = True

    def on_capture_pause(self):
        self.pause_revalidate = True
        self.resume_at = None
        self.pct_stale = {'hp', 'qi'}
        if self.rec is not None and self.tstate == 'run':
            ts = [x[0] for x in self.rec['s'][-1:]] + [x[0] for x in self.rec['d'][-1:]]
            if ts:
                self.rec.setdefault('gaps', []).append(max(ts))
        self.cand = None
        self.cand_n = 0
        self.cand_t = 0.0
        self.gone_since = None
        self.zero_since = None
        self.icon_hits = 0
        self.icon_gone_since = None
        self.qi_cand = None
        self.qi_data = None
        if isinstance(getattr(self, 'hist', None), dict):
            self.hist.clear()
        if isinstance(getattr(self, 'same', None), dict):
            self.same.pop('team', None)
        self.clear_name_state()
        self.discard_stale_hud_work()

    def clear_name_state(self):
        self.icon_gen += 1
        self.name_t = -99.0
        self.name_onset = None
        self.name_text = ''
        self.name_miss_since = None
        if isinstance(getattr(self, 'name_buf', None), list):
            self.name_buf.clear()
        if isinstance(getattr(self, 'same', None), dict):
            self.same.pop('icon', None)

    def _hud_payload_matches(self, data):
        g = data.get('gen')
        if g is not None:
            if g != self.hud_gen:
                return False
        elif self.hud_gen > 0:
            return False
        if not self.mon:
            return True
        m = data.get('mon')
        if m is not None and tuple(m) != (int(self.mon['left']), int(self.mon['top']), int(self.mon['width']), int(self.mon['height'])):
            return False
        if data.get('res') and tuple(data['res']) != (self.mon['width'], self.mon['height']):
            return False
        return True

    def poll_game_client(self, windows=None, fg_hwnd=None):
        if not self.cfg.get('auto_hud', True) or self.all_enabled_manual():
            was_paused = self.client_paused
            self.client_found = True
            self.client_paused = False
            self.client_pause_reason = ''
            self.pause_revalidate = False
            self.resume_at = None
            self.pct_stale = set()
            if was_paused:
                self.hud_update_state()
            return True
        if windows is None:
            try:
                fg_hwnd, windows = _enum_win32_windows()
            except Exception:
                fg_hwnd, windows = (None, [])
        mons = getattr(getattr(self, 'sct', None), 'monitors', None) or [self.mon]
        client = find_game_client(os.getpid(), mons, self.last_game_hwnd, windows=windows, fg_hwnd=fg_hwnd, target=self.cfg.get('capture_target'))
        was_paused = self.client_paused
        if client is None:
            self.client_found = False
            self.client_paused = True
            self.client_pause_reason = 'Waiting for game window'
            if not was_paused:
                self.on_capture_pause()
            else:
                self.discard_stale_hud_work()
            self.hud_update_state()
            return False
        self.client_found = True
        if self.can_switch_client():
            self.set_client_rect(client)
        else:
            bounds_ok = (self.mon is not None
                         and int(client['left']) == int(self.mon['left'])
                         and int(client['top']) == int(self.mon['top'])
                         and int(client['width']) == int(self.mon['width'])
                         and int(client['height']) == int(self.mon['height']))
            hwnd_ok = self.last_game_hwnd is None or client.get('hwnd') == self.last_game_hwnd
            if not bounds_ok or not hwnd_ok:
                self.client_paused = True
                self.client_pause_reason = ('Game window moved or resized (paused; Reset timer to rebind)'
                                            if not bounds_ok else 'Game window changed (paused; Reset timer to rebind)')
                if not was_paused:
                    self.on_capture_pause()
                else:
                    self.discard_stale_hud_work()
                self.hud_update_state()
                return False
        obscured = is_client_obscured(client, fg_hwnd, os.getpid(), windows=windows)
        self.client_paused = bool(obscured)
        self.client_pause_reason = 'Game window obscured (paused)' if obscured else ''
        if not was_paused and self.client_paused:
            self.on_capture_pause()
        elif self.client_paused:
            self.discard_stale_hud_work()
        self.hud_update_state()
        if was_paused and not self.client_paused and self.hud_worker is not None:
            self.hud_worker.wake()
        return True

    def set_capture_target(self, target):
        if isinstance(target, dict):
            t = {'exe': str(target.get('exe') or '').lower(), 'cls': str(target.get('cls') or ''), 'title': str(target.get('title') or '')}
            if not any(t.values()):
                t = None
            elif target.get('hwnd') is not None:
                t['hwnd'] = int(target['hwnd'])
        else:
            t = None
        self.cfg['capture_target'] = t
        self.discard_stale_hud_work()
        self.clear_name_state()
        self.touch()
        if t is None:
            self.set_status('Window target cleared (auto game).')
        else:
            label = t['title'] or t['exe'] or t['cls']
            self.set_status(f'Window target: {label[:36]}')

    def select_window(self):
        try:
            _fg, raw = _enum_win32_windows()
        except Exception:
            raw = []
        own = os.getpid()
        cands = [r for w in raw for r in (_valid_client(w, own),) if r is not None]
        cands.sort(key=lambda r: (0 if is_game_window(r) else 1, -(r['width'] * r['height'])))
        win = tk.Toplevel(self.root)
        win.title('Select game window')
        try:
            win.iconbitmap(ICON)
        except Exception:
            pass
        win.attributes('-topmost', True)
        win.configure(bg=BG)
        cur = self.cfg.get('capture_target')
        cur_txt = (cur.get('title') or cur.get('exe') or cur.get('cls')) if isinstance(cur, dict) else 'Auto (Where Winds Meet)'
        tk.Label(win, text=f'Current: {cur_txt}', bg=BG, fg=GOLD, font=('Segoe UI', 9, 'bold'), anchor='w').pack(fill='x', padx=8, pady=(8, 4))
        lb = tk.Listbox(win, width=56, height=min(12, max(4, len(cands))), bg=PANEL, fg=TEXT, selectbackground=GOLD, selectforeground=BG, bd=0, highlightthickness=1, highlightbackground=GOLD_DIM, font=('Segoe UI', 9))
        lb.pack(fill='both', expand=True, padx=8, pady=4)
        for r in cands:
            name = r['title'] or r['cls'] or '(untitled)'
            lb.insert('end', f"{name} ({r['exe'] or '?'}, {r['width']}x{r['height']})")
        if cands:
            lb.selection_set(0)
        brow = tk.Frame(win, bg=BG)
        brow.pack(fill='x', padx=8, pady=(4, 8))
        bstyle = dict(bg=PANEL, fg=GOLD, activebackground=GOLD, activeforeground=BG, bd=0, relief='flat', highlightthickness=1, highlightbackground=GOLD_DIM, cursor='hand2', font=('Segoe UI', 9, 'bold'), padx=8, pady=3)

        def choose(_e=None):
            sel = lb.curselection()
            if not sel:
                return
            r = cands[sel[0]]
            self.set_capture_target({'exe': r['exe'], 'cls': r['cls'], 'title': r['title'], 'hwnd': r['hwnd']})
            self.poll_game_client()
            win.destroy()

        def clear_target():
            self.set_capture_target(None)
            self.poll_game_client()
            win.destroy()

        lb.bind('<Double-Button-1>', choose)
        tk.Button(brow, text='Select', command=choose, **bstyle).pack(side='left', padx=(0, 4))
        tk.Button(brow, text='Clear (auto game)', command=clear_target, **bstyle).pack(side='left', padx=4)
        tk.Button(brow, text='Cancel', command=win.destroy, **bstyle).pack(side='right')
        win.focus_force()

    def on_auto_hud_toggle(self):
        on = bool(self.auto_hud.get())
        if on and cv2 is None:
            self.cfg['auto_hud'] = False
            self.auto_hud.set(False)
            self.set_status('Auto-detect needs OpenCV (cv2). Use Mark buttons for manual setup.')
            return
        was_paused = self.client_paused
        self.setv('auto_hud', on)
        if not on:
            self.client_found = True
            self.client_paused = False
            self.client_pause_reason = ''
            self.pause_revalidate = False
            self.resume_at = None
            self.pct_stale = set()
            self.hud_update_state()
            if was_paused:
                self.set_status('Auto-detect off (manual capture is not paused when covered).')
        else:
            if getattr(self, 'sct', None) is not None and not self.all_enabled_manual():
                self.poll_game_client()
            else:
                self.hud_update_state()
            if not self.client_paused and self.hud_worker is not None:
                self.hud_worker.wake(reset=True)

    def ask_restart(self, turning_on):
        win = tk.Toplevel(self.root)
        win.title('Restart needed')
        win.configure(bg=BG)
        win.resizable(False, False)
        try:
            win.iconbitmap(ICON)
        except Exception:
            pass
        try:
            win.attributes('-topmost', True)
        except Exception:
            pass
        win.transient(self.root)
        tk.Frame(win, bg=GOLD, height=1).pack(fill='x')
        box = tk.Frame(win, bg=BG, padx=18, pady=14)
        box.pack()
        word = 'on' if turning_on else 'off'
        tk.Label(box, text=f'Turning the text reader {word} needs a restart.', bg=BG, fg=GOLD, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        tk.Label(box, text='Your settings are saved and the program opens again by itself.', bg=BG, fg=TEXT, font=('Segoe UI', 9), justify='left').pack(anchor='w', pady=(6, 10))
        result = [False]
        def choose(v):
            result[0] = v
            win.destroy()
        row = tk.Frame(box, bg=BG)
        row.pack(fill='x')
        b_ok = self.btn(row, 'Restart now', lambda: choose(True))
        b_ok.pack_configure(side='left', fill='x', expand=True, padx=(0, 3))
        b_no = self.btn(row, 'Cancel', lambda: choose(False))
        b_no.pack_configure(side='left', fill='x', expand=True, padx=(3, 0))
        win.protocol('WM_DELETE_WINDOW', lambda: choose(False))
        win.update_idletasks()
        try:
            x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_width()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - win.winfo_height()) // 3
            win.geometry(f'+{max(x, 0)}+{max(y, 0)}')
        except Exception:
            pass
        try:
            win.grab_set()
        except Exception:
            pass
        b_ok.focus_set()
        self.root.wait_window(win)
        return result[0]

    def on_ocr_toggle(self):
        new = bool(self.ocr_on.get())
        if new == bool(self.cfg.get('ocr_on', True)):
            return
        if self.ask_restart(new):
            self.setv('ocr_on', new)
            self.restart_app()
        else:
            self.ocr_on.set(not new)

    def restart_app(self):
        exe = sys.executable
        cmd = [exe] if getattr(sys, 'frozen', False) else [exe, os.path.abspath(sys.argv[0])]
        env = dict(os.environ)
        env['GUJABOSS_RESTART_PID'] = str(os.getpid())
        env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        env.pop('_MEIPASS2', None)
        flags = 8 | 512 if os.name == 'nt' else 0
        try:
            subprocess.Popen(cmd, cwd=APP_DIR, env=env, creationflags=flags, close_fds=True)
        except Exception:
            log_error('restart')
            self.set_status('Restart failed. Close the program and open it again.')
            return
        self.quit()

    def auto_capture_all(self):
        if cv2 is None:
            self.use_auto_detection()
            return
        names = {'hp': 'HP', 'qi': 'Qi', 'icon': 'icon', 'team_area': 'team list', 'dmg_area': 'damage panel'}
        kept = [k for k in names if isinstance(self.cfg.get(k), dict) and self.cfg[k].get('source') == 'manual']
        todo = [k for k in names if k not in kept]
        if todo:
            self.use_auto_detection(todo)
        self.cap_deadline = time.monotonic() + 25.0
        note = (' Kept your marked: ' + ', '.join(names[k] for k in kept) + '.') if kept else ''
        self.set_status('Auto capture: looking for ' + (', '.join(names[k] for k in todo) or 'nothing new') + '.' + note)
        self.root.after(500, self.auto_capture_poll)

    def auto_capture_poll(self):
        names = (('hp', 'HP'), ('qi', 'Qi'), ('icon', 'icon'), ('team_area', 'team list'), ('dmg_area', 'damage panel'))
        found = [n for k, n in names if isinstance(self.cfg.get(k), dict)]
        missing = [n for k, n in names if not isinstance(self.cfg.get(k), dict)]
        if not missing:
            self.set_status('Auto capture done: ' + ', '.join(found) + '.')
            return
        if time.monotonic() >= getattr(self, 'cap_deadline', 0):
            self.set_status('Auto capture found: ' + (', '.join(found) or 'nothing') + '. Not found: ' + ', '.join(missing) + '. Open a fight view with the bars and panels showing, then click again.')
            return
        self.root.after(500, self.auto_capture_poll)

    def redetect_hud(self):
        if cv2 is None:
            self.cfg['auto_hud'] = False
            if hasattr(self, 'auto_hud'):
                self.auto_hud.set(False)
            self.set_status('Auto-detect needs OpenCV (cv2). Use Mark buttons for manual setup.')
            return
        if not self.cfg.get('auto_hud', True):
            self.cfg['auto_hud'] = True
            if hasattr(self, 'auto_hud'):
                self.auto_hud.set(True)
        if self.all_enabled_manual():
            self.touch()
            self.hud_update_state()
            self.set_status('All regions are manual. Click Use auto (all) to use auto-detect.')
            return
        if getattr(self, 'sct', None) is not None:
            self.poll_game_client()
        self.discard_stale_hud_work()
        res = f"{self.mon['width']}x{self.mon['height']}" if self.mon else None
        prof = (self.cfg.get('auto_profiles') or {}).get(res)
        for k in ('hp', 'qi', 'icon', 'team_area', 'dmg_area'):
            r = self.cfg.get(k)
            if isinstance(r, dict) and r.get('source') == 'manual':
                continue
            self.cfg[k] = None
            if isinstance(prof, dict):
                prof.pop(k, None)
            if k == 'icon':
                self.clear_name_state()
        self.hud_team_ocr = None
        self.hud_dmg_ocr = None
        self.hud_team_count = None
        self.dmg_short_reads = 0
        if self.hud_reval is not None:
            self.hud_reval.clear()
        self.team_slots = []
        self.last_team_job = 0.0
        self.touch()
        self.hud_update_state()
        if not self.client_paused and self.hud_worker is not None:
            self.hud_worker.wake(reset=True)
        self.set_status(self.client_pause_reason if self.client_paused and self.client_pause_reason else 'Waiting for clear boss bars')

    def use_auto_detection(self, keys=None):
        if cv2 is None:
            self.cfg['auto_hud'] = False
            if hasattr(self, 'auto_hud'):
                self.auto_hud.set(False)
            self.set_status('Auto-detect needs OpenCV (cv2). Use Mark buttons for manual setup.')
            return
        all_keys = ('hp', 'qi', 'icon', 'team_area', 'dmg_area')
        if keys is None:
            target_keys = list(all_keys)
        elif isinstance(keys, str):
            target_keys = [keys] if keys in all_keys else []
        else:
            target_keys = [k for k in keys if k in all_keys]
        if not target_keys:
            return
        if not self.cfg.get('auto_hud', True):
            self.cfg['auto_hud'] = True
            if hasattr(self, 'auto_hud'):
                self.auto_hud.set(True)
        backups = self.cfg.setdefault('manual_backup', {})
        res = f"{self.mon['width']}x{self.mon['height']}" if self.mon else None
        prof = (self.cfg.get('auto_profiles') or {}).get(res)
        for k in target_keys:
            cur = self.cfg.get(k)
            if isinstance(cur, dict) and cur.get('source') == 'manual':
                backups[k] = dict(cur)
            self.cfg[k] = None
            if isinstance(prof, dict):
                prof.pop(k, None)
            if self.hud_reval is not None:
                self.hud_reval.discard(k)
        if 'team_area' in target_keys:
            self.hud_team_ocr = None
            self.hud_team_count = None
            self.team_slots = []
            self.last_team_job = 0.0
        if 'dmg_area' in target_keys:
            self.hud_dmg_ocr = None
            self.dmg_short_reads = 0
        if 'icon' in target_keys:
            self.icon_scale = None
            self.clear_name_state()
        self.discard_stale_hud_work()
        self.touch()
        if getattr(self, 'sct', None) is not None and not self.all_enabled_manual():
            self.poll_game_client()
        else:
            self.hud_update_state()
        if not self.client_paused and self.hud_worker is not None:
            self.hud_worker.wake(reset=True)
        if len(target_keys) == 1:
            label = {'icon': 'Icon', 'team_area': 'Team list', 'dmg_area': 'Damage panel'}.get(target_keys[0], target_keys[0].upper())
            self.set_status(f'Switched {label} to auto-detect.')
        else:
            self.set_status('Switched to auto-detect.')

    def restore_manual_regions(self, keys=None):
        all_keys = ('hp', 'qi', 'icon', 'team_area', 'dmg_area')
        if keys is None:
            target_keys = list(all_keys)
        elif isinstance(keys, str):
            target_keys = [keys] if keys in all_keys else []
        else:
            target_keys = [k for k in keys if k in all_keys]
        backups = self.cfg.get('manual_backup')
        if not isinstance(backups, dict):
            self.set_status('No saved manual regions to restore.')
            return False
        restored = 0
        for k in target_keys:
            bk = backups.get(k)
            if not isinstance(bk, dict):
                continue
            self.cfg[k] = dict(bk, source='manual')
            if self.hud_reval is not None:
                self.hud_reval.discard(k)
            if k == 'icon':
                self.icon_scale = None
                self.clear_name_state()
                self.ensure_icon_templates(min(int(bk['w']), int(bk['h'])))
                self.update_icon_preview()
            elif k == 'team_area':
                self.team_slots = []
                self.last_team_job = 0.0
            restored += 1
        if not restored:
            self.set_status('No saved manual regions to restore.')
            return False
        if self.all_enabled_manual():
            self.client_found = True
            self.client_paused = False
            self.client_pause_reason = ''
            self.pause_revalidate = False
            self.resume_at = None
            self.pct_stale = set()
        self.touch()
        self.hud_update_state()
        self.set_status('Manual regions restored.')
        return True

    def overlay_rects(self):
        m = self.mon
        if not m:
            return ()
        out = []
        for win, active in ((getattr(self, 'root', None), not getattr(self, 'minimized', False)),
                            (getattr(self, 'tbox', None), bool(getattr(self, 'tbox_shown', False)))):
            if win is None or not active:
                continue
            try:
                if hasattr(win, 'state') and win.state() != 'normal':
                    continue
                wx, wy = (win.winfo_x() - m['left'], win.winfo_y() - m['top'])
                ww, wh = (win.winfo_width(), win.winfo_height())
                if ww > 1 and wh > 1:
                    out.append((wx, wy, ww, wh))
            except Exception:
                pass
        return tuple(out)

    def hud_need(self):
        if cv2 is None or not self.cfg.get('auto_hud', True):
            return set()
        need = set()
        reval = self.hud_reval or set()

        def unlocked(k):
            r = self.cfg.get(k)
            if isinstance(r, dict) and r.get('source') == 'manual':
                return False
            return r is None or k in reval

        if unlocked('hp') or unlocked('qi'):
            need.update(('hp', 'qi'))
        if self.cfg.get('timer_on') and unlocked('icon'):
            need.add('icon')
        if self.cfg.get('dps_on') and unlocked('team_area'):
            need.add('team_area')
        if (self.cfg.get('dps_on') or self.cfg.get('team_box_on')) and unlocked('dmg_area'):
            need.add('dmg_area')
        return need

    def hud_update_state(self):
        need = self.hud_need()
        paused = self.capture_paused()
        hp, qi = (self.cfg.get('hp'), self.cfg.get('qi'))
        bars = ((hp['x'], hp['y'], hp['w'], hp['h']), (qi['x'], qi['y'], qi['w'], qi['h'])) if isinstance(hp, dict) and isinstance(qi, dict) else None
        bar_ov = False
        if bars and (self.hud_reval and ('hp' in self.hud_reval or 'qi' in self.hud_reval)):
            for k, b in (('hp', bars[0]), ('qi', bars[1])):
                dt = (getattr(self, 'dtext', None) or {}).get(k)
                if dt is not None and getattr(dt, 'shown', False):
                    dr = (dt.cx - dt.w // 2, dt.cy - dt.h // 2, dt.w, dt.h)
                    if _rects_overlap(dr, b):
                        bar_ov = True
        prev_st = self.hud_state or {}
        bars_auto = (isinstance(hp, dict) and hp.get('source') == 'auto', isinstance(qi, dict) and qi.get('source') == 'auto')
        idle = self.tstate == 'idle'
        self.hud_state = {
            'need': need,
            'gen': self.hud_gen,
            'mon': None if paused else (dict(self.mon) if self.mon else None),
            'paused': paused,
            'bars': bars,
            'bars_auto': bars_auto,
            'idle': idle,
            'template_red': self.template_red,
            'ocr_ready': bool(self.ocr is not None and self.ocr.ready),
            'team_count': len(self.team_slots) or self.hud_team_count or None,
            'excl': self.overlay_rects(),
            'bar_ov_overlap': bar_ov,
        }
        periodic = bool(bars and any(bars_auto) and idle)
        was_periodic = bool(prev_st.get('bars') and any(prev_st.get('bars_auto') or ()) and prev_st.get('idle') and not prev_st.get('paused'))
        if (need or (periodic and not was_periodic)) and not paused and self.hud_worker is not None:
            self.hud_worker.wake()

    def apply_auto_bars(self, data):
        if not self.cfg.get('auto_hud', True) or self.capture_paused():
            return False
        if data.get('reval') and self.tstate != 'idle':
            return False
        if not self._hud_payload_matches(data):
            return False
        hb, qb = (data['hp'], data['qi'])
        h_img, q_img = (data['hp_img'], data['qi_img'])
        cals = {}
        for k, box, img in (('hp', hb, h_img), ('qi', qb, q_img)):
            cur = self.cfg.get(k)
            if isinstance(cur, dict) and cur.get('source') == 'manual':
                continue
            if img is None or img.size == 0 or box[2] < 8:
                return False
            cal = calibrate(img)
            _raw, kv, purity = measure(cut_band(img, cal), cal, 1.0)
            if purity < 0.85 or kv < box[2] - 1:
                return False
            cals[k] = {'x': int(box[0]), 'y': int(box[1]), 'w': int(box[2]), 'h': int(box[3]), 'source': 'auto', **cal}
        if not cals:
            return False
        for k, r in cals.items():
            self.cfg[k] = r
            if self.hud_reval is not None:
                self.hud_reval.discard(k)
            if isinstance(getattr(self, 'hist', None), dict):
                self.hist.pop(k, None)
        if data.get('reval'):
            icon = self.cfg.get('icon')
            if isinstance(icon, dict) and icon.get('source') == 'auto':
                if self.hud_reval is None:
                    self.hud_reval = set()
                self.hud_reval.add('icon')
        self.ensure_icon_templates(round(0.055 * hb[2]))
        self.save_auto_profile()
        self.touch()
        self.hud_update_state()
        return True

    def apply_auto_icon(self, data):
        if not self.cfg.get('auto_hud', True) or self.capture_paused():
            return False
        if not self._hud_payload_matches(data):
            return False
        cur = self.cfg.get('icon')
        if isinstance(cur, dict) and cur.get('source') == 'manual':
            return False
        bx, by, bw, bh = data['box']
        self.cfg['icon'] = {'x': int(bx), 'y': int(by), 'w': int(bw), 'h': int(bh), 'source': 'auto', 'kind': data['type']}
        if self.hud_reval is not None:
            self.hud_reval.discard('icon')
        self.clear_name_state()
        self.icon_scale = None
        self.ensure_icon_templates(max(bw, bh) - 4)
        self.update_icon_preview(kind=data['type'])
        self.save_auto_profile()
        self.touch()
        self.hud_update_state()
        return True

    def on_hud_team(self, lines, ts, meta):
        if not self.cfg.get('auto_hud', True) or not isinstance(meta, dict) or self.capture_paused():
            return
        if not self._hud_payload_matches(meta):
            return
        cur = self.cfg.get('team_area')
        if isinstance(cur, dict) and cur.get('source') == 'manual':
            return
        box, bar_ys, pitch, rows = (meta['box'], meta['bar_ys'], float(meta['pitch']), int(meta['rows']))
        excl = meta.get('excl') or ()
        if excl:
            lines = [ln for ln in lines if not _in_any_rect(box[0] + (ln['x0'] + ln['x1']) / 2.0, box[1] + (ln['y0'] + ln['y1']) / 2.0, excl)]
        parsed = parse_team_rows(lines)
        if not parsed or not all((any((by - 0.95 * pitch <= r['yc'] <= by - 0.10 * pitch for r in parsed)) for by in bar_ys)):
            return
        keys = [r['key'] for r in parsed]
        tol = max(4, 0.01 * float(meta.get('scale', 1080)))
        prev = self.hud_team_ocr
        if prev is not None and prev['rows'] == rows and max((abs(a - b) for a, b in zip(prev['box'], box))) <= tol and any((name_score(k, False, name_variants(pk)) >= 0.75 for k in keys for pk in prev['keys'])):
            if ts - prev['ts'] < 1.0:
                return
            self.cfg['team_area'] = {'x': int(box[0]), 'y': int(box[1]), 'w': int(box[2]), 'h': int(box[3]), 'source': 'auto'}
            self.hud_team_count = rows
            self.hud_team_ocr = None
            self.team_slots = []
            self.last_team_job = 0.0
            if self.hud_reval is not None:
                self.hud_reval.discard('team_area')
            self.save_auto_profile()
            self.touch()
            self.hud_update_state()
            self._reval_dmg_if_needed(rows)
        else:
            self.hud_team_ocr = {'ts': ts, 'box': list(box), 'rows': rows, 'keys': keys}

    def _reval_dmg_if_needed(self, expected):
        if not expected or not self.cfg.get('auto_hud', True):
            return
        cur = self.cfg.get('dmg_area')
        if not (isinstance(cur, dict) and cur.get('source') == 'auto'):
            return
        locked_rows = cur.get('rows')
        if locked_rows is not None and locked_rows != expected:
            if self.hud_reval is None:
                self.hud_reval = set()
            if 'dmg_area' not in self.hud_reval:
                self.hud_reval.add('dmg_area')
                self.hud_dmg_ocr = None
                self.hud_update_state()

    def on_hud_dmg(self, lines, ts, meta):
        if not self.cfg.get('auto_hud', True) or not isinstance(meta, dict) or self.capture_paused():
            return
        if not self._hud_payload_matches(meta):
            return
        cur = self.cfg.get('dmg_area')
        if isinstance(cur, dict) and cur.get('source') == 'manual':
            return
        px, py = (meta.get('px', 0), meta.get('py', 0))
        words = [(ln['x0'] + px, ln['y0'] + py, ln['x1'] + px, ln['y1'] + py, ln['text'], ln['conf']) for ln in lines]
        prop = hud_damage_geometry(meta['frame'], words, meta.get('team_count'), meta.get('excl') or ())
        if prop is None:
            return
        ox, oy = (meta.get('ox', 0), meta.get('oy', 0))
        bx, by, bw, bh = prop['box']
        box = [int(bx + ox), int(by + oy), int(bw), int(bh)]
        tol = max(4, 0.01 * float(meta.get('scale', 1080)))
        rows = int(prop['rows'])
        prev = self.hud_dmg_ocr
        if prev is not None and prev.get('rows', rows) == rows and max((abs(a - b) for a, b in zip(prev['box'], box))) <= tol:
            self.cfg['dmg_area'] = {'x': box[0], 'y': box[1], 'w': box[2], 'h': box[3], 'source': 'auto', 'rows': rows}
            self.hud_dmg_ocr = None
            self.dmg_short_reads = 0
            if self.hud_reval is not None:
                self.hud_reval.discard('dmg_area')
            self.save_auto_profile()
            self.touch()
            self.hud_update_state()
        else:
            self.hud_dmg_ocr = {'ts': ts, 'box': box, 'rows': rows, 'geometry_only': bool(prop.get('geometry_only'))}

    def hud_drain(self, now):
        q = self.hud_q
        if q is None:
            return
        if self.capture_paused():
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break
            return
        running = self.tstate == 'run'
        reading = running or (self.tstate == 'done' and self.rec is not None and not self.rec['finalized'] and self.rec['read_until'] is not None and now <= self.rec['read_until'] and (self.rec['read_from'] is None or now >= self.rec['read_from']))
        dmg_due = bool(reading and self.rec is not None and self.cfg.get('dmg_area') and now - self.last_dmg_job >= OCR_DMG_EVERY)
        w = self.ocr
        ocr_free = bool(w is not None and w.ready and w.jobs.qsize() < 2 and not dmg_due)
        reval = self.hud_reval or set()

        def open_slot(key):
            cur = self.cfg.get(key)
            return cur is None or (isinstance(cur, dict) and cur.get('source') != 'manual' and key in reval)
        while True:
            try:
                kind, data = q.get_nowait()
            except queue.Empty:
                break
            if kind == 'bars':
                self.apply_auto_bars(data)
            elif kind == 'icon':
                self.apply_auto_icon(data)
            elif kind == 'team_prop':
                if not self.cfg.get('auto_hud', True) or not open_slot('team_area'):
                    continue
                if not self._hud_payload_matches(data):
                    continue
                if w is not None and w.ready:
                    if ocr_free and now - self.hud_team_job_t >= 1.0:
                        meta = {k: data[k] for k in ('box', 'bar_ys', 'pitch', 'rows', 'scale', 'excl', 'res')}
                        if 'mon' in data:
                            meta['mon'] = data['mon']
                        meta['gen'] = data.get('gen', self.hud_gen)
                        if w.submit('hud_team', data['crop'], now, meta):
                            self.hud_team_job_t = now
                            ocr_free = w.jobs.qsize() < 2
                elif (not self.ocr_enabled or (w is not None and w.error)) and not data.get('needs_ocr') and data.get('stable3'):
                    bx, by, bw, bh = data['box']
                    self.cfg['team_area'] = {'x': int(bx), 'y': int(by), 'w': int(bw), 'h': int(bh), 'source': 'auto'}
                    self.hud_team_count = int(data['rows'])
                    if self.hud_reval is not None:
                        self.hud_reval.discard('team_area')
                    self.save_auto_profile()
                    self.touch()
                    self.hud_update_state()
                    self._reval_dmg_if_needed(self.hud_team_count)
            elif kind == 'dmg_patch':
                if not self.cfg.get('auto_hud', True) or not open_slot('dmg_area'):
                    continue
                if not self._hud_payload_matches(data):
                    continue
                if ocr_free and now - self.hud_dmg_job_t >= 1.0:
                    meta = {k: data[k] for k in ('frame', 'ox', 'oy', 'px', 'py', 'scale', 'team_count', 'excl', 'res')}
                    if 'mon' in data:
                        meta['mon'] = data['mon']
                    meta['gen'] = data.get('gen', self.hud_gen)
                    if w.submit('hud_dmg', data['patch'], now, meta):
                        self.hud_dmg_job_t = now
                        ocr_free = w.jobs.qsize() < 2

    def grab(self, r):
        box = {'left': self.mon['left'] + r['x'], 'top': self.mon['top'] + r['y'], 'width': r['w'], 'height': r['h']}
        return np.array(self.sct.grab(box))

    def grab_region(self, key):
        r = self.cfg.get(key)
        if not isinstance(r, dict):
            return None
        if self.capture_paused():
            return None
        if not region_fits(r, self.mon):
            if r.get('source') == 'auto':
                self.cfg[key] = None
                if self.hud_reval is not None:
                    self.hud_reval.discard(key)
                self.hud_update_state()
            return None
        return self.grab(r)

    def capture_template(self):
        r = self.cfg.get('icon')
        if not r:
            self.status.set('Mark the icon area first.')
            return
        img = self.grab_region('icon')
        if img is None:
            if self.client_paused and self.client_pause_reason:
                self.status.set(self.client_pause_reason)
            else:
                self.status.set('Icon area is outside the current window.')
            return
        rgb = np.ascontiguousarray(img[:, :, :3][:, :, ::-1])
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
        m1, v1 = hk_parse(text)
        m2, v2 = hk_parse(self.cfg.get(other, ''))
        if v2 is not None and (set(m1), v1) == (set(m2), v2):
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
                active_mods = {m for m, mvk in HK_MODS.items() if key_down(mvk)}
                rmods, rvk = hk_parse(self.cfg.get('reset_hotkey', DEFAULT['reset_hotkey']))
                if rvk is None:
                    rmods, rvk = hk_parse(DEFAULT['reset_hotkey'])
                smods, svk = hk_parse(self.cfg.get('save_hotkey', ''))
                r_key = bool(rvk is not None and key_down(rvk))
                s_key = bool(svk is not None and key_down(svk))
                r_fire = r_key and (not self.hk_down) and active_mods == set(rmods)
                s_fire = s_key and (not self.sk_down) and active_mods == set(smods)
                self.hk_down = r_key
                self.sk_down = s_key
                if s_fire:
                    self.save_fight()
                if r_fire and (rvk != svk or not s_fire):
                    self.reset_timer()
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
        self.hp_start_t = None
        self.panel_t = None
        self.panel_cand = None
        self.panel_hist = []
        self.hp_track_reset()
        self.last_client_check = 0.0
        self.pause_revalidate = False
        self.resume_at = None
        self.pct_stale = set()
        self.clear_name_state()
        if require_absent and self.cfg.get('icon'):
            self.icon_gone_since = None
            self.need_absent = True
        elif require_absent:
            self.icon_gone_since = None
            self.need_absent = False

    def on_timer_toggle(self):
        self.setv('timer_on', bool(self.timer_on.get()))
        self.reset_timer()
        self.need_absent = False
        self.hud_update_state()

    def scan_icon(self, now):
        r = self.cfg.get('icon')
        if not r:
            self.icon_var.set('Looking for boss icon' if self.cfg.get('auto_hud', True) else 'Mark the icon area')
            return
        if not self.templates and r.get('kind') != 'diamond':
            self.icon_var.set('Icon not available')
            return
        raw_img = self.grab_region('icon')
        if raw_img is None:
            return
        if self.frame_no % 4 == 0:
            self.update_icon_preview(raw_img, r.get('kind'))
        if not self.name_buf or now - self.name_buf[-1][0] >= 0.08:
            self.name_buf.append((now, luma_img(raw_img)))
            while self.name_buf and now - self.name_buf[0][0] > NAME_BUF:
                self.name_buf.pop(0)
        thr = self.cfg['match_thr']
        score, sc = (-1.0, None)
        if self.templates:
            g = redness(raw_img)
            scales = {round(self.icon_scale + d, 2) for d in (-0.1, 0.0, 0.1)} if self.icon_scale is not None else None
            score, sc = best_match(g, self.templates, scales)
            if score < thr and scales is not None:
                score, sc = best_match(g, self.templates)
        red_hit = score >= thr
        diamond_hit = False
        diamond_trigger = False
        if not red_hit and (r.get('kind') == 'diamond' or self.cfg.get('auto_hud', True)):
            d_sc, _ = hud_match_diamond(raw_img)
            diamond_hit = d_sc >= 0.40
            if diamond_hit:
                self.diamond_miss_since = None
                if self.diamond_confirmed:
                    diamond_trigger = True
                elif self.bar_state in ('fill', 'empty'):
                    if not self.diamond_in_enc:
                        if self.diamond_encounters < 1:
                            self.diamond_in_enc = True
                            self.diamond_encounters = 1
                        else:
                            self.diamond_in_enc = True
                            self.diamond_encounters = 2
                            self.diamond_confirmed = True
                            self.cfg['diamond_confirmed'] = True
                            self.cfg['diamond_encounters'] = 2
                            self.save_auto_profile()
                            self.touch()
                            diamond_trigger = True
            elif self.diamond_in_enc:
                if self.diamond_miss_since is None:
                    self.diamond_miss_since = now
                bar_gone = self.bar_state == 'gone' and self.gone_since is not None and now - self.gone_since >= STOP_CONFIRM
                if bar_gone and now - self.diamond_miss_since >= STOP_CONFIRM:
                    self.diamond_in_enc = False
        self.icon_matched = red_hit or diamond_trigger
        by_name = not red_hit and r.get('kind') != 'diamond' and self.name_ok(now)
        if self.icon_matched or by_name:
            if red_hit:
                self.icon_scale = sc
            if red_hit or by_name:
                self.icon_hits += 1
                if self.icon_hits == 1:
                    self.icon_first = now
                    if by_name and self.name_onset is not None and (0 <= now - self.name_onset <= NAME_BACK):
                        self.icon_first = self.name_onset
            else:
                self.icon_hits = 0
            self.icon_gone_since = None
            self.icon_last = now
            if by_name:
                self.icon_var.set(f'Found by name: {self.name_text[:18]}')
            elif red_hit:
                self.icon_var.set('Boss icon found')
            else:
                self.icon_var.set('')
        else:
            self.icon_hits = 0
            if self.icon_gone_since is None:
                self.icon_gone_since = now
            elif self.need_absent and now - self.icon_gone_since >= 1.0:
                self.need_absent = False
            if diamond_hit:
                self.icon_var.set('')
            else:
                self.icon_var.set('Looking for boss icon')

    def name_ok(self, now):
        if now < self.name_t or now - self.name_t > NAME_HOLD:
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
                now = time.perf_counter()
                if self.capture_paused() or (fid is not None and fid != self.icon_gen) or now - ts > NAME_HOLD:
                    continue
                for ln in lines:
                    txt = ''.join((ch for ch in ln['text'] if ch.isalpha()))
                    if len(txt) >= 3 and ln['conf'] >= 0.6:
                        sm = self.same.get('icon')
                        if sm is not None and abs(sm[1] - ts) < 1e-06:
                            self.same['icon'] = (sm[0], sm[1], True)
                        fresh = ts - self.name_t > NAME_HOLD
                        self.name_t = max(self.name_t, ts)
                        self.name_text = ln['text'].strip()
                        if fresh:
                            try:
                                self.name_onset = find_name_onset(self.name_buf, ts, (ln['x0'], ln['y0'], ln['x1'], ln['y1']))
                            except Exception:
                                self.name_onset = None
                            if self.name_onset is None:
                                self.name_onset = ts
                        break
            elif kind == 'hud_dmg':
                self.on_hud_dmg(lines, ts, fid)
            elif kind == 'hud_team':
                self.on_hud_team(lines, ts, fid)
            elif kind == 'dmg':
                if fid is not None:
                    target = self.find_rec(fid)
                    if target is not None:
                        target['in_flight'] = max(0, target['in_flight'] - 1)
                self.on_dmg(lines, ts, fid)

    def name_scan(self, now):
        if not self.ocr_enabled:
            return
        self.ocr_drain()
        if self.capture_paused() or self.pause_revalidate:
            return
        r = self.cfg.get('icon')
        if not (self.cfg.get('timer_on') and r) or r.get('kind') == 'diamond' or (self.tstate == 'run' and self.bar_state in ('fill', 'empty')):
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
            img = self.grab_region('icon')
            if img is None:
                return
            last = self.same.get('icon')
            if last is not None and now - last[1] < SAME_MAX and same_picture(img, last[0]):
                self.name_last_job = now
                if last[2]:
                    self.name_t = now
            elif w.submit('icon', img, now, self.icon_gen):
                self.name_last_job = now
                self.same['icon'] = (img, now, False)

    def icon_ready(self):
        return bool(self.cfg.get('icon')) and (bool(self.templates) or self.diamond_confirmed)

    def qi_shield_ok(self, now):
        if self.tstate != 'run' or not self.icon_ready():
            return True
        return now - self.icon_last < SHIELD_ICON_WINDOW

    def stop_end(self):
        end = self.gone_since
        if end is not None and self.icon_ready() and self.icon_last is not None and abs(self.icon_last - end) <= 3.0:
            end = max(self.icon_last, end - GONE_BACK)
        return end

    def apply_tgt(self, est):
        return

    def edge_reset(self):
        self.edge_hist = []
        self.edge_base = None
        self.edge_t = None
        self.edge_cnt = 0
        self.edge_first = None
        self.edge_back = 0

    def edge_scan(self, now):
        r = self.cfg.get('hp')
        if not isinstance(r, dict) or not self.cfg.get('timer_on'):
            return
        m = self.mon
        x0, y0 = (max(int(r['x']) - 24, 0), max(int(r['y']) - 4, 0))
        x1, y1 = (min(int(r['x'] + r['w']) + 24, int(m['width'])), min(int(r['y'] + r['h']) + 4, int(m['height'])))
        if x1 - x0 < 100 or y1 - y0 < 6:
            return
        img = self.grab({'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0})
        c0 = max((img.shape[0] - 4) // 2, 0)
        band = img[c0:c0 + 4, :, :3].astype(np.int16)
        ref = r.get('ref') or (0, 0, 255)
        d_thr = max(12.0, min(60.0, 0.53 * (ref[2] - max(ref[0], ref[1]))))
        r_thr = max(24.0, min(140.0, 0.66 * ref[2]))
        red = ((band[:, :, 2] - np.maximum(band[:, :, 0], band[:, :, 1])) > d_thr) & (band[:, :, 2] > r_thr)
        cols = np.flatnonzero(red.mean(axis=0) > 0.6)
        ln = int(cols[-1] - cols[0] + 1) if len(cols) >= 20 else 0
        if self.edge_base is not None and ln < (1.0 - EDGE_MAX_DROP) * self.edge_base:
            return
        if self.edge_t is not None:
            if now - self.edge_t > EDGE_EXPIRE:
                self.edge_reset()
                return
            self.edge_back = self.edge_back + 1 if ln >= self.edge_base else 0
            if self.edge_back >= EDGE_UNDO:
                self.edge_t = None
                self.edge_first = None
                self.edge_cnt = 0
                self.edge_back = 0
            return
        hist = self.edge_hist
        hist.append((now, ln))
        while hist and now - hist[0][0] > EDGE_STATIC + 0.3:
            hist.pop(0)
        if self.edge_base is None:
            if len(hist) >= 12 and now - hist[0][0] >= EDGE_STATIC:
                lens = [v for _, v in hist]
                if min(lens) > 100 and max(lens) - min(lens) <= 1:
                    self.edge_base = int(np.median(lens))
            return
        if ln > self.edge_base + 1:
            self.edge_base = None
            self.edge_cnt = 0
            self.edge_first = None
            return
        if ln <= self.edge_base - 1:
            if self.edge_cnt == 0:
                self.edge_first = now
            self.edge_cnt += 1
            if self.edge_cnt >= EDGE_SUSTAIN:
                self.edge_t = self.edge_first
        else:
            self.edge_cnt = 0
            self.edge_first = None

    def tgt_templates(self, bw):
        key, lst = self.tgt_tpl
        if key == bw:
            return lst
        base = self.template_base
        lst = []
        if base is not None:
            s_est = 0.036 * bw / max(base.shape)
            img = Image.fromarray((base * 255).astype(np.uint8))
            cur = max(0.3, s_est * 0.7)
            while cur <= s_est * 1.4:
                w, h = (max(6, int(img.width * cur)), max(6, int(img.height * cur)))
                t = np.asarray(img.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0
                if t.sum() >= 8:
                    tz = t - t.mean()
                    norm = float(np.sqrt((tz ** 2).sum()))
                    if norm > 0.001:
                        lst.append((round(cur, 2), tz, norm))
                cur += 0.05
        self.tgt_tpl = (bw, lst)
        return lst

    def tgt_scan(self, now):
        r = self.cfg.get('hp')
        if not isinstance(r, dict) or self.capture_paused():
            self.tgt_hits = 0
            return
        w = int(r['w'])
        rect = {'x': int(r['x'] + 0.40 * w), 'y': int(r['y'] - 0.045 * w), 'w': int(0.60 * w), 'h': int(0.05 * w)}
        if rect['y'] < 0 or not region_fits(rect, self.mon):
            self.tgt_hits = 0
            return
        tl = self.tgt_templates(w)
        if not tl:
            self.tgt_hits = 0
            return
        score, _ = best_match(redness(self.grab(rect)), tl)
        if score >= TGT_THR:
            self.tgt_hits += 1
            if self.tgt_hits == 1:
                self.tgt_first = now
        else:
            self.tgt_hits = max(self.tgt_hits - 1, 0)

    def write_start_log(self):
        try:
            def rel(v):
                return 'none' if v is None else f'{v - self.t0:+.2f}'
            line = (f"{time.strftime('%Y-%m-%d %H:%M:%S')}  final={self.final:.2f}s  start_used={self.start_src or '?'}  "
                    f"hp_start_vs_used={rel(self.log_hp_t0)}  edge_start_vs_used={rel(self.log_edge_t0)}  target_icon_start_vs_used={rel(self.log_tgt_t0)}  stop={self.stop_reason or '?'}  stop_backdated={self.stop_gap:.2f}s\n")
            with open(os.path.join(APP_DIR, 'start_log.txt'), 'a', encoding='utf-8') as fh:
                fh.write(line)
        except Exception:
            pass

    def finish_timer(self, end, now=None):
        now = time.perf_counter() if now is None else now
        self.final = max(float(end) - self.t0, 0.0)
        self.stop_gap = now - float(end)
        self.write_start_log()
        self.stop_reason = ''
        self.tgt_hits = 0
        self.done_at = now
        self.tstate = 'done'
        self.hp_start_t = None
        self.panel_t = None
        self.panel_cand = None
        self.panel_hist = []
        self.hp_track_reset()
        if self.icon_gone_since is not None and now - self.icon_gone_since >= 1.0:
            self.need_absent = False
        else:
            self.need_absent = True
            self.icon_gone_since = None
        self.icon_hits = 0
        self.zero_since = None
        self.resume_at = None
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
                rec['read_from'] = now + DONE_DELAY if self.can_read_dmg() else now
                rec['read_until'] = rec['read_from'] + DONE_READ if self.can_read_dmg() else now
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
        if self.capture_paused():
            if not self.pause_revalidate:
                self.on_capture_pause()
            if self.tstate == 'run':
                text = fmt_time(now - self.t0)
            elif self.tstate == 'done':
                text = fmt_time(self.final)
            else:
                self.timer_var.set('')
                return None
            self.timer_var.set(text)
            return text
        if self.pause_revalidate:
            if self.resume_at is None:
                self.resume_at = now
            if not (self.cfg.get('hp') and 'f0' in self.cfg['hp']):
                self.pause_revalidate = False
        if self.pause_revalidate:
            if self.tstate == 'run':
                if self.frame_no % 2 == 0:
                    self.scan_icon(now)
                text = fmt_time(now - self.t0)
            elif self.tstate == 'done':
                text = fmt_time(self.final)
            else:
                self.timer_var.set('')
                return None
            self.timer_var.set(text)
            return text
        if self.tstate in ('idle', 'done'):
            if self.cfg.get('timer_on') and self.bar_state == 'fill' and not self.hp_shaded:
                self.edge_scan(now)
            if self.frame_no % 2 == 0:
                self.scan_icon(now)
                self.panel_scan(now)
                if self.cfg.get('timer_on'):
                    self.tgt_scan(now)
                else:
                    self.tgt_hits = 0
            icon_go = self.icon_hits >= 2 and (self.bar_state == 'fill' or not self.cfg.get('hp'))
            if not self.need_absent and (icon_go or self.hp_start_t is not None):
                self.close_rec(now)
                tgt_est = self.tgt_first - TGT_LAG if self.tgt_hits >= TGT_HITS else None
                if icon_go:
                    self.t0 = self.icon_first
                    self.start_src = 'icon'
                    self.log_hp_t0 = None
                else:
                    self.t0 = self.hp_start_t - HP_START_LAG
                    self.start_src = 'hp'
                    self.log_hp_t0 = self.t0
                    if self.edge_t is not None:
                        e_est = self.edge_t - EDGE_LAG
                        self.log_edge_t0 = e_est
                        if -PANEL_WINDOW <= self.t0 - e_est <= EDGE_AHEAD:
                            self.t0 = e_est
                            self.start_src = 'edge'
                self.log_tgt_t0 = tgt_est
                self.tgt_done = icon_go
                if tgt_est is not None and self.start_src == 'hp':
                    self.apply_tgt(tgt_est)
                self.hp_start_t = None
                self.hp_track_reset()
                self.tstate = 'run'
                self.hp_seen = False
                self.fill_last = now
                self.zero_since = None
                self.resume_at = None
                self.icon_last = now
                self.last_team_job = 0.0
                self.run_started = now
                self.rec_start(now)
        if self.tstate == 'run' and not self.tgt_done:
            if now - self.run_started > TGT_REFINE_WINDOW:
                self.tgt_done = True
            else:
                if self.frame_no % 2 == 0:
                    self.tgt_scan(now)
                if self.tgt_hits >= TGT_HITS:
                    self.log_tgt_t0 = self.tgt_first - TGT_LAG
                    self.apply_tgt(self.log_tgt_t0)
                    self.tgt_done = True
        if self.tstate == 'run':
            st = self.bar_state
            if st == 'fill' or self.qi_cand == 'fill' or (st == 'empty' and not self.icon_ready()):
                self.icon_last = now
                self.icon_gone_since = None
            elif self.frame_no % 2 == 0:
                self.scan_icon(now)
            if st == 'fill':
                self.fill_last = now
            if st == 'fill' and self.last_pct.get('hp', 0.0) > 0.0:
                self.hp_seen = True
                self.zero_since = None
            icon_absent = not self.icon_ready() or (now - self.icon_last >= STOP_CONFIRM and (self.resume_at is None or now - self.resume_at >= STOP_CONFIRM))
            if self.hp_seen:
                if self.cfg['stop_gone_on'] and st == 'gone' and (self.gone_since is not None):
                    if now - self.gone_since >= STOP_CONFIRM and icon_absent:
                        self.stop_reason = 'gone'
                        self.finish_timer(self.stop_end(), now)
                elif self.cfg['stop_gone_on'] and st == 'empty' and self.icon_ready() and icon_absent and (self.hp_fill_last <= HP_ZERO_MAX):
                    self.stop_reason = 'empty'
                    self.finish_timer(max(self.icon_last, self.state_t), now)
                elif self.cfg['stop_gone_on'] and st == 'shield' and self.icon_ready() and (now - self.icon_last >= SHIELD_STOP_AFTER):
                    self.stop_reason = 'shield'
                    self.finish_timer(self.icon_last, now)
                elif self.cfg['stop_zero_on'] and st == 'empty' and (self.hp_fill_last <= HP_ZERO_MAX):
                    if self.zero_since is None:
                        self.zero_since = self.state_t
                    if now - self.zero_since >= float(self.cfg['stop_delay']):
                        end = self.zero_since if self.cfg['stop_at_zero'] else now
                        self.stop_reason = 'zero'
                        self.finish_timer(end, now)
                elif st != 'empty':
                    self.zero_since = None
            if self.tstate == 'run' and st != 'fill' and now - self.fill_last >= FILL_LOST_STOP and (not self.icon_ready() or now - self.icon_last >= SHIELD_STOP_AFTER):
                end = self.icon_last if self.icon_ready() else self.fill_last
                self.stop_reason = 'fill-lost'
                self.finish_timer(end, now)
        if self.tstate == 'run':
            pending = self.hp_seen and self.cfg['stop_gone_on'] and (self.bar_state == 'gone') and (self.gone_since is not None) and self.icon_ready() and (now - self.icon_last >= 0.5)
            text = fmt_time((self.stop_end() if pending else now) - self.t0)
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
        self.hud_update_state()

    def _tbox_size(self):
        tbox = getattr(self, 'tbox', None)
        tw = th = 0
        if tbox is not None:
            for fn in ('winfo_width', 'winfo_reqwidth'):
                try:
                    v = int(getattr(tbox, fn)())
                    if v > tw:
                        tw = v
                except Exception:
                    pass
            for fn in ('winfo_height', 'winfo_reqheight'):
                try:
                    v = int(getattr(tbox, fn)())
                    if v > th:
                        th = v
                except Exception:
                    pass
        return (max(60, tw), max(40, th))

    def _place_tbox(self):
        tbox = getattr(self, 'tbox', None)
        m = self.mon
        if tbox is None or not m or not hasattr(tbox, 'geometry'):
            return
        tw, th = self._tbox_size()
        res = f"{int(m['width'])}x{int(m['height'])}"
        lp = self.cfg.get('layout_pos')
        lpos = lp.get(res) if isinstance(lp, dict) else None
        rel = lpos.get('team_box_rel') if isinstance(lpos, dict) else None
        px = py = None
        if isinstance(rel, (list, tuple)) and len(rel) == 2:
            try:
                px, py = (int(m['left']) + int(rel[0]), int(m['top']) + int(rel[1]))
            except (TypeError, ValueError):
                pass
        if px is None:
            pos = self.cfg.get('team_box_pos')
            if isinstance(pos, (list, tuple)) and len(pos) == 2:
                try:
                    px, py = (int(pos[0]), int(pos[1]))
                except (TypeError, ValueError):
                    pass
        if px is None:
            px, py = (20 + int(m['left']), 20 + int(m['top']))
        px, py = clamp_box_origin(px, py, tw, th, m)
        try:
            tbox.geometry(f'+{px}+{py}')
        except Exception:
            pass

    def reset_overlay_positions(self):
        for k in ('pos_hp', 'pos_qi', 'pos_timer'):
            self.cfg.pop(k, None)
        self.cfg['team_box_pos'] = None
        m = self.mon
        lp = self.cfg.get('layout_pos')
        if m and isinstance(lp, dict):
            lp.pop(f"{int(m['width'])}x{int(m['height'])}", None)
        for dt in (getattr(self, 'dtext', None) or {}).values():
            dt.sig = None
        self._place_tbox()
        self.touch()
        self.set_status('Overlay positions reset.')

    def build_team_box(self):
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
        self.tb_rows = tk.Frame(inner, bg=BG)
        self.tb_rows_sig = None
        self.apply_team_style()
        for w in (self.tbox, inner, t, self.tb_val, self.tb_rows):
            w.bind('<ButtonPress-1>', self.tb_press)
            w.bind('<B1-Motion>', self.tb_move)
            w.bind('<ButtonRelease-1>', self.tb_release)
            w.configure(cursor='fleur')
        self._place_tbox()
        self.tbox.withdraw()

    def apply_team_style(self):
        if self.tbox is None:
            return
        on = bool(self.cfg.get('team_bg_on', False))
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
        self.tb_rows.configure(bg=bg)
        self.tb_rows_sig = None

    def update_dlist(self, rec, fresh, collapsed):
        rows = []
        if rec is not None and self.tstate in ('run', 'done') and not collapsed:
            for k, total in rec['dmg'].items():
                try:
                    total = float(total)
                except (TypeError, ValueError):
                    continue
                rows.append((total, self.display_name(rec, k), rec['dps'].get(k), k in fresh))
            rows.sort(key=lambda r: -r[0])
        sig = tuple((n, int(t), None if d is None else round_dps(d), f) for t, n, d, f in rows)
        if sig == self.tb_rows_sig:
            return
        self.tb_rows_sig = sig
        for w in self.tb_rows.winfo_children():
            w.destroy()
        if not rows:
            self.tb_rows.pack_forget()
            return
        on = bool(self.cfg.get('team_bg_on', False))
        bg = self.valid_color('team_bg') if on else BOX_KEY
        fg = self.valid_color('team_fg')
        size = max(8, min(60, int(self.cfg.get('team_size', 18))))
        self.tb_rows.pack(fill='x', padx=8, pady=(0, 6))
        small = max(9, int(size / 1.5))
        rh = int(small * 2.5)
        W = max(340, int(size * 19))
        total_all = sum(r[0] for r in rows) or 1.0
        cv = tk.Canvas(self.tb_rows, width=W, height=rh * len(rows), bg=bg, highlightthickness=0, bd=0, cursor='fleur')
        cv.pack()
        for i, (total, name, dps, ok) in enumerate(rows):
            y0 = i * rh + 2
            y1 = (i + 1) * rh - 2
            cv.create_rectangle(0, y0, W, y1, fill=BAR_TRACK, outline='')
            cv.create_rectangle(0, y0, max(3, int(W * total / total_all)), y1, fill=BAR_FILL if ok else BAR_STALE, outline='')
            ym = (y0 + y1) // 2
            col = fg if ok else STALE_FG
            cv.create_text(8, ym, text=name, anchor='w', fill=col, font=('Segoe UI', small, 'bold'))
            cv.create_text(W - 8, ym, text=f'{int(total):,}', anchor='e', fill=col, font=('Segoe UI', small, 'bold italic'))
            if dps is not None:
                cv.create_text(W - 12 - int(small * 9.5), ym, text=fmt_dps(dps) + '/s', anchor='e', fill=GOLD if ok else STALE_FG, font=('Segoe UI', max(7, small - 2), 'bold'))
        cv.bind('<ButtonPress-1>', self.tb_press)
        cv.bind('<B1-Motion>', self.tb_move)
        cv.bind('<ButtonRelease-1>', self.tb_release)
        self.clamp_tbox()

    def clamp_tbox(self):
        try:
            self.tbox.update_idletasks()
            tw, th = self._tbox_size()
            x, y = clamp_box_origin(int(self.tbox.winfo_x()), int(self.tbox.winfo_y()), tw, th, self.mon)
            self.tbox.geometry(f'+{x}+{y}')
        except Exception:
            pass

    def tb_press(self, e):
        self.tb_moved = False
        self.tb_down = e.widget
        self.tb_off = (e.x_root - self.tbox.winfo_x(), e.y_root - self.tbox.winfo_y())

    def tb_move(self, e):
        self.tb_moved = True
        m = self.mon
        tw, th = self._tbox_size()
        x, y = clamp_box_origin(e.x_root - self.tb_off[0], e.y_root - self.tb_off[1], tw, th, m)
        self.tbox.geometry(f'+{x}+{y}')

    def tb_release(self, e):
        if not getattr(self, 'tb_moved', True) and getattr(self, 'tb_down', None) is self.tb_title:
            self.setv('tbox_collapsed', not self.cfg.get('tbox_collapsed', False))
            self.tb_title_last = None
            return
        m = self.mon
        tw, th = self._tbox_size()
        x, y = (int(self.tbox.winfo_x()), int(self.tbox.winfo_y()))
        if m:
            x, y = clamp_box_origin(x, y, tw, th, m)
            res = f"{int(m['width'])}x{int(m['height'])}"
            lp = self.cfg.get('layout_pos')
            if not isinstance(lp, dict):
                lp = self.cfg['layout_pos'] = {}
            lp.setdefault(res, {})['team_box_rel'] = [x - int(m['left']), y - int(m['top'])]
        self.setv('team_box_pos', [x, y])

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
            'done_at': None, 'read_from': None, 'read_until': None, 'wait_until': None,
            'finalized': False, 'pending_save': False, 'stop_save_at': None,
            'folder': None, 'in_flight': 0,
            'dmg': {}, 'dmg_rej': {}, 'dmg_t': {}, 'dmg_trunc': set(),
            'dmg_raw': {}, 'dps': {}, 'key_slot': {}, 'team_dps': None,
            'roster': self.team_roster(), 'unsure': [], 'dmg_sample_t': None, 'dmg_full': {}, 'gaps': [],
        }
        self.rec_last = 0.0
        if not self.capture_paused():
            self.pct_stale = set()

    def rec_sample(self, now):
        if self.capture_paused() or self.pause_revalidate:
            return
        if self.rec is None or self.tstate != 'run' or now - self.rec_last < 0.25:
            return
        if len(self.rec['s']) >= 40000:
            return
        self.rec_last = now
        stale = self.pct_stale or ()
        hp = round(self.last_pct['hp'], 1) if self.cfg.get('hp') and 'hp' in self.last_pct and 'hp' not in stale else None
        qi = round(self.last_pct['qi'], 1) if self.cfg.get('qi') and 'qi' in self.last_pct and 'qi' not in stale else None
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

    def write_fight(self, rec, final, now, stale_ref=None):
        root = os.path.join(APP_DIR, 'Fights')
        staged = {}
        folder = rec.get('folder')
        created_folder = False
        try:
            data = build_fight_data(rec, final, self.cfg['hp_text'], self.cfg['qi_text'], stale_ref=stale_ref)
            if not folder:
                stamp = time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(rec['wall']))
                folder, n = (os.path.join(root, stamp), 2)
                while os.path.exists(folder):
                    folder, n = (os.path.join(root, f'{stamp}_{n}'), n + 1)
                os.makedirs(folder, exist_ok=False)
                created_folder = True
            else:
                os.makedirs(folder, exist_ok=True)
            for ext, writer in (('.csv', write_fight_csv), ('.html', write_fight_html), ('.png', render_fight_png)):
                fd, tmp_path = tempfile.mkstemp(prefix='.fight_', suffix=ext, dir=folder)
                os.close(fd)
                staged[ext] = tmp_path
                writer(tmp_path, data)
                if not (os.path.isfile(tmp_path) and os.path.getsize(tmp_path) > 0):
                    raise OSError(f'Incomplete export for {ext}')
            base = os.path.join(folder, 'fight')
            for ext in ('.csv', '.html', '.png'):
                os.replace(staged[ext], base + ext)
                staged.pop(ext, None)
            rec['folder'] = folder
            self.set_status(f'Saved to Fights/{os.path.basename(folder)} (png, html, csv)', now)
        except Exception as e:
            for tmp_path in staged.values():
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            if created_folder and folder:
                try:
                    os.rmdir(folder)
                except OSError:
                    pass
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
                latest_dmg = max((cur.get('dmg_sample_t') or 0.0), max(cur.get('dmg_t', {}).values(), default=0.0))
                stale_ref = t_save if (stuck and t_save is not None and latest_dmg <= t_save) else None
                self.write_fight(cur, max(now - cur['t0'], 0.1), now, stale_ref=stale_ref)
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
                cons = Counter(s['votes']).most_common(1)[0][0]
                out.append({'id': s['id'], 'key': cons, 'keys': name_variants(cons), 'name': Counter(raws).most_common(1)[0][0] if raws else ''})
        return out

    def same_player_new_name(self, rec, r):
        for k0, v0 in rec['dmg'].items():
            if abs(float(v0) - float(r['value'])) <= max(1.0, 0.002 * float(r['value'])):
                a, b = (rec['dmg_full'].get(k0, k0), r['key'])
                n = 0
                while n < min(len(a), len(b)) and a[n] == b[n]:
                    n += 1
                if n >= 4:
                    return True
        return False

    def place_keys(self, rec):
        roster, keys = (rec['roster'], list(rec['dmg']))
        sc = [[name_score(rec['dmg_full'].get(k, k), k in rec['dmg_trunc'], s.get('keys', ())) for s in roster] for k in keys]
        ex = [[k not in rec['dmg_trunc'] and rec['dmg_full'].get(k, k) == (s.get('key') or max(s['keys'], key=len)) for s in roster] for k in keys]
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
        self._reval_dmg_if_needed(len(self.team_slots))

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
        if rec is self.rec and not is_final:
            rec['roster'] = self.team_roster()
        rows = parse_damage_rows(lines)
        cur_dmg = self.cfg.get('dmg_area')
        expected = len(self.team_slots) or self.hud_team_count or 0
        if rec is self.rec and isinstance(cur_dmg, dict) and cur_dmg.get('source') == 'auto' and expected >= 2:
            if 0 < len(rows) < expected:
                self.dmg_short_reads += 1
                if self.dmg_short_reads >= 3:
                    if self.hud_reval is None:
                        self.hud_reval = set()
                    if 'dmg_area' not in self.hud_reval:
                        self.hud_reval.add('dmg_area')
                        self.hud_dmg_ocr = None
                        self.hud_update_state()
            elif len(rows) >= expected:
                self.dmg_short_reads = 0
        roster_now = rec['roster'] or self.team_roster()
        if len(roster_now) >= 2 and len(rows) > len(roster_now):
            ranked = sorted(((name_score(r['key'], r['trunc'], sl.get('keys', ())), i, j) for i, r in enumerate(rows) for j, sl in enumerate(roster_now)), reverse=True)
            used_rows, used_slots_now = set(), set()
            for _v, i, j in ranked:
                if i not in used_rows and j not in used_slots_now:
                    used_rows.add(i)
                    used_slots_now.add(j)
            rows = [r for i, r in enumerate(rows) if i in used_rows]
        keys, trunc, full = (list(rec['dmg']), rec['dmg_trunc'], rec['dmg_full'])
        roster_keys = {s.get('key') or max(s['keys'], key=len) for s in rec['roster'] if s.get('keys') or s.get('key')}
        sc = []
        for r in rows:
            row_sc = []
            for k in keys:
                fk = full.get(k, k)
                if not r['trunc'] and k not in trunc and r['key'] != fk and r['key'] in roster_keys and fk in roster_keys:
                    row_sc.append(0.0)
                else:
                    row_sc.append(id_score(r['key'], r['trunc'], fk, k in trunc))
            sc.append(row_sc)
        ex = [[r['key'] == full.get(k, k) and r['trunc'] == (k in trunc) for k in keys] for r in rows]
        assign, unsure = match_unique(sc, ex, ID_THR)
        new_keys = [r['key'] for i, r in enumerate(rows) if i not in assign and max(sc[i], default=0.0) < ID_THR]
        got = set()
        for i, r in enumerate(rows):
            if i in assign:
                k = keys[assign[i]]
                is_new = False
            elif i in unsure or max(sc[i], default=0.0) >= ID_THR or new_keys.count(r['key']) > 1:
                unsure.add(i)
                continue
            elif (not is_final) and self.same_player_new_name(rec, r):
                unsure.add(i)
                continue
            else:
                if is_final:
                    if rec['roster']:
                        used_slots = set(rec['key_slot'].values())
                        if not any((name_score(r['key'], r['trunc'], s.get('keys', ())) >= 0.75 for s in rec['roster'] if s['id'] not in used_slots)):
                            continue
                    else:
                        cand = rec.setdefault('final_new', {})
                        prev = cand.get(r['key'])
                        if prev is None or ts <= prev[1]:
                            if prev is None:
                                cand[r['key']] = (r['value'], ts)
                            continue
                        pv, pt = prev
                        cap = pv + max(pv * 0.6, 80000) * min(max(ts - pt, 1.0), 2.0)
                        if not pv <= r['value'] <= cap:
                            cand[r['key']] = (r['value'], ts)
                            continue
                        cand.pop(r['key'], None)
                rk = r['key']
                if rk in rec['dmg']:
                    n = 2
                    while f'{rk}#{n}' in rec['dmg']:
                        n += 1
                    k = f'{rk}#{n}'
                else:
                    k = rk
                is_new = True
            if not self.accept_damage(rec, k, r['value'], ts, is_final):
                continue
            got.add(k)
            if is_new:
                if k != r['key']:
                    full[k] = r['key']
                if r['trunc']:
                    trunc.add(k)
                rec['dmg_raw'][k] = r['raw']
            elif not r['trunc'] and k in trunc:
                full[k] = r['key']
                trunc.discard(k)
                rec['dmg_raw'][k] = r['raw']
            elif k not in rec['dmg_raw']:
                rec['dmg_raw'][k] = r['raw']
        rec['unsure'] = [rows[i]['raw'] for i in sorted(unsure)]
        rec['key_slot'] = self.place_keys(rec)
        if is_final:
            self.settle_dps(rec, rec['final'])
        else:
            if not (self.stop_pending() and self.gone_since is not None and ts > self.gone_since):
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
        want_box = bool(self.cfg.get('team_box_on')) and bool(self.show.get()) and (not self.hidden or self.box_preview.get())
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
                title = 'TEAM DPS'
            else:
                val = fmt_dps(sum((rec['dps'][k] for k in fresh)))
                if len(fresh) < len(ages):
                    title = 'TEAM DPS'
        if val != self.tb_last:
            self.tb_val.configure(text=val)
            self.tb_last = val
        tt = getattr(self, 'tb_title', None)
        collapsed = bool(self.cfg.get('tbox_collapsed', False))
        title = ('▸ ' if collapsed else '▾ ') + title
        if tt is not None and title != getattr(self, 'tb_title_last', None):
            tt.configure(text=title)
            self.tb_title_last = title
        try:
            fresh_keys = set(self.rec_freshness(rec, now)[0]) if rec is not None and self.tstate in ('run', 'done') else set()
            self.update_dlist(rec, fresh_keys, collapsed)
        except Exception:
            log_error('dlist')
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
            msg = 'Open Total Damage to enable DPS' if self.cfg.get('auto_hud', True) else 'Mark the damage panel area'
        elif self.cfg.get('dps_on') and (not self.cfg.get('team_area')):
            msg = 'Looking for team list' if self.cfg.get('auto_hud', True) else 'Mark the team list area'
        else:
            msg = self.dps_info
        if msg != self.dps_msg.get():
            self.dps_msg.set(msg)
        if not w.ready:
            return
        running = self.tstate == 'run'
        reading = running or (self.tstate == 'done' and self.rec is not None and (not self.rec['finalized']) and (self.rec['read_until'] is not None) and (now <= self.rec['read_until']) and (self.rec['read_from'] is None or now >= self.rec['read_from']))
        if reading and self.rec is not None and self.cfg.get('dmg_area') and (now - self.last_dmg_job >= OCR_DMG_EVERY) and (w.jobs.qsize() < 2):
            img = self.grab_region('dmg_area')
            if img is not None and w.submit('dmg', img, now, self.rec['id']):
                self.rec['in_flight'] += 1
                self.last_dmg_job = now
        if self.cfg.get('dps_on') and self.cfg.get('team_area'):
            every = OCR_TEAM_EVERY if running else OCR_TEAM_IDLE
            if now - self.last_team_job >= every and w.jobs.qsize() < 2:
                img = self.grab_region('team_area')
                if img is not None:
                    last = self.same.get('team')
                    if last is not None and now - last[1] < SAME_MAX and same_picture(img, last[0]):
                        self.last_team_job = now
                    elif w.submit('team', img, now):
                        self.last_team_job = now
                        self.same['team'] = (img, now, False)
        self.ocr_drain()
        self.finalize_tick(now)

    def draw_dps(self, now=None):
        if not (self.cfg.get('dps_on') and self.cfg.get('dps_inline', False) and self.show.get() and (not self.hidden) and (self.tstate in ('run', 'done'))):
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
        updated = 0
        auto_updated = False
        for k in ('hp', 'qi'):
            r = self.cfg.get(k)
            if not isinstance(r, dict):
                continue
            img = self.grab_region(k)
            if img is not None and img.size > 0:
                try:
                    cal = calibrate(img)
                except Exception:
                    continue
                r.update(cal)
                updated += 1
                if r.get('source') == 'auto':
                    auto_updated = True
                elif r.get('source') == 'manual':
                    self.cfg.setdefault('manual_backup', {})[k] = dict(r)
        if updated == 0:
            if self.capture_paused():
                self.status.set(self.client_pause_reason or 'Capture paused.')
            else:
                self.status.set('Nothing to recalibrate.')
            return False
        if auto_updated:
            self.save_auto_profile()
        self.touch()
        self.status.set('Colours recalibrated.')
        return True

    def mark(self, key):
        if self.capture_paused():
            self.status.set(self.client_pause_reason or 'Capture paused.')
            return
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
            self.save_manual_region(key, x0, y0, x1, y1)
        c.bind('<ButtonPress-1>', down)
        c.bind('<B1-Motion>', move)
        c.bind('<ButtonRelease-1>', up)
        win.bind('<Escape>', lambda e: finish())
        win.focus_force()

    def save_manual_region(self, key, x0, y0, x1, y1):
        if self.capture_paused():
            self.status.set(self.client_pause_reason or 'Capture paused.')
            return False
        if x1 - x0 < 10 or y1 - y0 < 2:
            self.status.set('Area too small.')
            return False
        r = {'x': int(x0), 'y': int(y0), 'w': int(x1 - x0), 'h': int(y1 - y0), 'source': 'manual'}
        if not region_fits(r, self.mon):
            self.status.set('Marked area is outside the current window.')
            return False
        if key in ('hp', 'qi'):
            try:
                img = self.grab(r)
                if img is None or img.size == 0:
                    raise ValueError('empty capture')
                cal = calibrate(img)
            except Exception:
                self.status.set('Could not capture bar pixels.')
                return False
            r.update(cal)
        if self.hud_reval is not None:
            self.hud_reval.discard(key)
        if key == 'icon':
            self.icon_scale = None
            self.clear_name_state()
            self.ensure_icon_templates(min(r['w'], r['h']))
            try:
                if hud_match_diamond(np.ascontiguousarray(self.grab(r)[:, :, :3]))[0] >= 0.40:
                    r['kind'] = 'diamond'
            except Exception:
                pass
        elif key == 'team_area':
            self.team_slots = []
            self.last_team_job = 0.0
        elif key == 'dmg_area':
            self.dmg_short_reads = 0
        self.cfg[key] = r
        self.cfg.setdefault('manual_backup', {})[key] = dict(r)
        if key == 'icon':
            self.update_icon_preview()
        if key in ('hp', 'qi') and self.pct_stale:
            self.pct_stale.discard(key)
        if self.all_enabled_manual():
            self.client_found = True
            self.client_paused = False
            self.client_pause_reason = ''
            self.pause_revalidate = False
            self.resume_at = None
            self.pct_stale = set()
        self.touch()
        self.hud_update_state()
        label = {'icon': 'Icon', 'team_area': 'Team list', 'dmg_area': 'Damage panel'}.get(key, key.upper())
        self.status.set(f'{label} area saved.')
        return True

    def draw_at(self, cx, cy, text, color, size, anchor='center'):
        font = ('Segoe UI', size, 'bold')
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            self.canvas.create_text(cx + dx, cy + dy, text=text, font=font, fill='black', anchor=anchor)
        self.canvas.create_text(cx, cy, text=text, font=font, fill=color, anchor=anchor)

    def panel_scan(self, now):
        r = self.cfg.get('dmg_area')
        if not isinstance(r, dict) or not self.cfg.get('timer_on') or self.bar_state != 'fill' or self.hp_shaded or self.panel_t is not None or self.need_absent:
            self.panel_hist = []
            self.panel_cand = None
            return
        img = self.grab_region('dmg_area')
        if img is None:
            return
        w = img.shape[1]
        col = img[:, int(w * 0.55):, :3].astype(np.float32)
        luma = col[:, :, 2] * 0.299 + col[:, :, 1] * 0.587 + col[:, :, 0] * 0.114
        c = int((luma > 200).sum())
        hist = self.panel_hist
        hist.append((now, c))
        while hist and now - hist[0][0] > 2.5:
            hist.pop(0)
        cand = self.panel_cand
        if cand is not None:
            base, level, t_first = cand
            if c < base + 0.5 * (level - base) if level > base else c > base + 0.5 * (level - base):
                self.panel_cand = None
            elif now - t_first >= PANEL_HOLD:
                self.panel_t = t_first
                self.panel_cand = None
                self.panel_hist = []
            return
        old = [v for t, v in hist if now - t >= 0.4]
        if len(old) < 5:
            return
        base = float(np.median(old))
        if max(old) - min(old) <= max(40.0, 0.25 * base) and abs(c - base) >= max(60.0, 0.3 * base):
            self.panel_cand = (base, float(c), now)

    def hp_track_reset(self):
        self.edge_reset()
        self.hpt_base = None
        self.hpt_first = None
        self.hpt_n = 0
        self.hpt_t2 = None
        self.hpt_pts = []

    def hp_track(self, now, raw):
        if self.tstate == 'run' or self.hp_start_t is not None or not self.cfg.get('timer_on'):
            return
        smooth = self.last_pct.get('hp', raw)
        if self.hpt_base is None or smooth > self.hpt_base:
            self.hpt_base = smooth
            self.hpt_first = None
            self.hpt_pts = []
            return
        dip = self.hpt_base - smooth
        if self.panel_t is not None:
            if now - self.panel_t > PANEL_WINDOW:
                self.panel_t = None
            elif dip >= HP_DIP_PANEL:
                self.hp_start_t = self.panel_t - PANEL_LAG
                return
        if dip < HP_DIP_RECOVER:
            self.hpt_first = None
            self.hpt_pts = []
            return
        if self.hpt_first is None:
            if dip < HP_DIP_BEGIN:
                return
            self.hpt_first = now
        if now - self.hpt_first > HP_DIP_WINDOW:
            self.hpt_base = smooth
            self.hpt_first = None
            self.hpt_pts = []
            return
        if dip >= HP_DIP_DONE:
            pt = self.panel_t if self.panel_t is not None else (self.panel_cand[2] if self.panel_cand is not None else None)
            if pt is not None and abs((pt - PANEL_LAG) - self.hpt_first) <= 3.0:
                self.hp_start_t = pt - PANEL_LAG
            else:
                self.hp_start_t = self.hpt_first - HP_START_LAG

    def push(self, key, value):
        hist = self.hist.setdefault(key, [])
        hist.append(value)
        del hist[:-5]
        self.last_pct[key] = float(np.median(hist))
        if self.pct_stale:
            self.pct_stale.discard(key)

    def own_text_spans(self, r):
        out = []
        for d in getattr(self, 'dtext', {}).values():
            if not getattr(d, 'shown', False):
                continue
            if d.cy + d.h / 2.0 - 5 <= r['y'] or d.cy - d.h / 2.0 + 5 >= r['y'] + r['h']:
                continue
            half = (d.w - 12) / 2.0 + 4
            out.append((round(d.cx - half) - r['x'], round(d.cx + half) - r['x']))
        return out

    def vote(self, cand, now):
        if cand == self.cand:
            self.cand_n += 1
        else:
            self.cand, self.cand_n, self.cand_t = (cand, 1, now)
        if (cand != self.bar_state or self.pause_revalidate) and self.cand_n >= CONFIRM_TICKS:
            if self.pause_revalidate and self.resume_at is None:
                self.resume_at = self.cand_t
            self.pause_revalidate = False
            self.bar_state = cand
            self.state_t = self.cand_t
            self.gone_since = self.cand_t if cand == 'gone' else None

    def update_hp(self, now):
        r = self.cfg.get('hp')
        if not r or 'f0' not in r:
            return False
        img = self.grab_region('hp')
        if img is None:
            return False
        spans = self.own_text_spans(r)
        seen = img
        if spans:
            img = hide_own_text(img, r, self.cfg['sens'], spans)
        cand, raw, k = bar_cand(img, r, self.cfg['sens'])
        self.hp_shaded = cand == 'fill' and self.tstate != 'run' and 'hp' in self.last_pct and bar_shaded(img, r, k)
        if self.hp_shaded:
            raw = self.last_pct['hp']
            self.edge_reset()
            self.panel_t = None
            self.panel_cand = None
            self.panel_hist = []
        if cand != 'fill' and spans:
            cand = region_look(cut_band(seen, r))
        if cand == 'empty' and self.tstate == 'run' and self.hp_fill_last > HP_ZERO_MAX:
            cand = 'gone'
        self.hp_now = cand
        if cand == 'fill':
            self.hp_k_last = k
        elif cand in ('shield', 'gone') and self.bar_state == 'fill' and self.hp_k_last > 0:
            kk, pur, ww = fill_strength(img, r, self.cfg['sens'])
            if kk >= 3 and pur >= 0.8 and abs(kk - self.hp_k_last) <= max(8, 0.04 * ww):
                cand = 'fill'
                self.hp_k_last = kk
        elif cand in ('shield', 'gone') and self.tstate == 'run' and self.hp_k_last > 0:
            kk, pur, ww = fill_strength(img, r, self.cfg['sens'])
            if pur >= 0.9 and kk >= 0.05 * ww and self.hp_k_last - 0.25 * ww <= kk <= self.hp_k_last + max(8, 0.04 * ww):
                cand = 'fill'
                self.hp_k_last = kk
        if cand == 'gone' and self.qi_cand not in (None, 'gone') and self.qi_shield_ok(now):
            cand = 'shield'
        self.vote(cand, now)
        if self.tstate != 'run' and self.bar_state == 'gone' and self.gone_since is not None and now - self.gone_since >= HP_GONE_RESET:
            self.hp_start_t = None
            self.hp_track_reset()
        if not self.pause_revalidate and cand == self.bar_state:
            if cand == 'fill':
                self.push('hp', raw)
                self.hp_fill_last = self.last_pct['hp']
                self.hp_track(now, raw)
            elif cand == 'empty' and self.hp_fill_last <= HP_ZERO_MAX:
                self.hist['hp'] = [0.0]
                self.last_pct['hp'] = 0.0
                if self.pct_stale:
                    self.pct_stale.discard('hp')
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
        img = self.grab_region('qi')
        if img is None:
            return
        spans = self.own_text_spans(r)
        seen = img
        if spans:
            img = hide_own_text(img, r, self.cfg['sens'], spans)
        self.qi_cand, raw, k = bar_cand(img, r, self.cfg['sens'])
        if self.qi_cand != 'fill' and spans:
            self.qi_cand = region_look(cut_band(seen, r))
        self.qi_data = (img, raw, k)

    def qi_looks_empty(self):
        r = self.cfg['qi']
        band = cut_band(self.qi_data[0], r)
        w = band.shape[1]
        head = band[:, 4:max(12, int(0.03 * w)), :3]
        frac = col_fraction(head, r['ref'], r['tol'] * self.cfg['sens'])
        if float((frac >= 0.5 * r['f0']).mean()) > 0.2:
            return False
        weight = np.array((0.114, 0.587, 0.299))
        return float(np.median(head @ weight)) < 0.62 * float(np.dot(r['ref'], weight))

    def update_qi(self, has_hp):
        if self.qi_data is None or self.pause_revalidate or (has_hp and self.hp_shaded):
            return
        if self.qi_cand not in ('fill', 'empty'):
            if not (has_hp and self.hp_now == 'fill' and self.bar_state == 'fill' and self.qi_looks_empty()):
                self.qi_zero_n = 0
                return
            self.qi_zero_n += 1
            if self.qi_zero_n >= CONFIRM_TICKS:
                self.push('qi', 0.0)
            return
        self.qi_zero_n = 0
        if has_hp and (self.bar_state not in ('fill', 'empty') or self.cand not in ('fill', 'empty')):
            return
        img, raw, k = self.qi_data
        self.push('qi', 0.0 if self.qi_cand == 'empty' else raw)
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
        if getattr(self, 'sct', None) is not None and getattr(self, 'ov', None) is not None:
            fg_now = _foreground_hwnd() if self.cfg.get('auto_hud', True) and not self.all_enabled_manual() else None
            fg_changed = fg_now is not None and fg_now != self.last_fg_hwnd
            if fg_changed or now - self.last_client_check >= CLIENT_POLL_EVERY:
                self.last_client_check = now
                if fg_now is not None:
                    self.last_fg_hwnd = fg_now
                try:
                    self.poll_game_client()
                except Exception:
                    pass
        try:
            self.hud_drain(now)
        except Exception:
            log_error('hud drain')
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
        if self.bar_state in ('gone', 'shield') or (self.bar_state == 'empty' and self.tstate != 'run'):
            if self.nofill_since is None:
                self.nofill_since = now
        else:
            self.nofill_since = None
        text = self.timer_step(now)
        try:
            self.rec_sample(now)
        except Exception:
            log_error('record')
        finalizing = self.rec is not None and self.tstate == 'done' and (not self.rec['finalized'])
        hide = self.cfg.get('auto_hide', True) and has_hp and (not self.pause_revalidate) and ((self.bar_state == 'gone' and self.gone_since is not None and now - self.gone_since >= float(self.cfg.get('hide_after', 5.0))) or (self.tstate != 'run' and self.nofill_since is not None and now - self.nofill_since >= float(self.cfg.get('hide_after', 5.0)))) and (not finalizing)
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
            self.draw_line()
        except Exception:
            log_error('hp line')
        try:
            self.dps_tick(now)
            self.draw_dps(now)
        except Exception:
            log_error('dps')
            self.dps_msg.set('DPS error (see gujaboss_error.log)')
        if self.hud_reval and self.tstate == 'run' and self.bar_state == 'fill' and has_hp and (not self.pause_revalidate):
            self.hud_reval.discard('hp')
            self.hud_reval.discard('qi')
        if self.hud_worker is not None and self.frame_no % 6 == 0:
            self.hud_update_state()
        if (self.rec and self.rec['pending_save']) or any(r['pending_save'] for r in self.pending_recs.values()):
            self.status.set('Finalizing damage…')
        elif self.client_paused and self.client_pause_reason and now >= self.status_until and self.cfg.get('auto_hud', True) and not self.all_enabled_manual():
            self.status.set(self.client_pause_reason)
        elif parts and now >= self.status_until:
            note = {'shield': '  (shield phase)', 'gone': '  (bar not visible)'}.get(self.bar_state, '') if has_hp else ''
            self.status.set('  |  '.join(parts) + note)
        elif not has_hp and not parts and now >= self.status_until and self.cfg.get('auto_hud', True):
            if cv2 is None:
                self.status.set('Auto-detect needs OpenCV (cv2). Use Mark buttons for manual setup.')
            elif self.all_enabled_manual():
                self.status.set('All regions are manual. Click Use auto (all) to use auto-detect.')
            else:
                self.status.set('Waiting for clear boss bars')
        return False

    def run(self):
        self.root.mainloop()
def lower_priority():
    if os.name != 'nt':
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)
    except Exception:
        pass

if __name__ == '__main__':
    wait_parent_exit()
    lower_priority()
    App().run()