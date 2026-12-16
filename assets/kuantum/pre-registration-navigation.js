/* Shared public-site navigation, without the legacy page-builder runtime. */
(() => {
  const header = document.getElementById('masthead');
  if (!header) return;
  const paths = {
    'tk-phone': '<path d="m7 3 4 5-3 3a16 16 0 0 0 5 5l3-3 5 4-1 4C10 22 2 14 3 4z"/>',
    'tk-envelope': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
    'tk-map-marker': '<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2"/>',
    'lp-icon-th-large': '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'
  };
  Object.entries(paths).forEach(([name, path]) => {
    document.querySelectorAll(`#masthead i.${name}, .thim-ekit__footer i.${name}`).forEach(icon => {
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      Object.entries({viewBox:'0 0 24 24',width:'18',height:'18',fill:'none',stroke:'currentColor','stroke-width':'1.6','aria-hidden':'true'}).forEach(([key,value]) => svg.setAttribute(key,value));
      svg.innerHTML = path;
      icon.replaceWith(svg);
    });
  });
  const original = header.querySelector('.menu-mobile-effect');
  const menu = header.querySelector('.main-navigation');
  if (!original || !menu) return;
  const toggle = document.createElement('button');
  toggle.className = original.className;
  toggle.type = 'button';
  toggle.innerHTML = '<span></span><span></span><span></span>';
  toggle.setAttribute('aria-label', 'Menüyü aç');
  toggle.setAttribute('aria-expanded', 'false');
  menu.id = 'pr-site-navigation';
  menu.setAttribute('aria-label', 'Ana menü');
  toggle.setAttribute('aria-controls', menu.id);
  original.replaceWith(toggle);
  const narrow = matchMedia('(max-width:1024px)');
  const setOpen = open => {
    document.body.classList.toggle('mobile-menu-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Menüyü kapat' : 'Menüyü aç');
    menu.inert = narrow.matches && !open;
  };
  toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
  header.querySelectorAll('.thim-ekits-menu__has-dropdown').forEach((item, index) => {
    const submenu = item.querySelector(':scope > .thim-ekits-menu__content');
    if (!submenu) return;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'pr-menu-expand';
    button.textContent = '+';
    button.setAttribute('aria-label', `${item.querySelector('a').textContent.trim()} alt menüsü`);
    button.setAttribute('aria-expanded', 'false');
    submenu.id = `pr-submenu-${index}`;
    button.setAttribute('aria-controls', submenu.id);
    button.addEventListener('click', () => {
      const expanded = item.classList.toggle('pr-menu-expanded');
      button.setAttribute('aria-expanded', String(expanded));
      button.textContent = expanded ? '−' : '+';
    });
    item.append(button);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && document.body.classList.contains('mobile-menu-open')) {
      setOpen(false);
      toggle.focus();
    }
  });
  document.addEventListener('click', event => {
    if (!header.contains(event.target)) setOpen(false);
  });
  narrow.addEventListener('change', () => setOpen(false));
  setOpen(false);
})();
