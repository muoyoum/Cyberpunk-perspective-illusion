# Build a 20 s seamless-loop soundtrack: bgm bed + programmatic SFX synced to the camera timeline.
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt

SR = 44100
DUR = 20.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR

def hp(x, f, order=4):
    return sosfiltfilt(butter(order, f / (SR / 2), "highpass", output="sos"), x)

def lp(x, f, order=4):
    return sosfiltfilt(butter(order, f / (SR / 2), "lowpass", output="sos"), x)

def bp(x, lo, hi, order=3):
    sos = butter(order, [lo / (SR / 2), hi / (SR / 2)], "bandpass", output="sos")
    return sosfilt(sos, x)

def pan(mono, p):  # equal-power, p in [-1,1]
    l = mono * np.sqrt((1 - p) / 2) * np.sqrt(2)
    r = mono * np.sqrt((1 + p) / 2) * np.sqrt(2)
    return np.column_stack([l, r])

def place(stereo, t0, gain=1.0):
    i0 = int(t0 * SR)
    seg = stereo[: N - i0] * gain
    mix[i0 : i0 + len(seg)] += seg

# ---------------- 1. BGM bed with a crossfade loop so 20 s -> 0 s is continuous ----------------
_sr, src = wavfile.read("audio/bgm_src.wav")
src = src.astype(np.float32) / 32768.0
if src.ndim == 1:
    src = np.column_stack([src, src])
bed = src[:N].copy()
xf = int(1.2 * SR)  # crossfade tail with the head of the track
fade_in = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
fade_out = np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
tail = bed[-xf:].copy()
head = src[:xf].copy()
bed[-xf:] = tail * fade_out[:, None] + head * fade_in[:, None]
# short overall fades so the loop point is bulletproof
fi = int(0.25 * SR)
bed[:fi] *= np.linspace(0, 1, fi)[:, None]
bed[-fi:] *= np.linspace(1, 0, fi)[:, None]
mix = bed * 0.62

# ---------------- 2. rain bed: filtered stereo noise, continuous across the loop ----------------
rainL = lp(hp(rng.standard_normal(N), 450), 7800)
rainR = lp(hp(rng.standard_normal(N), 450), 7800)
lfo = 1 + 0.15 * np.sin(2 * np.pi * (4 / DUR) * t)  # 4 full cycles in 20 s -> loops cleanly
rain = np.column_stack([rainL, rainR])
rain /= np.abs(rain).max()
mix += rain * 0.10 * lfo[:, None]

# ---------------- helpers for one-shot SFX ----------------
def whoosh(t0, dur, lo, hi, level, p0, p1):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    x = bp(x, lo, hi)
    env = np.exp(-np.linspace(0, 3.2, n)) * (1 - np.exp(-np.linspace(0, 40, n)))
    x *= env
    tt = np.linspace(0, 1, n)
    L = x * np.sqrt((1 - (p0 + (p1 - p0) * tt)) / 2) * np.sqrt(2)
    R = x * np.sqrt((1 + (p0 + (p1 - p0) * tt)) / 2) * np.sqrt(2)
    place(np.column_stack([L, R]), t0, level)

def boom(t0, level=0.4):
    n = int(0.9 * SR)
    tt = np.arange(n) / SR
    f = 92 * np.exp(-tt * 3.2) + 48  # pitch drop 92 -> ~50 Hz
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) * np.exp(-tt * 3.4)
    thump = lp(rng.standard_normal(n), 160) * np.exp(-tt * 16)
    mono = tone + 0.6 * thump
    place(pan(mono, 0), t0, level)

def blip(t0, freq, p, level=0.08):
    n = int(0.12 * SR)
    tt = np.arange(n) / SR
    mono = np.sign(np.sin(2 * np.pi * freq * tt)) * 0.5 + np.sin(2 * np.pi * freq * tt)
    mono *= np.exp(-tt * 22)
    place(pan(mono, p), t0, level)

# ---------------- 3. corner reveals: whoosh + boom (snapped to musical onsets) ----------------
whoosh(7.95, 0.7, 500, 2400, 0.22, -0.7, 0.7); boom(8.2)            # c1W opens (onset 8.2)
whoosh(11.7, 0.7, 400, 2000, 0.2, 0.6, -0.6); boom(12.1, 0.32)     # high oblique
boom(14.5, 0.3); whoosh(14.35, 0.6, 600, 2600, 0.18, -0.5, 0.5)    # c2T (onset 14.5)
whoosh(16.55, 0.7, 500, 2400, 0.22, 0.7, -0.7); boom(16.7, 0.38)   # c2W opens (onset 16.7)

# ---------------- 4. monorail through the tower, 9.4-11.6 s, peak ~10.5, pans across ------------
i0, i1 = int(9.4 * SR), int(11.6 * SR)
m = i1 - i0
ttm = np.arange(m) / SR
rumb = lp(rng.standard_normal(m), 130)
shape = np.sin(np.pi * np.arange(m) / m) ** 1.4  # bell: approach -> pass -> recede
rumb *= shape
trL = np.zeros(m); trR = np.zeros(m)
panv = np.linspace(-0.9, 0.9, m)  # train crosses left -> right
trL = rumb * np.sqrt((1 - panv) / 2) * np.sqrt(2)
trR = rumb * np.sqrt((1 + panv) / 2) * np.sqrt(2)
mix[i0:i1] += np.column_stack([trL, trR]) * 0.3
# wheel clacks on the ~0.35 s beat grid
for k in np.arange(9.6, 11.4, 0.35):
    cn = int(0.05 * SR)
    cx = hp(rng.standard_normal(cn), 1500) * np.exp(-np.linspace(0, 30, cn))
    cx += np.sin(2 * np.pi * 2100 * np.arange(cn) / SR) * np.exp(-np.linspace(0, 26, cn)) * 0.5
    pk = np.sin(np.pi * (k - 9.4) / (11.6 - 9.4)) ** 1.4
    place(pan(cx, np.interp(k, [9.4, 11.6], [-0.9, 0.9])), k, 0.13 * pk + 0.03)

# ---------------- 5. river: ferry horn + cableway bells (17.4-19.2 s) ----------------
h0, h1 = 17.7, 19.0
hn = int((h1 - h0) * SR)
ht = np.arange(hn) / SR
vib = 1 + 0.012 * np.sin(2 * np.pi * 5.2 * ht)
horn = (np.sin(2 * np.pi * 311 * vib * ht) + 0.8 * np.sin(2 * np.pi * 370 * vib * ht)
        + 0.4 * np.sin(2 * np.pi * 155.5 * vib * ht))
henv = np.ones(hn)
a = int(0.25 * SR); b = int(0.4 * SR)
henv[:a] *= np.linspace(0, 1, a); henv[-b:] *= np.linspace(1, 0, b)
place(pan(horn * henv, 0.35), h0, 0.16)
for k in [18.05, 18.4, 18.75]:  # cableway bells, snapped to onsets
    bn = int(0.5 * SR)
    bt = np.arange(bn) / SR
    bell = np.sin(2 * np.pi * 1318 * bt) + 0.6 * np.sin(2 * np.pi * 1976 * bt)
    bell *= np.exp(-bt * 7)
    place(pan(bell, 0.25), k, 0.15)

# ---------------- 6. big whip whoosh back to flat (18.6-19.4 s), the fastest camera move ----------
whoosh(18.62, 0.9, 240, 1700, 0.3, 0.85, -0.85)

# ---------------- 7. subtle electronic blips for robots / holograms ----------------
for k, f, p in [(6.15, 1175, -0.6), (13.95, 1568, 0.6), (5.8, 880, 0.5)]:
    blip(k, f, p)

# ---------------- soft limiter + normalise ----------------
mix = np.tanh(mix * 1.25) / np.tanh(np.array(1.25))
peak = np.abs(mix).max()
mix = mix / peak * 0.92
wavfile.write("audio/soundtrack_20s.wav", SR, (mix * 32767).astype(np.int16))
print("wrote audio/soundtrack_20s.wav", mix.shape, "peak", round(float(peak), 3), "rms",
      round(float(np.sqrt((mix ** 2).mean())), 4))
