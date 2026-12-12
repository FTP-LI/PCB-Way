(() => {
  const root = document.documentElement;
  const handbook = new URL('../', document.currentScript.src);
  const key = 'pcb-way-reading-theme';
  const guide = document.currentScript.hasAttribute('data-guide');
  let theme = 'light';
  try {
    if (localStorage.getItem(key) === 'dark') theme = 'dark';
  } catch {}
  root.dataset.theme = theme;

  document.addEventListener('DOMContentLoaded', () => {
    const host = document.querySelector('main') || document.body;
    const bar = document.createElement('div');
    bar.className = 'reader-bar';
    const label = document.createElement('label');
    label.append('阅读主题');
    const choice = document.createElement('select');
    choice.id = 'reading-theme';
    choice.add(new Option('深色', 'dark'));
    choice.add(new Option('浅色', 'light'));
    choice.value = theme;
    choice.addEventListener('change', () => {
      root.dataset.theme = choice.value;
      try { localStorage.setItem(key, choice.value); } catch {}
    });
    label.append(choice);
    if (guide) {
      const links = host.querySelector(':scope > nav:first-child');
      if (links) bar.append(links);
      else bar.classList.add('theme-only');
      bar.append(label);
      host.prepend(bar);
      return;
    }
    const route = document.createElement('a');
    route.href = document.querySelector('script[data-route-home]').dataset.routeHome;
    const routePage = decodeURIComponent(new URL(route.href).pathname.split('/').pop());
    route.textContent = routePage.replace(/\.html$/, '');
    const navigation = document.createElement('nav');
    navigation.setAttribute('aria-label', '站点导航');
    const library = document.createElement('a');
    library.href = new URL('工程与资料库.html', handbook).href;
    library.textContent = '工程与资料库';
    const home = document.createElement('a');
    home.href = new URL('../index.html', handbook).href;
    home.textContent = '手册首页';
    navigation.append(home, route, library);
    bar.append(navigation, label);
    host.prepend(bar);
  });
})();

function revealReadingSection() {
  let target;
  try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { return; }
  if (!target) return;
  let expanded = false;
  for (let node = target; node; node = node.parentElement) {
    if (node.matches('details:not([open])')) {
      node.open = true;
      expanded = true;
    }
  }
  if (expanded) target.scrollIntoView();
}
window.addEventListener('hashchange', revealReadingSection);
document.addEventListener('DOMContentLoaded', revealReadingSection);
