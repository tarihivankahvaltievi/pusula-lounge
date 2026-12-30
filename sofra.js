// Native disclosure and anchor navigation remain usable when scripts are off.
(() => {
  const menu = document.querySelector('.drawer');
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target) || event.target.closest('a')) menu.open = false;
  });
  const search = document.querySelector('.lookup');
  if (!search) return;
  const input = search.querySelector('input');
  const status = search.querySelector('[role=status]');
  const groups = [...document.querySelectorAll('.answers section')];
  const normalize = text => text.toLocaleLowerCase('tr').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/ı/g, 'i');
  const questions = [...document.querySelectorAll('.answers details')].map(item => ({
    item, text: normalize([...item.children].map(el => el.textContent).join(' '))
  }));
  function filter() {
    const terms = normalize(input.value.trim()).split(/\s+/);
    let count = 0;
    for (const { item, text } of questions) {
      item.hidden = !terms.every(term => text.includes(term));
      if (!item.hidden) count++;
    }
    groups.forEach(group => { group.hidden = !group.querySelector('details:not([hidden])'); });
    status.textContent = !terms[0] ? '' : count ? count + ' soru bulundu.' : 'Eşleşen soru yok. Başka bir kelime deneyin veya aşağıdan bize ulaşın.';
  }
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.matches('.answers details')) return;
    input.value = '';
    filter();
    target.open = true;
    target.scrollIntoView({ block: 'start' });
  }
  search.hidden = false;
  input.addEventListener('input', filter);
  window.addEventListener('hashchange', reveal);
  filter();
  reveal();
})();
