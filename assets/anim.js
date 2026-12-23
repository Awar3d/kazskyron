// Анимации сайта: появление блоков при прокрутке, слова заголовков, счётчики, параллакс,
// наклон сертификата за курсором и переход-«шторка» (по ссылкам внутри страницы и между страницами).
// Класс js-anim ставит маленький скрипт в <head>; без него (или при «Уменьшить движение») страница статична.
(() => {
  const root = document.documentElement;
  if (!root.classList.contains('js-anim')) return;
  window.__animReady = true;

  const SEL = '.a-rv,.a-st>*,.a-words,.a-hero,.a-mask,.a-tilt,.a-meter';
  // Подписи шторки по языкам (lang у <html>: ru, kk, en)
  const NAMES = {
    ru: ['Школа операторов БАС', 'Курс оператора БАС категории 1', 'О школе', 'Новости', 'Галерея', 'Контакты'],
    kk: ['ҰАЖ операторлары мектебі', '1-санатты ҰАЖ операторы курсы', 'Мектеп туралы', 'Жаңалықтар', 'Галерея', 'Байланыс'],
    en: ['UAS operator school', 'Category 1 UAS operator course', 'About the school', 'News', 'Gallery', 'Contacts'],
  };
  const FILES = ['index.html', 'kurs.html', 'o-shkole.html', 'novosti.html', 'galereya.html', 'kontakty.html'];
  const pagesFor = (lang) => {
    const n = NAMES[lang] || NAMES.ru;
    return Object.fromEntries([['', n[0]], ...FILES.map((f, i) => [f, n[i]])]);
  };
  const PAGES = pagesFor(root.lang);
  const page = (path) => path.slice(path.lastIndexOf('/') + 1);
  const dir = (path) => path.slice(0, path.lastIndexOf('/'));
  const samePath = (a, b) => dir(a) === dir(b) && page(a).replace('index.html', '') === page(b).replace('index.html', '');
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  // --- Заголовки: каждое слово в своей «прорези» ---
  document.querySelectorAll('.a-words').forEach((h) => {
    let i = 0;
    const walk = (node) => [...node.childNodes].forEach((n) => {
      if (n.nodeType === 1) { if (n.tagName !== 'BR') walk(n); return; }
      if (n.nodeType !== 3) return;
      const frag = document.createDocumentFragment();
      n.textContent.split(/(\s+)/).forEach((w) => {
        if (!w) return;
        if (/^\s+$/.test(w)) { frag.append(w); return; }
        const outer = document.createElement('span');
        const inner = document.createElement('span');
        outer.className = 'a-w';
        inner.textContent = w;
        inner.style.setProperty('--i', i++);
        outer.append(inner);
        frag.append(outer);
      });
      n.replaceWith(frag);
    });
    walk(h);
    h.classList.add('a-split');
  });

  // Рисунки дронов качаются не в такт
  document.querySelectorAll('.art').forEach((el, i) => el.style.setProperty('--n', i % 5));

  // --- Появление: блоки, вошедшие в экран одновременно, появляются по очереди ---
  let hold = null; // область, блоки которой ждут, пока уйдёт шторка
  const show = (els) => {
    let k = 0;
    els.sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
    els.forEach((el) => {
      if (el.classList.contains('in')) return;
      const own = el.style.getPropertyValue('--d');
      if (!own && !el.classList.contains('a-words')) {
        const d = Math.min(k++, 7) * 0.075;
        el.style.setProperty('--d', `${d}s`);
        setTimeout(() => el.style.removeProperty('--d'), d * 1000 + 1900);
      }
      el.classList.add('in');
    });
  };
  const io = new IntersectionObserver((entries) => {
    const fresh = [];
    for (const e of entries) {
      if (e.isIntersecting && !(hold && hold.contains(e.target))) { fresh.push(e.target); io.unobserve(e.target); }
    }
    if (fresh.length) show(fresh);
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  const watch = (scope) => scope.querySelectorAll(SEL).forEach((el) => { if (!el.classList.contains('in')) { io.unobserve(el); io.observe(el); } });

  // --- Числа считаются от нуля ---
  const NUM = /(\d[\d\u00a0 ]*\d|\d)/;
  const fmt = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0');
  const counters = [...document.querySelectorAll('.a-count')].map((el) => {
    const parts = el.textContent.split(NUM);
    const nums = parts.map((p, k) => (k % 2 ? parseInt(p.replace(/\D/g, ''), 10) : null));
    if (!nums.some((n) => n >= 5)) return null;
    const render = (t) => parts.map((p, k) => (k % 2 && nums[k] >= 5 ? fmt(Math.round(nums[k] * t)) : p)).join('');
    el.textContent = render(0);
    return { el, render, done: false };
  }).filter(Boolean);
  const countIo = new IntersectionObserver((entries) => {
    for (const e of entries) {
      const c = counters.find((x) => x.el === e.target);
      if (!e.isIntersecting || !c || c.done || (hold && hold.contains(c.el))) continue;
      c.done = true;
      countIo.unobserve(c.el);
      const t0 = performance.now() + 150;
      const step = (now) => {
        const k = Math.max(0, Math.min(1, (now - t0) / 1600));
        c.el.textContent = c.render(1 - Math.pow(1 - k, 4));
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }
  }, { threshold: 0.5 });
  const watchCounters = () => counters.forEach((c) => { if (!c.done) { countIo.unobserve(c.el); countIo.observe(c.el); } });

  // --- Параллакс фото и полоса прокрутки под шапкой ---
  const layers = [...document.querySelectorAll('[data-parallax]')];
  const needBar = !(window.CSS && CSS.supports('animation-timeline: scroll()'));
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  let mx = 0; let my = 0; let raf = 0;
  const frame = () => {
    raf = 0;
    const y = window.scrollY;
    layers.forEach((el) => {
      const box = el.parentElement.getBoundingClientRect();
      if (box.bottom < -200 || box.top > window.innerHeight + 200) return;
      const k = parseFloat(el.dataset.parallax);
      const base = el.closest('.a-hero') ? y : (box.top + box.height / 2 - window.innerHeight / 2) * -1;
      el.style.translate = `${(mx * 14).toFixed(1)}px ${(base * k + my * 10).toFixed(1)}px`;
    });
    if (needBar) {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      root.style.setProperty('--sp', max > 0 ? (y / max).toFixed(4) : 0);
    }
  };
  const tick = () => { if (!raf) raf = requestAnimationFrame(frame); };
  window.addEventListener('scroll', tick, { passive: true });
  window.addEventListener('resize', tick);
  const hero = document.querySelector('.a-hero');
  if (hero && fine) {
    hero.addEventListener('pointermove', (e) => {
      const r = hero.getBoundingClientRect();
      mx = (e.clientX - r.left) / r.width - 0.5;
      my = (e.clientY - r.top) / r.height - 0.5;
      tick();
    });
    hero.addEventListener('pointerleave', () => { mx = 0; my = 0; tick(); });
  }
  frame();

  // --- Сертификат наклоняется за курсором ---
  if (fine) {
    document.querySelectorAll('.a-tilt').forEach((el) => {
      el.addEventListener('pointermove', (e) => {
        if (!el.classList.contains('in')) return;
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        el.classList.add('tilting');
        el.style.transform = `perspective(1100px) rotateY(${(x * 9).toFixed(2)}deg) rotateX(${(-y * 9).toFixed(2)}deg) scale(1.02)`;
        el.style.boxShadow = `${(-x * 30).toFixed(0)}px ${(30 - y * 20).toFixed(0)}px 70px #0006`;
      });
      el.addEventListener('pointerleave', () => {
        el.classList.remove('tilting');
        el.style.transform = '';
        el.style.boxShadow = '';
      });
    });
  }

  const curtain = document.querySelector('.a-curtain');
  if (!curtain) { root.classList.remove('kz-arrive'); watch(document); watchCounters(); return; }
  const text = curtain.querySelector('.a-curtain-text');
  const kicker = curtain.querySelector('.a-curtain-kicker');
  const title = curtain.querySelector('.a-curtain-title');
  const drone = curtain.querySelector('.a-curtain-drone');
  const ease = 'cubic-bezier(.7,0,.25,1)';
  const flight = 'cubic-bezier(.45,0,.2,1)';
  let busy = false;

  const reset = () => {
    curtain.getAnimations({ subtree: true }).forEach((a) => a.cancel());
    curtain.style.display = 'none';
    text.style.opacity = '0';
    busy = false;
  };
  const cover = () => {
    curtain.style.display = 'flex';
    curtain.animate([{ clipPath: 'inset(100% 0 0 0)' }, { clipPath: 'inset(0 0 0 0)' }],
      { duration: 520, easing: ease, fill: 'forwards' });
  };
  const uncover = () => curtain.animate([{ clipPath: 'inset(0 0 0 0)' }, { clipPath: 'inset(0 0 100% 0)' }],
    { duration: 620, easing: ease, fill: 'forwards' }).finished.then(reset);
  const D_START = 'translate(-260px, 110px) rotate(14deg)';
  const dMid = () => `translate(${window.innerWidth / 2 - drone.getBoundingClientRect().width / 2}px, 0) rotate(0deg)`;
  const dEnd = () => `translate(${window.innerWidth + 90}px, -130px) rotate(-14deg)`;

  // --- Пришли с другой страницы: открываем шторку ---
  if (root.classList.contains('kz-arrive')) {
    busy = true;
    hold = document.body;
    const label = Array.isArray(window.__kzArrive) ? window.__kzArrive : ['KAZSKYRON', PAGES[page(location.pathname)] || ''];
    [kicker.textContent, title.textContent] = label;
    curtain.style.display = 'flex';
    text.style.opacity = '1';
    (async () => {
      await wait(240);
      text.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(-26px)' }],
        { duration: 380, easing: 'ease-in', fill: 'forwards' });
      drone.animate([{ transform: dMid(), opacity: 1 }, { transform: dEnd(), opacity: 1 }],
        { duration: 760, easing: flight, fill: 'both' });
      await wait(170);
      root.classList.remove('kz-arrive');
      uncover();
      await wait(200);
      hold = null;
      watch(document);
      watchCounters();
    })();
  } else {
    watch(document);
    watchCounters();
  }

  // Вернулись кнопкой «Назад» на страницу из кэша браузера — шторку убрать
  window.addEventListener('pageshow', (e) => {
    if (!e.persisted) return;
    root.classList.remove('kz-arrive');
    hold = null;
    reset();
    watch(document);
    watchCounters();
  });

  function labels(target) {
    if (target.id === 'top') return ['KAZSKYRON', PAGES[page(location.pathname)] || PAGES['']];
    const eyebrow = target.querySelector('.eyebrow');
    const h = target.querySelector('h2');
    return [eyebrow ? eyebrow.textContent.trim() : 'KAZSKYRON', h ? h.textContent.trim() : ''];
  }

  // --- Переход к разделу на этой же странице ---
  async function go(target, hash) {
    busy = true;
    [kicker.textContent, title.textContent] = labels(target);
    cover();
    text.animate([
      { opacity: 0, transform: 'translateY(30px)' },
      { opacity: 1, transform: 'none', offset: 0.4 },
      { opacity: 1, transform: 'none', offset: 0.72 },
      { opacity: 0, transform: 'translateY(-26px)' },
    ], { duration: 1100, delay: 170, easing: 'ease-out', fill: 'both' });
    drone.animate([{ transform: D_START }, { transform: dMid(), offset: 0.5 }, { transform: dEnd() }],
      { duration: 1400, easing: flight, fill: 'both' });

    await wait(540);
    // Под шторкой: прячем блоки раздела без анимации и прыгаем к нему
    hold = target;
    root.classList.add('a-instant');
    target.querySelectorAll(SEL).forEach((el) => el.classList.remove('in'));
    const header = document.querySelector('header');
    const offset = header && getComputedStyle(header).position === 'sticky' ? header.offsetHeight - 1 : 0;
    window.scrollTo({ top: target.getBoundingClientRect().top + window.scrollY - offset, behavior: 'instant' });
    void root.offsetHeight;
    root.classList.remove('a-instant');
    if (location.hash !== hash) history.pushState(null, '', hash);

    await wait(380);
    uncover();

    await wait(160);
    hold = null;
    watch(target);
    watchCounters();
    if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  }

  // --- Переход на другую страницу: шторка закрывает экран, дрон долетает до середины ---
  async function leave(url, lang) {
    busy = true;
    const label = ['KAZSKYRON', pagesFor(lang || root.lang)[page(url.pathname)] || 'KAZSKYRON'];
    [kicker.textContent, title.textContent] = label;
    cover();
    text.animate([{ opacity: 0, transform: 'translateY(30px)' }, { opacity: 1, transform: 'none' }],
      { duration: 440, delay: 170, easing: 'ease-out', fill: 'both' });
    drone.animate([{ transform: D_START }, { transform: dMid() }], { duration: 680, easing: flight, fill: 'both' });
    try { sessionStorage.setItem('kz-arrive', JSON.stringify(label)); } catch (e) { /* без хранилища страница откроется без шторки */ }
    await wait(680);
    location.href = url.href;
  }

  document.addEventListener('click', (ev) => {
    const a = ev.target.closest('a[href]');
    if (!a || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    if ((a.target && a.target !== '_self') || a.hasAttribute('download') || a.classList.contains('skip')) return;
    const url = new URL(a.href, location.href);
    if (url.origin !== location.origin || !/^https?:$/.test(url.protocol)) return;

    if (samePath(url.pathname, location.pathname)) {
      const id = url.hash.length > 1 ? decodeURIComponent(url.hash.slice(1)) : 'top';
      const target = document.getElementById(id);
      if (!target) return;
      ev.preventDefault();
      if (busy) return;
      if (target.contains(a) || (id === 'top' && window.scrollY < 40)) { target.scrollIntoView({ behavior: 'smooth' }); return; }
      go(target, url.hash || '#top');
      return;
    }
    if (!(page(url.pathname) in PAGES)) return;
    ev.preventDefault();
    if (!busy) leave(url, a.hreflang);
  });
})();
