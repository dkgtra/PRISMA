const semua = semuaEl, D = window.HARGA;
const rp = v => 'Rp' + Math.round(v).toLocaleString('id-ID');
addEventListener('scroll', () => $('#atas').classList.toggle('gulir-turun', scrollY > 10), { passive: true });
semua('.spark').forEach(s => {
  const h = D.item.find(k => k.id == s.dataset.id)?.harga.filter(v => v != null) || [];
  if (h.length < 2) return;
  const min = Math.min(...h), r = Math.max(...h) - min;
  s.setAttribute('viewBox', '0 0 100 30'); s.setAttribute('preserveAspectRatio', 'none');
  const titik = h.map((v, i) => `${i / (h.length - 1) * 100},${r ? 28 - (v - min) / r * 26 : 15}`).join(' ');
  s.innerHTML = (s.classList.contains('besar') ? `<polygon points="0,30 ${titik} 100,30"/>` : '') + `<polyline pathLength="1" vector-effect="non-scaling-stroke" points="${titik}"/>`;
});
let grafik;
function gambar() {
  const k = D.item.find(i => i.id == $('#komoditas').value);
  if (!k) return;
  if (!window.Chart) { $('.grafik').textContent = 'Grafik gagal dimuat. Periksa koneksi internet.'; return; }
  $('#garis').parentElement.classList.remove('memuat');
  grafik?.destroy();
  gayaGrafik();
  grafik = new Chart($('#garis'), { type: 'line', data: { labels: D.label, datasets: [{ label: k.nama, data: k.harga, borderColor: WARNA_GRAFIK[0], backgroundColor: '#0A7DBB12', fill: true, borderWidth: 2.5, tension: .25, pointRadius: 0, pointHoverRadius: 5, spanGaps: true }] },
    options: { maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
      animation: diam ? false : { duration: 450 },
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => rp(c.parsed.y) } } },
      scales: { y: { ticks: { callback: rp } }, x: { grid: { display: false }, ticks: { maxTicksLimit: innerWidth < 600 ? 4 : 7, maxRotation: 0, autoSkipPadding: 16 } } } } });
}
$('#komoditas').onchange = gambar; gambar();

const menuKop = document.getElementById('menu-kop');
addEventListener('click', e => { if (menuKop.open && (!menuKop.contains(e.target) || e.target.closest('a'))) menuKop.open = false; });
addEventListener('keydown', e => { if (e.key === 'Escape' && menuKop.open) { menuKop.open = false; menuKop.querySelector('summary').focus(); } });
