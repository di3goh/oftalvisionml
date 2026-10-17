/* Calendario compartido; conserva los campos ISO y la validación nativa. */
(() => {
  if (typeof HTMLDialogElement === 'undefined') return;
  const iso = d => `${String(d.getFullYear()).padStart(4, '0')}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const parse = value => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value || '')) return null;
    const d = new Date(`${value}T12:00:00`);
    return Number.isNaN(d.getTime()) || iso(d) !== value ? null : d;
  };
  const today = parse(document.body.dataset.today) || new Date();
  const caption = d => d.toLocaleDateString('es-PE', {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'});
  document.querySelectorAll('input[type="date"]:not([disabled]):not([readonly])').forEach((input, index) => {
    const id = `calendar-${index}`;
    const label = input.labels?.[0]?.textContent.trim().replace(/\s*\*$/, '') || input.getAttribute('aria-label') || 'Fecha';
    const control = document.createElement('div');
    control.className = 'date-control';
    input.before(control);
    control.append(input);
    const open = document.createElement('button');
    open.type = 'button';
    open.className = 'date-trigger';
    open.setAttribute('aria-label', `Abrir calendario: ${label}`);
    open.setAttribute('aria-haspopup', 'dialog');
    open.setAttribute('aria-controls', id);
    open.innerHTML = '<svg aria-hidden="true"><use href="#icon-calendar"/></svg>';
    control.append(open);
    const dialog = document.createElement('dialog');
    dialog.id = id;
    dialog.className = 'date-picker';
    dialog.setAttribute('aria-labelledby', `${id}-title`);
    dialog.innerHTML = `<div class="calendar-title"><div><span class="eyebrow green">ELIGE UNA FECHA</span><h2 id="${id}-title"></h2></div><button type="button" class="calendar-close" aria-label="Cerrar calendario">×</button></div>
      <div class="date-picker-head"><button type="button" data-month="-1" aria-label="Mes anterior">‹</button><div class="calendar-selectors"><select aria-label="Mes"></select><input type="number" aria-label="Año" min="1" max="9999" inputmode="numeric"></div><button type="button" data-month="1" aria-label="Mes siguiente">›</button></div>
      <p class="sr-only" id="${id}-help">Flechas: cambiar de día. Re Pág y Av Pág: cambiar de mes. Enter: elegir. Escape: cerrar.</p>
      <div class="date-picker-week" aria-hidden="true"><span>Lu</span><span>Ma</span><span>Mi</span><span>Ju</span><span>Vi</span><span>Sá</span><span>Do</span></div>
      <div class="date-picker-days" role="group" aria-describedby="${id}-help"></div><p class="calendar-selection" aria-live="polite"></p>
      <div class="calendar-footer"><button type="button" class="button secondary compact" data-today>Hoy</button><button type="button" class="text-link" data-clear>Quitar fecha</button><button type="button" class="text-link" data-close>Cerrar</button></div>`;
    dialog.querySelector('h2').textContent = label;
    const monthSelect = dialog.querySelector('select'), yearInput = dialog.querySelector('input');
    const grid = dialog.querySelector('.date-picker-days');
    const minimum = parse(input.min), maximum = parse(input.max);
    const allowed = d => (!minimum || iso(d) >= iso(minimum)) && (!maximum || iso(d) <= iso(maximum));
    const clamp = d => new Date(minimum && d < minimum ? minimum : maximum && d > maximum ? maximum : d);
    for (let m = 0; m < 12; m++) monthSelect.add(new Option(new Date(2024, m, 1).toLocaleDateString('es-PE', {month: 'long'}), m));
    yearInput.min = minimum?.getFullYear() || 1;
    yearInput.max = maximum?.getFullYear() || 9999;
    let cursor = clamp(parse(input.value) || today);
    const choose = value => {
      input.value = value;
      input.dispatchEvent(new Event('input', {bubbles: true}));
      input.dispatchEvent(new Event('change', {bubbles: true}));
      dialog.close();
    };
    const render = (focus = false) => {
      const year = cursor.getFullYear(), month = cursor.getMonth();
      monthSelect.value = month;
      yearInput.value = year;
      grid.replaceChildren();
      grid.setAttribute('aria-label', cursor.toLocaleDateString('es-PE', {month: 'long', year: 'numeric'}));
      const first = new Date(cursor); first.setDate(1);
      for (let i = 0; i < (first.getDay() + 6) % 7; i++) grid.append(document.createElement('span'));
      const last = new Date(cursor); last.setMonth(month + 1, 0);
      for (let day = 1; day <= last.getDate(); day++) {
        const d = new Date(cursor); d.setDate(day);
        const value = iso(d), button = document.createElement('button');
        button.type = 'button'; button.textContent = day; button.dataset.date = value;
        button.setAttribute('aria-label', caption(d));
        button.setAttribute('aria-pressed', String(value === input.value));
        if (value === iso(today)) button.setAttribute('aria-current', 'date');
        button.disabled = !allowed(d);
        button.tabIndex = value === iso(cursor) ? 0 : -1;
        button.addEventListener('click', () => choose(value));
        grid.append(button);
      }
      dialog.querySelector('.calendar-selection').textContent = parse(input.value) ? `Seleccionada: ${caption(parse(input.value))}` : 'Selecciona el día para confirmar.';
      dialog.querySelector('[data-today]').disabled = !allowed(today);
      dialog.querySelector('[data-clear]').hidden = input.required;
      dialog.querySelectorAll('[data-month]').forEach(button => {
        const target = new Date(cursor); target.setDate(1); target.setMonth(month + Number(button.dataset.month));
        const end = new Date(target); end.setMonth(end.getMonth() + 1, 0);
        button.disabled = target.getFullYear() < 1 || target.getFullYear() > 9999 || (minimum && end < minimum) || (maximum && target > maximum);
      });
      if (focus) grid.querySelector('[tabindex="0"]')?.focus();
    };
    const changeMonth = delta => {
      const target = new Date(cursor), day = target.getDate();
      target.setDate(1); // El día 31 no debe provocar un salto de mes.
      target.setMonth(target.getMonth() + delta);
      if (target.getFullYear() < 1 || target.getFullYear() > 9999) return;
      const end = new Date(target); end.setMonth(end.getMonth() + 1, 0);
      target.setDate(Math.min(day, end.getDate())); cursor = clamp(target); render(true);
    };
    grid.addEventListener('keydown', event => {
      const current = parse(event.target.dataset.date); if (!current) return;
      const moves = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7, Home: -((current.getDay() + 6) % 7), End: 6 - (current.getDay() + 6) % 7};
      if (event.key === 'PageUp' || event.key === 'PageDown') {
        event.preventDefault(); cursor = current; changeMonth(event.key === 'PageUp' ? -1 : 1);
      } else if (Object.hasOwn(moves, event.key)) {
        event.preventDefault(); current.setDate(current.getDate() + moves[event.key]);
        if (current.getFullYear() >= 1 && current.getFullYear() <= 9999) { cursor = clamp(current); render(true); }
      }
    });
    monthSelect.addEventListener('change', () => { cursor.setDate(1); cursor.setMonth(Number(monthSelect.value)); cursor = clamp(cursor); render(); });
    yearInput.addEventListener('change', () => {
      if (!yearInput.value || !yearInput.checkValidity()) { yearInput.value = cursor.getFullYear(); return; }
      cursor.setDate(1); cursor.setFullYear(Number(yearInput.value)); cursor = clamp(cursor); render();
    });
    dialog.querySelectorAll('[data-month]').forEach(b => b.addEventListener('click', () => changeMonth(Number(b.dataset.month))));
    dialog.querySelector('[data-today]').addEventListener('click', () => choose(iso(today)));
    dialog.querySelector('[data-clear]').addEventListener('click', () => choose(''));
    dialog.querySelectorAll('[data-close], .calendar-close').forEach(b => b.addEventListener('click', () => dialog.close()));
    dialog.addEventListener('click', event => {
      const r = dialog.getBoundingClientRect();
      if (event.target === dialog && (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom)) dialog.close();
    });
    dialog.addEventListener('close', () => open.focus());
    open.addEventListener('click', () => { cursor = clamp(parse(input.value) || today); render(); dialog.showModal(); grid.querySelector('[tabindex="0"]')?.focus(); });
    input.addEventListener('keydown', e => { if (e.altKey && e.key === 'ArrowDown') { e.preventDefault(); open.click(); } });
    document.body.append(dialog);
  });
})();
