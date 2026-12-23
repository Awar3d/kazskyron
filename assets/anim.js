// Появление блоков при прокрутке и переход-«шторка»: по ссылкам внутри страницы и между страницами.
// Класс js-anim ставит маленький скрипт в <head>; без него (или при «Уменьшить движение») страница статична.
// При переходе на другую страницу шторка закрывает экран, а на новой странице открывается (класс kz-arrive).
(() => {
  const root = document.documentElement;
  if (!root.classList.contains('js-anim')) return;
  window.__animReady = true;

  const SEL = '.a-rv,.a-st>*,.a-sv>*,.a-pop,.a-tilt,.a-bar,.a-sun2';
  const PAGES = {
    '': 'Школа операторов дронов',
    'index.html': 'Школа операторов дронов',
    'kurs.html': 'Курс оператора БАС категории 1',
    'o-shkole.html': 'О школе',
    'novosti.html': 'Новости',
    'galereya.html': 'Галерея',
    'kontakty.html': 'Контакты',
  };
  const page = (path) => path.slice(path.lastIndexOf('/') + 1);
  const dir = (path) => path.slice(0, path.lastIndexOf('/'));
  const samePath = (a, b) => dir(a) === dir(b) && page(a).replace('index.html', '') === page(b).replace('index.html', '');

  let hold = null; // область, блоки которой ждут, пока уйдёт шторка
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting && !(hold && hold.contains(e.target))) e.target.classList.add('in');
    }
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  const watch = (scope) => scope.querySelectorAll(SEL).forEach((el) => { io.unobserve(el); io.observe(el); });

  const curtain = document.querySelector('.a-curtain');
  if (!curtain) { root.classList.remove('kz-arrive'); watch(document); return; }
  const text = curtain.querySelector('.a-curtain-text');
  const kicker = curtain.querySelector('.a-curtain-kicker');
  const title = curtain.querySelector('.a-curtain-title');
  const drone = curtain.querySelector('.a-curtain-drone');
  const ease = 'cubic-bezier(.7,0,.3,1)';
  const flight = 'cubic-bezier(.45,0,.2,1)';
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  let busy = false;

  const reset = () => {
    curtain.getAnimations({ subtree: true }).forEach((a) => a.cancel());
    curtain.style.display = 'none';
    busy = false;
  };
  const cover = () => {
    curtain.style.display = 'flex';
    curtain.animate([{ clipPath: 'inset(100% 0 0 0)' }, { clipPath: 'inset(0 0 0 0)' }],
      { duration: 460, easing: ease, fill: 'forwards' });
  };
  const uncover = () => curtain.animate([{ clipPath: 'inset(0 0 0 0)' }, { clipPath: 'inset(0 0 100% 0)' }],
    { duration: 500, easing: ease, fill: 'forwards' }).finished.then(reset);
  const D_START = 'translate(-240px, 90px) rotate(12deg)';
  const dMid = () => `translate(${window.innerWidth / 2 - 90}px, 0) rotate(0deg)`;
  const dEnd = () => `translate(${window.innerWidth + 80}px, -110px) rotate(-12deg)`;

  // --- Пришли с другой страницы: открываем шторку ---
  if (root.classList.contains('kz-arrive')) {
    busy = true;
    hold = document.body;
    const label = Array.isArray(window.__kzArrive) ? window.__kzArrive : ['KAZSKYRON', PAGES[page(location.pathname)] || ''];
    [kicker.textContent, title.textContent] = label;
    curtain.style.display = 'flex';
    text.style.opacity = '1';
    (async () => {
      await wait(260);
      text.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(-24px)' }],
        { duration: 380, easing: 'ease-in', fill: 'forwards' });
      drone.animate([{ transform: dMid(), opacity: 1 }, { transform: dEnd(), opacity: 1 }],
        { duration: 700, easing: flight, fill: 'both' });
      await wait(160);
      root.classList.remove('kz-arrive');
      uncover().then(() => { text.style.opacity = '0'; });
      await wait(140);
      hold = null;
      watch(document);
    })();
  }
  document.querySelectorAll(SEL).forEach((el) => io.observe(el));

  // Вернулись кнопкой «Назад» на страницу из кэша браузера — шторку убрать
  window.addEventListener('pageshow', (e) => {
    if (!e.persisted) return;
    root.classList.remove('kz-arrive');
    hold = null;
    text.style.opacity = '0';
    reset();
    watch(document);
  });

  function labels(target) {
    if (target.id === 'top') return ['KAZSKYRON', PAGES[page(location.pathname)] || 'Школа операторов дронов'];
    const h = target.querySelector('h2');
    const prev = h && h.previousElementSibling;
    return [prev && prev.tagName === 'SPAN' ? prev.textContent : 'KAZSKYRON', h ? h.textContent : ''];
  }

  // --- Переход к секции на этой же странице ---
  async function go(target, hash) {
    busy = true;
    [kicker.textContent, title.textContent] = labels(target);
    cover();
    text.animate([
      { opacity: 0, transform: 'translateY(28px)' },
      { opacity: 1, transform: 'none', offset: 0.4 },
      { opacity: 1, transform: 'none', offset: 0.72 },
      { opacity: 0, transform: 'translateY(-24px)' },
    ], { duration: 1050, delay: 160, easing: 'ease-out', fill: 'both' });
    drone.animate([{ transform: D_START }, { transform: dMid(), offset: 0.5 }, { transform: dEnd() }],
      { duration: 1350, easing: flight, fill: 'both' });

    await wait(480);
    // Под шторкой: прячем блоки секции без анимации и прыгаем к ней
    hold = target;
    root.classList.add('a-instant');
    target.querySelectorAll(SEL).forEach((el) => el.classList.remove('in'));
    window.scrollTo({ top: target.getBoundingClientRect().top + window.scrollY, behavior: 'instant' });
    void root.offsetHeight;
    root.classList.remove('a-instant');
    if (location.hash !== hash) history.pushState(null, '', hash);

    await wait(380);
    uncover();

    await wait(140);
    hold = null;
    watch(target);
    if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  }

  // --- Переход на другую страницу: шторка закрывает экран, дрон долетает до середины ---
  async function leave(url) {
    busy = true;
    const label = ['KAZSKYRON', PAGES[page(url.pathname)] || 'KAZSKYRON'];
    [kicker.textContent, title.textContent] = label;
    cover();
    text.animate([{ opacity: 0, transform: 'translateY(28px)' }, { opacity: 1, transform: 'none' }],
      { duration: 420, delay: 160, easing: 'ease-out', fill: 'both' });
    drone.animate([{ transform: D_START }, { transform: dMid() }], { duration: 640, easing: flight, fill: 'both' });
    try { sessionStorage.setItem('kz-arrive', JSON.stringify(label)); } catch (e) { /* без хранилища страница откроется без шторки */ }
    await wait(640);
    location.href = url.href;
  }

  document.addEventListener('click', (ev) => {
    const a = ev.target.closest('a[href]');
    if (!a || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    if ((a.target && a.target !== '_self') || a.hasAttribute('download')) return;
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
    if (!busy) leave(url);
  });
})();
