/* Gerak tambahan: riak tombol, garis progres gulir, meter, dan pita harga berjalan. */
(() => {
  const tenang = matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.addEventListener('pointerdown', e => {
    const t = e.target.closest('.btn');
    if (!t || tenang) return;
    const k = t.getBoundingClientRect(), d = Math.max(k.width, k.height) * 2;
    const z = parseFloat(getComputedStyle(document.documentElement).zoom) || 1;
    const r = document.createElement('i');
    r.className = 'riak';
    r.style.cssText = `width:${d / z}px;height:${d / z}px;left:${(e.clientX - k.left - d / 2) / z}px;top:${(e.clientY - k.top - d / 2) / z}px`;
    t.append(r);
    setTimeout(() => r.remove(), 600);
  });

  const kop = document.querySelector('.kop-situs');
  if (kop) addEventListener('scroll', () =>
    kop.style.setProperty('--gulir', scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)), { passive: true });

  const meter = document.querySelector('.meter');
  if (meter) {
    if ('IntersectionObserver' in window) new IntersectionObserver(([x], o) => {
      if (x.isIntersecting) { meter.classList.add('tampil'); o.disconnect(); }
    }).observe(meter);
    else meter.classList.add('tampil');
  }

  const data = window.HARGA?.item;
  if (!kop || !data) return;
  const isi = data.filter(k => k.harga.at(-1) != null).map(k => {
    const kini = k.harga.at(-1), lalu = k.harga.at(-2);
    const s = document.createElement('span'), h = document.createElement('b');
    h.textContent = 'Rp' + Math.round(kini).toLocaleString('id-ID');
    s.append(k.nama, h);
    if (lalu) {
      const p = (kini - lalu) / lalu * 100;
      s.append(p ? `${p > 0 ? '▲' : '▼'} ${Math.abs(p).toFixed(1).replace('.', ',')}%` : 'Tetap');
    }
    return s;
  });
  if (!isi.length) return;
  const pita = document.createElement('div'), jalur = document.createElement('div');
  pita.className = 'ticker';
  pita.setAttribute('aria-hidden', 'true');
  pita.style.setProperty('--lama', isi.length * 5 + 's');
  jalur.append(...isi, ...(tenang ? [] : isi.map(s => s.cloneNode(true))));
  pita.append(jalur);
  kop.after(pita);
})();
