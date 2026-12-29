// Forms and campaign codes are exercised in an offline DOM. No network or bookings.
const fs = require('node:fs'), assert = require('node:assert/strict');
const {JSDOM} = require(process.env.JSDOM_PATH || 'jsdom');
const read = file => fs.readFileSync(file,'utf8');
const base = 'https://www.pusulalounge.com';
const load = route => new JSDOM(read('.'+route.split('?')[0]+'index.html'), {
  url:base+route, runScripts:'outside-only'
}).window;
const msg = a => new URL(a.href).searchParams.get('text');
for (const lang of ['tr','ar','en','ru']) {
  const w = load(lang==='tr'?'/kahvalti/':'/'+lang+'/breakfast/');
  const opts = [...w.document.querySelectorAll('#choose-table div a')];
  assert.equal(opts.length,3);
  const group = w.document.querySelector('.party-question');
  assert.equal(new URL(group.href).pathname,'/905078162994');
  assert.equal(msg(group).split('…').length,4);
  for (const [idx, opt] of opts.entries()) {
    const size = idx+2;
    const r = load(opt.getAttribute('href'));
    r.eval(read('rezervasyon/reservation.js'));
    const d = r.document;
    assert.equal(d.querySelector('#guests').value,String(size));
    assert.ok(msg(d.querySelector('#direct-whatsapp-hero')).endsWith(': '+size));
    const price = [1700,2500,3400][idx];
    const chosen = () => d.querySelector('.breakfast-choice[aria-pressed=true]');
    assert.equal(Number(chosen().querySelector('bdi').textContent.replace(/\D/g,'')),price);
    assert.ok(d.querySelector('.selected-spread').textContent.includes(chosen().querySelector('bdi').textContent));
    d.querySelectorAll('.breakfast-choice')[2].click();
    assert.equal(d.querySelector('#guests').value,'4');
    assert.ok(msg(d.querySelector('#direct-whatsapp-hero')).endsWith(': 4'));
    d.querySelector('#guest-plus').click();
    assert.equal(chosen(),null);
    assert.ok(d.querySelector('.selected-spread').hidden);
    r.close();
  }
  w.close();
  console.log('PASS picker and WhatsApp',lang);
}
for(const [camp,code] of [['ar_breakfast_taksim','PL-A'],['tourist_breakfast_en_ru_ar','PL-T'],['UNTRUSTED','']]){
  for(const mode of ['allow','decline',null]){
    const w=load('/ar/breakfast/?utm_source=google&utm_medium=cpc&utm_campaign='+camp+'&gclid=NEVER_COPY');
    if(mode) w.localStorage.setItem('pusula-ads-measurement',mode);
    w.eval(read('ads-measurement.js'));
    const a=w.document.querySelector('.party-question');
    const url=w.pusulaBookingLink(a.href);
    assert.equal(w.pusulaBookingLink(url),url);
    assert.ok(!decodeURIComponent(url).includes('NEVER_COPY'));
    assert.ok(!decodeURIComponent(url).includes('UNTRUSTED'));
    const ok=mode==='allow'&&Boolean(code);
    assert.equal(msg({href:url}).includes('[PL-'),ok);
    if(ok){
      assert.ok(msg({href:url}).endsWith('['+code+']'));
      const nav=load('/ar/reservation/?visit=breakfast&guests=3');
      nav.localStorage.setItem('pusula-ads-measurement','allow');
      nav.sessionStorage.setItem('pusula-table-ref',w.sessionStorage.getItem('pusula-table-ref'));
      nav.eval(read('rezervasyon/reservation.js'));
      nav.eval(read('ads-measurement.js'));
      const hero=nav.document.getElementById('direct-whatsapp-hero');
      hero.addEventListener('click',event=>event.preventDefault(),true);
      hero.click();
      assert.ok(msg(hero).endsWith('3\n['+code+']'));
      nav.Date.now=()=>Date.now()+31*60*1000;
      assert.ok(!msg({href:nav.pusulaBookingLink(hero.href)}).includes('[PL-'));
      nav.close();
    }
    w.document.querySelector('.ads-privacy-controls button:last-child').click();
    assert.ok(!msg({href:w.pusulaBookingLink(url)}).includes('[PL-'));
    assert.equal(w.sessionStorage.getItem('pusula-table-ref'),null);
    w.close();
  }
}
console.log('PASS opt-in, rejection, expiry scope and campaign allowlist');
