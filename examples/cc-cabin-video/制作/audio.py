# -*- coding: utf-8 -*-
"""Synthesise every sound effect + a quiet pad bed, place them on the cue times exported by the page,
lay the voiceover at each shot's vo time, and write one stereo WAV. No samples, no downloads."""
import json, os, subprocess, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
FF = os.environ.get('FFMPEG', 'ffmpeg')
rng = np.random.RandomState(7)
PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]

def t_(d): return np.arange(int(SR * d)) / SR
def st(k): return 2.0 ** (k / 12.0)
def dec(d, tau, a=0.002):
    t = t_(d); e = np.exp(-t / tau); n = max(1, int(a * SR)); e[:n] *= np.linspace(0, 1, n); return e
def sine(f, d, ph=0.0): return np.sin(2 * np.pi * f * t_(d) + ph)
def sweep(f0, f1, d, curve=1.0):
    t = t_(d); x = (t / d) ** curve; f = f0 + (f1 - f0) * x; return np.sin(2 * np.pi * np.cumsum(f) / SR)
def noise(d): return rng.uniform(-1, 1, int(SR * d))
def filt(x, kind, fc, order=2):
    fc = np.atleast_1d(fc).astype(float) / (SR / 2); fc = np.clip(fc, 1e-4, 0.999)
    b, a = signal.butter(order, fc if len(fc) > 1 else fc[0], btype=kind); return signal.lfilter(b, a, x)
def hann(n): return np.hanning(n)
def fade(x, a=0.003, r=0.01):
    x = x.copy(); na, nr = int(a * SR), int(r * SR)
    if na: x[:na] *= np.linspace(0, 1, na)
    if nr: x[-nr:] *= np.linspace(1, 0, nr)
    return x
def mixin(dst, src, at=0.0, g=1.0):
    i = int(at * SR); n = min(len(src), len(dst) - i)
    if n > 0: dst[i:i + n] += src[:n] * g
def swept_noise(d, f0, f1, f2=None, q=0.9):
    """band-passed noise whose centre moves f0 -> f1 (-> f2): done in short blocks."""
    n = int(SR * d); x = noise(d); out = np.zeros(n); blk = 480; zi = None
    for i in range(0, n, blk):
        p = i / n
        fc = f0 + (f1 - f0) * (p * 2) if (f2 is not None and p < .5) else (f1 + (f2 - f1) * (p * 2 - 1) if f2 is not None else f0 + (f1 - f0) * p)
        lo, hi = fc / (1 + q), fc * (1 + q)
        b, a = signal.butter(2, [max(lo, 30) / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], btype='band')
        if zi is None: zi = signal.lfilter_zi(b, a) * 0
        seg, zi = signal.lfilter(b, a, x[i:i + blk], zi=zi); out[i:i + blk] = seg
    return out
def bell(f, d, tau, parts=((1, 1), (2.01, .45), (3.02, .22), (4.2, .1))):
    return sum(a * sine(f * m, d) * dec(d, tau / (1 + .35 * k)) for k, (m, a) in enumerate(parts))
def click(d=0.012, fc=3000): return filt(noise(d), 'high', fc) * dec(d, d / 4)

def make(name, v=0):
    p = st(PENTA[v % len(PENTA)])
    if name == 'type':
        x = np.zeros(int(SR * .03)); mixin(x, click(0.014, 3500), 0, .7); mixin(x, sine(1700 * st((v * 5) % 7 - 3), 0.03) * dec(0.03, 0.006), 0, .35); return x
    if name == 'key':
        x = np.zeros(int(SR * .09)); mixin(x, click(0.012, 2500), 0, .9); mixin(x, sine(170 * st(v % 3), .08) * dec(.08, .02), 0, .9); return x
    if name == 'tick':
        x = np.zeros(int(SR * .06)); mixin(x, sine(1250 * st(v % 5), .06) * dec(.06, .012), 0, .8); mixin(x, click(.008, 4000), 0, .5); return x
    if name == 'blip': return (sine(660 * p, .11) + .3 * sine(1320 * p, .11)) * dec(.11, .03)
    if name == 'ok': return bell(880 * p, .28, .09, ((1, 1), (2, .3), (3, .08)))
    if name == 'ding': return bell(1320 * st([0, 3, 5, 7][v % 4]), .9, .28)
    if name == 'pop': return sweep(280 * p, 760 * p, .07, .6) * dec(.07, .022)
    if name == 'whoosh': n = int(SR * .36); return swept_noise(.36, 350, 2600, 500) * hann(n) ** 1.2
    if name == 'swipe': n = int(SR * .17); return swept_noise(.17, 900, 5200) * hann(n)
    if name == 'slash': n = int(SR * .13); return swept_noise(.13, 6500, 1200) * hann(n) ** .8
    if name == 'caption':
        x = np.zeros(int(SR * .16)); mixin(x, sine(132, .16) * dec(.16, .04), 0, 1); mixin(x, click(.03, 5000), 0, .35); return x
    if name == 'stamp':
        x = np.zeros(int(SR * .28)); mixin(x, sweep(105, 48, .28, .5) * dec(.28, .07), 0, 1.0); mixin(x, filt(noise(.08), 'low', 900) * dec(.08, .02), 0, .8); return x
    if name == 'thud': return sweep(120, 58, .16, .5) * dec(.16, .045)
    if name == 'impact':
        x = np.zeros(int(SR * .9)); mixin(x, sweep(82, 34, .9, .4) * dec(.9, .22), 0, 1.0); mixin(x, filt(noise(.3), 'low', 700) * dec(.3, .06), 0, .9)
        mixin(x, filt(noise(.5), 'band', [1500, 6000]) * dec(.5, .12), 0, .25); return x
    if name == 'paper': n = int(SR * .24); m = np.abs(filt(noise(.24), 'low', 40)) * 14 + .2; return filt(noise(.24), 'band', [1800, 7000]) * hann(n) * np.clip(m, 0, 1)
    if name == 'drop': return sweep(950, 240, .28, 1.6) * dec(.28, .12)
    if name == 'alarm':
        x = np.zeros(int(SR * .42))
        for k, f in enumerate([880, 660, 880]): mixin(x, filt(signal.square(2 * np.pi * f * st(-v) * t_(.11)), 'low', 3200) * fade(np.ones(int(SR * .11)), .004, .02), k * .13, .7)
        return x
    if name == 'shimmer':
        x = np.zeros(int(SR * .8))
        for k in range(6): mixin(x, sine(2093 * st(PENTA[k + 1]), .5) * dec(.5, .14), k * .045, .5)
        return x
    if name == 'soft': return sine(520 * st([0, 3, 7, 10, 12][v % 5]), .32) * fade(dec(.32, .11), .03, .05)
    if name == 'step': return bell(740 * st([0, 4, 7][v % 3]), .3, .09, ((1, 1), (2, .25)))
    if name == 'collect':
        x = np.zeros(int(SR * .5))
        for k, s in enumerate([0, 4, 7]): mixin(x, bell(1047 * st(s + 2 * v), .32, .1, ((1, 1), (2, .3))), k * .055, .8)
        return x
    if name == 'plug':
        x = np.zeros(int(SR * .6)); mixin(x, sweep(150, 70, .14, .5) * dec(.14, .04), 0, 1.0); mixin(x, bell(988 * st([0, 4, 7][v % 3]), .5, .16), .02, .7); return x
    if name == 'question': t = t_(.34); f = 520 + 300 * (t / .34) ** 2; return np.sin(2 * np.pi * np.cumsum(f * (1 + .012 * np.sin(2 * np.pi * 7 * t))) / SR) * fade(np.ones(len(t)), .01, .12)
    if name == 'clack':
        x = np.zeros(int(SR * .09)); mixin(x, sine(820, .05) * dec(.05, .008), 0, 1); mixin(x, sine(410, .08) * dec(.08, .018), 0, .6); mixin(x, click(.01, 2500), 0, .7); return x
    if name == 'build':
        d = .85; n = int(SR * d); up = np.linspace(.15, 1, n) ** 1.5
        return (swept_noise(d, 300, 1800) * .7 + filt(signal.sawtooth(2 * np.pi * np.cumsum(np.linspace(110, 250, n)) / SR), 'low', 1200) * .35) * up * fade(np.ones(n), .02, .08)
    if name == 'warn':
        x = np.zeros(int(SR * .3))
        for k in range(2): mixin(x, filt(signal.square(2 * np.pi * 233 * t_(.09)), 'low', 1400) * fade(np.ones(int(SR * .09)), .004, .02), k * .13, .8)
        return x
    if name == 'break':
        x = np.zeros(int(SR * .55)); mixin(x, filt(noise(.09), 'high', 2200) * dec(.09, .018), 0, 1.0); mixin(x, sweep(640, 70, .4, .45) * dec(.4, .1), 0, .8)
        for k in range(7): mixin(x, click(.006, 5000), .06 + rng.uniform(0, .32), rng.uniform(.3, .8))
        return x
    if name == 'wobble': t = t_(.6); return np.sin(2 * np.pi * 300 * t + 5 * np.sin(2 * np.pi * 9 * t)) * fade(np.ones(len(t)), .02, .2) * .7
    if name == 'clang':
        d = .9; x = sum(a * sine(f, d) * dec(d, tau) for f, a, tau in [(523, 1, .22), (1187, .7, .18), (1873, .5, .13), (2740, .35, .09), (3610, .2, .06)])
        mixin(x, click(.012, 2000), 0, 1.2); mixin(x, sweep(140, 60, .2, .5) * dec(.2, .05), 0, .9); return x
    if name == 'riser':
        d = .7; n = int(SR * d); up = np.linspace(0, 1, n) ** 2.2
        return (swept_noise(d, 500, 6000) * .8 + sweep(220, 1300, d, 2) * .35) * up * fade(np.ones(n), .01, .012)
    if name == 'scan': t = t_(.7); return sweep(1500, 2600, .7) * (.6 + .4 * np.sin(2 * np.pi * 22 * t)) * fade(np.ones(len(t)), .03, .1) * .5
    if name == 'counter':
        x = np.zeros(int(SR * .95))
        for k in range(22): mixin(x, sine(900 * st(k * .55), .03) * dec(.03, .007), k * .038, .7)
        return x
    if name == 'tunnel': d = 1.3; n = int(SR * d); return filt(noise(d), 'band', [120, 700]) * hann(n) * .9
    if name == 'flicker':
        x = np.zeros(int(SR * .5))
        for k in range(5): mixin(x, (filt(signal.square(2 * np.pi * 100 * t_(.045)), 'low', 900) * .6 + click(.045, 3000) * .5) * fade(np.ones(int(SR * .045)), .002, .01), k * .075 + rng.uniform(0, .02), .8)
        return x
    if name == 'mute': return sweep(320, 140, .24, .7) * fade(dec(.24, .1), .005, .05)
    if name == 'bounce': t = t_(.22); f = 240 + 330 * np.sin(np.pi * t / .22); return np.sin(2 * np.pi * np.cumsum(f) / SR) * dec(.22, .08)
    if name == 'low':
        d = 1.6; return (sine(55, d) + .5 * sine(82.5, d) + .25 * filt(noise(d), 'low', 300)) * fade(dec(d, .6), .02, .3)
    if name == 'glass': return bell(2200, .5, .12, ((1, 1), (1.5, .5), (2.7, .3))) * .9
    if name == 'weld':
        d = .85; n = int(SR * d); gate = (np.abs(filt(noise(d), 'low', 35)) * 16 > .45).astype(float); gate = filt(gate, 'low', 400)
        return (filt(noise(d), 'high', 3200) * .9 + filt(signal.square(2 * np.pi * 100 * t_(d)), 'low', 700) * .3) * gate * fade(np.ones(n), .01, .08)
    if name == 'lock':
        x = np.zeros(int(SR * .32)); mixin(x, click(.01, 2500), 0, 1); mixin(x, sine(900, .03) * dec(.03, .006), 0, .6); mixin(x, click(.012, 1800), .09, 1.1); mixin(x, sweep(130, 62, .2, .5) * dec(.2, .05), .09, 1.0); return x
    if name == 'buzz': d = .36; return filt(signal.square(2 * np.pi * 147 * t_(d)) + .5 * signal.square(2 * np.pi * 110 * t_(d)), 'low', 1500) * fade(np.ones(int(SR * d)), .005, .04) * .7
    if name == 'scroll':
        d = 1.7; x = np.zeros(int(SR * d))
        for k in range(int(d * 22)): mixin(x, click(.008, 4200), k / 22.0, .5 * (1 - .5 * k / (d * 22)))
        return x
    if name == 'send':
        x = np.zeros(int(SR * .5)); n = int(SR * .26); mixin(x, swept_noise(.26, 600, 5200) * hann(n), 0, .8); mixin(x, sweep(500, 1200, .1, .6) * dec(.1, .03), .2, .9); return x
    if name == 'outro':
        d = 2.6; n = int(SR * d); x = sum(a * (sine(f, d) + .5 * sine(f * 1.003, d, 1.0)) for f, a in [(130.8, .5), (196, .5), (261.6, .7), (329.6, .6), (392, .5), (587.3, .35)])
        return filt(x, 'low', 2400) * fade(np.ones(n), .12, 1.6) * .35
    raise KeyError(name)

GAIN = dict(type=.30, key=.6, tick=.34, blip=.42, ok=.36, ding=.40, pop=.5, whoosh=.42, swipe=.36, slash=.5, caption=.55, stamp=.95, thud=.7, impact=1.15,
            paper=.42, drop=.4, alarm=.36, shimmer=.24, soft=.32, step=.42, collect=.4, plug=.6, question=.38, clack=.6, build=.4, warn=.4, wobble=.22,
            clang=.6, riser=.5, scan=.3, counter=.3, tunnel=.5, flicker=.4, mute=.42, bounce=.45, low=.8, glass=.36, weld=.4, lock=.8, buzz=.42, scroll=.3, send=.6, outro=1.0)
GAIN['break'] = .7

def pan(x, p):  # p in -1..1, equal power
    a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1)

def bed(total, bounds):
    """very quiet pad; the chord follows the chapters."""
    chords = [(110, 164.8, 220, 261.6), (130.8, 196, 261.6, 329.6), (146.8, 220, 293.7, 349.2), (174.6, 261.6, 349.2, 440), (130.8, 196, 261.6, 392)]
    n = int(SR * total); out = np.zeros(n); t = np.arange(n) / SR; edges = [0] + bounds + [total]
    for k, ch in enumerate(chords):
        a, b = edges[k], edges[k + 1]; env = np.clip((t - a) / 2.0 + .5, 0, 1) * np.clip((b - t) / 2.0 + .5, 0, 1)
        if k == 0: env = np.clip(t / 1.0, 0, 1) * np.clip((b - t) / 2.0 + .5, 0, 1)
        if k == len(chords) - 1: env = np.clip((t - a) / 2.0 + .5, 0, 1) * np.clip((total - t) / 2.5, 0, 1)
        x = sum((np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.004 * t + 1.3) + .5 * np.sin(2 * np.pi * f * .997 * t + 2.1)) * (1 + .25 * np.sin(2 * np.pi * (.07 + .03 * i) * t + i)) / (1 + i * .4) for i, f in enumerate(ch))
        out += x * env
    out = filt(out, 'low', 1600); return out / np.max(np.abs(out))

def read_mp3(path):
    raw = subprocess.run([FF, '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0

def main():
    timing = json.load(open(os.path.join(HERE, 'build/timing.json'))); cues = json.load(open(os.path.join(HERE, 'build/cues.json')))
    total = timing['total']; n = int(SR * total) + SR // 2
    vo = np.zeros(n); peak = 0
    clips = [read_mp3(os.path.join(HERE, 'vo/shot%02d.mp3' % s['n'])) for s in timing['shots']]
    peak = max(np.max(np.abs(c)) for c in clips)
    for s, c in zip(timing['shots'], clips): mixin(vo, c, s['vo'], 0.84 / peak)
    fx = np.zeros((n, 2)); cache = {}; missing = set()
    for i, c in enumerate(cues):
        key = (c['name'], c.get('v', 0))
        if key not in cache:
            try: x = make(*key); cache[key] = x / (np.max(np.abs(x)) + 1e-9)
            except KeyError: missing.add(c['name']); continue
        x = cache[key] * GAIN.get(c['name'], .4) * c.get('vol', 1) * .5
        p = ((i * 37) % 11 - 5) / 5 * .32 if c['name'] not in ('impact', 'stamp', 'low', 'outro', 'caption', 'thud') else 0
        s = pan(x, p); j = int(c['t'] * SR); m = min(len(s), n - j)
        if m > 0: fx[j:j + m] += s[:m]
    if missing: print('MISSING SFX:', sorted(missing))
    # chapter bounds = start of shots 4, 9, 13, 15
    st_ = {s['n']: s['start'] for s in timing['shots']}; b = bed(n / SR, [st_[4], st_[9], st_[16], st_[19]])[:n] * .028
    mix = fx + vo[:, None] + b[:, None]
    mix = np.tanh(mix * 1.05) / np.tanh(1.05) * .97
    print('peaks  vo %.2f  fx %.2f  mix %.2f   rms vo %.3f fx %.3f bed %.3f' % (np.max(np.abs(vo)), np.max(np.abs(fx)), np.max(np.abs(mix)), np.sqrt(np.mean(vo ** 2)), np.sqrt(np.mean(fx ** 2)), np.sqrt(np.mean(b ** 2))))
    wavfile.write(os.path.join(HERE, 'build/mix.wav'), SR, (mix * 32767).astype(np.int16))
    wavfile.write(os.path.join(HERE, 'build/sfx_only.wav'), SR, (np.clip(fx, -1, 1) * 32767).astype(np.int16))
    print('wrote build/mix.wav  %.2fs  cues %d  kinds %d' % (n / SR, len(cues), len({c['name'] for c in cues})))

if __name__ == '__main__': main()
