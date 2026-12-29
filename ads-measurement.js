(() => {
  'use strict';
  const tagId = 'AW-18465361078';
  // Conversion labels: populate phoneConversion / directionsConversion when created in Google Ads.
  const conversionConfig = {
    whatsappConversion: tagId + '/cT-jCN-70rcdELaZ_ORE',
    preparedConversion: tagId + '/D4btCJed_sodELaZ_ORE',
    phoneConversion: '',
    directionsConversion: '',
  };
  const eventToConversion = {
    reservation_form_prepared: conversionConfig.preparedConversion,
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
    tr: ['Reklam ölçümü', 'Google Ads, formun tamamlanmasını ve WhatsApp’a yönlendirmeyi ölçebilir. Bunlar rezervasyon teyidi değildir.', 'İzin ver', 'Reddet'],
    en: ['Ad measurement', 'Google Ads can measure completed forms and WhatsApp redirects. Neither confirms a booking.', 'Allow', 'Decline'],
    ru: ['Измерение рекламы', 'Google Ads может учитывать заполнение формы и переход в WhatsApp. Это не подтверждение брони.', 'Разрешить', 'Отклонить'],
    ar: ['قياس الإعلانات', 'يمكن لإعلانات Google قياس إكمال النموذج والانتقال إلى واتساب. هذا لا يعني تأكيد الحجز.', 'سماح', 'رفض'],
    ko: ['광고 측정', 'Google Ads는 양식 작성 완료 및 WhatsApp 이동을 측정할 수 있습니다. 예약 확정은 아닙니다.', '허용', '거부'],
    zh: ['广告衡量', 'Google Ads 可衡量表单填写完成和跳转至 WhatsApp 的次数。这不代表预订已确认。', '允许', '拒绝'],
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
  const sourceNote = {
    ar: 'عند السماح بالقياس قد يظهر رمز الحملة في مسودة واتساب لمدة 30 دقيقة. يمكنك حذفه قبل الإرسال.',
    tr: 'Ölçüme izin verirseniz 30 dakika boyunca WhatsApp taslağına kampanya kodu eklenebilir. Göndermeden önce silebilirsiniz.',
    en: 'If you allow measurement, WhatsApp drafts may include a campaign code for 30 minutes. You can remove it before sending.'
  }[document.documentElement.lang];
  if (sourceNote) explanation.textContent += ' ' + sourceNote;
  const accept = document.createElement('button');
  const reject = document.createElement('button');
  accept.type = reject.type = 'button';
  accept.textContent = allow;
  reject.textContent = decline;
  controls.append(summary, explanation, accept, ' ', reject);
  const footer = document.querySelector('footer') || document.body;
  footer.append(controls);

  // A short, non-unique campaign label for the restaurant. No click ID,
  // search term, free-form parameter, contact detail or message is stored.
  const refKey = 'pusula-table-ref';
  const landing = new URLSearchParams(location.search);
  const validRef = code => code === 'PL-A' || code === 'PL-T';
  let currentRef = null;
  function startRef() {
    currentRef = null;
    try {
      if (choice !== 'allow') { sessionStorage.removeItem(refKey); return; }
      if (!sourceNote) return;
      if (landing.has('utm_campaign') || landing.has('utm_source') || landing.has('gclid') ||
          landing.has('fbclid') || (document.referrer && new URL(document.referrer).origin !== location.origin)) {
        sessionStorage.removeItem(refKey);
        if (landing.get('utm_source') !== 'google' || landing.get('utm_medium') !== 'cpc') return;
        const name = landing.get('utm_campaign');
        const code = name === 'ar_breakfast_taksim' ? 'PL-A' : name === 'tourist_breakfast_en_ru_ar' ? 'PL-T' : '';
        if (!validRef(code)) return;
        currentRef = { code, until: Date.now() + 1800000 };
        sessionStorage.setItem(refKey, JSON.stringify(currentRef));
      } else {
        const prior = JSON.parse(sessionStorage.getItem(refKey) || 'null');
        if (validRef(prior?.code) && prior.until > Date.now()) currentRef = prior;
        else sessionStorage.removeItem(refKey);
      }
    } catch { currentRef = null; }
  }
  startRef();
  window.addEventListener('storage', event => {
    if (event.key === preferenceKey && event.newValue !== 'allow') {
      choice = 'decline';
      startRef();
    }
  });
  window.pusulaBookingLink = href => {
    const url = new URL(href);
    if (url.origin !== 'https://wa.me' || url.pathname !== '/905078162994') return href;
    const original = url.searchParams.get('text');
    if (!original) return href;
    const clean = original.replace(/\n\[PL-[AT]\]$/, '');
    const code = choice === 'allow' && currentRef?.until > Date.now() ? currentRef.code : '';
    const value = code ? clean + '\n[' + code + ']' : clean;
    if (value === original) return href;
    url.searchParams.set('text', value);
    return url.href;
  };
  document.addEventListener('click', event => {
    const link = event.target.closest?.('a[href^="https://wa.me/905078162994"]');
    if (link && !event.defaultPrevented) link.href = window.pusulaBookingLink(link.href);
  }, true);

  function choose(value) {
    choice = value;
    startRef();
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

  // Track 1-tap WhatsApp clicks from sticky bars, menu inline CTAs, and blog guides site-wide.
  // Reservation pages already dispatch reservation_whatsapp_open via reservation.js.
  if (!document.getElementById('reservation-form')) {
    document.addEventListener('click', event => {
      const link = event.target.closest('a[href^="https://wa.me/"]');
      if (!link || event.defaultPrevented) return;
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target === '_blank') {
        window.dispatchEvent(new CustomEvent('pusula:interaction', {
          detail: { name: 'reservation_whatsapp_open', path: location.pathname, language: document.documentElement.lang }
        }));
        return;
      }
      const custom = new CustomEvent('pusula:interaction', {
        cancelable: true,
        detail: { name: 'reservation_whatsapp_open', path: location.pathname, language: document.documentElement.lang }
      });
      custom.continueNavigation = () => window.location.assign(link.href);
      window.dispatchEvent(custom);
      if (custom.defaultPrevented) event.preventDefault();
    });
  }
})();
