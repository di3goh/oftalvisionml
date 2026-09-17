(() => {
  const form = document.getElementById('clinical-entry-form');
  const editor = form?.querySelector('[data-clinical-editor]');
  const note = editor?.querySelector('textarea');
  const writePanel = editor?.querySelector('[data-editor-write]');
  const previewPanel = editor?.querySelector('[data-editor-preview]');
  if (!form || !editor || !note || !writePanel || !previewPanel) return;

  function insertFormat(kind) {
    const start = note.selectionStart;
    const end = note.selectionEnd;
    const selected = note.value.slice(start, end);
    let replacement;
    if (kind === 'heading') replacement = `### ${selected || 'Título'}`;
    else if (kind === 'bold') replacement = `**${selected || 'texto'}**`;
    else if (kind === 'italic') replacement = `*${selected || 'texto'}*`;
    else if (kind === 'bullets') replacement = (selected || 'Elemento').split('\n').map(line => `- ${line}`).join('\n');
    else if (kind === 'numbers') replacement = (selected || 'Elemento').split('\n').map((line, index) => `${index + 1}. ${line}`).join('\n');
    else if (kind === 'quote') replacement = (selected || 'Texto').split('\n').map(line => `> ${line}`).join('\n');
    else return;
    if (['heading', 'bullets', 'numbers', 'quote'].includes(kind)) {
      const before = note.value.slice(0, start);
      const after = note.value.slice(end);
      if (before && !before.endsWith('\n\n')) replacement = `${before.endsWith('\n') ? '\n' : '\n\n'}${replacement}`;
      if (after && !after.startsWith('\n\n')) replacement = `${replacement}${after.startsWith('\n') ? '\n' : '\n\n'}`;
    }
    note.setRangeText(replacement, start, end, 'select');
    note.focus();
    note.dispatchEvent(new Event('input', { bubbles: true }));
  }

  editor.querySelectorAll('[data-format]').forEach(button => {
    button.addEventListener('click', () => insertFormat(button.dataset.format));
  });

  let pendingPreview;
  let activeRequest;
  async function showPreview() {
    activeRequest?.abort();
    if (!note.value.trim()) {
      previewPanel.textContent = 'Escribe una nota para ver cómo quedará.';
      return;
    }
    previewPanel.textContent = 'Preparando vista previa…';
    activeRequest = new AbortController();
    try {
      const body = new FormData();
      body.set('reason', note.value);
      const response = await fetch(form.dataset.previewUrl, {
        method: 'POST',
        body,
        credentials: 'same-origin',
        headers: { 'X-CSRFToken': form.querySelector('[name=csrfmiddlewaretoken]').value },
        signal: activeRequest.signal,
      });
      if (!response.ok) throw new Error('Preview unavailable');
      const data = await response.json();
      // The server sanitizes the HTML; never insert raw textarea content here.
      previewPanel.innerHTML = data.html;
    } catch (error) {
      if (error.name !== 'AbortError') previewPanel.textContent = 'No se pudo mostrar la vista previa. Tu nota sigue disponible en Escribir.';
    }
  }

  editor.querySelectorAll('[data-editor-tab]').forEach(button => {
    button.addEventListener('click', () => {
      const preview = button.dataset.editorTab === 'preview';
      writePanel.hidden = preview;
      previewPanel.hidden = !preview;
      editor.querySelectorAll('[data-editor-tab]').forEach(tab => {
        const selected = tab === button;
        tab.classList.toggle('active', selected);
        tab.setAttribute('aria-pressed', String(selected));
      });
      if (preview) showPreview();
      else note.focus();
    });
  });

  note.addEventListener('input', () => {
    if (previewPanel.hidden) return;
    clearTimeout(pendingPreview);
    pendingPreview = setTimeout(showPreview, 350);
  });
})();
