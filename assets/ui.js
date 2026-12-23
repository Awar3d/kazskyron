// Частые вопросы (раскрытие ответов) и форма «Заявка на консультацию»: выбор способа связи и отправка менеджеру в WhatsApp.
document.querySelectorAll('[data-faq-btn]').forEach((btn) => {
  const answer = btn.closest('h3').parentElement.querySelector('[data-faq-a]');
  const icon = btn.querySelector('svg');
  if (!answer) return;
  btn.addEventListener('click', () => {
    const open = answer.hidden;
    answer.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    if (icon) icon.style.transform = `rotate(${open ? 45 : 0}deg)`;
  });
});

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
