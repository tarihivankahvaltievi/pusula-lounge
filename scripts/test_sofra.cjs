// Test the three redesigned routes with the release CSP. No messaging or analytics traffic.
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const assert = require('node:assert/strict');
const base = process.env.PREVIEW_URL || 'http://127.0.0.1:8875';
const routes = ['/kahvalti/', '/blog/van-kahvaltisi-nedir-pusula-sofrasi/', '/sik-sorulan-sorular/'];
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    for (const javaScriptEnabled of [true, false]) {
      for (const width of [320, 390, 740, 768, 1024, 1440]) {
        const page = await browser.newPage({ viewport: { width, height: 850 }, javaScriptEnabled });
        page.setDefaultTimeout(5000);
        await page.route('https://**', r => r.fulfill({ contentType: 'application/javascript', body: '' }));
        const errors = [];
        page.on('pageerror', e => errors.push(e.message));
        page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
        for (const route of routes) {
          await page.goto(base + route);
          await page.evaluate(async () => {
            await document.fonts.ready;
            await Promise.all([...document.images].map(img => { img.loading = 'eager'; return img.decode(); }));
          });
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, route);
          assert.ok(await page.locator('h1').isVisible());
          if (width < 1000) {
            const toggle = page.locator('.drawer summary');
            await toggle.click();
            assert.ok(await page.locator('.drawer a[href="/menu/"]').isVisible());
            if (javaScriptEnabled) await page.keyboard.press('Escape');
            else await toggle.click();
            assert.ok(await page.locator('.drawer nav').isHidden());
          }
          if (route === routes[0]) {
            await page.locator('#choose-table li a').nth(1).click();
            await page.waitForLoadState("load");
            assert.equal(new URL(page.url()).searchParams.get('guests'), '3');
            if (javaScriptEnabled) assert.equal(await page.locator('#guests').inputValue(), '3');
          } else if (route === routes[1]) {
            if (await page.locator('.article-sidebar details:not([open])').count())
              await page.locator('.article-sidebar summary').click();
            await page.locator('.article-sidebar a[href="#section-4"]').click();
            assert.equal(new URL(page.url()).hash, '#section-4');
          } else {
            const input = page.locator('#query');
            assert.equal(await input.isVisible(), javaScriptEnabled);
            if (javaScriptEnabled) {
              await input.fill('CAY');
              assert.ok(await page.locator('#tea').isVisible());
              await input.fill('eşleşmeyen');
              assert.equal(await page.locator('.answers details:visible').count(), 0);
              await page.goto(base + route + '#prices');
              await page.waitForSelector('#prices[open]');
              assert.equal(await input.inputValue(), '');
            }
            await page.locator('#tea summary').click();
            assert.ok(await page.locator('#tea p').isVisible());
          }
        }
        assert.deepEqual(errors, []);
        await page.close();
      }
    }
    console.log('PASS 36 page checks with and without JS, 320–1440px.');
  } finally { await browser.close(); }
})();
