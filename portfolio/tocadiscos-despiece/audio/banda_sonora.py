"""Soundtrack for the turntable exploded-view animation.

Everything here is synthesised from scratch (no samples): whooshes for parts leaving and
coming back, landing clicks weighted by each part's mass, marimba blips as the names draw in,
the record drop, motor hum, needle drop and vinyl crackle, and an original lo-fi tune that
"plays" on the record.

Usage: python3 banda_sonora.py events.json out.wav
events.json comes from window.__td.events() in index.html, so the sound follows the animation.
"""
import json
import sys
import wave

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


# ---------- helpers ----------
def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env_ad(n, a, d, curve=4.0):
    """attack then exponential-ish decay, n samples, a/d in seconds"""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-4), np.exp(-curve * (t - a) / max(d, 1e-4)))
    return e


def fft_band(x, lo=None, hi=None, soft=0.15):
    """band-limit a signal with a smooth FFT mask"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo:
        m *= 1 / (1 + (lo / np.maximum(f, 1)) ** (1 / soft))
    if hi:
        m *= 1 / (1 + (f / hi) ** (1 / soft))
    return np.fft.irfft(X * m, len(x))


def sweep_noise(dur, f0, f1, width=0.6, shape=None):
    """noise whose band centre glides from f0 to f1 (log), overlap-add STFT"""
    n = int(dur * SR)
    N, H = 1024, 256
    noise = rng.standard_normal(n + N)
    out = np.zeros(n + N)
    win = np.hanning(N)
    freqs = np.fft.rfftfreq(N, 1 / SR)
    lf = np.log(np.maximum(freqs, 1))
    for s in range(0, n, H):
        u = s / max(n - 1, 1)
        fc = np.exp(np.log(f0) + (np.log(f1) - np.log(f0)) * u)
        mask = np.exp(-0.5 * ((lf - np.log(fc)) / width) ** 2)
        seg = np.fft.irfft(np.fft.rfft(noise[s:s + N] * win) * mask, N)
        out[s:s + N] += seg * win
    out = out[:n]
    out /= np.max(np.abs(out)) + 1e-9
    if shape is not None:
        out *= shape(np.linspace(0, 1, n))
    return out


def follow_noise(speed, width=0.55):
    """noise that follows a speed curve (one value per sample, 0..1): loud and bright while the part moves fast,
    quiet and dull as it starts and stops, so the whoosh is the part's own motion"""
    n = len(speed)
    N, H = 1024, 256
    noise = rng.standard_normal(n + N)
    out = np.zeros(n + N)
    win = np.hanning(N)
    lf = np.log(np.maximum(np.fft.rfftfreq(N, 1 / SR), 1))
    for s in range(0, n, H):
        sp = speed[min(s + N // 2, n - 1)]
        fc = 420 + 2400 * sp
        mask = np.exp(-0.5 * ((lf - np.log(fc)) / width) ** 2)
        out[s:s + N] += np.fft.irfft(np.fft.rfft(noise[s:s + N] * win) * mask, N) * win
    out = out[:n]
    out /= np.max(np.abs(out)) + 1e-9
    return out * speed ** 1.4


class Track:
    def __init__(self, dur):
        self.L = np.zeros(int(dur * SR) + SR)
        self.R = np.zeros_like(self.L)

    def add(self, at, sig, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i < 0:
            sig = sig[-i:]
            i = 0
        j = min(i + len(sig), len(self.L))
        sig = sig[: j - i] * gain
        lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        self.L[i:j] += sig * lg * 1.414
        self.R[i:j] += sig * rg * 1.414


# ---------- sound designs ----------
def whoosh_out(dur=0.55, bright=1.0):
    # a part leaving: quick swell, band falling away (doppler-like)
    return sweep_noise(dur, 2600 * bright, 650 * bright, 0.55,
                       lambda u: np.sin(np.pi * np.minimum(u * 1.6, 1)) ** 1.5 * (1 - u) ** 0.6)


def whoosh_in(dur=0.8, lo=320, hi=1500):
    # a part coming back: rises and ends right at the landing
    return sweep_noise(dur, lo, hi, 0.6, lambda u: u ** 2.2 * (1 - np.exp(-(1 - u) * 40)))


def thunk(f=88, dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * f * t * (1 - 0.25 * t / dur)) * env_ad(n, 0.002, dur, 5)
    knock = fft_band(rng.standard_normal(n), 60, 500) * env_ad(n, 0.001, 0.05, 6)
    return 0.8 * body + 0.5 * knock / (np.max(np.abs(knock)) + 1e-9)


def clack(f=900):
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    burst = fft_band(rng.standard_normal(n), 1400, 5200) * env_ad(n, 0.0005, 0.025, 7)
    ring = np.sin(2 * np.pi * f * t) * env_ad(n, 0.0005, 0.05, 6)
    return 0.6 * burst / (np.max(np.abs(burst)) + 1e-9) + 0.45 * ring


def tick(f=3400):
    n = int(0.04 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env_ad(n, 0.0003, 0.012, 6) + 0.2 * rng.standard_normal(n) * env_ad(n, 0.0002, 0.004, 6)


def marimba(freq, dur=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * freq * t) * env_ad(n, 0.002, dur, 5)
         + 0.35 * np.sin(2 * np.pi * freq * 3.99 * t) * env_ad(n, 0.001, dur * 0.25, 6)
         + 0.12 * np.sin(2 * np.pi * freq * 9.2 * t) * env_ad(n, 0.0005, 0.03, 6))
    return s


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ---------- the tune: an original lo-fi groove in D, 100 bpm ----------
def tune(dur):
    bpm = 100
    beat = 60 / bpm
    n = int(dur * SR)
    out = np.zeros(n + SR)

    def put(at, sig, g=1.0):
        i = int(at * SR)
        if i >= n:
            return
        j = min(i + len(sig), len(out))
        out[i:j] += sig[: j - i] * g

    def epiano(freqs, d):
        m = int(d * SR)
        t = np.arange(m) / SR
        s = np.zeros(m)
        for fq in freqs:
            s += (np.sin(2 * np.pi * fq * t) + 0.25 * np.sin(2 * np.pi * fq * 2 * t) * np.exp(-t * 6)
                  + 0.08 * np.sin(2 * np.pi * fq * 7.1 * t) * np.exp(-t * 30))
        s *= env_ad(m, 0.004, d, 2.6) * (1 + 0.12 * np.sin(2 * np.pi * 4.5 * t))
        return s / len(freqs)

    def bass(fq, d):
        m = int(d * SR)
        t = np.arange(m) / SR
        s = np.sin(2 * np.pi * fq * t) + 0.3 * np.sin(2 * np.pi * fq * 2 * t)
        return s * env_ad(m, 0.006, d, 3.2)

    def kick():
        m = int(0.3 * SR)
        t = np.arange(m) / SR
        return np.sin(2 * np.pi * (52 * t + 60 * (1 - np.exp(-t * 30)) / 30)) * env_ad(m, 0.001, 0.28, 5)

    def brush(d=0.18):
        m = int(d * SR)
        return fft_band(rng.standard_normal(m), 1800, 7000) * env_ad(m, 0.01, d, 4) * 0.35

    def hat():
        m = int(0.05 * SR)
        return fft_band(rng.standard_normal(m), 6000, 11000) * env_ad(m, 0.0005, 0.03, 6) * 0.25

    # chords (midi notes), two beats each: Dmaj7 Bm7 | Em9 A13
    chords = [[62, 66, 69, 73], [59, 62, 66, 69], [64, 67, 71, 74], [57, 61, 66, 67]]
    roots = [38, 35, 40, 33]
    walk = {38: [38, 42], 35: [35, 38], 40: [40, 43], 33: [33, 37]}
    melody = [(0, 78, 1), (1, 81, .5), (1.5, 83, .5), (2, 81, 1), (3.5, 78, .5), (4, 76, 1.5),
              (5.5, 74, .5), (6, 76, 1), (7, 73, 1), (8, 78, 1), (9, 81, .5), (9.5, 85, .5), (10, 83, 2)]
    sw = 0.08 * beat  # swing
    for bar in range(int(dur / (4 * beat)) + 2):
        b0 = bar * 4 * beat
        for half in range(2):
            ci = (bar * 2 + half) % 4
            at = b0 + half * 2 * beat
            put(at, epiano([midi(m) for m in chords[ci]], 1.6 * beat), 0.42)
            put(at + 1.5 * beat + sw, epiano([midi(m) for m in chords[ci]], 0.45 * beat), 0.22)
            for k, note in enumerate(walk[roots[ci]]):
                put(at + k * beat, bass(midi(note), 0.95 * beat), 0.55)
        for k in range(4):
            if k in (0, 2):
                put(b0 + k * beat, kick(), 0.6)
            if k in (1, 3):
                put(b0 + k * beat, brush(), 0.9)
            put(b0 + k * beat, hat(), 1)
            put(b0 + k * beat + beat / 2 + sw, hat(), 0.7)
    for (bt, note, ln) in melody:
        m = int(ln * beat * SR)
        t = np.arange(m) / SR
        v = np.sin(2 * np.pi * midi(note) * t) * env_ad(m, 0.01, ln * beat, 2.2) * (1 + 0.2 * np.sin(2 * np.pi * 5.5 * t))
        put(bt * beat + (sw if bt % 1 else 0), v, 0.3)
    out = out[:n]
    # through the record: band-limited, a little warm saturation and the 45 rpm wow
    out = fft_band(out, 110, 5200, 0.2)
    out = np.tanh(out * 1.6) / 1.2
    tt = np.arange(n) / SR
    warp = tt + 0.0018 * np.sin(2 * np.pi * 0.75 * tt) / (2 * np.pi * 0.75)
    out = np.interp(warp * SR, np.arange(n), out)
    return out


def crackle(dur, density=38):
    n = int(dur * SR)
    s = np.zeros(n)
    k = rng.poisson(density * dur)
    for _ in range(k):
        i = rng.integers(0, n - 200)
        L = rng.integers(20, 160)
        s[i:i + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(.2, 1)
    s = fft_band(s, 700, 9000)
    hiss = fft_band(rng.standard_normal(n), 3000, 12000) * 0.04
    return s / (np.max(np.abs(s)) + 1e-9) * 0.5 + hiss


def hum(dur, up=1.5, down=1.5, hold=None):
    n = int(dur * SR)
    t = np.arange(n) / SR
    a = np.minimum(1, t / up) * np.clip((dur - t) / down, 0, 1)
    s = (np.sin(2 * np.pi * 50 * t) * .5 + np.sin(2 * np.pi * 100 * t) * .35 + np.sin(2 * np.pi * 150 * t) * .12)
    rum = fft_band(rng.standard_normal(n), 20, 140) * 0.6
    return (s + rum / (np.max(np.abs(rum)) + 1e-9)) * a


def pad(dur):
    # a soft felt-piano-like bed (D add9) that breathes under the whole sequence, so there is never dead air
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for i, m in enumerate([50, 57, 62, 64, 66, 69]):
        f = midi(m) * (1 + 0.0015 * np.sin(2 * np.pi * (0.11 + 0.03 * i) * t))
        s += np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.07 + 0.02 * i) * t + i))
    s = fft_band(s, 80, 1800)
    s /= np.max(np.abs(s)) + 1e-9
    a = np.minimum(1, t / 1.2) * np.clip((dur - t) / 1.5, 0, 1)
    return s * a


def room(dur):
    n = int(dur * SR)
    s = fft_band(rng.standard_normal(n), 150, 4000)
    return s / (np.max(np.abs(s)) + 1e-9)


def whir(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = fft_band(rng.standard_normal(n), 500, 1600) * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * t))
    s /= np.max(np.abs(s)) + 1e-9
    return s * np.sin(np.pi * t / dur) ** 0.8


# ---------- score ----------
def build(ev):
    T = ev['T']
    tr = Track(T['CYC'])
    PAN = {0: -0.1, 1: 0.45, 2: 0.25, 3: -0.35}
    WOUT = {'h': (0.75, 0.7), 'm': (0.55, 1.0), 'l': (0.4, 1.35)}
    vtop = max(max(p['v']) for p in ev['parts'])
    SFX = 0.62  # everything but the tune sits about 4 dB lower than in the first mix
    for p in ev['parts']:
        w, pan = p['w'], PAN[p['g']]
        d, br = WOUT[w]
        # leaving: the whoosh is shaped by the part's own speed, frame by frame, so it swells and fades
        # exactly as the part speeds up and brakes on screen
        v = np.array(p['v'], float)
        if v.max() < 1:
            continue
        sp = np.interp(np.arange(int(len(v) * p['vdt'] * SR)) / SR, np.arange(len(v)) * p['vdt'] + p['vdt'] / 2, v / v.max())
        rel = (v.max() / vtop) ** 0.5
        tr.add(p['v0'], follow_noise(sp) * rel, SFX * 1.25 * {'h': .34, 'm': .22, 'l': .14}[w], pan)
    # coming back, group by group: one long slow-motion breath per group, from when its first part starts
    # moving to when its last part touches down, so the whooshes follow what is seen instead of piling up
    for g in sorted({p['g'] for p in ev['parts']}):
        ps = [p for p in ev['parts'] if p['g'] == g]
        b0, b1 = min(p['back'] for p in ps), max(p['land'] for p in ps)
        n = int((b1 - b0) * SR)
        u = np.linspace(0, 1, n)
        s = sweep_noise(b1 - b0, 200, 900, 0.7, lambda u: np.sin(np.pi * np.minimum(u * 1.4, 1) / 2) ** 2 * (1 - np.exp(-(1 - u) * 25)))
        tr.add(b0, s, SFX * 0.14, PAN[g])
    # touch-downs, exactly when each part visibly reaches home; parts landing together (left and right feet,
    # springs) share one sound instead of doubling up
    hits = sorted(ev['parts'], key=lambda p: p['land'])
    done = []
    for p in hits:
        w, pan, land = p['w'], PAN[p['g']], p['land']
        same = [q for q in done if abs(q['land'] - land) < 0.03 and q['w'] == w]
        done.append(p)
        if same:
            continue
        if w == 'h':
            tr.add(land, thunk(rng.uniform(78, 96)), SFX * 0.4, pan)
        elif w == 'm':
            tr.add(land, clack(rng.uniform(780, 1050)), SFX * 0.26, pan)
        else:
            tr.add(land, tick(rng.uniform(3000, 4200)), SFX * 0.22, pan)
        if p.get('settle'):  # a small hop before it settles
            tr.add(p['settle'], tick(rng.uniform(2400, 3000)), SFX * 0.08, pan)
    # the bed: room tone throughout, a soft pad until the needle drops
    tr.add(0, room(T['CYC']), SFX * 0.006)
    tr.add(0, pad(T['T9'] + 0.3), SFX * 0.045)
    # camera: airy pull-back at the start, a low swell as it pushes in
    tr.add(0, sweep_noise(1.9, 900, 260, 0.8, lambda u: np.sin(np.pi * u) ** 1.2), SFX * 0.07)
    # the swell starts and stops with the push-in and is loudest where the camera moves fastest
    tr.add(T['ZT0'], sweep_noise(T['ZD'], 120, 420, 0.9, lambda u: np.sin(np.pi * u) ** 1.5), SFX * 0.09)
    # names: a marimba note for each, climbing a D major pentatonic
    penta = [74, 76, 78, 81, 83, 86, 88, 90, 93, 95]
    for i, at in enumerate(ev['labels']):
        tr.add(at, marimba(midi(penta[(i * 3) % len(penta)] - (12 if i % 4 == 3 else 0))), SFX * 0.15, 0.35 if i % 2 else -0.35)
    # the record: falls, lands with a soft flop and a tiny bounce
    tr.add(T['T6'], whoosh_in(T['land'] - T['T6'], 400, 1800), SFX * 0.2)
    tr.add(T['land'], thunk(118, 0.16), SFX * 0.35)
    tr.add(T['land'], fft_band(rng.standard_normal(int(.08 * SR)), 200, 2000) * env_ad(int(.08 * SR), .001, .04, 6), SFX * 0.25)
    tr.add(T['land'] + 0.16, tick(2200), SFX * 0.08)
    # start lever, motor, arm whir, needle down, crackle and the tune, needle up, arm back, record lifted off
    tr.add(T['T7'], clack(620), SFX * 0.3, 0.3)
    tr.add(T['T7'], hum(T['T11'] + 1.5 - T['T7'], 1.5, 1.5), SFX * 0.12)
    tr.add(T['T7'] + 0.1, whir(T['T8'] - T['T7']), SFX * 0.07, 0.4)
    tr.add(T['T9'], thunk(70, 0.12), SFX * 0.25, -0.05)
    tr.add(T['T9'], tick(1500), SFX * 0.12)
    cr_d = T['T10'] - T['T9'] + 0.15
    cr = crackle(cr_d)
    cr *= np.minimum(1, np.arange(len(cr)) / (0.05 * SR)) * np.clip((len(cr) - np.arange(len(cr))) / (0.1 * SR), 0, 1)
    tr.add(T['T9'], cr, SFX * 0.13)
    start = T['T9'] + 0.35
    tdur = T['T10'] + 0.45 - start
    tn = tune(tdur)
    fade = np.clip((len(tn) - np.arange(len(tn))) / (0.45 * SR), 0, 1) * np.minimum(1, np.arange(len(tn)) / (0.25 * SR))
    tr.add(start, tn * fade, 0.55)
    tr.add(T['T10'], tick(1700), SFX * 0.12)
    tr.add(T['T11'], whir(T['T12'] - T['T11']), SFX * 0.07, 0.4)
    tr.add(T['T12'] - 0.05, clack(700), SFX * 0.2, 0.4)
    tr.add(T['T12'], whoosh_out(0.8, 0.8), SFX * 0.18)
    L, R = tr.L[:int(T['CYC'] * SR)], tr.R[:int(T['CYC'] * SR)]
    # level set by the tune, so lowering the effects really lowers them
    a, b = int((T['T9'] + 0.6) * SR), int(T['T10'] * SR)
    rms = np.sqrt(((L[a:b] + R[a:b]) ** 2 / 4).mean())
    x = np.stack([L, R], 1) * (10 ** (-22 / 20) / rms)
    pk = np.max(np.abs(x))
    if pk > 0.9:  # gentle safety limit on the rare peak
        x = np.where(np.abs(x) > 0.8, np.sign(x) * (0.8 + 0.15 * np.tanh((np.abs(x) - 0.8) / 0.15)), x)
    return x


def write(path, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    ev = json.load(open(sys.argv[1]))
    write(sys.argv[2], build(ev))
