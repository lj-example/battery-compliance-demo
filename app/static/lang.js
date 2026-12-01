(function () {
  "use strict";

  function setLang(lang) {
    var next = lang === "zh" ? "zh" : "en";
    document.documentElement.lang = next;
    var button = document.getElementById("langToggleBtn");
    if (button) {
      button.textContent = next === "en" ? "中文" : "English";
    }
    var titleEn = document.body.getAttribute("data-title-en");
    var titleZh = document.body.getAttribute("data-title-zh");
    if (titleEn && titleZh) {
      document.title = next === "zh" ? titleZh : titleEn;
    }
  }

  var params = new URLSearchParams(window.location.search);
  setLang(params.get("lang") === "zh" ? "zh" : "en");

  document.querySelectorAll("details.card-box").forEach(function (item) {
    var summary = item.querySelector("summary");
    if (!summary) return;
    summary.setAttribute("aria-expanded", item.open ? "true" : "false");
    item.addEventListener("toggle", function () {
      summary.setAttribute("aria-expanded", item.open ? "true" : "false");
    });
  });

  var button = document.getElementById("langToggleBtn");
  if (!button) return;
  button.addEventListener("click", function () {
    var next = document.documentElement.lang === "zh" ? "en" : "zh";
    var url = new URL(window.location.href);
    url.searchParams.set("lang", next);
    window.history.replaceState(null, "", url);
    setLang(next);
  });
})();
