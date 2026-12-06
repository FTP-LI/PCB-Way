const openButton = document.querySelector("[data-n630]");
const message = document.querySelector("#pdf-status");
const viewer = document.querySelector("#n630-view");
const pageLink = document.querySelector("#n630-pdf");
openButton.addEventListener("click", async () => {
  openButton.disabled = true;
  message.textContent = "正在从作者附件读取原图…";
  try {
    const response = await fetch(openButton.dataset.n630, {headers: {Range: "bytes=110-68377"}});
    if (response.status !== 206) {
      await response.body?.cancel();
      throw new Error("附件服务未返回分段数据");
    }
    const pdf = await new Response(response.body.pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer();
    const digest = await crypto.subtle.digest("SHA-256", pdf);
    const hash = Array.from(new Uint8Array(digest), value => value.toString(16).padStart(2, "0")).join("");
    if (hash !== "66c5e0171e121fd1a4a39eadb90241ad8d84cfc979dfd7a279b9a12094fb7ea4") {
      throw new Error("作者附件与已核验的版本不同");
    }
    const url = URL.createObjectURL(new Blob([pdf], {type: "application/pdf"}));
    viewer.data = url + "#page=4";
    pageLink.href = viewer.data;
    viewer.hidden = false;
    pageLink.hidden = false;
    message.textContent = "原理图已核验，共5页。";
    openButton.hidden = true;
  } catch (error) {
    message.textContent = "在线预览未打开。可下载下方作者附件，解压N630原理图.pdf并翻到第4页。";
    openButton.disabled = false;
  }
});
