// 本地完整资料库使用随工程归档的文件，公开副本使用页面中的发布方链接。
(() => {
  if (location.protocol !== "file:") return;
  const script = document.currentScript;
  const probe = new Image();
  probe.onload = () => {
    for (const element of document.querySelectorAll('[data-local-original]')) {
      const attribute = ({ IMG: 'src', OBJECT: 'data', A: 'href' })[element.tagName];
      if (!attribute) continue;
      element.setAttribute(attribute, element.dataset.localOriginal);
      if (element.hasAttribute('data-local-label')) element.textContent = element.dataset.localLabel;
    }
  };
  probe.src = new URL(script.dataset.marker, document.baseURI).href;
})();
