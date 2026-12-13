/* Asisten Akademik Prodi: antarmuka percakapan yang terhubung ke POST /chat.
   Kerangka dari uiCookies Chat UI (AI Assistant, gratis; https://uicookies.com/license/).
   Semua teks dari server dimasukkan lewat textContent (bukan innerHTML) agar aman dari injeksi HTML. */
(function () {
  var API_URL = 'http://127.0.0.1:8000/chat';   // ganti saat deploy
  var MAX_CHARS = 2000;                         // sama dengan batas di backend
  var DATA_UPDATED = '';                        // isi mis. '7 Des 2026' setelah data diverifikasi Data Engineer

  var app = document.querySelector('[data-assistant]');
  var log = app.querySelector('[data-log]'), form = app.querySelector('[data-composer]'), input = app.querySelector('[data-input]');
  var send = form.querySelector('[type="submit"]'), status = app.querySelector('[data-status]'), count = app.querySelector('[data-count]');
  var busy = false, lastText = '';
  var pad = function (n) { return String(n).padStart(2, '0'); };

  var updated = app.querySelector('[data-updated]');
  if (DATA_UPDATED) updated.textContent = ' Informasi diperbarui: ' + DATA_UPDATED + '.';

  function stamp(t) {
    var d = new Date();
    t.textContent = pad(d.getHours()) + ':' + pad(d.getMinutes());
    t.dateTime = d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T' + t.textContent;
  }
  function add(kind) {
    var node = app.querySelector('template[data-tpl="' + kind + '"]').content.firstElementChild.cloneNode(true);
    stamp(node.querySelector('[data-time]'));
    log.appendChild(node);
    log.scrollTop = log.scrollHeight;
    return node;
  }
  function line(text, cls) {
    var p = document.createElement('p');
    if (cls) p.className = cls;
    p.textContent = text;
    return p;
  }
  function grow() {
    input.style.height = 'auto';
    input.style.height = input.scrollHeight + 'px';
    send.disabled = busy || !input.value.trim();
    count.textContent = input.value.length + ' / ' + MAX_CHARS;
    count.classList.toggle('near', input.value.length >= MAX_CHARS * 0.9);
  }
  function setBusy(on) {
    busy = on;
    if (on) log.setAttribute('aria-busy', 'true'); else log.removeAttribute('aria-busy');
    grow();
  }
  function paragraphs(answer, text) {
    String(text || '').split(/\n{2,}/).forEach(function (part) {
      if (part.trim()) answer.appendChild(line(part.trim()));
    });
  }

  function render(bot, d) {
    bot.querySelector('[data-thinking]').hidden = true;
    paragraphs(bot.querySelector('[data-answer]'), d.answer);
    var meta = bot.querySelector('[data-meta]');
    if (d.route === 'rujuk_admin') bot.classList.add('ai-admin');
    if (d.sources && d.sources.length) meta.appendChild(line('Sumber: ' + d.sources.join(', ')));
    if (d.catatan) meta.appendChild(line(d.catatan, 'warn'));
    log.scrollTop = log.scrollHeight;
  }
  function renderError(bot, err) {
    bot.querySelector('[data-thinking]').hidden = true;
    bot.classList.add('ai-error');
    var jaringan = !err.fromServer;
    var pesan = jaringan ? 'Layanan belum dapat dihubungi. Pastikan server berjalan, lalu coba lagi.' : err.message;
    bot.querySelector('[data-answer]').appendChild(line(pesan));
    if (jaringan) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'ai-retry'; b.setAttribute('data-retry', ''); b.textContent = 'Coba lagi';
      bot.querySelector('[data-meta]').appendChild(b);
    }
    status.textContent = 'Terjadi kesalahan: ' + pesan;
    log.scrollTop = log.scrollHeight;
  }

  function ask(text, isRetry) {
    if (busy || !text) return;
    lastText = text;
    var empty = log.querySelector('[data-empty]');
    if (empty) empty.remove();
    if (!isRetry) add('user').querySelector('[data-text]').textContent = text;
    var bot = add('bot');
    bot.querySelector('[data-thinking]').hidden = false;
    setBusy(true);
    fetch(API_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: text }) })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) {
          if (!r.ok) {
            var e = new Error(typeof d.detail === 'string' ? d.detail : 'Server mengembalikan kesalahan (' + r.status + ').');
            e.fromServer = true;
            throw e;
          }
          return d;
        });
      })
      .then(function (d) { render(bot, d); })
      .catch(function (err) { renderError(bot, err); })
      .then(function () { setBusy(false); input.focus(); });
  }

  input.addEventListener('input', grow);
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); }
  });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var text = input.value.trim();
    if (!text || busy) return;
    input.value = ''; grow(); ask(text, false);
  });
  app.addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    if (b.hasAttribute('data-prompt')) { ask((b.querySelector('b') || b).textContent, false); }
    if (b.hasAttribute('data-retry')) { b.closest('[data-bot]').remove(); ask(lastText, true); }
  });
  grow();
})();
