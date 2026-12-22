// Появление блоков при прокрутке и переход-«шторка» при клике по ссылкам меню.
// Класс js-anim ставит маленький скрипт в <head>; без него (или при «Уменьшить движение») страница статична.
(() => {
  const root = document.documentElement;
  if (!root.classList.contains('js-anim')) return;
  window.__animReady = true;

  const SEL = '.a-rv,.a-st>*,.a-sv>*,.a-pop,.a-tilt,.a-bar,.a-sun2';
  let hold = null; // секция, блоки которой ждут, пока уйдёт шторка

  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting && !(hold && hold.contains(e.target))) e.target.classList.add('in');
    }
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  document.querySelectorAll(SEL).forEach((el) => io.observe(el));

  const curtain = document.querySelector('.a-curtain');
  if (!curtain) return;
  const text = curtain.querySelector('.a-curtain-text');
  const kicker = curtain.querySelector('.a-curtain-kicker');
  const title = curtain.querySelector('.a-curtain-title');
  const drone = curtain.querySelector('.a-curtain-drone');
  const ease = 'cubic-bezier(.7,0,.3,1)';
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  let busy = false;

  function labels(target) {
    if (target.id === 'top') return ['KAZSKYRON', 'Школа операторов дронов'];
    const h = target.querySelector('h2');
    const prev = h && h.previousElementSibling;
    return [prev && prev.tagName === 'SPAN' ? prev.textContent : 'KAZSKYRON', h ? h.textContent : ''];
  }

  async function go(target, hash) {
    busy = true;
    [kicker.textContent, title.textContent] = labels(target);
    curtain.style.display = 'flex';
    const w = window.innerWidth;
    curtain.animate([{ clipPath: 'inset(100% 0 0 0)' }, { clipPath: 'inset(0 0 0 0)' }],
      { duration: 460, easing: ease, fill: 'forwards' });
    text.animate([
      { opacity: 0, transform: 'translateY(28px)' },
      { opacity: 1, transform: 'none', offset: 0.4 },
      { opacity: 1, transform: 'none', offset: 0.72 },
      { opacity: 0, transform: 'translateY(-24px)' },
    ], { duration: 1050, delay: 160, easing: 'ease-out', fill: 'both' });
    drone.animate([
      { transform: 'translate(-240px, 90px) rotate(12deg)' },
      { transform: `translate(${w / 2 - 90}px, 0) rotate(0deg)`, offset: 0.5 },
      { transform: `translate(${w + 80}px, -110px) rotate(-12deg)` },
    ], { duration: 1350, easing: 'cubic-bezier(.45,0,.2,1)', fill: 'both' });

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
    curtain.animate([{ clipPath: 'inset(0 0 0 0)' }, { clipPath: 'inset(0 0 100% 0)' }],
      { duration: 500, easing: ease, fill: 'forwards' }).finished.then(() => {
      curtain.style.display = 'none';
      curtain.getAnimations({ subtree: true }).forEach((a) => a.cancel());
      busy = false;
    });

    await wait(140);
    hold = null;
    target.querySelectorAll(SEL).forEach((el) => { io.unobserve(el); io.observe(el); });
    if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  }

  document.addEventListener('click', (ev) => {
    const a = ev.target.closest('a[href^="#"]');
    if (!a || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    const hash = a.getAttribute('href');
    const target = hash.length > 1 && document.getElementById(hash.slice(1));
    if (!target) return;
    ev.preventDefault();
    if (busy) return;
    if (target.contains(a)) { target.scrollIntoView({ behavior: 'smooth' }); return; }
    go(target, hash);
  });
})();
