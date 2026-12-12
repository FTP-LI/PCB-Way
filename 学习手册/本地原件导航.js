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
    const original = anchor && (anchor.classList.contains("lab-figure") || anchor.href === image.src || /\.pdf$/i.test(anchor.pathname));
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
  const archive = new URL("../资料归档/", script.src);
  const readingCopies = new URL("源码对读/", archive);
  const pending = [];
  function openCode(event) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0 || event.defaultPrevented) return;
    const link = event.currentTarget;
    const modal = document.createElement("dialog");
    if (!modal.showModal) return;
    event.preventDefault();
    const top = link.getBoundingClientRect().top;
    modal.className = "source-reading";
    modal.setAttribute("aria-label", "源码对读");
    modal.innerHTML = '<div class="source-tools"><strong></strong><a target="_blank" rel="noopener">单独打开</a><button type="button">返回正文</button></div><div class="source-layout"><div class="source-note"><b></b><p></p></div><iframe title="指定行与上下文"></iframe></div>';
    const title = link.textContent.trim() || "源码对读";
    const line = link.hash.slice(2).replace("-L", "～");
    const file = decodeURIComponent(link.pathname.split("/").pop()).replace(/\.html$/i,"");
    modal.querySelector("strong").textContent = file + " · 第" + line + "行";
    modal.querySelector("a").href = link.href;
    const note = modal.querySelector(".source-note");
    const context = link.closest("p,li,td,dd,figcaption");
    note.querySelector("b").textContent = title;
    const paragraph = link.dataset.readingNote || context?.innerText.trim();
    note.querySelector("p").textContent = paragraph && paragraph !== title ? paragraph : "高亮处对应正文引用。上下滚动可对照函数入口、条件分支和返回值。";
    const frame = modal.querySelector("iframe");
    frame.src = link.href;
    const close = modal.querySelector("button");
    close.onclick = () => modal.close();
    modal.onclose = () => {
      modal.remove();
      link.focus({preventScroll:true});
      const shift = link.getBoundingClientRect().top - top;
      if (Math.abs(shift) > 1) window.scrollBy({top:shift, behavior:"instant"});
    };
    document.body.append(modal);
    modal.showModal();
    close.focus();
  }
  function enableCode(link, target) {
    link.href = target;
    link.setAttribute("aria-haspopup", "dialog");
    link.dataset.sourceReading = "";
    link.title = "在本页对读源码 · 第" + link.hash.slice(2).replace("-L", "～") + "行";
    link.addEventListener("click",openCode);
  }
  function enableReadingCopies() {
    const css = document.createElement("style");
    css.textContent = [
      ".source-reading{padding:0;width:min(96vw,1480px);height:90dvh;max-width:96vw;max-height:94dvh;background:var(--surface,#fff);color:var(--ink,#193244);border:1px solid var(--line,#a3b4bd);border-radius:8px;font:15px/1.6 system-ui}",
      ".source-reading[open]{display:flex;flex-direction:column}.source-reading::backdrop{background:#081521a8}",
      ".source-reading .source-tools{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem 1rem;padding:.6rem 1rem;border-bottom:1px solid var(--line,#ccd8dc)}",
      ".source-reading .source-tools strong{flex:1 1 15rem;overflow-wrap:anywhere}.source-reading .source-tools a{color:var(--link,#175677)}",
      ".source-reading button{cursor:pointer;font:inherit;padding:.4rem .8rem;border:1px solid var(--line,#9bafb8);border-radius:4px;background:var(--raised,#edf2f6);color:inherit}",
      ".source-reading .source-layout{flex:1;min-height:0;display:grid;grid-template-columns:minmax(14rem,26%) minmax(0,1fr);grid-template-rows:minmax(0,1fr)}",
      ".source-reading .source-note{overflow:auto;overscroll-behavior:contain;padding:1rem;overflow-wrap:anywhere}.source-reading .source-note p{font:inherit;color:inherit;margin:.65rem 0 0;white-space:pre-line}",
      ".source-reading iframe{box-sizing:border-box;display:block;width:100%;height:100%;min-height:0;border:0;background:white}",
      "@media(max-width:760px){.source-reading .source-layout{grid-template-columns:100%;grid-template-rows:auto minmax(0,1fr)}.source-reading .source-note{max-height:17dvh;padding:.6rem .9rem}.source-reading .source-tools strong{flex-basis:100%}.source-reading .source-tools{justify-content:space-between;padding:.45rem .9rem}}"
    ].join("\n");
    document.head.append(css);
    if (!pending.length) return;
    // Older offline archives keep their raw links until the local copies have been built.
    const ready = new Image();
    ready.onload = () => {
      for (const [link, target] of pending) enableCode(link,target);
    };
    ready.src = new URL("就绪.png", readingCopies).href;
  }
  const probe = new Image();
  probe.onload = () => {
    for (const element of document.querySelectorAll('[data-local-original]')) {
      const attribute = ({ IMG: 'src', OBJECT: 'data', A: 'href' })[element.tagName];
      if (!attribute) continue;
      const publicFragment = element.tagName === "A" ? element.hash : "";
      element.setAttribute(attribute, element.dataset.localOriginal);
      // Some vendors publish source as a ZIP. Its line reference lives on the local HTML copy.
      const fragment = publicFragment || (element.tagName === "A" ? element.hash : "");
      const lines = /^#L\d+(?:-L\d+)?$/.test(fragment) && fragment;
      if (lines && element.href.startsWith(archive.href)) {
        if (element.pathname.endsWith(".html") && element.hash === lines) {
          enableCode(element,element.href);
        } else if ((!element.hash || element.hash === lines) && !element.pathname.endsWith(".html")) {
          const original = new URL(element.href);
          original.hash = "";
          const path = original.href.slice(archive.href.length);
          pending.push([element,new URL(path + ".html" + lines, readingCopies).href]);
        }
      }
      if (element.tagName === "A" && element.dataset.sheetPreview) {
        element.setAttribute("aria-haspopup", "dialog");
        element.addEventListener("click", showSheet);
      }
      if (element.hasAttribute('data-local-label')) element.textContent = element.dataset.localLabel;
    }
    enableReadingCopies();
  };
  probe.src = new URL(script.dataset.marker, document.baseURI).href;
})();
