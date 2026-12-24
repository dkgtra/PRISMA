/* Perilaku bersama: menu, toast, dialog konfirmasi, rangka muat, angka naik. */
const $ = s => document.querySelector(s), semuaEl = s => document.querySelectorAll(s), badan = document.body;
const diam = matchMedia('(prefers-reduced-motion: reduce)').matches;
const warnaToken = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
/* tampilan bawaan semua grafik */
const WARNA_GRAFIK = ['#0A7DBB', '#D9730D', '#64748B', '#7B55C7', '#C2457E'];
function gayaGrafik() {
  const d = Chart.defaults, t = d.plugins.tooltip;
  d.devicePixelRatio = devicePixelRatio * (parseFloat(getComputedStyle(document.documentElement).zoom) || 1); // grafik tetap tajam saat diperbesar
  d.font.family = warnaToken('--huruf'); d.font.size = 13; d.color = warnaToken('--teks-2'); d.borderColor = '#EBEEF3';
  Object.assign(d.plugins.legend.labels, {usePointStyle: true, pointStyle: 'circle', boxWidth: 8, boxHeight: 8, padding: 16});
  Object.assign(t, {backgroundColor: warnaToken('--primer'), padding: 10, cornerRadius: 8, usePointStyle: true, boxPadding: 4});
}
const simpan = (k, v) => { try { localStorage.setItem(k, v); } catch {} };
const ambil = k => { try { return localStorage.getItem(k); } catch { return null; } };

function ikonEl(nama) {
  const ns = 'http://www.w3.org/2000/svg', s = document.createElementNS(ns, 'svg'), u = document.createElementNS(ns, 'use');
  s.setAttribute('class', 'ikon'); s.setAttribute('aria-hidden', 'true'); u.setAttribute('href', `${badan.dataset.ikon}#${nama}`);
  s.append(u); return s;
}

/* toast(pesan, {jenis: sukses|bahaya|waspada|info, urung: fungsi}) */
function toast(teks, { jenis = 'info', urung } = {}) {
  const wadah = $('#toast'); if (!wadah) return;
  const t = document.createElement('div'), isi = document.createElement('span');
  t.className = `roti ${jenis}`; isi.textContent = teks;
  t.append(ikonEl({ sukses: 'check-circle', bahaya: 'x-circle', waspada: 'exclamation-triangle', info: 'info-circle' }[jenis]), isi);
  const hilang = () => { t.classList.add('pergi'); setTimeout(() => t.remove(), 300); };
  const tombol = (isiTombol, label, aksi) => { const b = document.createElement('button'); b.type = 'button'; b.append(isiTombol); if (label) b.setAttribute('aria-label', label); b.onclick = () => { aksi?.(); hilang(); }; t.append(b); };
  if (urung) tombol('Urungkan', '', urung);
  tombol(ikonEl('x-lg'), 'Tutup pemberitahuan');
  while (wadah.children.length >= 3) wadah.firstChild.remove();
  wadah.append(t);
  setTimeout(hilang, jenis === 'bahaya' ? 9000 : 4500);
}
try { JSON.parse($('#toast')?.dataset.pesan || '[]').forEach(([jenis, teks]) => toast(teks, { jenis })); } catch {}

/* dialog konfirmasi untuk <form data-konfirmasi="..."> */
semuaEl('form[data-konfirmasi]').forEach(f => f.addEventListener('submit', e => {
  const d = $('#konfirmasi');
  if (!d?.showModal || f.dataset.setuju) return;
  e.preventDefault(); e.stopImmediatePropagation();
  $('#konfirmasi-judul').textContent = f.dataset.judul;
  $('#konfirmasi-isi').textContent = f.dataset.konfirmasi;
  const ya = d.querySelector('[value=ya]'); ya.textContent = f.dataset.ya || 'Lanjutkan';
  ya.onclick = () => { d.close(); f.dataset.setuju = 1; f.requestSubmit(); };
  d.querySelector('[value=batal]').onclick = () => d.close();
  d.showModal(); d.querySelector('[value=batal]').focus();
}));

/* tombol memuat + rangka pada hasil saat formulir dikirim */
semuaEl('form').forEach(f => f.addEventListener('submit', e => {
  if (e.defaultPrevented || (f.id === 'form-masuk' && !f.querySelector('#sandi').value)) return;
  const b = f.querySelector('button:not([type=button])');
  b?.setAttribute('aria-busy', 'true');
  const sasaran = f.dataset.rangka && $(f.dataset.rangka);
  if (sasaran) {
    sasaran.setAttribute('aria-busy', 'true');
    sasaran.replaceChildren(...Array.from({ length: 6 }, () => { const r = document.createElement('div'); r.className = 'rangka blok'; r.style.height = '52px'; return r; }));
  }
}));
addEventListener('pageshow', e => { if (e.persisted) { if ($('.rangka')) location.reload(); semuaEl('form [aria-busy]').forEach(b => b.removeAttribute('aria-busy')); } });
let jeda; // tanggal yang diketik: tunggu selesai dulu sebelum halaman dimuat ulang
semuaEl('[data-kirim]').forEach(el => el.addEventListener('change', () => {
  clearTimeout(jeda);
  if (el.type !== 'date') return el.form.requestSubmit();
  jeda = setTimeout(() => { if (el.value >= '2000') el.form.requestSubmit(); }, 800);
}));

/* menu samping */
const menu = $('#menu');
if (menu) {
  const ponsel = () => matchMedia('(max-width:768px)').matches;
  const tandai = () => menu.setAttribute('aria-expanded', ponsel() ? badan.classList.contains('buka') : !badan.classList.contains('ciut'));
  if (ambil('ciut') === '1') badan.classList.add('ciut');
  tandai();
  menu.onclick = () => {
    if (ponsel()) { if (badan.classList.toggle('buka')) $('.sisi nav a')?.focus(); }
    else simpan('ciut', badan.classList.toggle('ciut') ? '1' : '0');
    tandai();
  };
  const tutup = () => { if (badan.classList.contains('buka')) { badan.classList.remove('buka'); tandai(); menu.focus(); } };
  $('.tirai')?.addEventListener('click', tutup);
  addEventListener('keydown', e => { if (e.key === 'Escape') tutup(); });
}
addEventListener('keydown', e => { const m = $('.menu-turun[open]'); if (e.key === 'Escape' && m) { m.open = false; m.querySelector('summary').focus(); } });
addEventListener('click', e => { const m = $('.menu-turun[open]'); if (m && !m.contains(e.target)) m.open = false; });

/* angka naik sekali, hanya untuk bilangan bulat */
if (!diam) semuaEl('[data-hitung]').forEach(el => {
  const akhir = +el.dataset.hitung;
  if (!Number.isInteger(akhir) || akhir < 2) return;
  const mulai = performance.now();
  const langkah = w => { const p = Math.min((w - mulai) / 600, 1); el.textContent = Math.round(akhir * (1 - (1 - p) ** 3)); if (p < 1) requestAnimationFrame(langkah); };
  requestAnimationFrame(langkah);
});

/* muncul saat digulir */
if ('IntersectionObserver' in window && !diam && $('.muncul')) {
  document.documentElement.classList.add('js');
  const o = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('tampil'); o.unobserve(e.target); } }), { threshold: .08 });
  semuaEl('.muncul').forEach(el => o.observe(el));
}

/* area tabel yang bisa digulir harus terjangkau papan ketik */
semuaEl('.gulir,.panel.rapat,.matriks').forEach(el => {
  el.tabIndex = 0; el.setAttribute('role', 'region');
  el.setAttribute('aria-label', el.closest('section')?.querySelector('h2')?.textContent || 'Tabel data');
});

;addEventListener('scroll',()=>{const c=document.body.classList;scrollY>48?c.add('tergulir'):scrollY<8&&c.remove('tergulir')},{passive:true});
