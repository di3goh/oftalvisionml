(() => {
  'use strict';
  const visitForm = document.getElementById('clinical-entry-form') || document.querySelector('[data-document-form]');
  if (visitForm) {
    let dirty = false;
    visitForm.addEventListener('input', () => {dirty = true;});
    visitForm.addEventListener('change', () => {dirty = true;});
    visitForm.addEventListener('submit', () => {dirty = false;});
    window.addEventListener('beforeunload', event => {if (dirty) {event.preventDefault(); event.returnValue = '';}});
  }
  const normal = value => value.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const select = document.getElementById('id_diagnoses');
  if (select) {
    const catalog = JSON.parse(document.getElementById('diagnosis-catalog')?.textContent || '[]');
    const categories = new Map(catalog.map(d => [String(d.id), d.category]));
    const search = document.querySelector('[data-diagnosis-search]');
    const category = document.querySelector('[data-diagnosis-category]');
    const picker = document.querySelector('[data-diagnosis-picker]');
    const chosen = picker.querySelector('[data-diagnosis-chosen]');
    const options = [...select.querySelectorAll('input[type="checkbox"]')];
    const suggestedCodes = new Set(['H52.1', 'H52.2', 'H52.4', 'H11.0', 'H10.1', 'H25.9']);
    const entries = new Map(catalog.map(d => [String(d.id), d]));
    const labels = new Map(options.map(option => [option, normal(option.closest('label').textContent)]));
    const filter = () => {
      const focused = document.activeElement;
      let matches = 0, selected = 0;
      const words = normal(search.value).trim().split(/\s+/).filter(Boolean);
      const initial = !words.length && !category.value;
      for (const option of options) {
        const card = option.closest('div');
        const label = labels.get(option);
        const match = (!initial || suggestedCodes.has(entries.get(option.value)?.code)) && words.every(word => label.includes(word) || (/^[a-z]\d{2}\.?\d*$/.test(word) && label.replace(/\./g, '').includes(word.replace(/\./g, '')))) && (!category.value || categories.get(option.value) === category.value);
        card.hidden = !option.checked && !match;
        const destination = option.checked ? chosen : select;
        if (card.parentElement !== destination) destination.append(card);
        if (option.checked) selected++;
        else if (match) matches++;
      }
      picker.querySelector('[data-diagnosis-selection]').hidden = false;
      picker.querySelector('[data-selection-empty]').hidden = selected > 0;
      picker.querySelector('[data-diagnosis-status]').textContent = initial
        ? `${matches} sugerencias iniciales · ${selected} seleccionados. Busca por código o nombre en todo el catálogo.`
        : `${matches} opciones disponibles · ${selected} seleccionados`;
      picker.querySelector('[data-diagnosis-empty]').hidden = matches > 0;
      picker.querySelector('[data-diagnosis-reset]').hidden = !search.value && !category.value;
      if (options.includes(focused)) focused.focus({preventScroll: true});
    };
    search.addEventListener('input', filter);
    category.addEventListener('change', filter);
    picker.addEventListener('change', event => { if (event.target.name === 'diagnoses') filter(); });
    picker.querySelector('[data-diagnosis-reset]').addEventListener('click', () => { search.value = ''; category.value = ''; filter(); search.focus(); });
    const code = document.getElementById('id_diagnosis_code');
    const description = document.getElementById('id_diagnosis_name');
    let suggested = '', suggestedCategory = '';
    code?.addEventListener('input', () => {
      const diagnosis = catalog.find(item => item.code === code.value.trim().toUpperCase());
      if (diagnosis) {
        description.value = diagnosis.name;
        suggested = diagnosis.name;
        suggestedCategory = diagnosis.category;
        document.getElementById('id_diagnosis_category').value = diagnosis.category;
        description.dispatchEvent(new Event('input', {bubbles: true}));
      } else if (description.value === suggested) {
        description.value = ''; suggested = '';
        const categoryField = document.getElementById('id_diagnosis_category');
        if (categoryField.value === suggestedCategory) categoryField.value = '';
        suggestedCategory = '';
      }
    });
    filter();
  }

  const conditions = document.getElementById('id_conditions');
  if (conditions) {
    const update = () => {
      ['allergies', 'drug_allergies', 'other'].forEach(option => {
        const field = document.getElementById('id_' + (option === 'other' ? 'other_history' : option));
        const box = conditions.querySelector('input[value="' + option + '"]');
        if (field && box) field.closest('.field').hidden = !box.checked && !field.value && !field.closest('.field').querySelector('.field-error');
      });
    };
    conditions.addEventListener('change', update);
    update();
  }

  const birth = document.getElementById('id_birth_date'), age = document.getElementById('id_age');
  if (birth && age) {
    const updateAge = () => {
      age.readOnly = !!birth.value;
      if (!birth.value) return;
      const date = new Date(birth.value + 'T12:00:00'), today = new Date();
      if (Number.isNaN(date.getTime())) return;
      age.value = today.getFullYear() - date.getFullYear() - (today.getMonth() < date.getMonth() || (today.getMonth() === date.getMonth() && today.getDate() < date.getDate()) ? 1 : 0);
    };
    birth.addEventListener('change', updateAge);
    updateAge();
  }

  document.querySelectorAll('[data-signed-decimal]').forEach(input => input.addEventListener('blur', () => {
    const raw = input.value.trim().replace(',', '.');
    if (!raw) return;
    const value = Number(raw);
    if (Number.isFinite(value)) input.value = (value >= 0 ? '+' : '') + value.toFixed(2);
  }));

  document.querySelectorAll('[data-medication-set]').forEach(set => {
    if (set.dataset.readonly) return;
    const total = set.querySelector('[name="medications-TOTAL_FORMS"]');
    const template = set.querySelector('[data-medication-template]');
    const add = set.querySelector('[data-add-medication]');
    const status = set.querySelector('.catalog-status');
    const prepare = row => {
      const searchBox = document.createElement('div');
      searchBox.className = 'medication-search';
      const label = document.createElement('label');
      const input = document.createElement('input');
      input.type = 'search';
      input.id = row.querySelector('[data-medication-name]').id + '-search';
      input.placeholder = 'Buscar marca, composición o nombre';
      input.autocomplete = 'off';
      label.htmlFor = input.id;
      label.textContent = 'Buscar en el catálogo de la clínica';
      const results = document.createElement('div');
      results.className = 'medication-results';
      const message = document.createElement('p');
      message.className = 'field-hint';
      message.setAttribute('aria-live', 'polite');
      searchBox.append(label, input, message, results);
      row.querySelector('.clinical-fields').before(searchBox);
      let timer, controller;
      const fields = ['generic_name', 'brand', 'composition', 'quantity', 'presentation', 'route'];
      const search = async () => {
        controller?.abort();
        const current = new AbortController();
        controller = current;
        message.textContent = 'Buscando medicamentos…';
        try {
          const response = await fetch(set.dataset.catalogUrl + '?q=' + encodeURIComponent(input.value), {signal: current.signal, headers: {'Accept': 'application/json'}});
          if (!response.ok) throw new Error('catalog');
          const choices = (await response.json()).medications;
          if (current.signal.aborted) return;
          results.replaceChildren();
          for (const item of choices) {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'medication-choice';
            const title = document.createElement('strong');
            title.textContent = item.brand || item.generic_name || item.composition;
            const detail = document.createElement('span');
            detail.textContent = [item.generic_name, item.composition, item.quantity, item.presentation, item.route].filter(Boolean).join(' · ');
            button.append(title, detail);
            button.addEventListener('click', () => {
              const conflicts = fields.some(name => { const field = row.querySelector('[name$="-' + name + '"]'); return field.value && field.value !== (item[name] || ''); }); if (conflicts) { message.textContent = 'Esta tarjeta ya contiene datos diferentes. Añade otro medicamento o vacía los campos que quieras reemplazar antes de seleccionar esta opción.'; return; }
              fields.forEach(name => {
                const field = row.querySelector('[name$="-' + name + '"]');

                if (!field.value) field.value = item[name] || '';
              });
              results.replaceChildren();
              message.textContent = 'Medicamento seleccionado. Los datos ausentes quedan vacíos. Completa dosis, frecuencia y duración.';
              row.dispatchEvent(new Event('input', {bubbles: true}));
              row.querySelector('[name$="-dose"]').focus();
            });
            results.append(button);
          }
          message.textContent = choices.length ? choices.length + ' opciones. Selecciona la presentación indicada por el profesional.' : 'Sin coincidencias. Puedes escribir los datos conocidos en los campos siguientes.';
        } catch (error) {
          if (error.name !== 'AbortError') {results.replaceChildren(); message.textContent = 'No se pudo cargar el catálogo. Puedes escribir los datos conocidos.';}
        }
      };
      input.addEventListener('input', () => {controller?.abort(); clearTimeout(timer); timer = setTimeout(search, 250);});
      input.addEventListener('focus', search);
      row.querySelector('[name$="-DELETE"]')?.addEventListener('change', event => {
        row.classList.toggle('medication-deleted', event.target.checked);
        row.querySelectorAll('input:not([type="checkbox"]),textarea,select').forEach(input => {input.required = !event.target.checked && ['dose', 'frequency', 'duration'].some(name => input.name.endsWith('-' + name));});
      });
    };
    set.querySelectorAll('[data-medication-row]').forEach(prepare);
    add?.addEventListener('click', () => {
      const index = Number(total.value);
      if (index >= 12) {status.textContent = 'Puedes registrar hasta 12 medicamentos en una atención.'; return;}
      const holder = document.createElement('div');
      holder.innerHTML = template.innerHTML.replace(/__prefix__/g, String(index));
      const row = holder.firstElementChild;
      set.querySelector('[data-medication-rows]').append(row);
      total.value = String(index + 1);
      prepare(row);
      row.querySelector('input').focus();
      if (index + 1 >= 12) add.disabled = true;
    });
  });

  const start = document.getElementById('id_leave_start'), days = document.getElementById('id_leave_days'), end = document.getElementById('id_leave_end');
  if (start && days && end) {
    const calculate = () => {
      const count = Number(days.value);
      if (!start.value || !Number.isInteger(count) || count < 1) return;
      const date = new Date(start.value + 'T12:00:00');
      date.setDate(date.getDate() + count - 1);
      end.value = [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-');
    };
    start.addEventListener('change', calculate); days.addEventListener('input', calculate);
  }
})();
