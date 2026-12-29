// Offline regression: ten locale forms, no live messages or advertising events.
const {JSDOM} = require(process.env.JSDOM_PATH || 'jsdom');
const fs = require('node:fs'), assert = require('node:assert/strict');
const code = fs.readFileSync('rezervasyon/reservation.js','utf8');
for (const lang of ['ar','en','tr','ru','fr','id','fil','ko','zh','zh-tw']) {
  const route = lang==='tr' ? '/rezervasyon/' : '/'+lang+'/reservation/';
  const html = fs.readFileSync('.'+route+'index.html','utf8');
  for (const [instant, date, time] of [
    ['2026-12-29T04:15Z','2026-12-29','08:00'],
    ['2026-12-29T13:14Z','2026-12-29','16:30'],
    ['2026-12-31T13:36Z','2027-01-01','08:00'],
    ['2026-12-31T20:48Z','2027-01-01','08:00']
  ]) {
    const {window:w} = new JSDOM(html,{url:'https://www.pusulalounge.com'+route+'?visit=breakfast',runScripts:'outside-only'});
    w.Date = class extends Date {
      static now(){return Date.parse(instant)}
      constructor(...a){super(...(a.length?a:[instant]))}
    };
    w.eval(code);
    const d=w.document, fields=d.querySelector('form').elements;
    assert.equal(fields.visitType.value,'breakfast');
    assert.equal(fields.date.value,date,lang);
    assert.equal(fields.time.value,time,lang);
    assert.equal([...fields.time.options].filter(o=>!o.disabled).length,18);
    assert.equal(d.querySelectorAll('.breakfast-cost').length,1);
    assert.deepEqual(Array.from(d.querySelectorAll('.breakfast-cost span bdi'),b=>b.textContent.replace(/\D/g,'')),['1700','2500','3400']);
    for (const a of d.querySelectorAll('.quick-wa-pill,#direct-whatsapp-hero')) {
      const u=new URL(a.href);
      assert.equal(u.host,'wa.me');
      assert.equal(u.pathname,'/905078162994');
      assert.equal(u.searchParams.get('text').split('…').length,4);
    }
    fields.visitType.value='dinner';
    fields.visitType.dispatchEvent(new w.Event('change'));
    assert.equal([...fields.time.options].filter(o=>!o.disabled).length,48);
    fields.time.value='21:00';
    fields.visitType.value='breakfast';
    fields.visitType.dispatchEvent(new w.Event('change'));
    assert.equal(fields.time.value,'');
    assert.equal(fields.date.value,date);
    w.close();
  }
  console.log('PASS',lang,'early, afternoon, after service, midnight, date rollover, meal changes, prices & WhatsApp');
}
