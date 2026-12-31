(() => {
  'use strict';
  document.querySelectorAll('[data-hours-calculator]').forEach(root => {
    const form = root.querySelector('form');
    const status = root.querySelector('[data-hours-status]');
    const panel = root.querySelector('[data-hours-result]');
    const fallback = root.querySelector('[data-hours-fallback]');
    const confirmed = form.elements.confirmed;
    let timer, version = 0, controller;
    if (!window.fetch || !window.AbortController) return;
    fallback.hidden = true;
    confirmed.required = false;
    const money = value => Number(value).toLocaleString('pt-BR', {style:'currency',currency:'BRL'});
    const show = result => {
      const values = {duration: result.hours + 'h' + String(result.remaining_minutes).padStart(2,'0') + 'min'};
      for (const key of ['expected','paid','difference','hourly']) values[key] = money(result[key]);
      for (const [key,value] of Object.entries(values)) root.querySelector('[data-hours-value="'+key+'"]').textContent = value;
      panel.hidden = false;
    };
    const schedule = () => {
      clearTimeout(timer);
      if (controller) controller.abort();
      const token = ++version;
      panel.hidden = true;
      status.textContent = '';
      if (!form.elements.weekly.value.trim() || !form.elements.paid.value.trim()) {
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
          status.textContent = payload.error || '';
          if (payload.result) show(payload.result);
        } catch (error) {
          if (token !== version || error.name === 'AbortError') return;
          status.textContent = 'Não foi possível calcular automaticamente. Tente novamente ou use o botão abaixo.';
          fallback.hidden = false;
          confirmed.required = true;
        }
      }, 300);
    };
    form.addEventListener('input', event => {
      if (event.target.name === 'weekly' || event.target.name === 'paid') schedule();
    });
    form.addEventListener('submit', event => {
      if (!fallback.hidden) return;
      event.preventDefault();
      schedule();
    });
    if (panel.hidden) schedule();
  });
})();
