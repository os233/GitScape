const toolbar = document.querySelector('header');
const sheet = document.querySelector('main');
const sources = Array.from(sheet.querySelectorAll('picture source[media]'), el => [el, el.media]);

function updatePreview() {
  const theme = toolbar.querySelector('input[name=theme]:checked').value;
  const narrow = toolbar.querySelector('input[name=width]:checked').value === 'narrow';
  document.documentElement.dataset.theme = theme;
  sheet.classList.toggle('narrow', narrow);

  // Override only the simulated conditions. Leave reduced motion to the browser.
  for (const [source, original] of sources) {
    const conditions = original.split(' and ');
    const dark = '(prefers-color-scheme: dark)';
    if (theme === 'light' && conditions.includes(dark)) {
      source.media = 'not all';
      continue;
    }
    source.media = conditions.filter(condition => {
      if (theme === 'dark' && condition === dark) return false;
      if (narrow && condition === '(max-width: 560px)') return false;
      return true;
    }).join(' and ') || 'all';
  }
}

toolbar.addEventListener('change', updatePreview);
updatePreview();
toolbar.hidden = false;
