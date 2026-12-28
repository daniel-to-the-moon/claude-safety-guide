import sys, glob, os
from PIL import Image
pre, out, per = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4
fs = sorted(glob.glob(pre + '*.png'))
for i in range(0, len(fs), per):
    ims = [Image.open(f).convert('RGB') for f in fs[i:i + per]]
    w, h = ims[0].size
    sh = Image.new('RGB', (w * len(ims) + 8 * (len(ims) - 1), h), (255, 0, 255))
    for k, im in enumerate(ims): sh.paste(im, (k * (w + 8), 0))
    p = '%s-%d.png' % (out, i // per); sh.save(p); print(p, sh.size, [os.path.basename(f)[-11:-4] for f in fs[i:i + per]])
