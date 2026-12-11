// 本地完整资料库使用随工程归档的文件，公开副本使用页面中的发布方链接。
(() => {
  const script = document.currentScript;
  function showSheet(event, source) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    const link = event.currentTarget;
    const dialog = document.createElement("dialog");
    if (!dialog.showModal) return;
    event.preventDefault();
    const readingTop = link.getBoundingClientRect().top;
    const title = source?.alt || link.textContent.trim() || "原图";
    dialog.setAttribute("aria-label", title);
    dialog.className = "diagram-viewer";
    dialog.style.cssText = "padding:0;width:96vw;max-width:1500px;max-height:94dvh;border:1px solid var(--line,#adbdc7);background:var(--surface,white);color:var(--ink,#16364e)";
    dialog.innerHTML = `<div style="display:flex;flex-wrap:wrap;align-items:center;gap:.45rem;padding:.55rem;font:15px/1.5 system-ui">
      <strong style="flex:1 1 17rem;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis"></strong>
      <a target="_blank" rel="noopener" style="color:var(--link,#18527b);margin-right:auto">打开原件</a>
      <button type="button">放大</button><button type="button">缩小</button><button type="button">关闭</button>
      </div><div tabindex="0" aria-label="原图，可滚动查看" style="height:min(74dvh,calc(94dvh - 7rem));overflow:auto;overscroll-behavior:contain;background:#edf1f4;color:#16364e"><img style="display:block;margin:auto;width:100%;max-width:none;height:auto"></div>`;
    const label = dialog.querySelector("strong");
    label.textContent = label.title = title;
    dialog.querySelector("a").href = link.href || source.src;
    const img = dialog.querySelector("img");
    const pane = img.parentElement;
    const [plus, minus, close] = dialog.querySelectorAll("button");
    for (const button of [plus, minus, close]) {
      button.style.cssText = "min-height:40px;padding:0 .6rem;font:inherit;cursor:pointer;border:1px solid var(--line,#adbdc7);border-radius:4px;background:var(--raised,#eef4f8);color:inherit";
    }
    img.alt = title;
    img.onerror = () => {
      plus.disabled = minus.disabled = true;
      img.replaceWith("预览图未加载，请选择“打开原件”。");
    };
    img.src = source?.src || link.dataset.sheetPreview;
    let scale = 1;
    function zoom(factor, x = pane.clientWidth / 2, y = pane.clientHeight / 2) {
      const previous = scale;
      scale = Math.max(1, Math.min(10, scale * factor));
      const left = (pane.scrollLeft + x) * scale / previous - x;
      const top = (pane.scrollTop + y) * scale / previous - y;
      img.style.width = scale * 100 + "%";
      pane.scrollTo(left, top);
      minus.disabled = scale <= 1;
      plus.disabled = scale >= 10;
      img.style.cursor = plus.disabled ? "zoom-out" : "zoom-in";
    }
    img.style.cursor = "zoom-in";
    img.onclick = e => {
      const rect = pane.getBoundingClientRect();
      zoom(scale >= 10 ? 0.1 : 1.6, e.clientX - rect.left, e.clientY - rect.top);
    };
    minus.disabled = true;
    plus.onclick = () => zoom(1.6);
    minus.onclick = () => zoom(1 / 1.6);
    close.onclick = () => dialog.close();
    dialog.onclose = () => {
      dialog.remove();
      link.focus({preventScroll:true});
      // Lazy-loaded plates above the current figure can change the document height.
      const shift = link.getBoundingClientRect().top - readingTop;
      if (Math.abs(shift) > 1) window.scrollBy({top:shift, behavior:"instant"});
    };
    document.body.append(dialog);
    dialog.showModal();
    close.focus();
  }
  // Preserve chapter navigation. Resolve the image at click time for offline copies and board selectors.
  for (const image of document.querySelectorAll("img")) {
    const anchor = image.closest("a[href]");
    const original = anchor && (anchor.href === image.src || /\.pdf$/i.test(anchor.pathname));
    let trigger = anchor;
    if (!original) {
      trigger = document.createElement("button");
      trigger.type = "button";
      trigger.textContent = "放大查看";
      trigger.style.cssText = "font:inherit;font-size:.9rem;padding:.3rem .65rem;margin:.35rem .5rem .35rem 0;border:1px solid var(--line,#adbdc7);border-radius:4px;color:var(--link,#18527b);background:var(--surface,white);cursor:zoom-in";
      const box = anchor || image.closest(".viewport,div[tabindex]") || image;
      box.after(trigger);
      if (!anchor) {
        image.style.cursor = "zoom-in";
        image.addEventListener("click", () => trigger.click());
      }
    }
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.dataset.figurePreview = "";
    trigger.style.cursor = "zoom-in";
    trigger.addEventListener("click", event => showSheet(event, image));
  }
  if (!script.dataset.marker || location.protocol !== "file:") return;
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
