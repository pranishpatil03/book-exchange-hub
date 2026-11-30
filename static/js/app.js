/* Client-side validation. Server-side rules in Django are the source of truth. */
(function () {
  "use strict";

  // ISBN-10 / ISBN-13 check-digit validation, mirrors books/validators.py
  function isbnProblem(raw) {
    var s = raw.replace(/[\s-]/g, "").toUpperCase();
    var total, i;
    if (/^\d{9}[\dX]$/.test(s)) {
      total = 0;
      for (i = 0; i < 10; i++) total += (10 - i) * (s[i] === "X" ? 10 : parseInt(s[i], 10));
      return total % 11 === 0 ? "" : "The ISBN check digit is wrong.";
    }
    if (/^\d{13}$/.test(s)) {
      total = 0;
      for (i = 0; i < 13; i++) total += parseInt(s[i], 10) * (i % 2 === 0 ? 1 : 3);
      return total % 10 === 0 ? "" : "The ISBN check digit is wrong.";
    }
    return "Enter a 10 or 13 digit ISBN.";
  }

  document.querySelectorAll("input[data-isbn]").forEach(function (el) {
    function check() { el.setCustomValidity(el.value ? isbnProblem(el.value) : ""); }
    el.addEventListener("input", check);
    el.addEventListener("blur", function () { check(); el.reportValidity(); });
    check();
  });

  // Avatar: extension + size check and live preview before upload
  document.querySelectorAll("input[data-avatar]").forEach(function (el) {
    var maxMb = parseFloat(el.dataset.maxMb || "2");
    var allowed = (el.getAttribute("accept") || "").split(",").map(function (x) { return x.trim().replace(".", ""); });
    var preview = document.getElementById("avatar-preview");
    el.addEventListener("change", function () {
      el.setCustomValidity("");
      if (preview) preview.hidden = true;
      var f = el.files && el.files[0];
      if (!f) return;
      var ext = f.name.split(".").pop().toLowerCase();
      if (allowed.indexOf(ext) === -1) {
        el.setCustomValidity("Use a " + allowed.join(", ").toUpperCase() + " image.");
      } else if (f.size > maxMb * 1024 * 1024) {
        el.setCustomValidity("That image is " + (f.size / 1048576).toFixed(1) + " MB. The limit is " + maxMb + " MB.");
      } else if (preview) {
        preview.src = URL.createObjectURL(f);
        preview.hidden = false;
      }
      if (!el.validity.valid) { el.reportValidity(); el.value = ""; }
    });
  });
})();
