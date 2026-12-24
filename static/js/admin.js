/* Halaman masuk dan pemantauan sinkronisasi. Bergantung pada ui.js */
const sandi = $('#sandi'), lihat = $('#lihat');
if (lihat) lihat.onclick = () => {
  const tampak = sandi.type === 'password';
  sandi.type = tampak ? 'text' : 'password';
  lihat.setAttribute('aria-pressed', tampak);
  lihat.setAttribute('aria-label', tampak ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi');
  lihat.replaceChildren(ikonEl(tampak ? 'eye-slash' : 'eye'));
  sandi.focus();
};
$('#form-masuk')?.addEventListener('submit', e => {
  if (sandi.value) return;
  e.preventDefault(); $('#sandi-kosong').hidden = false; sandi.setAttribute('aria-invalid', 'true'); sandi.setAttribute('aria-describedby', 'sandi-kosong'); sandi.focus();
});
sandi?.addEventListener('input', () => { $('#sandi-kosong').hidden = true; sandi.removeAttribute('aria-invalid'); });

const pantau = $('#pantau');
if (pantau) {
  let gagal = 0;
  const cek = async () => {
    try {
      const r = await fetch(pantau.dataset.status, { headers: { Accept: 'application/json' }, redirect: 'error' });
      if (!r.ok) throw new Error(r.status);
      gagal = 0;
      if (!(await r.json()).berjalan) return location.reload();
    } catch {
      if (++gagal >= 3) return toast('Status tidak bisa dibaca. Muat ulang halaman ini.', { jenis: 'bahaya' });
    }
    setTimeout(cek, 4000);
  };
  setTimeout(cek, 3000);
}
