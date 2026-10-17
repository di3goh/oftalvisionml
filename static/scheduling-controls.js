/* Modern month/time dialogs with editable native inputs and server validation. */
(() => {
  'use strict';
  if (typeof HTMLDialogElement === 'undefined') return;
  const pad = value => String(value).padStart(2, '0');
  const today = document.body.dataset.today || new Date().toISOString().slice(0, 10);
  const mount = (input, kind, index) => {
    const label = input.getAttribute('aria-label') || input.labels?.[0]?.textContent.trim() || (kind === 'time' ? 'Hora' : 'Mes');
    const wrapper = document.createElement('div'); wrapper.className = 'schedule-control'; input.before(wrapper); wrapper.append(input);
    const trigger = document.createElement('button'); trigger.type = 'button'; trigger.className = 'schedule-trigger';
    trigger.textContent = kind === 'time' ? 'Elegir hora' : 'Elegir mes';
    trigger.setAttribute('aria-label', `Elegir ${kind === 'time' ? 'hora' : 'mes'}: ${label}`);
    trigger.setAttribute('aria-haspopup', 'dialog'); wrapper.append(trigger);
    const dialog = document.createElement('dialog'); dialog.className = 'schedule-dialog'; dialog.id = `schedule-${kind}-${index}`;
    dialog.setAttribute('aria-labelledby', dialog.id + '-title'); trigger.setAttribute('aria-controls', dialog.id);
    const heading = document.createElement('div'); heading.className = 'calendar-title';
    const title = document.createElement('h2'); title.id = dialog.id + '-title'; title.textContent = kind === 'time' ? 'Elige la hora' : 'Elige el mes';
    const close = document.createElement('button'); close.type = 'button'; close.className = 'calendar-close'; close.textContent = '×'; close.setAttribute('aria-label', 'Cerrar selector'); close.onclick = () => dialog.close();
    heading.append(title, close); dialog.append(heading); document.body.append(dialog);
    const choose = value => { input.value = value; input.dispatchEvent(new Event('input', {bubbles: true})); input.dispatchEvent(new Event('change', {bubbles: true})); dialog.close(); };
    dialog.addEventListener('close', () => trigger.focus());
    dialog.addEventListener('click', event => { if (event.target === dialog) { const r = dialog.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close(); } });
    return {dialog, trigger, choose};
  };
  document.querySelectorAll('input[type="time"]:not([disabled]):not([readonly])').forEach((input, index) => {
    const {dialog, trigger, choose} = mount(input, 'time', index);
    const preview = document.createElement('p'); preview.className = 'time-preview'; preview.setAttribute('role', 'status');
    const hint = document.createElement('p'); hint.className = 'field-hint'; hint.textContent = 'Formato de 24 horas · Hora de Lima. El horario disponible se valida al guardar la cita.';
    const hourTitle = document.createElement('h3'); hourTitle.textContent = '1. Elige la hora';
    const hours = document.createElement('div'); hours.className = 'time-hours'; hours.setAttribute('role', 'group'); hours.setAttribute('aria-label', 'Horas');
    const minuteTitle = document.createElement('h3'); minuteTitle.textContent = '2. Ajusta los minutos';
    const minutes = document.createElement('div'); minutes.className = 'minute-presets'; minutes.setAttribute('role', 'group'); minutes.setAttribute('aria-label', 'Minutos frecuentes');
    const minuteLabel = document.createElement('label'); minuteLabel.className = 'minute-exact'; minuteLabel.textContent = 'Minuto exacto (00–59)';
    const exact = document.createElement('input'); exact.type = 'number'; exact.min = '0'; exact.max = '59'; exact.step = '1'; exact.inputMode = 'numeric'; minuteLabel.append(exact);
    const confirm = document.createElement('button'); confirm.type = 'button'; confirm.className = 'button primary'; confirm.textContent = 'Usar esta hora';
    const footer = document.createElement('div'); footer.className = 'calendar-footer'; footer.append(confirm);
    let hour = null;
    const value = () => `${pad(hour)}:${pad(Number(exact.value))}`;
    const update = () => {
      const valid = hour !== null && exact.value !== '' && exact.validity.valid;
      confirm.disabled = !valid || (!!input.min && value() < input.min) || (!!input.max && value() > input.max);
      preview.textContent = hour === null ? 'Selecciona una hora' : `${pad(hour)}:${exact.value === '' ? '––' : pad(Number(exact.value))}`;
      hours.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(Number(button.dataset.hour) === hour)));
      minutes.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(exact.value !== '' && Number(button.dataset.minute) === Number(exact.value))));
    };
    for (let h = 0; h < 24; h++) {
      const button = document.createElement('button'); button.type = 'button'; button.dataset.hour = h; button.textContent = pad(h) + ':00';
      button.onclick = () => { hour = h; update(); }; hours.append(button);
    }
    for (const minute of [0, 15, 30, 45]) {
      const button = document.createElement('button'); button.type = 'button'; button.dataset.minute = minute; button.textContent = ':' + pad(minute);
      button.onclick = () => { exact.value = minute; update(); }; minutes.append(button);
    }
    exact.addEventListener('input', update); confirm.onclick = () => { if (!confirm.disabled) choose(value()); };
    dialog.append(preview, hint, hourTitle, hours, minuteTitle, minutes, minuteLabel, footer);
    trigger.onclick = () => { const match = /^(\d{2}):(\d{2})/.exec(input.value); hour = match ? Number(match[1]) : null; exact.value = match ? match[2] : '0'; update(); dialog.showModal(); (hours.querySelector('[aria-pressed="true"]') || hours.querySelector('[data-hour="9"]')).focus(); };
  });
  document.querySelectorAll('input[type="month"]:not([disabled]):not([readonly])').forEach((input, index) => {
    const {dialog, trigger, choose} = mount(input, 'month', index);
    const navigation = document.createElement('div'); navigation.className = 'month-navigation';
    const previous = document.createElement('button'); previous.type = 'button'; previous.className = 'button secondary compact'; previous.textContent = '‹'; previous.setAttribute('aria-label', 'Año anterior');
    const next = document.createElement('button'); next.type = 'button'; next.className = 'button secondary compact'; next.textContent = '›'; next.setAttribute('aria-label', 'Año siguiente');
    const yearLabel = document.createElement('label'); yearLabel.textContent = 'Año';
    const year = document.createElement('input'); year.type = 'number'; year.min = '1'; year.max = '9999'; year.step = '1'; year.inputMode = 'numeric'; yearLabel.append(year);
    const grid = document.createElement('div'); grid.className = 'month-grid'; grid.setAttribute('role', 'group'); grid.setAttribute('aria-label', 'Meses del año');
    const current = document.createElement('button'); current.type = 'button'; current.className = 'button secondary'; current.textContent = 'Mes actual'; current.onclick = () => choose(today.slice(0, 7));
    navigation.append(previous, yearLabel, next); dialog.append(navigation, grid, current);
    const render = () => {
      const valid = year.value !== '' && year.validity.valid;
      grid.replaceChildren();
      for (let m = 1; m <= 12; m++) {
        const button = document.createElement('button'); button.type = 'button'; button.dataset.month = m;
        button.textContent = new Date(2024, m - 1, 1).toLocaleDateString('es-PE', {month: 'long'});
        const value = `${String(year.value).padStart(4, '0')}-${pad(m)}`;
        button.disabled = !valid || (!!input.min && value < input.min) || (!!input.max && value > input.max);
        button.setAttribute('aria-pressed', String(value === input.value)); button.onclick = () => choose(value); grid.append(button);
      }
      previous.disabled = !valid || Number(year.value) <= 1; next.disabled = !valid || Number(year.value) >= 9999;
    };
    previous.onclick = () => { year.value = Number(year.value) - 1; render(); }; next.onclick = () => { year.value = Number(year.value) + 1; render(); };
    year.addEventListener('input', render);
    trigger.onclick = () => { year.value = (input.value || today).slice(0, 4); render(); dialog.showModal(); (grid.querySelector('[aria-pressed="true"]') || grid.querySelector('button:not([disabled])'))?.focus(); };
  });
})();
