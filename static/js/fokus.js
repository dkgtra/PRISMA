/* Animasi titik fokus dengan Motion (penerus Framer Motion, tanpa React) */
(() => {
  const M = window.Motion;
  if (!M || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const { animate, inView, stagger, hover } = M;
  const semua = s => [...document.querySelectorAll(s)];
  const pegas = { type: 'spring', stiffness: 220, damping: 22 };
  const masuk = (els, tunda = 0) => { if (els.length) animate(els, { opacity: [0, 1], y: [28, 0], scale: [.96, 1] }, { ...pegas, delay: stagger(.09, { startDelay: tunda }) }); };

  masuk(semua('.hero .masuk > *'));
  /* kartu harga dianimasikan lewat CSS agar tidak menimpa miring 3D */

  /* harga utama berhitung naik */
  const harga = document.querySelector('.panggung .layar > strong');
  const angka = harga && Number(harga.textContent.replace(/\D/g, ''));
  if (angka) animate(angka * .6, angka, { duration: 1.2, ease: 'easeOut', onUpdate: v => { harga.textContent = 'Rp' + Math.round(v).toLocaleString('id-ID'); } });

  /* kelompok kartu muncul bergiliran saat terlihat */
  semua('.daftar-pantau, .status, .ringkas, div.tiga, .cara').forEach(grup => {
    grup.classList.remove('muncul');
    const anak = [...grup.children];
    anak.forEach(a => { a.style.opacity = 0; });
    inView(grup, () => { masuk(anak); }, { amount: .15 });
  });

  hover('.daftar-pantau > a, .status > a', el => {
    animate(el, { y: -6 }, pegas);
    return () => { animate(el, { y: 0 }, pegas); };
  });
})();
