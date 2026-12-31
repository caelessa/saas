(() => {
  'use strict';
  document.querySelectorAll('[data-hours-calculator]').forEach(root => {
    const form = root.querySelector('form');
    const save = root.querySelector('[data-hours-save]');
    const status = root.querySelector('[data-hours-status]');
    const panel = root.querySelector('[data-hours-result]');
    const fallback = root.querySelector('[data-hours-fallback]');
    const confirmed = form.elements.confirmed;
    const weekly = form.elements.weekly;
    const paid = form.elements.paid;
    // Browsers can restore/autofill values without dispatching input events.
    let timer, version = 0, controller, lastValues;
    const valuesKey = () => JSON.stringify([weekly.value.trim(), paid.value.trim()]);
    if (!window.fetch || !window.AbortController) return;
    fallback.hidden = true;
    confirmed.required = false;
    const money = value => Number(value).toLocaleString('pt-BR', {style:'currency',currency:'BRL'});
    const show = (result, saveToken) => {
      const values = {duration: result.hours + 'h' + String(result.remaining_minutes).padStart(2,'0') + 'min'};
      for (const key of ['expected','paid','difference','hourly']) values[key] = money(result[key]);
      for (const [key,value] of Object.entries(values)) root.querySelector('[data-hours-value="'+key+'"]').textContent = value;
      panel.hidden = false;
      if (save) { save.elements.token.value = saveToken || ''; save.hidden = !saveToken; }
    };
    const schedule = (force = false) => {
      const signature = valuesKey();
      if (!force && signature === lastValues) return;
      lastValues = signature;
      clearTimeout(timer);
      if (controller) controller.abort();
      const token = ++version;
      panel.hidden = true;
      if (save) { save.hidden = true; save.elements.token.value = ''; save.elements.confirmed.checked = false; }
      status.textContent = '';
      if (!weekly.value.trim() || !paid.value.trim()) {
        status.textContent = 'Informe o repasse líquido para calcular automaticamente.';
        return;
      }
      status.textContent = 'Calculando…';
      timer = setTimeout(async () => {
        controller = new AbortController();
        try {
          const data = new FormData(form);
          data.set('automatic','1');
          const response = await fetch(form.action, {method:'POST',body:data,signal:controller.signal,credentials:'same-origin'});
          if (!response.ok) throw new Error('Consulta indisponível.');
          const payload = await response.json();
          if (token !== version) return;
          if (signature !== valuesKey()) { schedule(); return; }
          status.textContent = payload.error || '';
          fallback.hidden = true;
          confirmed.required = false;
          if (payload.result) show(payload.result, payload.save_token);
        } catch (error) {
          if (token !== version || error.name === 'AbortError') return;
          status.textContent = 'Não foi possível calcular automaticamente. Tente novamente ou use o botão abaixo.';
          fallback.hidden = false;
          confirmed.required = true;
        }
      }, 300);
    };
    // Direct listeners cover input and change even if another component stops bubbling.
    for (const field of [weekly, paid]) {
      for (const event of ['input', 'change', 'keyup', 'focusout']) {
        field.addEventListener(event, () => schedule());
      }
    }
    window.addEventListener('pageshow', () => schedule());
    document.addEventListener('visibilitychange', () => { if (!document.hidden) schedule(); });
    // Detect silent value restoration. No requests occur unless values change.
    window.setInterval(() => { if (!document.hidden) schedule(); }, 500);
    form.addEventListener('submit', event => {
      if (!fallback.hidden) return;
      event.preventDefault();
      schedule(true);
    });
    if (save) save.addEventListener('submit', event => {
      if (valuesKey() !== lastValues || !save.elements.token.value) { event.preventDefault(); schedule(true); }
    });
    if (panel.hidden) schedule();
    else lastValues = valuesKey();
  });
})();
