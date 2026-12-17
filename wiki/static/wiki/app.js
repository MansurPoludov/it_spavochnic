(function () {
  var root = document.documentElement;

  // тема оформления
  var tb = document.getElementById('theme');
  if (tb) tb.addEventListener('click', function () {
    var dark = getComputedStyle(root).getPropertyValue('--bg').trim() === '#0c111b';
    var next = dark ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch (e) {}
  });

  // озвучка текста
  document.querySelectorAll('[data-speak]').forEach(function (b) {
    b.addEventListener('click', function () {
      if (!('speechSynthesis' in window)) { alert('Озвучка не поддерживается этим браузером.'); return; }
      speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(b.dataset.speak);
      u.lang = 'ru-RU';
      speechSynthesis.speak(u);
    });
  });

  // копирование ссылки
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var old = b.textContent;
      var done = function () { b.textContent = 'Ссылка скопирована'; setTimeout(function () { b.textContent = old; }, 1800); };
      if (navigator.clipboard) navigator.clipboard.writeText(location.href).then(done, function () { prompt('Скопируйте ссылку:', location.href); });
      else prompt('Скопируйте ссылку:', location.href);
    });
  });

  // фильтр на странице раздела
  var f = document.querySelector('[data-filter]');
  if (f) f.addEventListener('input', function () {
    var q = f.value.trim().toLowerCase(), shown = 0;
    document.querySelectorAll('.row-item').forEach(function (r) {
      var ok = !q || r.dataset.text.indexOf(q) > -1;
      r.hidden = !ok;
      if (ok) shown++;
    });
    document.querySelectorAll('.group').forEach(function (g) {
      g.hidden = !g.querySelector('.row-item:not([hidden])');
    });
    var n = document.getElementById('nothing');
    if (n) n.hidden = shown > 0;
  });
})();

// быстрый поиск: клавиша «/» переводит фокус в строку поиска
document.addEventListener('keydown', function (e) {
  var t = (document.activeElement && document.activeElement.tagName) || '';
  if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(t) && !e.ctrlKey && !e.metaKey) {
    var i = document.querySelector('.sform input');
    if (i) { e.preventDefault(); i.focus(); }
  }
});
