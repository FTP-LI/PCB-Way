// 本地完整资料库使用随工程归档的文件，公开副本使用页面中的发布方链接。
(() => {
  const script = document.currentScript;
  function showSheet(event) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    const link = event.currentTarget;
    const dialog = document.createElement("dialog");
    if (!dialog.showModal) return;
    event.preventDefault();
    dialog.style.cssText = "padding:0;width:96vw;max-width:1500px;border:1px solid #adbdc7;background:white;color:#16364e";
    dialog.innerHTML = `<div style="display:flex;gap:.6rem;align-items:center;flex-wrap:wrap;padding:.7rem;font:15px/1.5 system-ui">
      <strong style="margin-right:auto"></strong><a target="_blank" rel="noopener">打开原件</a>
      <button type="button">放大</button><button type="button">缩小</button><button type="button">关闭</button>
      </div><div style="height:72vh;overflow:auto;overscroll-behavior:contain;background:#edf1f4"><img style="display:block;margin:auto;width:100%;max-width:none;height:auto"></div>`;
    const title = link.textContent.trim() || link.querySelector("img")?.alt || "原图";
    dialog.setAttribute("aria-label", title);
    dialog.querySelector("strong").textContent = title;
    dialog.querySelector("a").href = link.href;
    const img = dialog.querySelector("img");
    img.alt = title;
    img.onerror = () => img.replaceWith("预览图未加载，请选择“打开原件”。");
    img.src = link.dataset.sheetPreview;
    let scale = 1;
    const [plus, minus, close] = dialog.querySelectorAll("button");
    function zoom(factor) {
      const pane = img.parentElement;
      if (!pane) return;
      const x = (pane.scrollLeft + pane.clientWidth / 2) / scale;
      const y = (pane.scrollTop + pane.clientHeight / 2) / scale;
      scale = Math.max(1, Math.min(10, scale * factor));
      img.style.width = scale * 100 + "%";
      pane.scrollTo(x * scale - pane.clientWidth / 2, y * scale - pane.clientHeight / 2);
      minus.disabled = scale <= 1;
      plus.disabled = scale >= 10;
    }
    minus.disabled = true;
    plus.onclick = () => zoom(1.6);
    minus.onclick = () => zoom(1 / 1.6);
    close.onclick = () => dialog.close();
    dialog.onclose = () => dialog.remove();
    document.body.append(dialog);
    dialog.showModal();
    close.focus();
  }
  for (const link of document.querySelectorAll("a[data-figure-preview]")) {
    link.dataset.sheetPreview = link.href;
    link.setAttribute("aria-haspopup", "dialog");
    link.addEventListener("click", showSheet);
  }
  if (location.protocol !== "file:") return;
  const probe = new Image();
  probe.onload = () => {
    for (const element of document.querySelectorAll('[data-local-original]')) {
      const attribute = ({ IMG: 'src', OBJECT: 'data', A: 'href' })[element.tagName];
      if (!attribute) continue;
      element.setAttribute(attribute, element.dataset.localOriginal);
      if (element.tagName === "A" && element.dataset.sheetPreview) {
        element.setAttribute("aria-haspopup", "dialog");
        element.addEventListener("click", showSheet);
      }
      if (element.hasAttribute('data-local-label')) element.textContent = element.dataset.localLabel;
    }
  };
  probe.src = new URL(script.dataset.marker, document.baseURI).href;
})();
