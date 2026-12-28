# Which reading did the engine use? Compare the spectrum around the target syllable:
# distance(a, 航 version) against distance(a, 形 version). a2 is a second take of a, giving the noise floor.
import json, io, sys, subprocess, numpy as np
from scipy.io import wavfile
from scipy.signal import stft
d = sys.argv[1]; FF = sys.argv[2]; SR = 16000
def load(p):
    subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-i', p, '-ac', '1', '-ar', str(SR), p[:-4] + '.wav'], check=True)
    return wavfile.read(p[:-4] + '.wav')[1].astype(float) / 32768
def melfb(n=40, nfft=400, lo=80, hi=7600):
    mel = lambda f: 2595 * np.log10(1 + f / 700); inv = lambda m: 700 * (10 ** (m / 2595) - 1)
    pts = inv(np.linspace(mel(lo), mel(hi), n + 2)); bins = np.floor((nfft + 1) * pts / SR).astype(int); fb = np.zeros((n, nfft // 2 + 1))
    for k in range(n):
        a, b, c = bins[k], bins[k + 1], bins[k + 2]
        fb[k, a:b] = (np.arange(a, b) - a) / max(b - a, 1); fb[k, b:c] = (c - np.arange(b, c)) / max(c - b, 1)
    return fb
FB = melfb()
def feat(x):
    _, _, Z = stft(x, SR, nperseg=400, noverlap=240); L = np.log(FB @ (np.abs(Z) ** 2) + 1e-8).T
    return L - L.mean(axis=1, keepdims=True)          # remove per-frame level: compare spectral shape, not loudness
def dtw(A, B):
    D = np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2); n, m = D.shape; C = np.full((n + 1, m + 1), np.inf); C[0, 0] = 0
    for i in range(1, n + 1):
        for j in range(1, m + 1): C[i, j] = D[i - 1, j - 1] + min(C[i - 1, j], C[i, j - 1], C[i - 1, j - 1])
    return C[n, m] / (n + m)
def window(v, i):
    # time span of the tokens covering characters i-1 .. i+1 (same span in every variant, whatever the segmentation)
    text, pos, spans = v['text'], 0, []
    for t0, du, w in v['words']:
        k = text.find(w, pos)
        if k < 0: continue
        spans.append((k, k + len(w), t0, t0 + du)); pos = k + len(w)
    hit = [s for s in spans if s[0] <= i + 1 and s[1] > i - 1]
    return min(s[2] for s in hit) - 0.03, max(s[3] for s in hit) + 0.03, [text[s[0]:s[1]] for s in hit]
for it in json.load(io.open(d + '/items.json', encoding='utf-8')):
    tag = '%s/s%02d_%03d' % (d, it['shot'], it['i']); F = {}
    for name, v in it['v'].items():
        x = load('%s_%s.mp3' % (tag, name)); t0, t1, toks = window(v, it['i']); F[name] = (feat(x[max(int(t0 * SR), 0):int(t1 * SR)]), toks, t1 - t0)
    same, hang, xing = dtw(F['a'][0], F['a2'][0]), dtw(F['a'][0], F['b'][0]), dtw(F['a'][0], F['c'][0])
    verdict = 'hang2' if hang < 0.6 * xing else 'xing2' if xing < 0.6 * hang else 'unclear'
    print('shot %2d  %-13s  tokens %-16s  repeat %.2f | vs 航 %.2f | vs 形 %.2f  -> engine reads %s' % (it['shot'], it['ctx'].replace('\n', ''), '/'.join(F['a'][1]), same, hang, xing, verdict))
