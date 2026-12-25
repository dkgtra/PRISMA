/* Navbar seluler: pil meluncur ke menu yang diketuk, ikon memantul, lalu pindah halaman. */
(() => {
  const nav = document.querySelector('.sisi nav');
  if (!nav) return;
  const hp = matchMedia('(max-width:768px)'), tenang = matchMedia('(prefers-reduced-motion: reduce)');
  const menu = [...nav.querySelectorAll('a')], asal = nav.querySelector('a.aktif');
  const pil = document.createElement('i');
  pil.className = 'pil';
  pil.setAttribute('aria-hidden', 'true');
  nav.prepend(pil);

  const pilih = a => {
    menu.forEach(x => x.classList.toggle('aktif', x === a));
    nav.classList.toggle('ada-pil', !!a);
    pil.style.opacity = a ? 1 : 0;
    if (!a) return;
    pil.style.width = a.offsetWidth + 'px';
    pil.style.transform = `translateX(${a.offsetLeft}px)`;
  };
  const ulang = () => pilih(asal);

  pil.style.transition = 'none';
  ulang();
  requestAnimationFrame(() => requestAnimationFrame(() => pil.style.transition = ''));
  addEventListener('resize', ulang);
  addEventListener('pageshow', ulang); // tombol kembali di browser
  document.fonts?.ready.then(ulang);

  nav.addEventListener('click', e => {
    const a = e.target.closest('a');
    if (!a || !hp.matches || tenang.matches || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    pilih(a);
    a.classList.remove('lompat');
    void a.offsetWidth; // ulangi animasi
    a.classList.add('lompat');
    setTimeout(() => location.assign(a.href), 280);
  });
})();
