// Progressive enhancement only: the page is fully readable without this file.
// - mobile navigation disclosure (keyboard operable, Escape closes)
// - optional light/dark theme switch stored in localStorage
(function () {
  'use strict';
  var root = document.documentElement;

  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (toggle && nav) {
    toggle.hidden = false;
    var setOpen = function (open) {
      nav.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    };
    toggle.addEventListener('click', function () {
      setOpen(toggle.getAttribute('aria-expanded') !== 'true');
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  var themeButton = document.querySelector('.theme-toggle');
  if (themeButton) {
    themeButton.hidden = false;
    var systemDark = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
    var current = function () {
      var forced = root.getAttribute('data-theme');
      if (forced === 'light' || forced === 'dark') { return forced; }
      return systemDark && systemDark.matches ? 'dark' : 'light';
    };
    var sync = function () {
      themeButton.setAttribute('aria-pressed', current() === 'dark' ? 'true' : 'false');
    };
    themeButton.addEventListener('click', function () {
      var next = current() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { window.localStorage.setItem('invar-theme', next); } catch (e) { /* ignore */ }
      sync();
    });
    if (systemDark && systemDark.addEventListener) { systemDark.addEventListener('change', sync); }
    sync();
  }
})();
