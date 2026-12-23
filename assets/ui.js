// Меню на телефоне, панель «WhatsApp / Записаться», плавное раскрытие модулей и вопросов,
// прокрутка типов БАС, фильтр галереи, увеличение сертификата, кнопка «Наверх»
// и форма «Заявка на консультацию» (отправка менеджеру в WhatsApp).
(() => {
  const $ = (s, n = document) => n.querySelector(s);
  const $$ = (s, n = document) => [...n.querySelectorAll(s)];
  const root = document.documentElement;
  const motion = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  const WA = '77008917727';
  // Тексты по языку страницы (lang у <html>: ru, kk, en)
  const T = {
    ru: {
      menuOpen: 'Открыть меню', menuClose: 'Закрыть меню',
      modsOpen: 'Раскрыть все модули ＋', modsClose: 'Свернуть модули −',
      read: 'Читать →', fold: 'Свернуть ↑', zoom: 'Увеличить',
      name: 'Напишите, как к вам обращаться.',
      phone: 'Укажите телефон или номер WhatsApp: 10–15 цифр, можно с плюсом.',
      ok: 'Отметьте согласие на обработку персональных данных.',
      check: 'Проверьте поля формы.',
      wa: ['Заявка с сайта KAZSKYRON', 'Имя', 'Телефон', 'Как удобнее связаться', 'Вопрос'],
      sent: 'Открываем WhatsApp с готовой заявкой — осталось нажать «Отправить». Не открылся? Напишите на',
    },
    kk: {
      menuOpen: 'Мәзірді ашу', menuClose: 'Мәзірді жабу',
      modsOpen: 'Барлық модульдерді ашу ＋', modsClose: 'Модульдерді жабу −',
      read: 'Оқу →', fold: 'Жабу ↑', zoom: 'Үлкейту',
      name: 'Сізге қалай жүгінуге болатынын жазыңыз.',
      phone: 'Телефон немесе WhatsApp нөмірін көрсетіңіз: 10–15 цифр, басында плюс болуы мүмкін.',
      ok: 'Дербес деректерді өңдеуге келісіміңізді белгілеңіз.',
      check: 'Форма өрістерін тексеріңіз.',
      wa: ['KAZSKYRON сайтынан өтінім', 'Аты', 'Телефон', 'Қалай байланысқан ыңғайлы', 'Сұрақ'],
      sent: 'Дайын өтініммен WhatsApp ашылуда — «Жіберу» түймесін басу ғана қалды. Ашылмады ма? Мына поштаға жазыңыз:',
    },
    en: {
      menuOpen: 'Open menu', menuClose: 'Close menu',
      modsOpen: 'Expand all modules ＋', modsClose: 'Collapse modules −',
      read: 'Read →', fold: 'Collapse ↑', zoom: 'Enlarge',
      name: 'Please tell us your name.',
      phone: 'Enter your phone or WhatsApp number: 10–15 digits, a leading plus is fine.',
      ok: 'Please tick the box to agree to the processing of personal data.',
      check: 'Please check the form fields.',
      wa: ['Request from the KAZSKYRON website', 'Name', 'Phone', 'Preferred contact method', 'Question'],
      sent: 'Opening WhatsApp with your request ready — just press “Send”. Didn’t open? Write to',
    },
  };
  const L = T[root.lang] || T.ru;

  // --- Меню на телефоне ---
  const nav = $('#nav');
  const burger = $('#burger');
  let menuOpen = false;
  const setMenu = (open, focusBack = true) => {
    if (!nav || !burger) return;
    menuOpen = open;
    nav.classList.toggle('open', open);
    root.classList.toggle('menu-open', open);
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? L.menuClose : L.menuOpen);
    if (open) setTimeout(() => { const a = $('a', nav); if (a) a.focus({ preventScroll: true }); }, 80);
    else if (focusBack) burger.focus({ preventScroll: true });
    document.dispatchEvent(new Event('k-menu'));
  };
  if (nav && burger) {
    $$(':scope>a', nav).forEach((a, i) => a.style.setProperty('--i', i));
    burger.addEventListener('click', () => setMenu(!menuOpen));
    document.addEventListener('keydown', (e) => {
      if (!menuOpen) return;
      if (e.key === 'Escape') setMenu(false);
      if (e.key === 'Tab') { // фокус не уходит из меню
        const items = [burger, ...$$('a', nav)];
        const first = items[0]; const last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    nav.addEventListener('click', (e) => {
      const a = e.target.closest('a');
      if (!a || !menuOpen) return;
      if (a.getAttribute('aria-current') === 'page') { e.preventDefault(); setMenu(false, false); return; }
      const url = new URL(a.href, location.href);
      // переход по разделу этой страницы: меню закрываем сразу, на другую страницу — шторка накроет меню сама
      if (url.pathname === location.pathname || a.target === '_blank' || url.origin !== location.origin) setMenu(false, false);
    });
    matchMedia('(min-width: 981px)').addEventListener('change', (m) => { if (m.matches && menuOpen) setMenu(false, false); });
    window.addEventListener('pageshow', (e) => { if (e.persisted && menuOpen) setMenu(false, false); });
  }

  // --- Панель внизу экрана на телефоне: после первого экрана, кроме формы и подвала ---
  const dock = $('.dock');
  if (dock) {
    const avoid = $$('#form, footer');
    let raf = 0;
    const update = () => {
      raf = 0;
      const near = avoid.some((el) => { const r = el.getBoundingClientRect(); return r.top < window.innerHeight * 0.92 && r.bottom > 0; });
      dock.classList.toggle('on', window.scrollY > 480 && !near && !menuOpen);
    };
    const schedule = () => { if (!raf) raf = requestAnimationFrame(update); };
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    document.addEventListener('k-menu', schedule);
    update();
  }

  // --- Раскрывающиеся блоки: плавно меняем высоту ---
  const toggle = (d, open) => {
    d._target = open;
    if (!motion) { d.open = open; return; }
    const from = d.offsetHeight;
    if (d._anim) d._anim.cancel();
    let to;
    if (open) { d.open = true; to = d.offsetHeight; } else { d.open = false; to = d.offsetHeight; d.open = true; }
    d.classList.add('anim');
    const a = d.animate({ height: [`${from}px`, `${to}px`] },
      { duration: Math.min(560, 240 + Math.abs(to - from) * 0.7), easing: 'cubic-bezier(.2,.75,.2,1)' });
    d._anim = a;
    a.onfinish = () => { d._anim = null; d.classList.remove('anim'); if (!open) d.open = false; };
  };
  $$('details').forEach((d) => {
    const summary = $('summary', d);
    if (!summary) return;
    summary.addEventListener('click', (e) => {
      e.preventDefault();
      toggle(d, !(d._target ?? d.open));
    });
  });

  // «Раскрыть все модули»
  $$('.toggleAll').forEach((btn) => {
    const list = $('.mods', btn.closest('.syllabus'));
    if (!list) return;
    const items = $$('details', list);
    const state = () => {
      const open = items.every((d) => d._target ?? d.open);
      btn.setAttribute('aria-expanded', String(open));
      btn.textContent = open ? L.modsClose : L.modsOpen;
    };
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('aria-expanded') === 'false';
      items.forEach((d, i) => setTimeout(() => toggle(d, target), i * 45));
      setTimeout(state, items.length * 45 + 600);
    });
    items.forEach((d) => d.addEventListener('toggle', state));
  });

  // Новости: «Читать →» / «Свернуть ↑»
  $$('.news article details').forEach((d) => {
    d.addEventListener('toggle', () => { $('summary', d).textContent = d.open ? L.fold : L.read; });
  });

  // --- Типы БАС: прокрутка стрелками и клавишами ---
  const types = $('#types');
  if (types) {
    $$('[data-scroll]').forEach((b) => b.addEventListener('click', () => {
      types.scrollBy({ left: +b.dataset.scroll * types.clientWidth * 0.8, behavior: motion ? 'smooth' : 'auto' });
    }));
    types.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      e.preventDefault();
      types.scrollBy({ left: (e.key === 'ArrowRight' ? 1 : -1) * 260, behavior: motion ? 'smooth' : 'auto' });
    });
  }

  // --- Галерея: фильтр ---
  const gal = $('#gal');
  const filters = $('#filters');
  if (gal && filters) {
    const figs = $$('figure', gal);
    const arrange = () => {
      const shown = figs.filter((f) => !f.hidden);
      shown.forEach((f, i) => f.classList.toggle('wide', i === 0 || i === 3));
      filters.dataset.total = shown.length;
    };
    filters.addEventListener('click', (e) => {
      const b = e.target.closest('button');
      if (!b || b.getAttribute('aria-pressed') === 'true') return;
      $$('button', filters).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      const f = b.dataset.f;
      const apply = () => {
        figs.forEach((fig) => { fig.hidden = !(f === 'all' || fig.dataset.f === f); });
        arrange();
        figs.filter((fig) => !fig.hidden).forEach((fig, i) => {
          fig.classList.add('out');
          setTimeout(() => fig.classList.remove('out'), 30 + i * 60);
        });
      };
      if (!motion) { apply(); return; }
      figs.forEach((fig) => fig.classList.add('out'));
      setTimeout(apply, 280);
    });
    arrange();
  }

  // --- Увеличение сертификата ---
  const zoom = $('#zoom');
  if (zoom && zoom.showModal) {
    $$('.certimg').forEach((pic) => {
      pic.tabIndex = 0;
      pic.setAttribute('role', 'button');
      pic.setAttribute('aria-label', `${L.zoom}: ${pic.alt}`);
      const open = () => { const img = $('img', zoom); img.src = pic.src; img.alt = pic.alt; zoom.showModal(); };
      pic.addEventListener('click', open);
      pic.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
    });
    zoom.addEventListener('click', () => zoom.close());
  }

  // --- Наверх ---
  $$('.to-top').forEach((b) => b.addEventListener('click', () => window.scrollTo({ top: 0, behavior: motion ? 'smooth' : 'auto' })));

  // --- Форма: заявка уходит менеджеру в WhatsApp ---
  const form = $('#form');
  if (form) {
    const sent = $('#sent');
    const phone = $('#f-phone');
    const say = (html) => { sent.innerHTML = html; sent.classList.add('on'); };
    phone.addEventListener('input', () => { phone.value = phone.value.replace(/[\s()-]/g, ''); });
    form.addEventListener('input', () => sent.classList.remove('on'));
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const bad = $$('input,select,textarea', form).find((el) => !el.checkValidity());
      if (bad) {
        const msg = { 'f-name': L.name, 'f-phone': L.phone, 'f-ok': L.ok }[bad.id] || L.check;
        say(msg);
        bad.focus();
        return;
      }
      const text = [
        L.wa[0],
        `${L.wa[1]}: ${$('#f-name').value.trim()}`,
        `${L.wa[2]}: ${phone.value.trim()}`,
        `${L.wa[3]}: ${$('#f-way').value}`,
        $('#f-msg').value.trim() && `${L.wa[4]}: ${$('#f-msg').value.trim()}`,
      ].filter(Boolean).join('\n');
      window.open(`https://wa.me/${WA}?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
      say(`${L.sent} <a href="mailto:kazskyron@gmail.com">kazskyron@gmail.com</a>.`);
    });
  }
})();
