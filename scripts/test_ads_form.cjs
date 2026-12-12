// Offline only. Never load a Google tag or navigate to WhatsApp.
const {JSDOM} = require(process.env.JSDOM_PATH || '/tmp/pusula-reservation-qa/node_modules/jsdom');
const assert = require('node:assert/strict');
const fs = require('node:fs');
for (const choice of ['allow','decline']) {
  const {window:w} = new JSDOM(fs.readFileSync('rezervasyon/index.html','utf8'), {
    url:'https://www.pusulalounge.com/rezervasyon/', runScripts:'outside-only'
  });
  w.localStorage.setItem('pusula-ads-measurement', choice);
  w.eval(fs.readFileSync('ads-measurement.js','utf8'));
  let navigations = 0;
  for (const name of ['reservation_form_prepared','reservation_whatsapp_open','reservation_form_prepared','reservation_whatsapp_open']) {
    const e = new w.CustomEvent('pusula:interaction',{detail:{name,note:'PRIVATE'},cancelable:name.endsWith('open')});
    e.continueNavigation = () => navigations++;
    if (w.dispatchEvent(e) && e.cancelable) e.continueNavigation();
  }
  const hits = (w.dataLayer || []).filter(a=>a[1]==='conversion').map(a=>a[2]);
  assert.deepEqual(Array.from(hits,h=>h.send_to),choice==='allow'?['AW-18465361078/D4btCJed_sodELaZ_ORE','AW-18465361078/cT-jCN-70rcdELaZ_ORE']:[]);
  assert(!JSON.stringify(hits).includes('PRIVATE'));
  for (const hit of hits) { hit.event_callback?.(); hit.event_callback?.(); }
  assert.equal(navigations,2);
  w.close();
  console.log('PASS',choice);
}
