// Prepare the authenticated PDF first; share on a fresh user gesture (iOS/PWA).
(() => {
  for (const root of document.querySelectorAll('[data-settlement-pdf]')) {
    const link = root.querySelector('a');
    const button = root.querySelector('button');
    const status = root.querySelector('[role="status"]');
    if (!link || !button || !status || !window.fetch || !window.File) continue;
    if (typeof navigator.share !== 'function' || typeof navigator.canShare !== 'function') {
      status.textContent = 'Se o PDF abrir em vez de baixar, use Compartilhar no Safari e escolha Salvar em Arquivos.';
      continue;
    }
    let file = null;
    function reset() {
      file = null;
      button.disabled = false;
      button.textContent = 'Preparar PDF para salvar ou compartilhar';
    }
    button.hidden = false;
    button.addEventListener('click', async () => {
      if (file) {
        // Invoke share synchronously in this click, not after a network request.
        button.disabled = true;
        try {
          await navigator.share({files: [file]});
          status.textContent = '';
          reset();
        } catch (error) {
          button.disabled = false;
          status.textContent = error.name === 'AbortError' ? 'Compartilhamento cancelado. Você pode tentar novamente.' : 'O aparelho não permitiu compartilhar. Abra o PDF e use o menu do Safari.';
        }
        return;
      }
      button.disabled = true;
      status.textContent = 'Preparando demonstrativo…';
      try {
        const response = await fetch(link.href, {credentials: 'same-origin', cache: 'no-store'});
        if (!response.ok || !/^application\/pdf(?:;|$)/i.test(response.headers.get('Content-Type') || '')) throw new Error('PDF indisponível');
        const blob = await response.blob();
        if (!blob.size) throw new Error('PDF vazio');
        const version = response.headers.get('X-Report-Version');
        const filename = /^\d+$/.test(version || '') ? root.dataset.filename.replace(/\.pdf$/, '-v' + version + '.pdf') : root.dataset.filename;
        const prepared = new File([blob], filename, {type: 'application/pdf'});
        if (!navigator.canShare({files: [prepared]})) {
          reset();
          status.textContent = 'O aparelho não permite compartilhar arquivos por este aplicativo. Abra ou baixe o PDF e use o menu Compartilhar do Safari.';
          return;
        }
        file = prepared;
        button.textContent = 'Salvar em Arquivos ou compartilhar';
        status.textContent = 'PDF pronto. Toque no botão e escolha Salvar em Arquivos ou o aplicativo de destino.';
      } catch (_) {
        reset();
        status.textContent = 'Não foi possível preparar o PDF. Confira a conexão e tente novamente, ou abra o demonstrativo pelo link.';
      } finally {
        button.disabled = false;
      }
    });
  }
})();
