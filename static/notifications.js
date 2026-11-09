(() => {
  const panel = document.querySelector('[data-print-notifications]');
  if (!panel) return;
  const trigger = panel.querySelector('summary');
  const badge = panel.querySelector('[data-notification-count]');
  const list = panel.querySelector('[data-notification-list]');
  const status = panel.querySelector('[data-notification-status]');
  let busy = false;
  async function refresh() {
    if (busy || document.hidden) return;
    busy = true;
    try {
      const response = await fetch(panel.dataset.url, {headers: {'Accept':'application/json'}, cache:'no-store'});
      if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error();
      const data = await response.json();
      badge.hidden = data.count === 0;
      badge.textContent = data.count > 99 ? '99+' : data.count;
      trigger.setAttribute('aria-label', `Impresiones: ${data.count} documentos pendientes o con error`);
      list.replaceChildren();
      for (const item of data.items) {
        const link = document.createElement('a');
        link.href = item.url;
        const title = document.createElement('strong');
        title.textContent = item.title;
        const info = document.createElement('span');
        info.textContent = `${item.floor} · ${item.status}`;
        const time = document.createElement('time');
        time.dateTime = item.created_at;
        time.textContent = 'Añadido ' + new Intl.DateTimeFormat('es-PE', {dateStyle:'short',timeStyle:'short'}).format(new Date(item.created_at));
        link.append(title,info,time);
        list.append(link);
      }
      status.textContent = data.count ? `${data.count === 1 ? '1 documento requiere' : data.count + ' documentos requieren'} atención. Mostrando: ${data.items.length}.` : 'No hay documentos pendientes ni con error.';
    } catch (_) {
      status.textContent = 'No se pudo actualizar. Consulta la cola de impresiones.';
    } finally { busy = false; }
  }
  panel.addEventListener('toggle', () => { if (panel.open) refresh(); });
  document.addEventListener('click', event => { if (!panel.contains(event.target)) panel.open = false; });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && panel.open) { panel.open = false; trigger.focus(); } });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  refresh();
  setInterval(refresh, 60000);
})();
