// Day or evening: the system's look until the person presses the switch. The choice stays.
(function () {
  var root = document.documentElement, system = matchMedia("(prefers-color-scheme: dark)"), kept = null;
  try { kept = localStorage.getItem("skiff-look"); } catch (e) {}
  if (kept === "day" || kept === "evening") root.dataset.look = kept;
  function evening() { return root.dataset.look ? root.dataset.look === "evening" : system.matches; }
  document.addEventListener("DOMContentLoaded", function () {
    var button = document.querySelector(".look");
    function show() { button.setAttribute("aria-checked", evening() ? "true" : "false"); }
    button.addEventListener("click", function () {
      root.dataset.look = evening() ? "day" : "evening";
      try { localStorage.setItem("skiff-look", root.dataset.look); } catch (e) {}
      show();
    });
    system.addEventListener("change", show);
    button.hidden = false;
    show();
  });
})();

// The top bar: clear only while there is nothing but sky under it, and on the phone without its Download
// while the hero's own is there. Without this script the bar is solid and has everything.
(function () {
  if (!("IntersectionObserver" in window)) return;
  var root = document.documentElement;
  root.classList.add("top", "greet");
  document.addEventListener("DOMContentLoaded", function () {
// Clear while the whole headline is below the bar, with 8px to spare.
    new IntersectionObserver(function (e) { root.classList.toggle("top", e[e.length - 1].intersectionRatio > .97); },
      { rootMargin: "-72px 0px 0px 0px", threshold: [0, .97, .99] }).observe(document.querySelector("h1"));
    new IntersectionObserver(function (e) {
      e = e[e.length - 1];
      root.classList.toggle("greet", e.isIntersecting || e.boundingClientRect.top > 64);
    }, { rootMargin: "-64px 0px 0px 0px" }).observe(document.querySelector(".get .main"));
  });
})();
