import ctypes
import json
import os
import queue
import re
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser
import webbrowser
import mss
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image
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
        path = os.path.join(APP_DIR, 'gujaboss_lite_error.log')
        if os.path.exists(path) and os.path.getsize(path) > 200000:
            os.remove(path)
        with open(path, 'a', encoding='utf-8') as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {tag}\n{tb}\n")
    except Exception:
        pass
CONFIG = os.path.join(APP_DIR, 'gujaboss_lite_config.json')
ICON = os.path.join(RES_DIR, 'icon.ico')
TEMPLATE_USER = os.path.join(APP_DIR, 'icon_template.png')
TEMPLATE_BUNDLED = os.path.join(RES_DIR, 'icon_template.png')
KOFI_IMG = os.path.join(RES_DIR, 'kofi.png')
TRANSPARENT = '#010101'
INTERVAL_MS = 50
PREVIEW_W = 200
CONFIRM_TICKS = 4
STOP_CONFIRM = 2.0
HP_ZERO_MAX = 10.0
KOFI_URL = 'https://ko-fi.com/gujanig'
VERSION = '1.11'
BG = '#0a0a0a'
PANEL = '#161616'
GOLD = '#d4af37'
GOLD_DIM = '#7a6522'
TEXT = '#e8d9a8'
DEFAULT = {'hp': None, 'qi': None, 'sens': 1.0, 'font_size': 14, 'hp_text': '#ff6b6b', 'qi_text': '#bfe9ff', 'icon': None, 'timer_on': False, 'pre_count': 1.7, 'stop_delay': 1.0, 'stop_zero_on': False, 'stop_at_zero': False, 'stop_gone_on': True, 'match_thr': 0.6, 'show_hp_pct': True, 'show_qi_pct': True, 'hide_after': 5.0, 'auto_hide': True, 'reset_hotkey': 'F10', 'line_on': False, 'lines': [{'on': True, 'pct': 50.0, 'color': '#ffffff', 'len': 0, 'h': 4, 'w': 2}], 'hk_ver': 108, 'cfg_ver': 2, 'thr_ver': 1101}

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
    loaded = None
    for path in (CONFIG,):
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
    lines = cfg.get('lines')
    if loaded is not None and 'lines' not in loaded and 'line_pct' in loaded:
        lines = [{'pct': loaded.get('line_pct'), 'color': loaded.get('line_color'), 'len': loaded.get('line_len'), 'h': loaded.get('line_h'), 'w': loaded.get('line_w')}]
    for old in ('line_pct', 'line_color', 'line_len', 'line_h', 'line_w'):
        cfg.pop(old, None)
    cfg['lines'] = [norm_line(x) for x in lines] if isinstance(lines, list) else [dict(LINE_DEFAULT)]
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
        self.line_win = None
        self.line_ui = []
        self._line_lock = False
        self.load_templates()
        self.root = tk.Tk()
        self.root.title(f'Gujaboss Lite {VERSION}')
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
        title = tk.Label(bar, text='GUJABOSS LITE', bg=BG, fg=GOLD, font=('Segoe UI', 11, 'bold'), padx=10, pady=6)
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
        self.line_on = tk.BooleanVar(value=bool(self.cfg['line_on']))
        self.chk(left, 'Show lines', self.line_on, lambda: self.setv('line_on', bool(self.line_on.get())))
        self.btn(left, 'HP threshold', self.open_line_win)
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
        self.hk_target = 'reset_hotkey'
        self.hk_label()
        self.thr = self.scale(tf, 'Icon match', 0.4, 0.95, 0.01, 180, 'match_thr', float)
        self.timer_var = tk.StringVar(value='')
        tk.Label(tf, textvariable=self.timer_var, bg=BG, fg=GOLD, font=('Consolas', 20, 'bold')).pack(pady=(4, 0))
        self.icon_var = tk.StringVar(value='')
        tk.Label(tf, textvariable=self.icon_var, bg=BG, fg=TEXT, font=('Segoe UI', 9)).pack()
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

    def valid_color(self, c):
        try:
            self.root.winfo_rgb(c)
            return c
        except Exception:
            return LINE_DEFAULT['color']

    def paint_swatch(self, btn, color):
        try:
            r, g, b = [v // 256 for v in self.root.winfo_rgb(color)]
        except Exception:
            r = g = b = 0
        fg = '#000000' if (r * 299 + g * 587 + b * 114) / 1000 > 140 else '#ffffff'
        btn.configure(bg=color, fg=fg, activebackground=color, activeforeground=fg)

    def set_line(self, i, key, val):
        self.cfg['lines'][i][key] = val
        self.touch()

    def pick_line_color(self, i, btn):
        try:
            rgb, hx = colorchooser.askcolor(color=self.valid_color(self.cfg['lines'][i]['color']), parent=self.line_win or self.root, title='Choose line colour')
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
        self.paint_swatch(sw, self.valid_color(cfgl['color']))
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
        if not r or 'start0' not in r:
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
            self.canvas.create_rectangle(x0, int(round(cy - half)), x0 + w, int(round(cy + half)), fill=self.valid_color(ln.get('color')), outline='')

    def touch(self):
        if self.save_job is not None:
            try:
                self.root.after_cancel(self.save_job)
            except Exception:
                pass
        self.save_job = self.root.after(300, lambda: save_config(self.cfg))


    def quit(self):
        save_config(self.cfg)
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    def hk_label(self):
        text = 'Press a key... (Esc)' if self.hk_listening else f"Hotkey: {self.cfg['reset_hotkey']}"
        self.hk_btn.configure(text=text)

    def hk_listen(self):
        if self.hk_listening:
            return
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
        self.setv('reset_hotkey', text)
        self.hk_end()
        return 'break'

    def hk_end(self):
        self.root.unbind('<KeyPress>')
        self.hk_listening = False
        self.hk_down = True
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
        except Exception:
            log_error('hotkey')
        try:
            self.root.after(20, self.hk_poll)
        except Exception:
            pass

    def reset_timer(self):
        self.tstate = 'idle'
        self.final = 0.0
        self.zero_since = None
        self.icon_hits = 0
        self.icon_gone_since = None
        self.need_absent = True

    def scan_icon(self, now):
        r = self.cfg.get('icon')
        if not r:
            self.icon_var.set('Mark the icon area')
            return
        if not self.templates:
            self.icon_var.set('Icon not available')
            return
        g = redness(self.grab(r))
        thr = self.cfg['match_thr']
        scales = None
        if self.icon_scale is not None:
            scales = {round(self.icon_scale + d, 2) for d in (-0.1, 0.0, 0.1)}
        score, sc = best_match(g, self.templates, scales)
        if score < thr and scales is not None:
            score, sc = best_match(g, self.templates)
        self.icon_matched = score >= thr
        if self.icon_matched:
            self.icon_scale = sc
            self.icon_hits += 1
            if self.icon_hits == 1:
                self.icon_first = now
            self.icon_gone_since = None
            self.icon_last = now
            self.icon_var.set(f'Icon found (match {score:.2f})')
        else:
            self.icon_hits = 0
            if self.icon_gone_since is None:
                self.icon_gone_since = now
            elif self.need_absent and now - self.icon_gone_since >= 1.0:
                self.need_absent = False
            self.icon_var.set(f'Icon not found (match {score:.2f}, needs {thr:.2f})')

    def finish_timer(self, end):
        self.final = end - self.t0
        self.tstate = 'done'
        self.need_absent = True
        self.icon_hits = 0
        self.icon_gone_since = None
        self.zero_since = None

    def timer_step(self, now):
        if not self.cfg['timer_on']:
            self.timer_var.set('')
            self.icon_var.set('')
            return None
        if self.tstate in ('idle', 'done'):
            if self.frame_no % 2 == 0:
                self.scan_icon(now)
            if not self.need_absent and self.icon_hits >= 2:
                self.t0 = self.icon_first - float(self.cfg['pre_count'])
                self.tstate = 'run'
                self.hp_seen = False
                self.zero_since = None
                self.icon_last = now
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
                        self.finish_timer(self.gone_since)
                elif self.cfg['stop_zero_on'] and st == 'empty' and (self.hp_fill_last <= HP_ZERO_MAX):
                    if self.zero_since is None:
                        self.zero_since = self.state_t
                    if now - self.zero_since >= float(self.cfg['stop_delay']):
                        end = self.zero_since if self.cfg['stop_at_zero'] else now
                        self.finish_timer(end)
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








    def on_timer_toggle(self):
        self.setv('timer_on', bool(self.timer_on.get()))
        self.reset_timer()
        self.need_absent = False





    def icon_ready(self):
        return bool(self.cfg.get('icon')) and bool(self.templates)

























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
        prompt = {'icon': 'Drag a box around the boss icon. Esc to cancel'}.get(key, f'Drag a box from the left end to the right end of the {key.upper()} bar. Esc to cancel')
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
            self.cfg[key] = r
            self.touch()
            label = {'icon': 'Icon'}.get(key, key.upper())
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
        text = self.timer_step(now)
        hide = self.cfg.get('auto_hide', True) and has_hp and (self.bar_state == 'gone') and (self.gone_since is not None) and (now - self.gone_since >= float(self.cfg.get('hide_after', 5.0)))
        if hide and (not self.hidden) and (self.tstate == 'done'):
            self.reset_timer()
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
        if parts:
            note = {'shield': '  (shield phase)', 'gone': '  (bar not visible)'}.get(self.bar_state, '') if has_hp else ''
            self.status.set('  |  '.join(parts) + note)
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
        return False

    def run(self):
        self.root.mainloop()
if __name__ == '__main__':
    App().run()