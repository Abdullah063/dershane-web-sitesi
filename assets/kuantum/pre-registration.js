(function () {
  'use strict';
  const form = document.getElementById('pr-form');
  if (!form) return;
  const fields = document.getElementById('pr-fields');
  const availability = document.getElementById('pr-availability');
  const summary = document.getElementById('pr-errors');
  const submit = document.getElementById('pr-submit');
  const success = document.getElementById('pr-success');
  const version = form.dataset.noticeVersion;
  let ready = false;
  let busy = false;
  const ids = {full_name: 'pr-name', phone: 'pr-phone', email: 'pr-email', adult_ack: 'pr-adult', privacy_ack: 'pr-privacy'};
  const messages = {
    invalid_name: 'Lütfen adınızı ve soyadınızı yazın (2–100 karakter).',
    invalid_phone: 'Lütfen geçerli bir Türkiye telefon numarası yazın. Örnek: 05XX XXX XX XX.',
    invalid_email: 'E-posta adresini kontrol edin veya isteğe bağlı bu alanı boş bırakın.',
    adult_required: 'Başvuranın yetişkin veya veli / yasal temsilci olduğunu belirtin.',
    privacy_required: 'Göndermeden önce Ön Kayıt Aydınlatma Metni’ni okuyup okundu bilgisini işaretleyin.'
  };

  async function request(url, options) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 25000);
    try {
      const response = await fetch(url, {...options, signal: controller.signal, credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer', redirect: 'error'});
      const payload = await response.json();
      return {response, payload};
    } finally { clearTimeout(timeout); }
  }

  function unavailable(message) {
    ready = false;
    fields.disabled = true;
    availability.hidden = false;
    availability.replaceChildren(document.createTextNode(message + ' '));
    const link = document.createElement('a');
    link.href = 'tel:+905542182626';
    link.textContent = '0554 218 26 26 üzerinden bize ulaşabilirsiniz.';
    availability.appendChild(link);
  }

  function clearErrors() {
    summary.hidden = true;
    summary.replaceChildren();
    Object.values(ids).forEach(id => {
      document.getElementById(id).removeAttribute('aria-invalid');
      const message = document.getElementById(id + '-error');
      message.hidden = true;
      message.textContent = '';
    });
  }

  function showErrors(errors) {
    clearErrors();
    const heading = document.createElement('strong');
    heading.textContent = 'Lütfen aşağıdaki bilgileri kontrol edin.';
    const list = document.createElement('ul');
    errors.forEach(([field, message]) => {
      const id = ids[field];
      const control = document.getElementById(id);
      control.setAttribute('aria-invalid', 'true');
      const hint = document.getElementById(id + '-error');
      hint.textContent = message;
      hint.hidden = false;
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.href = '#' + id;
      link.textContent = message;
      link.addEventListener('click', event => { event.preventDefault(); control.focus(); });
      item.appendChild(link);
      list.appendChild(item);
    });
    summary.append(heading, list);
    summary.hidden = false;
    document.getElementById(ids[errors[0][0]]).focus();
  }

  function failure(message) {
    summary.textContent = message;
    summary.hidden = false;
    summary.focus();
  }

  function validate(data) {
    const errors = [];
    if (data.full_name.length < 2 || data.full_name.length > 100 || !/\p{L}/u.test(data.full_name) || !/^[\p{L}\p{M} '.’\-]+$/u.test(data.full_name)) errors.push(['full_name', messages.invalid_name]);
    const phone = data.phone.replace(/\D/g, '').replace(/^0090/, '').replace(/^90(?=\d{10}$)/, '').replace(/^0(?=\d{10}$)/, '');
    if (data.phone.length > 30 || !/^[0-9+() .\-]+$/.test(data.phone) || !/^[2-5]\d{9}$/.test(phone)) errors.push(['phone', messages.invalid_phone]);
    if (data.email && (!document.getElementById('pr-email').validity.valid || !/^[^\s@]+@[^\s@]+\.[A-Za-z]{2,63}$/.test(data.email))) errors.push(['email', messages.invalid_email]);
    if (!data.adult_ack) errors.push(['adult_ack', messages.adult_required]);
    if (!data.privacy_ack) errors.push(['privacy_ack', messages.privacy_required]);
    return errors;
  }

  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    if (!ready || busy) return;
    const data = {
      full_name: document.getElementById('pr-name').value.trim(),
      phone: document.getElementById('pr-phone').value.trim(),
      email: document.getElementById('pr-email').value.trim(),
      adult_ack: document.getElementById('pr-adult').checked,
      privacy_ack: document.getElementById('pr-privacy').checked,
      website: document.getElementById('pr-website').value,
      notice_version: version
    };
    const errors = validate(data);
    if (errors.length) { showErrors(errors); return; }
    clearErrors();
    busy = true;
    fields.disabled = true;
    form.setAttribute('aria-busy', 'true');
    submit.querySelector('span').textContent = 'Talebiniz gönderiliyor…';
    availability.textContent = 'Talebiniz iletiliyor. Lütfen bu sayfayı açık tutun.';
    availability.hidden = false;
    try {
      const {response, payload: result} = await request(form.getAttribute('action'), {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)});
      if (!response.ok || result.accepted !== true || !/^ON-[A-F0-9]{12}$/.test(result.receipt_id || '')) {
        if (['invalid_name', 'invalid_phone', 'invalid_email'].includes(result.error)) {
          fields.disabled = false;
          const key = {invalid_name:'full_name', invalid_phone:'phone', invalid_email:'email'}[result.error];
          showErrors([[key, messages[result.error]]]);
        } else if (response.status === 409) {
          unavailable('Aydınlatma metni güncellendi. Yeni metni görmek için sayfayı yenileyin.');
          failure('Talebiniz gönderilmedi. Sayfayı yenileyip güncel aydınlatma metnini okuyarak tekrar deneyin.');
        } else if (response.status === 503) {
          unavailable('Şu anda online talep alınamıyor.');
          failure('Talebiniz gönderilmedi. Telefonla bize ulaşabilirsiniz.');
        } else {
          failure(response.status === 429 ? 'Çok kısa sürede birden fazla deneme yapıldı. Talebiniz yeniden gönderilmedi. Daha sonra tekrar deneyin veya bizi arayın.' : 'Talebiniz alınamadı. Bilgileriniz bu sayfada korunuyor; tekrar deneyin veya bizi arayın.');
        }
        return;
      }
      form.reset();
      form.hidden = true;
      availability.hidden = true;
      document.getElementById('pr-receipt').textContent = result.receipt_id;
      success.hidden = false;
      success.focus();
    } catch {
      failure('Gönderimin tamamlandığı doğrulanamadı. Bilgileriniz bu sayfada korunuyor. Yeniden denemeden önce bağlantınızı kontrol edin; gerekirse bizi arayın.');
    } finally {
      busy = false;
      form.removeAttribute('aria-busy');
      fields.disabled = !ready;
      submit.querySelector('span').textContent = 'Ön kayıt talebimi gönder';
      if (ready && !form.hidden) availability.hidden = true;
    }
  });

  async function initialize() {
    try {
      const {response, payload: status} = await request('/api/on-kayit/status', {method: 'GET'});
      if (!response.ok) throw new Error('unavailable');
      if (status.ready !== true) { unavailable('Şu anda online talep alınamıyor.'); return; }
      if (status.notice_version !== version) { unavailable('Aydınlatma metni güncellendi. Lütfen sayfayı yenileyin.'); return; }
      ready = true;
      fields.disabled = false;
      availability.hidden = true;
    } catch { unavailable('Şu anda online talep alınamıyor.'); }
  }
  initialize();
})();
