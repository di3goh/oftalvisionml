(() => {
  'use strict';
  const editor = document.querySelector('[data-annotation-editor]');
  if (!editor) return;
  const canvas = editor.querySelector('[data-annotation-canvas]'), image = editor.querySelector('[data-annotation-image]');
  const context = canvas.getContext('2d');
  const form = editor.querySelector('[data-annotation-form]'), input = form.querySelector('[name="shapes"]');
  const status = editor.querySelector('[data-annotation-status]');
  let shapes = JSON.parse(document.getElementById('annotation-shapes').textContent), tool = 'pen', active = null, dirty = false;
  const drawShape = shape => {
    const points = shape.points.map(([x, y]) => [x * canvas.width, y * canvas.height]);
    if (!points.length) return;
    context.strokeStyle = shape.color; context.fillStyle = shape.color; context.lineWidth = Math.max(2, canvas.width / 300); context.lineCap = 'round';
    const [x, y] = points[0], [x2, y2] = points.at(-1);
    context.beginPath();
    if (shape.type === 'pen') {context.moveTo(x, y); points.slice(1).forEach(([px, py]) => context.lineTo(px, py)); if (points.length === 1) context.lineTo(x + 1, y + 1); context.stroke();}
    else if (shape.type === 'rect') context.strokeRect(x, y, x2 - x, y2 - y);
    else if (shape.type === 'ellipse') {context.ellipse((x + x2) / 2, (y + y2) / 2, Math.abs(x2 - x) / 2, Math.abs(y2 - y) / 2, 0, 0, 2 * Math.PI); context.stroke();}
    else {context.font = Math.max(14, canvas.width / 45) + 'px sans-serif'; context.fillText(shape.text, x, y);}
  };
  const render = () => {context.clearRect(0, 0, canvas.width, canvas.height); shapes.forEach(drawShape); if (active) drawShape(active);};
  const resize = () => {canvas.width = Math.min(image.naturalWidth, 1600); canvas.height = Math.round(canvas.width * image.naturalHeight / image.naturalWidth); render();};
  image.addEventListener('load', resize); if (image.complete && image.naturalWidth) resize();
  image.addEventListener('error', () => {status.textContent = 'No se pudo cargar la imagen. Recarga la página antes de anotar.';});
  const point = event => {const rect = canvas.getBoundingClientRect(); return [Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)), Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height))];};
  const finish = () => {if (!active) return; shapes.push(active); active = null; dirty = true; status.textContent = 'Cambios pendientes de guardar.'; render();};
  if (!editor.dataset.readonly) {
    editor.querySelectorAll('[data-tool]').forEach(button => button.addEventListener('click', () => {tool = button.dataset.tool; editor.querySelectorAll('[data-tool]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));}));
    canvas.addEventListener('pointerdown', event => {
      if (!event.isPrimary || active) return;
      if (!image.naturalWidth || shapes.length >= 200) {status.textContent = 'Se permiten hasta 200 marcas por versión.'; return;}
      const text = editor.querySelector('[data-annotation-text]').value.trim();
      if (tool === 'text' && !text) {status.textContent = 'Escribe el texto que quieres colocar en la imagen.'; return;}
      canvas.setPointerCapture(event.pointerId);
      active = {type: tool, color: editor.querySelector('[data-annotation-color]').value, points: [point(event)], text: tool === 'text' ? text : ''};
      if (tool === 'text') finish(); else render();
    });
    canvas.addEventListener('pointermove', event => {if (!active) return; if (tool === 'pen') {if (active.points.length < 2000) active.points.push(point(event));} else active.points[1] = point(event); render();});
    canvas.addEventListener('pointerup', finish); canvas.addEventListener('pointercancel', finish);
    editor.querySelector('[data-annotation-undo]').addEventListener('click', () => {shapes.pop(); dirty = true; status.textContent = 'Cambios pendientes de guardar.'; render();});
    form.querySelector('[name="note"]').addEventListener('input', () => {dirty = true;});
    form.addEventListener('submit', event => {
      input.value = JSON.stringify(shapes);
      if (input.value.length > 250000) {event.preventDefault(); status.textContent = 'La capa tiene demasiados trazos. Deshaz algunos antes de guardar.'; return;}
      dirty = false;
    });
    window.addEventListener('beforeunload', event => {if (dirty) {event.preventDefault(); event.returnValue = '';}});
  }
})();
