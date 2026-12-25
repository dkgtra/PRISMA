/* Grafik, daftar peringatan, pantauan, dan tabel halaman publik. Bergantung pada ui.js */
function grafik(d) {
  window.dataHarga = d;
  if (!$('#tren')) return;
  if (!window.Chart) { $('.grafik').textContent = 'Grafik gagal dimuat. Periksa koneksi internet.'; return; }
  const warna = WARNA_GRAFIK;
  gayaGrafik();
  $('#tren').parentElement.classList.remove('memuat');
  const rp = v => (v < 0 ? '-' : '') + 'Rp' + Math.abs(Math.round(v)).toLocaleString('id-ID');
  let pilih = d.awal.length ? [...d.awal] : d.item.slice(0, 3).map(k => k.id), chart;
  function ringkasan(daftar) {
    const buat = (tag, isi, kelas) => { const e = document.createElement(tag); e.textContent = isi; if (kelas) e.className = kelas; return e; };
    const kartu = daftar.filter(x => x.h.length).map(({k, warna, h}) => {
      const beda = h.at(-1) - h[0], el = document.createElement('div'), nama = buat('b', k.nama);
      nama.style.setProperty('--titik', warna);
      const rentang = buat('span', `${rp(Math.min(...h))} – ${rp(Math.max(...h))}`);
      rentang.title = 'Terendah – tertinggi';
      const ubah = buat('em', beda ? `${beda > 0 ? '▲' : '▼'} ${rp(Math.abs(beda))}` : 'Tetap', beda > 0 ? 'naik' : beda < 0 ? 'turun' : '');
      ubah.title = 'Selisih awal ke akhir periode';
      el.append(nama, ubah, rentang);
      return el;
    });
    $('#ekstrem').replaceChildren(...(kartu.length ? kartu : [buat('p', 'Tidak ada data pada periode ini.')]));
  }
  function gambar() {
    const dari = $('#dari').value, sampai = $('#sampai').value;
    const idx = d.tanggal.map((t, i) => i).filter(i => (!dari || d.tanggal[i] >= dari) && (!sampai || d.tanggal[i] <= sampai));
    const potong = a => idx.map(i => a[i]);
    ringkasan(idx.length ? d.item.filter(k => pilih.includes(k.id)).map((k, i) => ({k, warna: warna[i], h: potong(k.harga).filter(v => v != null)})) : []);
    chart?.destroy();
    chart = new Chart($('#tren'), {type: 'line', data: {labels: potong(d.label),
      datasets: d.item.filter(k => pilih.includes(k.id)).map((k, i) => ({label: k.nama, data: potong(k.harga),
        borderColor: warna[i], backgroundColor: warna[i], borderWidth: 2, tension: .25, pointRadius: idx.length > 60 ? 0 : 3, pointHoverRadius: 5}))},
      options: {maintainAspectRatio: false, animation: diam ? false : {duration: 450}, interaction: {mode: 'index', intersect: false},
        plugins: {legend: {position: 'bottom'}, tooltip: {callbacks: {label: c => c.dataset.label + ': ' + rp(c.parsed.y)}}},
        scales: {y: {ticks: {callback: rp}}, x: {grid: {display: false}, ticks: {maxTicksLimit: innerWidth < 600 ? 4 : 8, maxRotation: 0, autoSkipPadding: 16}}}}});
  }
  d.item.forEach(k => {
    const l = document.createElement('label'), c = document.createElement('input');
    c.type = 'checkbox'; c.checked = pilih.includes(k.id);
    c.onchange = () => {
      if (c.checked && pilih.length >= 5) { c.checked = false; toast('Maksimal 5 komoditas. Hapus satu dulu.', {jenis: 'waspada'}); return; }
      pilih = c.checked ? [...pilih, k.id] : pilih.filter(i => i !== k.id); gambar();
    };
    l.append(c, ' ' + k.nama); $('#pilihan').append(l);
  });
  if (!$('#dari').dataset.semua) $('#dari').value = d.tanggal.slice(-90)[0] || '';
  $('#dari').onchange = $('#sampai').onchange = gambar; gambar();
}

function daftar() {
  const tab = [...document.querySelectorAll('#tab button')], kartu = [...$('#kartu').children];
  let kat = new URLSearchParams(location.search).get('kat') || 'Semua';
  function saring() {
    const q = $('#cari').value.toLowerCase(), arah = +$('#urut').value;
    let n = 0;
    kartu.sort((a, b) => arah * (a.dataset.p - b.dataset.p)).forEach((k, i) => {
      k.hidden = !((kat === 'Semua' || k.dataset.kat === kat || (kat === 'Dipantau' && pantau().includes(+k.querySelector('.pin').dataset.id))) && k.dataset.nama.includes(q));
      n += !k.hidden;
      // Pindahkan hanya jika urutan berubah, agar halaman tidak melompat saat Pantau diklik.
      if ($('#kartu').children[i] !== k) $('#kartu').insertBefore(k, $('#kartu').children[i]);
    });
    $('#nihil').hidden = n > 0;
    tab.forEach(t => t.setAttribute('aria-pressed', t.dataset.kat === kat));
  }
  tab.forEach(t => t.onclick = () => { kat = t.dataset.kat; saring(); });
  document.addEventListener('pantau', saring);
  $('#cari').oninput = $('#urut').onchange = saring; saring();
}
function pantau() { try { return JSON.parse(ambil('pantau')) || []; } catch { return []; } }
function lukisPin() {
  const p = pantau();
  semuaEl('.pin').forEach(b => { const ya = p.includes(+b.dataset.id); b.setAttribute('aria-pressed', ya);
    b.replaceChildren(ikonEl(ya ? 'star-fill' : 'star'), ya ? 'Dipantau' : 'Pantau'); });
  const wadah = $('#pantauan div'), d = window.dataHarga;
  if (!wadah || !d) return;
  const baris = new Map([...document.querySelectorAll('.gerak tbody tr')].map(r => [+r.querySelector('a').getAttribute('href').split('/').pop(), r]));
  const buat = (tag, teks = '') => Object.assign(document.createElement(tag), { textContent: teks });
  const daftar = buat('ul'); daftar.className = 'pantau-kartu';
  daftar.append(...d.item.filter(k => p.includes(k.id)).map(k => {
    const el = buat('li'), r = baris.get(k.id), lepas = buat('button');
    lepas.type = 'button'; lepas.className = 'pin btn btn-sm btn-outline-secondary'; lepas.dataset.id = k.id;
    lepas.title = 'Hapus dari pantauan'; lepas.setAttribute('aria-label', `Hapus ${k.nama} dari pantauan`); lepas.append(ikonEl('star-fill'));
    if (!r) { el.append(buat('span'), buat('span', `${k.nama}: belum ada data`), lepas); return el; }
    const isi = i => r.cells[i].textContent.trim(), v = +r.cells[3].dataset.v, info = buat('small');
    el.className = v > 0 ? 'naik' : v < 0 ? 'turun' : '';
    info.append(buat('span', v ? `${v > 0 ? '▲' : '▼'} ${isi(3)} (${isi(4)})` : 'Tetap'), ...[...r.cells[5].childNodes].map(n => n.cloneNode(true)));
    el.append(r.querySelector('img').cloneNode(), r.querySelector('a').cloneNode(true), lepas, buat('strong', isi(2)), info);
    return el;
  }));
  wadah.replaceChildren(...(daftar.children.length ? [daftar] : []));
  wadah.insertAdjacentHTML('beforeend', `<a class="btn btn-sm btn-outline-secondary pantau-tambah" href="/perubahan">${daftar.children.length ? 'Tambah komoditas' : 'Pilih komoditas untuk dipantau'}</a>`);
}
function ubahPin(id) {
  const lama = pantau(), ada = lama.includes(id);
  const set = v => { simpan('pantau', JSON.stringify(v)); lukisPin(); document.dispatchEvent(new Event('pantau')); };
  set(ada ? lama.filter(i => i !== id) : [...lama, id]);
  toast(ada ? 'Dihapus dari pantauan' : 'Ditambahkan ke pantauan', {jenis: 'sukses', urung: () => set(lama)});
}
document.addEventListener('click', e => {
  const pin = e.target.closest('.pin'), salin = e.target.closest('[data-salin]');
  if (pin) ubahPin(+pin.dataset.id);
  if (salin) (navigator.clipboard?.writeText(salin.dataset.salin) ?? Promise.reject())
    .then(() => toast('Ringkasan disalin', {jenis: 'sukses'}), () => toast('Gagal menyalin. Buka lewat localhost atau HTTPS.', {jenis: 'bahaya'}));
  if (e.target.closest('a[href*="/export/"]')) toast('File ekspor sedang disiapkan');
});
// tombol maju/mundur tanggal pengamatan
semuaEl('input[name=tgl]').forEach(i => {
  const t = JSON.parse(document.body.dataset.tanggal), grup = document.createElement('span'); grup.className = 'langkah';
  i.before(grup); grup.append(i);
  [[-1, 'chevron-left', 'Pengamatan sebelumnya'], [1, 'chevron-right', 'Pengamatan berikutnya']].forEach(([a, ikon, nama]) => {
    const b = document.createElement('button'), tuju = a < 0 ? t.filter(x => x < i.value).at(-1) : t.find(x => x > i.value);
    b.type = 'button'; b.className = 'btn btn-outline-secondary'; b.title = nama; b.setAttribute('aria-label', nama);
    b.append(ikonEl(ikon)); b.disabled = !tuju;
    b.onclick = () => { i.value = tuju; i.form.requestSubmit(); };
    a < 0 ? grup.prepend(b) : grup.append(b);
  });
});
// ganti tampilan kartu/daftar dan kepadatan tabel
function saklar(tombol, kunci, kelas, mati, nyala) {
  const gambar = () => tombol.textContent = document.body.classList.contains(kelas) ? nyala : mati;
  document.body.classList.toggle(kelas, ambil(kunci) === '1'); gambar();
  tombol.onclick = () => { simpan(kunci, document.body.classList.toggle(kelas) ? '1' : '0'); gambar(); };
}
if ($('#tampil')) saklar($('#tampil'), 'daftar', 'mode-daftar', 'Tampilan daftar', 'Tampilan kartu');
if ($('.matriks')) { const b = document.createElement('button'); b.className = 'btn btn-sm btn-outline-secondary blok'; $('.matriks').before(b); saklar(b, 'padat', 'padat', 'Rapatkan baris', 'Longgarkan baris'); }
document.addEventListener('keydown', e => { if (e.key === '/' && $('#cari') && !e.target.matches('input,select,textarea')) { e.preventDefault(); $('#cari').focus(); } });
addEventListener('DOMContentLoaded', lukisPin); lukisPin();
semuaEl('input[name=tgl]').forEach(i => { i.id = 'tgl'; const l = i.closest('label'); if (l) l.htmlFor = 'tgl'; });
// tabel pergerakan: cari, filter status, urutkan
const badanTabel = $('#saring-nama') && $('.gerak tbody');
if (badanTabel) {
  let semuaBaris = false; // "lihat selengkapnya": awalnya 10 baris
  const lagi = document.createElement('button'); lagi.type = 'button'; lagi.className = 'btn btn-outline-secondary lihat-lagi';
  badanTabel.closest('.gulir').after(lagi);
  const saringTabel = () => { const q = $('#saring-nama').value.toLowerCase(), s = $('#saring-status').value; let n = 0;
    [...badanTabel.rows].forEach(r => { const cocok = r.cells[0].dataset.v.toLowerCase().includes(q) && (!s || r.dataset.status === s); r.hidden = !cocok || (!semuaBaris && n >= 10); n += cocok; });
    $('#tabel-kosong').hidden = n > 0; lagi.hidden = n <= 10;
    lagi.textContent = semuaBaris ? 'Tampilkan lebih sedikit' : `Lihat selengkapnya (${n - 10} lagi)`; };
  lagi.onclick = () => { semuaBaris = !semuaBaris; saringTabel(); if (!semuaBaris) badanTabel.closest('section').scrollIntoView(); };
  $('#saring-nama').oninput = $('#saring-status').onchange = saringTabel;
  const urutkan = (i, arah) => { badanTabel.append(...[...badanTabel.rows].sort((x, y) => { const p = x.cells[i].dataset.v, q = y.cells[i].dataset.v;
    return arah * (isNaN(p) || isNaN(q) ? p.localeCompare(q, 'id') : p - q); })); saringTabel(); };
  saringTabel();
  const kepala = [...badanTabel.closest('table').tHead.rows[0].cells];
  kepala.forEach((th, i) => th.querySelector('button').onclick = () => {
    const arah = th.getAttribute('aria-sort') === 'ascending' ? -1 : 1;
    kepala.forEach(x => x.removeAttribute('aria-sort')); th.setAttribute('aria-sort', arah > 0 ? 'ascending' : 'descending');
    urutkan(i, arah);
  });
  $('#urut-ponsel').onchange = e => urutkan(+e.target.value, +e.target.value ? -1 : 1);
}
