/* No tracker is loaded here. Optional analytics listens to these anonymous events.
   Names, phone numbers, dates, notes and request messages must never enter telemetry. */
(() => {
  'use strict';
  const resuming = new WeakSet();
  function emit(name) {
    window.dispatchEvent(new CustomEvent('pusula:interaction', {
      detail: { name, path: location.pathname, language: document.documentElement.lang },
    }));
  }
  function emitWithNavigation(clickEvent, link, name) {
    const canDefer = !clickEvent.defaultPrevented
      && !clickEvent.metaKey
      && !clickEvent.ctrlKey
      && !clickEvent.shiftKey
      && !clickEvent.altKey
      && (clickEvent.button === 0 || clickEvent.button === undefined);
    if (!canDefer) {
      emit(name);
      return;
    }
    const custom = new CustomEvent('pusula:interaction', {
      cancelable: true,
      detail: { name, path: location.pathname, language: document.documentElement.lang },
    });
    custom.continueNavigation = () => {
      if (!link.target || link.target === '_self') {
        window.location.assign(link.href);
      } else {
        resuming.add(link);
        link.click();
        resuming.delete(link);
      }
    };
    window.dispatchEvent(custom);
    if (custom.defaultPrevented) clickEvent.preventDefault();
  }
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link || resuming.has(link)) return;
    const url = new URL(link.href, location.href);
    const google = url.hostname === 'google.com' || url.hostname.endsWith('.google.com');
    if (url.hostname === 'wa.me') {
      const name = link.dataset.interaction === 'menu-inquiry'
        ? 'menu_inquiry_whatsapp_open'
        : 'reservation_whatsapp_open';
      emitWithNavigation(event, link, name);
    } else if (url.protocol === 'tel:') {
      emitWithNavigation(event, link, 'phone_click');
    } else if ((google || url.hostname === 'share.google') && link.dataset.interaction === 'reviews') {
      emit('reviews_click');
    } else if (google && /^\/maps\/dir(?:\/|$)/.test(url.pathname)) {
      emitWithNavigation(event, link, 'directions_click');
    } else if (url.hostname === 'share.google' || (google && /^\/maps(?:\/|$)/.test(url.pathname))) {
      emit('map_profile_click');
    } else if (url.origin === location.origin && /^\/(?:en\/|ru\/|ar\/|ko\/|zh\/)?menu\/$/.test(url.pathname)) {
      emit('menu_click');
    } else if (url.origin === location.origin && (url.pathname === '/rezervasyon/' || /^\/(?:en|ru|ar|ko|zh)\/reservation\/$/.test(url.pathname))) {
      emit('reservation_page_click');
    }
  });
})();
