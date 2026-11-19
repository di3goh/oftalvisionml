/* Synthetic rendered samples only; never connects to production. */
const { chromium } = require(process.env.PLAYWRIGHT_PACKAGE || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const assert = require('node:assert/strict');
(async () => {
  const root = path.resolve('outputs/ui-review');
  const server = http.createServer((req, res) => {
    const file = path.resolve(root, '.' + new URL(req.url, 'http://localhost').pathname);
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return res.writeHead(404).end();
    const ext = path.extname(file);
    res.setHeader('Content-Type', ({'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.png':'image/png','.woff2':'font/woff2'})[ext] || 'application/octet-stream');
    fs.createReadStream(file).pipe(res);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({executablePath: process.env.UI_BROWSER || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true});
    const origin = `http://127.0.0.1:${server.address().port}`;
    const report = [];
    for (const width of [1440,390]) {
      const page = await browser.newPage({viewport:{width,height:1000}});
      await page.route('**/notificaciones/impresiones/', route => route.fulfill({json:{count:1,items:[{title:'Documento ficticio',floor:'Segundo piso',status:'Pendiente',created_at:'2026-11-08T09:30:00-05:00',url:'/print-queue-populated.html'}]}}));
      await page.goto(origin + '/dashboard.html');
      assert.equal(await page.locator('html').getAttribute('data-theme'), 'light');
      await page.locator('[data-theme-toggle]').click();
      assert.equal(await page.locator('html').getAttribute('data-theme'), 'dark');
      await page.reload();
      assert.equal(await page.locator('html').getAttribute('data-theme'), 'dark');
      for (const theme of ['dark','light']) {
        await page.evaluate(t => { localStorage.setItem('oftalvista-theme',t); }, theme);
        for (const file of fs.readdirSync(root).filter(f => f.endsWith('.html'))) {
          await page.goto(origin + '/' + file);
          await page.evaluate(() => document.fonts.ready);
          if (theme === 'dark') {
            const lowContrast = await page.evaluate(() => {
              const channels = color => color.match(/[\d.]+/g).map(Number);
              const luminance = color => channels(color).slice(0, 3).map(value => {
                const channel = value / 255;
                return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
              }).reduce((sum, channel, index) => sum + channel * [0.2126, 0.7152, 0.0722][index], 0);
              const controls = document.querySelectorAll('input:not([type=checkbox],[type=radio]),select,textarea,label,.field-hint,.field-error,.form-section-heading>span');
              return [...controls].filter(el => el.getClientRects().length && !el.disabled && getComputedStyle(el).visibility === 'visible').flatMap(el => {
                let surface = el;
                while (surface && channels(getComputedStyle(surface).backgroundColor)[3] === 0) surface = surface.parentElement;
                const background = luminance(getComputedStyle(surface || document.body).backgroundColor);
                const colors = [getComputedStyle(el).color];
                if (el.placeholder) colors.push(getComputedStyle(el, '::placeholder').color);
                return colors.map(luminance).filter(value =>
                  (Math.max(value, background) + 0.05) / (Math.min(value, background) + 0.05) < 4.5
                ).map(() => el.id || el.getAttribute('for') || el.className || el.tagName);
              });
            });
            assert.deepEqual(lowContrast, [], `Low contrast at ${width}px in ${file}`);
            assert.equal(await page.locator('html').evaluate(el => getComputedStyle(el).colorScheme), 'dark');
            if (file === 'patient-form.html') {
              const option = page.locator('.phone-input option').first();
              assert.deepEqual(await option.evaluate(el => {
                const style = getComputedStyle(el);
                return [style.color, style.backgroundColor];
              }), ['rgb(224, 224, 224)', 'rgb(48, 48, 48)']);
            }
          }
          if (file === 'dashboard.html') {
            const action = page.locator('.agenda-row-actions .button').first();
            assert.ok(await action.count());
            const color = await action.evaluate(el => getComputedStyle(el).backgroundColor);
            assert.equal(color, 'rgb(8, 124, 102)');
            if (width === 1440) {
              const row = await action.locator('xpath=ancestor::div[contains(@class,"agenda-row")][last()]').boundingBox();
              const button = await action.boundingBox();
              assert.ok(button.y + button.height <= row.y + row.height + 1);
              assert.ok(row.height < 130, 'The action must share the appointment row');
            }
            const selected = page.locator('.week-day.selected');
            await selected.hover();
            await selected.evaluate(el => Promise.all(el.getAnimations().map(animation => animation.finished)));
            const colors = await selected.evaluate(el => ({ background: getComputedStyle(el).backgroundColor, color: getComputedStyle(el).color }));
            assert.equal(colors.color, 'rgb(255, 255, 255)');
            assert.equal(colors.background, 'rgb(6, 100, 81)');
            assert.equal(await page.locator('[data-theme-toggle] svg').count(), 1);
            assert.equal(await page.locator('[data-theme-toggle]').getAttribute('aria-label'), theme === 'dark' ? 'Activar modo claro' : 'Activar modo oscuro');
            const notifications = page.locator('[data-print-notifications]');
            await notifications.locator('summary').click();
            await page.waitForFunction(() => document.querySelector('[data-notification-list] a'));
            assert.equal(await notifications.locator('[data-notification-count]').textContent(), '1');
            assert.match(await notifications.locator('time').textContent(), /Añadido/);
            await page.screenshot({path:path.join(root,`notifications-${theme}-${width}.png`)});
            await page.keyboard.press('Escape');
            assert.equal(await notifications.getAttribute('open'), null);
          }
          if (file === 'appointment-form.html') {
            await page.locator('.schedule-trigger').first().click();
            const dialog = page.locator('.schedule-dialog[open]');
            await dialog.locator('.time-direct-input').fill('14:30');
            await dialog.evaluate(el => Promise.all(el.getAnimations({subtree:true}).map(animation => animation.finished)));
            if (theme === 'dark') {
              assert.equal(await dialog.locator('.minute-presets button').first().evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(57, 57, 57)');
              assert.equal(await dialog.locator('.button.primary').evaluate(el => getComputedStyle(el).color), 'rgb(255, 255, 255)');
            }
            await page.screenshot({path:path.join(root,`time-dialog-${theme}-${width}.png`)});
            await page.keyboard.press('Escape');
          }
          if (file === 'patient-form.html') {
            const checkbox = page.locator('.consent-field input[type=checkbox]');
            await checkbox.check();
            assert.equal(await checkbox.isChecked(), true);
          }
          for (const select of await page.locator('select:not([multiple]):not([size])').all()) {
            const style = await select.evaluate(el => ({appearance:getComputedStyle(el).appearance,padding:parseFloat(getComputedStyle(el).paddingRight),phonePrefix:el.matches('.field .phone-input select')}));
            assert.equal(style.appearance, 'none', file);
            assert.ok(style.padding >= (style.phonePrefix ? 28 : 40), file);
          }
          if (theme === 'dark' && await page.locator('.patient-picker input').count()) {
            await page.locator('.patient-picker input').first().focus();
            const result = page.locator('.patient-result').first();
            if (await result.count()) {
              const expected = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--color-surface').trim());
              assert.equal(expected, '#262626');
              assert.equal(await result.evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(38, 38, 38)');
              await result.hover();
              await result.evaluate(el => Promise.all(el.getAnimations().map(a => a.finished)));
              assert.equal(await result.evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(51, 51, 51)');
            }
          }
          if (file === 'clinical-form.html') {
            assert.equal(await page.locator('html').getAttribute('data-theme'), theme, 'The clinical form must preserve the selected theme');
            const diagnosis = page.locator('.diagnosis-cards label:visible').first();
            assert.ok(await diagnosis.count(), 'The diagnosis catalog must render cards');
            const resting = await diagnosis.evaluate(el => ({background:getComputedStyle(el).backgroundColor,color:getComputedStyle(el).color}));
            assert.equal(resting.background, theme === 'dark' ? 'rgb(38, 38, 38)' : 'rgb(255, 255, 255)');
            assert.notEqual(resting.background, resting.color, 'Diagnosis text must remain visible');
            await diagnosis.hover();
            await diagnosis.evaluate(el => Promise.all(el.getAnimations().map(a => a.finished)));
            assert.equal(await diagnosis.evaluate(el => getComputedStyle(el).backgroundColor), theme === 'dark' ? 'rgb(51, 51, 51)' : 'rgb(232, 232, 232)');
            await diagnosis.locator('input[type=checkbox]').check();
            assert.equal(await diagnosis.locator('input[type=checkbox]').isChecked(), true);
            if (theme === 'dark') assert.notEqual(await diagnosis.evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(255, 255, 255)');
          }
          const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2);
          report.push({file,width,theme,overflow});
          if (file === 'revenue-form.html') {
            await page.screenshot({path:path.join(root,`billing-before-${theme}-${width}.png`),fullPage:true});
            await page.locator('label[for=id_payment_method_1]').click();
            assert.equal(await page.locator('input[name=payment_method][value=card]').isChecked(), true);
            assert.equal(await page.locator('input[name=payment_method]:checked').count(), 1);
            assert.equal(await page.locator('.form-help').count(), 0);
          }
          if (['dashboard.html','clinical-form.html','patient-form.html','login.html','whatsapp.html','print-queue-populated.html','revenue-form.html','revenue-populated.html'].includes(file)) await page.screenshot({path:path.join(root,`theme-${theme}-${width}-${file.replace('.html','.png')}`),fullPage:true});
        }
      }
      await page.close();
    }
    fs.writeFileSync(path.join(root,'theme-report.json'),JSON.stringify(report,null,2));
    const failures = report.filter(r => r.overflow);
    console.log(JSON.stringify({screens:report.length,overflow:failures}));
    assert.equal(failures.length,0);
  } finally { await browser?.close(); await new Promise(resolve => server.close(resolve)); }
})().catch(error => { console.error(error); process.exitCode=1; });
