// Частые вопросы, меню и панель с кнопками на телефоне, форма «Заявка на консультацию» (отправка менеджеру в WhatsApp).

// --- Частые вопросы: плавно раскрываем ответ ---
document.querySelectorAll('[data-faq-btn]').forEach((btn) => {
  const answer = btn.closest('h3').parentElement.querySelector('[data-faq-a]');
  const icon = btn.querySelector('svg');
  if (!answer) return;
  btn.addEventListener('click', () => {
    const open = answer.dataset.open !== 'true';
    answer.dataset.open = String(open);
    btn.setAttribute('aria-expanded', String(open));
    if (icon) icon.style.transform = `rotate(${open ? 45 : 0}deg)`;
  });
});

// --- Меню на телефоне ---
const kMenu = (() => {
  const menu = document.getElementById('k-menu');
  const burger = document.querySelector('.k-burger');
  if (!menu || !burger) return { isOpen: () => false };
  const root = document.documentElement;
  const close = menu.querySelector('.k-menu-close');
  let open = false;
  const set = (v, focusBack = true) => {
    open = v;
    menu.classList.toggle('open', v);
    burger.setAttribute('aria-expanded', String(v));
    root.style.overflow = v ? 'hidden' : '';
    if (v) setTimeout(() => close.focus({ preventScroll: true }), 60);
    else if (focusBack) burger.focus({ preventScroll: true });
    document.dispatchEvent(new Event('k-menu'));
  };
  burger.addEventListener('click', () => set(true));
  close.addEventListener('click', () => set(false));
  document.addEventListener('keydown', (e) => {
    if (!open) return;
    if (e.key === 'Escape') set(false);
    if (e.key === 'Tab') { // фокус не уходит из меню
      const items = [...menu.querySelectorAll('a,button')];
      const first = items[0]; const last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  // ссылка в меню: закрываем его; переход делает anim.js (шторка) или браузер
  menu.addEventListener('click', (e) => {
    const a = e.target.closest('a');
    if (!a || a.target === '_blank') return;
    if (a.getAttribute('aria-current') === 'page') { e.preventDefault(); set(false, false); return; }
    setTimeout(() => set(false, false), a.getAttribute('href').startsWith('#') ? 450 : 900);
  });
  window.addEventListener('resize', () => { if (open && window.innerWidth > 980) set(false, false); });
  window.addEventListener('pageshow', (e) => { if (e.persisted && open) set(false, false); });
  return { isOpen: () => open };
})();

// --- Панель «WhatsApp / Записаться» внизу экрана на телефоне ---
(() => {
  const dock = document.querySelector('.k-dock');
  if (!dock) return;
  const contacts = document.getElementById('contacts');
  let raf = 0;
  const update = () => {
    raf = 0;
    const c = contacts && contacts.getBoundingClientRect();
    const nearForm = c && c.top < window.innerHeight * 0.9 && c.bottom > 0;
    dock.classList.toggle('on', window.scrollY > 420 && !nearForm && !kMenu.isOpen());
  };
  const schedule = () => { if (!raf) raf = requestAnimationFrame(update); };
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  document.addEventListener('k-menu', schedule);
  update();
})();

(() => {
  const form = document.getElementById('k-form');
  if (!form) return;
  const WA = '77008917727';
  const ACCENT = '#1F6BFF';
  const ways = [...form.querySelectorAll('[data-way]')];
  const msg = document.getElementById('k-form-msg');
  let way = (ways.find((b) => b.getAttribute('aria-pressed') === 'true') || ways[0]).dataset.way;

  const paint = () => ways.forEach((b) => {
    const on = b.dataset.way === way;
    b.setAttribute('aria-pressed', String(on));
    b.style.background = on ? ACCENT : '#FFFFFF';
    b.style.color = on ? '#FFFFFF' : '#1A1E25';
    b.style.borderColor = on ? ACCENT : '#C5D2E6';
  });
  ways.forEach((b) => b.addEventListener('click', () => { way = b.dataset.way; paint(); }));

  const field = (id) => document.getElementById(id);
  const say = (text, ok) => { msg.textContent = text; msg.style.color = ok ? '#14803F' : '#B42318'; };

  form.addEventListener('submit', (e) => e.preventDefault());
  field('k-send').addEventListener('click', () => {
    const name = field('k-name').value.trim();
    const phone = field('k-phone').value.trim();
    const question = field('k-msg').value.trim();
    if (phone.replace(/\D/g, '').length < 10) {
      say('Укажите телефон или номер WhatsApp.');
      field('k-phone').focus();
      return;
    }
    if (!field('k-consent').checked) {
      say('Отметьте согласие на обработку персональных данных.');
      field('k-consent').focus();
      return;
    }
    const text = [
      'Заявка с сайта KAZSKYRON',
      name && `Имя: ${name}`,
      `Телефон: ${phone}`,
      `Как удобнее связаться: ${way}`,
      question && `Вопрос: ${question}`,
    ].filter(Boolean).join('\n');
    window.open(`https://wa.me/${WA}?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
    say('Открываем WhatsApp с готовой заявкой — осталось нажать «Отправить».', true);
  });
})();
