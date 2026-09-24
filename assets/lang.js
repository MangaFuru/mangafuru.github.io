/* Language comes from the URL and initial HTML. Never override it with a
   browser preference. Real links still work when JavaScript is disabled. */
(function () {
  "use strict";
  function preserveFragment() {
    document.querySelectorAll("a[data-language-link]").forEach(function (link) {
      const target = new URL(link.href);
      target.hash = window.location.hash;
      link.href = target.href;
    });
  }
  preserveFragment();
  window.addEventListener("hashchange", preserveFragment);
})();
