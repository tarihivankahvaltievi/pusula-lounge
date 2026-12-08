(() => {
  'use strict';
  const tagId = 'AW-18465361078';
  const conversion = tagId + '/cT-jCN-70rcdELaZ_ORE';
  const preferenceKey = 'pusula-ads-measurement';
  const copy = {
    tr: ['Reklam ölçümü', 'Google Ads, reklamların ardından WhatsApp’ın kaç kez açıldığını ölçebilir.', 'İzin ver', 'Reddet'],
    en: ['Ad measurement', 'Google Ads can measure how often people open WhatsApp after clicking an ad.', 'Allow', 'Decline'],
    ru: ['Измерение рекламы', 'Google Ads может измерять, как часто после клика по рекламе открывают WhatsApp.', 'Разрешить', 'Отклонить'],
    ar: ['قياس الإعلانات', 'يمكن لخدمة إعلانات Google قياس مرات فتح واتساب بعد النقر على الإعلان.', 'سماح', 'رفض'],
    ko: ['광고 측정', 'Google Ads는 광고 클릭 후 WhatsApp이 열린 횟수를 측정할 수 있습니다.', '허용', '거부'],
    zh: ['广告衡量', 'Google Ads 可衡量点击广告后打开 WhatsApp 的次数。', '允许', '拒绝'],
  };
  const [label, description, allow, decline] = copy[document.documentElement.lang] || copy.en;
  let choice;
  let tagStarted = false;

  try {
    choice = localStorage.getItem(preferenceKey);
  } catch {
    // Visitors can still choose for the current page if storage is unavailable.
  }

  function gtag() {
    window.dataLayer.push(arguments);
  }

  // Google Consent Mode v2 (Advanced):
  // Default storage stays strictly 'denied' unless visitor explicitly allowed,
  // while cookieless tag health & modeled conversion pings keep AW tag verified.
  function startTag(granted) {
    if (tagStarted) return;
    tagStarted = true;
    window.dataLayer = window.dataLayer || [];
    const state = granted ? 'granted' : 'denied';
    gtag('consent', 'default', {
      ad_storage: state,
      ad_user_data: state,
      ad_personalization: 'denied',
      analytics_storage: 'denied',
      wait_for_update: 500,
    });
    gtag('set', 'url_passthrough', true);
    gtag('set', 'ads_data_redaction', !granted);
    gtag('js', new Date());
    gtag('config', tagId, { allow_ad_personalization_signals: false });
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + tagId;
    document.head.append(script);
  }

  const controls = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = label;
  const explanation = document.createElement('p');
  explanation.textContent = description;
  const accept = document.createElement('button');
  const reject = document.createElement('button');
  accept.type = reject.type = 'button';
  accept.textContent = allow;
  reject.textContent = decline;
  controls.append(summary, explanation, accept, ' ', reject);
  controls.open = choice !== 'allow' && choice !== 'decline';
  const adClick = ['gclid', 'gbraid', 'wbraid'].some(
    parameter => new URLSearchParams(location.search).has(parameter)
  );
  const reservationPreferences = document.getElementById('reservation-ad-preferences');
  const footer = document.querySelector('footer') || document.body;
  const landingContent = document.querySelector('main');

  if (reservationPreferences) {
    controls.className = 'reservation-ad-controls';
    if (adClick && controls.open) reservationPreferences.append(controls);
    else {
      controls.open = false;
      footer.append(controls);
    }
  } else if (adClick && controls.open && landingContent) {
    landingContent.prepend(controls);
  } else {
    footer.append(controls);
  }

  function choose(value) {
    choice = value;
    try {
      localStorage.setItem(preferenceKey, value);
    } catch {
      // The current page still respects the choice.
    }
    if (value === 'allow') {
      if (tagStarted) {
        gtag('set', 'ads_data_redaction', false);
        gtag('consent', 'update', { ad_storage: 'granted', ad_user_data: 'granted' });
      } else {
        startTag(true);
      }
    } else if (tagStarted) {
      gtag('set', 'ads_data_redaction', true);
      gtag('consent', 'update', { ad_storage: 'denied', ad_user_data: 'denied' });
    }
    controls.open = false;
    summary.focus();
  }

  accept.addEventListener('click', () => choose('allow'));
  reject.addEventListener('click', () => choose('decline'));

  // Load with Consent Mode v2 default='denied' (cookieless) unless user explicitly declined.
  if (choice === 'allow') startTag(true);
  else if (choice !== 'decline') startTag(false);

  window.addEventListener('pusula:interaction', event => {
    if (choice === 'decline' || event.detail?.name !== 'reservation_whatsapp_open') return;
    if (!tagStarted) startTag(choice === 'allow');
    const parameters = { send_to: conversion };
    if (event.cancelable) {
      event.preventDefault();
      let pending = true;
      const continueNavigation = () => {
        if (!pending) return;
        pending = false;
        clearTimeout(fallback);
        event.continueNavigation();
      };
      const fallback = setTimeout(continueNavigation, 1000);
      parameters.event_callback = continueNavigation;
    }
    gtag('event', 'conversion', parameters);
  });
})();
