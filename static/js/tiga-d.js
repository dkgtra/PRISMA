/* Gerak 3D landing page: kartu mengikuti arah kursor dan cincin komoditas */
(() => {
  const tenang = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const miring = (area, sasaran, kuat) => {
    area.addEventListener('pointermove', e => {
      if (e.pointerType !== 'mouse') return;
      const r = area.getBoundingClientRect();
      sasaran.style.setProperty('--ry', ((e.clientX - r.left) / r.width - .5) * kuat + 'deg');
      sasaran.style.setProperty('--rx', (.5 - (e.clientY - r.top) / r.height) * kuat + 'deg');
    });
    area.addEventListener('pointerleave', () => { sasaran.style.removeProperty('--rx'); sasaran.style.removeProperty('--ry'); });
  };
  if (!tenang) {
    const hero = document.querySelector('.hero'), panggung = hero?.querySelector('.panggung');
    if (panggung) miring(hero, panggung, 12);
    document.querySelectorAll('.cara li > div').forEach(k => miring(k, k, 14));
  }
  const cincin = document.querySelector('.cincin'), tombol = document.querySelector('.cincin-jeda');
  if (!cincin) return;
  tombol.onclick = () => { const jeda = cincin.closest('section').classList.toggle('jeda'); tombol.setAttribute('aria-pressed', jeda); tombol.textContent = jeda ? 'Putar lagi' : 'Jeda putaran'; };
  /* fokus keyboard: kartu terpilih diputar ke depan */
  cincin.addEventListener('focusin', e => {
    if (tenang || !e.target.matches(':focus-visible')) return;
    const i = [...cincin.children].indexOf(e.target.closest('li'));
    cincin.style.animation = 'none';
    cincin.style.transform = `translateZ(calc(var(--r) * -1)) rotateY(${-360 / cincin.children.length * i}deg)`;
  });
  cincin.addEventListener('focusout', () => { cincin.style.animation = cincin.style.transform = ''; });
})();
