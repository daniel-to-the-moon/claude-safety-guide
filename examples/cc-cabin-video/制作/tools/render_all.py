#!/usr/bin/env python3
"""Render the whole timeline in N parallel segments, concatenate, mux the audio mix.
usage: render_all.py [workers] [out_name] [t0 t1]"""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
FF = os.environ.get('FFMPEG', 'ffmpeg'); NODE = os.environ.get('NODE', 'node')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
name = sys.argv[2] if len(sys.argv) > 2 else 'cc-cabin-竖屏-v1.mp4'
FPS = 30; total = json.load(open(P + '/build/timing.json'))['total']
t0 = float(sys.argv[3]) if len(sys.argv) > 4 else 0.0; t1 = float(sys.argv[4]) if len(sys.argv) > 4 else total
f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS)); seg = P + '/build/seg'
subprocess.run(['rm', '-rf', seg]); os.makedirs(seg)
st = time.time(); procs = []
for i in range(N):
    a, b = f0 + (f1 - f0) * i // N, f0 + (f1 - f0) * (i + 1) // N
    log = open('%s/seg%d.log' % (seg, i), 'w')
    procs.append(subprocess.Popen([NODE, 'render.js', str(a / FPS), str(b / FPS), str(FPS), '%s/seg%d.mp4' % (seg, i)], cwd=HERE, stdout=log, stderr=subprocess.STDOUT))
print('frames', f1 - f0, 'workers', N, flush=True)
rc = [p.wait() for p in procs]
for i in range(N): print(open('%s/seg%d.log' % (seg, i)).read().strip().split('\n')[-1], flush=True)
if any(rc): sys.exit('render failed %r' % rc)
open(seg + '/list.txt', 'w').write(''.join("file '%s/seg%d.mp4'\n" % (seg, i) for i in range(N)))
subprocess.run([FF, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', seg + '/list.txt', '-c', 'copy', P + '/build/video.mp4'], check=True)
out = P + '/out/' + name
cmd = [FF, '-y', '-loglevel', 'error', '-i', P + '/build/video.mp4']
cmd += (['-ss', str(t0), '-t', str(t1 - t0)] if t0 or t1 != total else []) + ['-i', P + '/build/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out]
subprocess.run(cmd, check=True)
print('RENDER_DONE %s %.0fs %.1f MB' % (out, time.time() - st, os.path.getsize(out) / 1e6), flush=True)
