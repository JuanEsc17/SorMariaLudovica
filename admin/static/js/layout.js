(function () {
  const app = document.getElementById('app');
  const toggle = document.getElementById('nav-toggle');
  const scrim = document.getElementById('scrim');

  function setNav(open) {

    if (!app || !toggle || !scrim) {
      return;
    }

    app.classList.toggle('nav-open', open);

    toggle.setAttribute(
      'aria-expanded',
      String(open)
    );

    scrim.hidden = !open;
  }


  if (toggle) {
    toggle.addEventListener('click', function () {
      setNav(
        !app.classList.contains('nav-open')
      );
    });
  }


  if (scrim) {
    scrim.addEventListener('click', function () {
      setNav(false);
    });
  }
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
      setNav(false);
    }
  });

  document
    .querySelectorAll('.flash__close')
    .forEach(function (button) {
      button.addEventListener('click', function () {
        const flash =
          button.closest('.flash');
        if (flash) {
          flash.remove();
        }
      });
    });

  document.addEventListener('click', function (event) {
    document
      .querySelectorAll('.account[open]')
      .forEach(function (account) {
        if (!account.contains(event.target)) {
          account.removeAttribute('open');
        }
      });
  });

  document
    .querySelectorAll('.sidebar a')
    .forEach(function (link) {
      link.addEventListener('click', function () {
        if (window.innerWidth <= 767) {
          setNav(false);
        }
      });
    });


  window.addEventListener('resize', function () {
    if (window.innerWidth > 767) {
      setNav(false);
    }
  });
})();