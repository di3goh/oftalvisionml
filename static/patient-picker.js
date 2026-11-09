/* Search the registered options; the original Django field remains the submitted value. */
(() => {
  'use strict';
  const normal = text => text.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  document.querySelectorAll('select[data-patient-picker]').forEach(select => {
    const options = [...select.options].filter(option => option.value).map(option => ({value: option.value, label: option.textContent}));
    const required = select.required;
    const container = document.createElement('div');
    container.className = 'patient-picker';
    select.before(container);
    const search = document.createElement('input');
    search.id = select.id + '-search'; search.type = 'search'; search.autocomplete = 'off';
    search.placeholder = 'Escribe el nombre o DNI del paciente'; search.required = required;
    const label = document.querySelector(`label[for="${select.id}"]`);
    if (label) label.htmlFor = search.id;
    else search.setAttribute('aria-label', 'Buscar paciente por nombre o DNI');
    search.setAttribute('aria-describedby', select.getAttribute('aria-describedby') || '');
    if (select.hasAttribute('aria-invalid')) search.setAttribute('aria-invalid', select.getAttribute('aria-invalid'));
    const status = document.createElement('p'); status.className = 'field-hint'; status.setAttribute('role', 'status');
    const results = document.createElement('div'); results.className = 'patient-picker-results'; results.id = select.id + '-results';
    results.setAttribute('role', 'group'); results.setAttribute('aria-label', 'Pacientes encontrados');
    search.setAttribute('aria-controls', results.id);
    const clear = document.createElement('button'); clear.type = 'button'; clear.className = 'button secondary compact'; clear.textContent = 'Cambiar paciente';
    let selected = options.find(option => option.value === select.value);
    const sync = () => {
      search.value = selected?.label || '';
      clear.hidden = !selected;
      status.textContent = selected ? 'Paciente seleccionado. Verifica su DNI antes de guardar.' : 'Escribe para buscar y elige una ficha de los resultados.';
      search.setCustomValidity(required && !selected ? 'Busca y selecciona un paciente registrado.' : '');
      results.hidden = true;
    };
    const choose = option => {
      selected = option; select.value = option.value;
      select.dispatchEvent(new Event('change', {bubbles: true}));
      sync(); search.focus();
    };
    const render = () => {
      const words = normal(selected ? '' : search.value).trim().split(/\s+/).filter(Boolean);
      const matches = options.filter(option => words.every(word => normal(option.label).includes(word)));
      results.replaceChildren(); results.hidden = false;
      for (const option of matches.slice(0, 20)) {
        const button = document.createElement('button'); button.type = 'button'; button.className = 'patient-result';
        button.textContent = option.label;
        button.addEventListener('click', () => choose(option));
        results.append(button);
      }
      status.textContent = matches.length ? `${matches.length} coincidencias${matches.length > 20 ? ' · se muestran 20; precisa la búsqueda' : ''}. Selecciona una ficha.` : 'Sin coincidencias. Prueba otro nombre o DNI. Si es nuevo, registra primero al paciente.';
    };
    search.addEventListener('input', () => {
      selected = null; select.value = ''; clear.hidden = true;
      search.setCustomValidity(required || search.value ? 'Selecciona una ficha de los resultados o limpia la búsqueda opcional.' : '');
      select.dispatchEvent(new Event('change', {bubbles: true})); render();
    });
    search.addEventListener('focus', () => { if (!selected) render(); });
    clear.addEventListener('click', () => { selected = null; select.value = ''; sync(); select.dispatchEvent(new Event('change', {bubbles: true})); search.focus(); render(); });
    container.addEventListener('keydown', event => {
      if (event.key === 'Escape') { search.focus(); results.hidden = true; }
      if (['ArrowDown', 'ArrowUp'].includes(event.key)) {
        event.preventDefault(); if (results.hidden) render();
        const buttons = [...results.querySelectorAll('button')], index = buttons.indexOf(document.activeElement);
        const next = index < 0 ? (event.key === 'ArrowDown' ? 0 : buttons.length - 1) : (index + (event.key === 'ArrowDown' ? 1 : -1) + buttons.length) % buttons.length;
        buttons[next]?.focus();
      }
      if (event.key === 'Enter' && event.target === search && !results.hidden) { event.preventDefault(); results.querySelector('button')?.focus(); }
    });
    // Keep the inline results stable while moving to another form control.
    // Collapsing on mousedown shifts that control before mouseup and loses clicks.
    // Choosing a patient or Escape closes the results explicitly.
    select.addEventListener('invalid', event => { event.preventDefault(); search.focus(); });
    container.append(search, clear, status, results);
    select.hidden = true; select.required = false;
    sync();
  });
})();
