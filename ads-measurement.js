(() => {
  'use strict';
  const tagId = 'AW-18465361078';
  // Conversion labels: populate phoneConversion / directionsConversion when created in Google Ads.
  const conversionConfig = {
    whatsappConversion: tagId + '/cT-jCN-70rcdELaZ_ORE',
    phoneConversion: '',
    directionsConversion: '',
  };
  const eventToConversion = {
    reservation_whatsapp_open: conversionConfig.whatsappConversion,
    phone_click: conversionConfig.phoneConversion,
    directions_click: conversionConfig.directionsConversion,
  };
  const eeaRegions = [
    'AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IS', 'IE',
    'IT', 'LV', 'LI', 'LT', 'LU', 'MT', 'NL', 'NO', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'GB',
  ];
  const preferenceKey = 'pusula-ads-measurement';
  const dedupePrefix = 'pusula-ads-conv:';
  const dedupeWindowMs = 60000;
  const copy = {
    tr: ['Reklam ölçümü', 'Google Ads, reklamların ardından WhatsApp’ın kaç kez açıldığını ölçebilir.', 'İzin ver', 'Reddet'],
    en: ['Ad measurement', 'Google Ads can measure how often people open WhatsApp after clicking an ad.', 'Allow', 'Decline'],
    ru: ['Измерение рекламы', 'Google Ads может измерять, как часто после клика по рекламе открывают WhatsApp.', 'Разрешить', 'Отклонить'],
    ar: ['قياس الإعلانات', 'يمكن لخدمة إعلانات Google قياس مرات فتح واتساب بعد النقر على الإعلان.', 'سماح', 'رفض'],
    ko: ['광고 측정', 'Google Ads는 광고 클릭 후 WhatsApp이 열린 횟수를 측정할 수 있습니다.', '허용', '거부'],
    zh: ['广告衡量', 'Google Ads 可衡量点击广告后打开 WhatsApp 的次数。', '允许', '拒绝'],
  };
  const [label, description, allow, decline] = copy[document.documentElement.lang] || copy.en;
  const recentConversions = new Map();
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

  // Google Consent Mode v2 (Regional):
  // EEA + UK default strictly to 'denied'; Turkey, Gulf/AR, RU, US and other non-EEA
  // visitors default to ad_storage/ad_user_data 'granted' without redacting gclid.
  function startTag(explicitAllow) {
    if (tagStarted) return;
    tagStarted = true;
    window.dataLayer = window.dataLayer || [];
    if (explicitAllow) {
      gtag('consent', 'default', {
        ad_storage: 'granted',
        ad_user_data: 'granted',
        ad_personalization: 'denied',
        analytics_storage: 'denied',
        wait_for_update: 500,
      });
      gtag('set', 'ads_data_redaction', false);
    } else {
      gtag('consent', 'default', {
        ad_storage: 'denied',
        ad_user_data: 'denied',
        ad_personalization: 'denied',
        analytics_storage: 'denied',
        region: eeaRegions,
        wait_for_update: 500,
      });
      gtag('consent', 'default', {
        ad_storage: 'granted',
        ad_user_data: 'granted',
        ad_personalization: 'denied',
        analytics_storage: 'denied',
        wait_for_update: 500,
      });
    }
    gtag('set', 'url_passthrough', true);
    gtag('js', new Date());
    gtag('config', tagId, { allow_ad_personalization_signals: false });
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + tagId;
    document.head.append(script);
  }

  function isDuplicateConversion(eventName) {
    const now = Date.now();
    const lastMemory = recentConversions.get(eventName);
    if (lastMemory && now - lastMemory < dedupeWindowMs) return true;
    try {
      const stored = Number(sessionStorage.getItem(dedupePrefix + eventName));
      if (stored && now - stored < dedupeWindowMs) return true;
    } catch {
      // Ignore storage access restrictions and rely on in-memory dedupe.
    }
    return false;
  }

  function recordConversion(eventName) {
    const now = Date.now();
    recentConversions.set(eventName, now);
    try {
      sessionStorage.setItem(dedupePrefix + eventName, String(now));
    } catch {
      // Ignore storage access restrictions.
    }
  }

  function makeTransactionId(eventName) {
    const suffix = (window.crypto && typeof window.crypto.randomUUID === 'function')
      ? window.crypto.randomUUID().slice(0, 12)
      : Math.random().toString(36).slice(2, 10);
    return eventName + '-' + Date.now() + '-' + suffix;
  }

  // Keep privacy controls cleanly tucked closed inside the footer, never blocking above-the-fold ad content.
  const controls = document.createElement('details');
  controls.className = 'ads-privacy-controls';
  controls.open = false;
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
  const footer = document.querySelector('footer') || document.body;
  footer.append(controls);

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

  if (choice === 'allow') startTag(true);
  else if (choice !== 'decline') startTag(false);

  window.addEventListener('pusula:interaction', event => {
    if (choice === 'decline') return;
    const eventName = event.detail?.name;
    const sendTo = eventName ? eventToConversion[eventName] : '';
    if (!sendTo) return;
    if (isDuplicateConversion(eventName)) return;
    recordConversion(eventName);
    if (!tagStarted) startTag(choice === 'allow');
    const parameters = {
      send_to: sendTo,
      transaction_id: makeTransactionId(eventName),
    };
    if (event.cancelable && typeof event.continueNavigation === 'function') {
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
