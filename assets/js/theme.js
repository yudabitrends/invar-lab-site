// Runs in <head> before first paint: marks JS as available and applies a
// stored colour-theme choice. No network access, no cookies, no tracking.
(function () {
  var root = document.documentElement;
  root.classList.remove('no-js');
  root.classList.add('js');
  try {
    var stored = window.localStorage.getItem('invar-theme');
    if (stored === 'light' || stored === 'dark') {
      root.setAttribute('data-theme', stored);
    }
  } catch (e) {
    /* storage unavailable: fall back to the system preference */
  }
})();
