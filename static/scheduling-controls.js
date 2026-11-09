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
    const hint = document.createElement('p'); hint.className = 'field-hint'; hint.textContent = 'Hora de Lima. Escribe la hora en formato de 24 horas, por ejemplo 17:05.';
    const label = document.createElement('label'); label.className = 'time-direct-label'; label.textContent = 'Hora de la cita';
    const exact = document.createElement('input'); exact.type = 'text'; exact.inputMode = 'numeric'; exact.placeholder = 'HH:MM'; exact.maxLength = 5; exact.autocomplete = 'off'; exact.className = 'time-direct-input'; label.append(exact);
    const error = document.createElement('p'); error.className = 'field-hint'; error.setAttribute('role', 'status');
    const shortcuts = document.createElement('div'); shortcuts.className = 'minute-presets'; shortcuts.setAttribute('aria-label', 'Ajustar la hora');
    const confirm = document.createElement('button'); confirm.type = 'button'; confirm.className = 'button primary'; confirm.textContent = 'Confirmar hora';
    const cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'button secondary'; cancel.textContent = 'Cancelar'; cancel.onclick = () => dialog.close();
    const footer = document.createElement('div'); footer.className = 'calendar-footer'; footer.append(cancel, confirm);
    const value = () => {
      const text = exact.value.trim();
      const match = /^(\d{1,2}):(\d{2})$/.exec(text) || /^(\d{2})(\d{2})$/.exec(text);
      return match && Number(match[1]) < 24 && Number(match[2]) < 60 ? `${pad(Number(match[1]))}:${pad(Number(match[2]))}` : null;
    };
    const update = () => {
      const time = value();
      const valid = time && (!input.min || time >= input.min) && (!input.max || time <= input.max);
      confirm.disabled = !valid;
      error.textContent = exact.value && !valid ? 'Ingresa una hora válida, de 00:00 a 23:59.' : 'También puedes escribir 1705 para indicar 17:05.';
      shortcuts.querySelectorAll('button').forEach(button => { button.disabled = !valid; });
    };
    for (const delta of [-5, 5, 10]) {
      const button = document.createElement('button'); button.type = 'button'; button.className = 'button secondary'; button.textContent = `${delta > 0 ? '+' : '−'}${Math.abs(delta)} min`;
      button.onclick = () => { const time = value(); if (!time) return; const [h, m] = time.split(':').map(Number); const total = Math.max(0, Math.min(1439, h * 60 + m + delta)); exact.value = `${pad(Math.floor(total / 60))}:${pad(total % 60)}`; update(); }; shortcuts.append(button);
    }
    exact.addEventListener('input', update);
    exact.addEventListener('blur', () => { const time = value(); if (time) exact.value = time; });
    const apply = () => { if (!confirm.disabled) choose(value()); };
    exact.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); apply(); } });
    confirm.onclick = apply;
    dialog.append(hint, label, error, shortcuts, footer);
    trigger.onclick = () => { exact.value = input.value.slice(0, 5); update(); dialog.showModal(); exact.focus(); exact.select(); };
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
