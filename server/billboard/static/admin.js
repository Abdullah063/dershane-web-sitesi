'use strict';
document.addEventListener('click', async event => {
  const button = event.target.closest('[data-copy]');
  if (!button) return;
  const field = document.getElementById(button.dataset.copy);
  const status = document.getElementById('copy-status');
  try {
    await navigator.clipboard.writeText(field.value);
    status.textContent = 'Kalıcı bağlantı kopyalandı.';
  } catch {
    field.select();
    status.textContent = 'Bağlantıyı seçtik. Kopyalamak için Ctrl+C veya ⌘C kullanın.';
  }
});

// Load the selected day's existing totals before staff update them.
const conversions = document.getElementById('conversion-form');
if (conversions) {
  const day = conversions.elements.day;
  const submit = conversions.querySelector('button[type=submit]');
  const status = document.getElementById('conversion-status');
  let sequence = 0;
  const loadTotals = async () => {
    const current = ++sequence;
    submit.disabled = true;
    status.textContent = 'Seçilen günün mevcut toplamları yükleniyor…';
    try {
      const response = await fetch(conversions.action + '?day=' + encodeURIComponent(day.value), {headers: {'Accept': 'application/json'}});
      if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error('Request failed');
      const values = await response.json();
      if (current !== sequence) return;
      for (const key of ['messages', 'calls', 'meetings', 'registrations']) conversions.elements[key].value = values[key];
      submit.disabled = false;
      status.textContent = 'Seçilen günün mevcut toplamları gösteriliyor. Kaydetmek bu değerleri günceller.';
    } catch {
      if (current === sequence) status.textContent = 'Mevcut toplamlar yüklenemedi. Sayfayı yenileyerek tekrar deneyin.';
    }
  };
  day.addEventListener('change', loadTotals);
  loadTotals();
}
