(() => {
  const dialog = document.getElementById('ff-document-viewer');
  if (!dialog || typeof dialog.showModal !== 'function') return;
  const frame = document.getElementById('ff-doc-frame');
  const download = document.getElementById('ff-doc-download');
  let trigger = null;
  document.addEventListener('click', event => {
    const link = event.target.closest('a[data-ff-document]');
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const url = new URL(link.href, location.href);
    const file = new URL(link.dataset.ffDownload || link.href, location.href);
    if (url.origin !== location.origin || file.origin !== location.origin) return;
    event.preventDefault();
    trigger = link;
    download.href = file.href;
    frame.src = url.href;
    dialog.showModal();
    document.getElementById('ff-doc-back').focus();
  });
  for (const id of ['ff-doc-back', 'ff-doc-close']) document.getElementById(id).addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    frame.removeAttribute('src');
    download.removeAttribute('href');
    if (trigger) trigger.focus({preventScroll:true});
    trigger = null;
  });
})();
