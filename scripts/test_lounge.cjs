// Test the full local journey without sending messages or loading third-party tags.
const {chromium} = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const assert = require('node:assert/strict');
const base = process.env.PREVIEW_URL || 'http://127.0.0.1:8875';

(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    for (const width of [320,390,768,1440]) {
      const page = await browser.newPage({viewport:{width,height:844},reducedMotion:'reduce'});
      await page.route('https://**', route => route.fulfill({body:''}));
      page.setDefaultTimeout(5000);
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('response', response => {
        if(response.status() >= 400) errors.push(response.url());
      });
      for (const lang of ['tr','en','ru','ar','ko','zh','zh-tw','fr','id','fil']) {
        const home = lang === 'tr' ? '/' : '/'+lang+'/';
        const book = lang === 'tr' ? '/rezervasyon/' : home+'reservation/';
        await page.goto(base+home);
        await page.evaluate(() => document.fonts.ready);
        const strips = await page.evaluate(() => performance.getEntriesByType('resource')
          .filter(r => r.name.includes('aycicegi')).map(r => [r.initiatorType,r.name]));
        assert.equal(strips.length,1);
        assert.equal(strips[0][0],'link');
        assert.equal(strips[0][1].includes('540.webp'),width<=700);
        assert.equal(await page.locator('.hero-slide').count(),3);
        assert.equal(await page.locator('.faq-item').count(),8);
        assert.equal(await page.locator('.hero-button--reservation').evaluate(el => el.pathname),book);
        if (width < 761) {
          const toggle = page.locator('.menu-toggle');
          const caption = await toggle.textContent();
          await toggle.click();
          assert.equal(await page.locator('.site-menu .locale-picker a').count(),9);
          await page.keyboard.press('Escape');
          assert.equal((await toggle.textContent()).trim(),caption.trim());
        }
        if (width === 390) {
          await page.locator('.stream-open').click();
          await page.locator('.stream-viewer img').evaluate(img => img.decode());
          await page.keyboard.press('Escape');
          await page.evaluate(() => scrollTo(0,0));
        }
        await page.locator('.hero-button--menu').click();
        await page.waitForURL(base+home+'menu/');
        assert.equal(await page.locator('.menu-item').count(),19);
        assert.equal(await page.locator('.portion-prices b').count(),3);
        assert.equal(await page.locator('.menu-visit,.menu-budget,.visit-intro').count(),0);
        await page.locator('.view-toggle').click();
        assert.equal(await page.locator('.item-detail:visible,.spread:visible').count(),0);
        await page.locator('.view-toggle').click();
        const query = page.locator('#menu-query');
        await query.fill(await page.locator('#kasarli-omlet h3').textContent());
        assert.equal(await page.locator('#kasarli-omlet').isVisible(),true);
        assert.equal(await page.locator('#sade-menemen').isVisible(),false);
        await query.fill('zzz-no-match');
        await page.locator('.search-empty button').click();
        await page.locator('.category-nav a[href="#menemenler"]').click();
        assert.equal(await page.locator('#menemenler .menu-item:visible').count(),7);
        await page.locator('.menu-end .visit-button').click();
        await page.waitForURL(base+book+'?visit=breakfast');
        await page.waitForLoadState('domcontentloaded');
        assert.equal(await page.locator('#visit-type').inputValue(),'breakfast');
        assert.equal(await page.locator('.reservation-header .brand').evaluate(el=>el.pathname),home);
        assert.equal(await page.locator('.language-switch a[href$="?visit=breakfast"]').count(),10);
        assert.deepEqual(errors,[],lang+' at '+width);
      }
      await page.close();
    }
    console.log('PASS 40 localized home, gallery, menu, reservation and single responsive preload checks.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
