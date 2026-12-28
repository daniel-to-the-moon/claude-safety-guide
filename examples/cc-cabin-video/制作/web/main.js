// Entry: expose seek() for the frame renderer; #play previews in real time.
TL.to({}, { duration: 0.001 }, D.total - 0.001);
window.TOTAL = D.total; window.CUES = CUES.sort((a, b) => a.t - b.t);
window.seek = t => { TL.seek(Math.min(Math.max(t, 0), D.total), true); return true; };
window.READY = Promise.all([document.fonts.ready, ...[...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }))]).then(() => { seek(0); return true; });
if (location.hash.includes('play')) {
  const st = document.getElementById('stage'), k = Math.min(innerWidth / 1080, innerHeight / 1920); st.style.transformOrigin = '0 0'; st.style.transform = `scale(${k})`;
  const m = /t=([\d.]+)/.exec(location.hash); READY.then(() => { TL.seek(m ? +m[1] : 0); TL.play(); });
}
