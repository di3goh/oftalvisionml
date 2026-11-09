/* Usage: PLAYWRIGHT_PACKAGE points to an installed playwright package. */
const { chromium } = require(process.env.PLAYWRIGHT_PACKAGE || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');

(async () => {
  const root = path.resolve('outputs/ui-review');
  const mime = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.png': 'image/png', '.woff2': 'font/woff2'};
  const server = http.createServer((request, response) => {
    const target = path.resolve(root, '.' + new URL(request.url, 'http://localhost').pathname);
    if (!target.startsWith(root + path.sep) || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
      response.writeHead(404).end(); return;
    }
    response.setHeader('Content-Type', mime[path.extname(target)] || 'application/octet-stream');
    fs.createReadStream(target).pipe(response);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({executablePath: process.env.UI_BROWSER || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true});
    const origin = `http://127.0.0.1:${server.address().port}`;
    for (const width of [1440, 390]) {
      const page = await browser.newPage({viewport: {width, height: 900}, locale: 'es-PE', timezoneId: 'America/Lima'});
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      const samples = fs.readdirSync(root).filter(name => name.endsWith('.html')).map(name => name.slice(0, -5));
      for (const sample of samples) {
        await page.goto(`${origin}/${sample}.html`);
        await page.evaluate(() => document.fonts.ready);
        assert.equal(await page.evaluate(() => [...document.fonts].some(font => font.family === 'IBM Plex Sans' && font.weight === '600' && font.status === 'loaded')), true, `${sample}: IBM Plex Semibold not loaded`);
        await page.screenshot({path: path.join(root, `${sample}-${width}.png`), fullPage: true});
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, `${sample}: overflow at ${width}`);
        assert.equal(await page.locator('.date-trigger').evaluateAll(buttons => buttons.every(button => {
          const field = button.closest('.date-control').getBoundingClientRect();
          const icon = button.getBoundingClientRect();
          return icon.right <= field.right + 1 && icon.left >= field.left;
        })), true, `${sample}: clipped calendar trigger at ${width}`);
      }
      await page.goto(`${origin}/appointment-form.html`);
      const input = page.locator('#id_starts_at_0');
      await input.fill('2026-01-31');
      const trigger = page.getByRole('button', {name: 'Abrir calendario: Fecha de la cita'});
      await trigger.click();
      const dialog = page.locator('dialog[open]');
      await dialog.getByRole('button', {name: 'Mes siguiente', exact: true}).click();
      assert.equal(await dialog.getByRole('combobox', {name: 'Mes', exact: true}).inputValue(), '1');
      assert.equal(await dialog.locator('[data-date]').count(), 28);
      await dialog.getByRole('spinbutton', {name: 'Año', exact: true}).fill('2028');
      await dialog.getByRole('spinbutton', {name: 'Año', exact: true}).press('Tab');
      assert.equal(await dialog.locator('[data-date]').count(), 29);
      await page.screenshot({path: path.join(root, `calendar-${width}.png`), fullPage: true});
      await dialog.locator('[data-date="2028-02-29"]').click();
      assert.equal(await input.inputValue(), '2028-02-29');
      assert.equal(await trigger.evaluate(button => document.activeElement === button), true);
      await trigger.click();
      await page.keyboard.press('ArrowRight');
      await page.keyboard.press('Enter');
      assert.equal(await input.inputValue(), '2028-03-01');
      await trigger.click();
      assert.equal(await dialog.locator('[data-clear]').isVisible(), false);
      await page.keyboard.press('Escape');
      assert.equal(await page.locator('dialog[open]').count(), 0);
      await page.goto(`${origin}/patient-form.html`);
      assert.equal(await page.locator('label[for="id_dni"]').textContent().then(text => text.includes('Obligatorio')), true);
      assert.equal(await page.locator('label[for="id_birth_date"]').textContent().then(text => text.includes('Completa uno de los dos')), true);
      assert.equal(await page.locator('label[for="id_phone"]').textContent().then(text => text.includes('Opcional')), true);
      await page.locator('#id_birth_date').fill('1980-05-12');
      await page.getByRole('button', {name: /Abrir calendario:.*nacimiento/}).click();
      await page.locator('dialog[open] [data-clear]').click();
      assert.equal(await page.locator('#id_birth_date').inputValue(), '');
      if (width === 390) {
        await page.getByRole('button', {name: 'Abrir menú', exact: true}).click();
        assert.equal(await page.locator('#menu-toggle').getAttribute('aria-expanded'), 'true');
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('#menu-toggle').getAttribute('aria-expanded'), 'false');
      }
      await page.goto(`${origin}/appointment-form.html`);
      const patientSearch = page.locator('#id_patient-search');
      await patientSearch.fill('00003001');
      await patientSearch.locator('..').screenshot({path: path.join(root, `patient-search-${width}.png`)});
      await page.getByRole('button', {name: /Paciente con nombre largo.*00003001/}).click();
      assert.equal(await page.locator('#id_patient').inputValue(), '2');
      await patientSearch.fill('no existe esta persona');
      assert.equal(await page.locator('#id_patient').inputValue(), '');
      assert.equal(await patientSearch.evaluate(input => input.checkValidity()), false);
      assert.equal(await page.locator('#id_patient-results button').count(), 0);
      await patientSearch.fill('ejemplo tres');
      await patientSearch.press('ArrowDown');
      await page.keyboard.press('Escape');
      assert.equal(await page.locator('#id_patient-results').isVisible(), false);
      await patientSearch.press('ArrowDown');
      await page.keyboard.press('Enter');
      assert.equal(await page.locator('#id_patient').inputValue(), '3');
      await page.getByRole('button', {name: 'Elegir hora: Hora de la cita', exact: true}).click();
      const timeEntry = page.locator('dialog[open] .time-direct-input');
      await timeEntry.fill('25:99');
      assert.equal(await page.getByRole('button', {name: 'Confirmar hora', exact: true}).isDisabled(), true);
      await timeEntry.fill('0932');
      await page.getByRole('button', {name: '+5 min', exact: true}).click();
      await page.getByRole('button', {name: 'Confirmar hora', exact: true}).click();
      assert.equal(await page.locator('#id_starts_at_1').inputValue(), '09:37');
      await page.getByRole('button', {name: 'Elegir hora: Hora de la cita', exact: true}).click();
      await page.screenshot({path: path.join(root, `time-picker-${width}.png`), fullPage: true});
      await page.keyboard.press('Escape');
      await page.goto(`${origin}/revenue.html`);
      await page.getByRole('button', {name: /Elegir mes:/}).click();
      await page.getByRole('spinbutton', {name: 'Año', exact: true}).fill('2025');
      await page.locator('dialog[open] [data-month="2"]').click();
      assert.equal(await page.locator('#billing-month').inputValue(), '2025-02');
      await page.getByRole('button', {name: /Elegir mes:/}).click();
      await page.screenshot({path: path.join(root, `month-picker-${width}.png`), fullPage: true});
      await page.keyboard.press('Escape');
      await page.goto(`${origin}/clinical-control.html`);
      assert.equal(await page.locator('#id_reason').count(), 0);
      assert.equal(await page.locator('#id_illness_duration').count(), 0);
      assert.equal(await page.locator('#id_tonometry_right').getAttribute('required'), null);
      assert.equal(await page.locator('#id_observations').count(), 1);
      await page.goto(`${origin}/clinical-form.html`);
      const contextDisclosure = page.locator('#consultation-context');
      assert.equal(await contextDisclosure.evaluate(element => element.open), width !== 390);
      if (width === 390) {
        await contextDisclosure.locator('summary').click();
        assert.equal(await contextDisclosure.evaluate(element => element.open), true);
        assert.equal(await contextDisclosure.locator('.clinical-context-panels').isVisible(), true);
        await contextDisclosure.locator('summary').press('Enter');
        assert.equal(await contextDisclosure.evaluate(element => element.open), false);
      }
      assert.equal(await page.locator('.clinical-details[open] summary').first().evaluate(element => getComputedStyle(element, '::after').content.includes('\u2212')), true);
      const medicineBefore = await page.locator('[data-medication-row] input, [data-medication-row] textarea').evaluateAll(inputs => inputs.map(input => input.value));
      assert.equal(await page.locator('#id_diagnoses>div:visible').count(), 6);
      for (const query of ['H10.1', 'h101', 'H10.2', 'h102']) {
        await page.locator('#diagnosis-search').fill(query);
        assert.equal(await page.locator('#id_diagnoses>div:visible').count(), 1);
        const code = query.toUpperCase().replace('.', '');
        assert.ok((await page.locator('#id_diagnoses>div:visible').innerText()).replace(/\./g, '').includes(code));
      }
      await page.locator('#diagnosis-search').fill('miopia');
      assert.equal(await page.locator('#id_diagnoses>div:visible').count(), 2);
      await page.getByLabel('H52.1 · Miopía', {exact: true}).check();
      assert.equal(await page.getByLabel('H52.1 · Miopía', {exact: true}).evaluate(input => document.activeElement === input), true);
      await page.locator('#diagnosis-search').fill('glaucoma');
      assert.ok(await page.locator('#id_diagnoses>div:visible').count() >= 3);
      assert.equal(await page.locator('[data-diagnosis-chosen] input:checked').count(), 1);
      assert.deepEqual(await page.locator('[data-medication-row] input, [data-medication-row] textarea').evaluateAll(inputs => inputs.map(input => input.value)), medicineBefore);
      await page.locator('#diagnosis-search').fill('sin coincidencias');
      assert.equal(await page.locator('[data-diagnosis-empty]').isVisible(), true);
      await page.getByRole('button', {name: 'Limpiar búsqueda', exact: true}).click();
      assert.equal(await page.locator('#id_diagnoses>div:visible').count(), 5);
      assert.equal(await page.locator('[data-diagnosis-chosen] input:checked').count(), 1);
      await page.getByText('Buscar otro código o registrar un diagnóstico fuera del catálogo', {exact: true}).click();
      await page.locator('#id_diagnosis_code').fill('h52.1');
      assert.equal(await page.locator('#id_diagnosis_name').inputValue(), 'Miopía');
      await page.locator('#id_diagnosis_code').fill('H99.8');
      assert.equal(await page.locator('#id_diagnosis_name').inputValue(), '');
      assert.equal(await page.locator('#id_diagnosis_category').inputValue(), '');
      await page.locator('#id_diagnosis_name').fill('Descripción libre de prueba');
      await page.locator('#diagnostico').screenshot({path: path.join(root, `diagnosis-picker-${width}.png`)});
      await page.goto(`${origin}/patient-errors.html`);
      assert.equal(await page.locator('[data-error-summary]').evaluate(element => element === document.activeElement), true);
      await page.locator('.error-jump[href="#id_dni"]').click();
      assert.equal(await page.locator('#id_dni').evaluate(element => element === document.activeElement), true);
      assert.equal(await page.locator('#id_dni').getAttribute('aria-invalid'), 'true');
      await page.goto(`${origin}/appointment-errors.html`);
      await page.locator('.error-jump[href="#id_starts_at"]').click();
      assert.equal(await page.locator('#id_starts_at_0').evaluate(element => element === document.activeElement), true);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(`UI ${width}px: ${samples.length} screens; patient/DNI search, diagnosis filtering/selection/manual entry, independent prescriptions, month/time dialogs, calendar, navigation and errors passed.`);
    }
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
