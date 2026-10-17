/* Shared, progressively enhanced form guidance. No patient data is persisted. */
(() => {
  'use strict';
  document.getElementById('id_phone_country')?.setAttribute('aria-label', 'Código de país del teléfono');
  document.querySelectorAll('.field').forEach(field => {
    const error = field.querySelector('.field-error');
    const help = field.querySelector('small[id]');
    const controls = field.querySelectorAll('input:not([type=hidden]), select, textarea');
    controls.forEach(control => {
      const descriptions = new Set((control.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean));
      if (help?.id) descriptions.add(help.id);
      if (error?.id) descriptions.add(error.id);
      if (descriptions.size) control.setAttribute('aria-describedby', [...descriptions].join(' '));
      if (error) control.setAttribute('aria-invalid', 'true');
    });
  });
  document.querySelectorAll('.error-jump').forEach(link => {
    link.addEventListener('click', event => {
      const targetId = link.hash.slice(1);
      const target = document.getElementById(targetId) || document.getElementById(targetId + '_0');
      let control = target?.matches('input, select, textarea') ? target : target?.querySelector('input, select, textarea');
      if (control?.matches('select[data-patient-picker]') && control.hidden) control = document.getElementById(control.id + '-search');
      if (control) {
        event.preventDefault();
        control.focus();
        control.scrollIntoView({block: 'center'});
      }
    });
  });
  document.querySelector('[data-error-summary]')?.focus();
  document.querySelectorAll('[data-unsaved-form]').forEach(form => {
    let dirty = false;
    form.addEventListener('input', () => { dirty = true; });
    form.addEventListener('change', () => { dirty = true; });
    form.addEventListener('submit', () => { dirty = false; });
    window.addEventListener('beforeunload', event => {
      if (dirty) { event.preventDefault(); event.returnValue = ''; }
    });
  });
})();
