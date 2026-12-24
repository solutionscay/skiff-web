// The small terminals: output comes in line by line while an agent works, only in view and only with motion allowed.
(function () {
  var still = matchMedia("(prefers-reduced-motion: reduce)"), MARGIN = [0, 0, 10, 10, 0, 0, 10, 0, 10], WIDTH = [62, 84, 36, 60, 36, 74, 48, 90, 30];
  function line(n) { var i = document.createElement("i"); i.style.marginLeft = MARGIN[n % 9] + "%"; i.style.width = WIDTH[n % 9] + "%"; return i; }
  function step(p) {
    var list = p.querySelector(".pl"), row = list && list.firstElementChild, n = p.n = (p.n || +p.dataset.seed || 0) + 1, add;
    if (!row) return;
    add = list.appendChild(line(n));
    add.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 460, delay: 130, easing: "steps(6, end)", fill: "backwards" });
    list.animate([{ transform: "none" }, { transform: "translateY(" + -row.getBoundingClientRect().height * 2.5 + "px)" }], { duration: 130 }).onfinish = function () { row.remove(); };
  }
  /** Calls `run(true)` when `el` comes into view with motion allowed, else `run(false)`. */
  function inView(el, run, part) {
    var seen = false, on = null;
    function go() { var now = seen && !document.hidden && !still.matches; if (now !== on) run(on = now); }
    new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; go(); }, { threshold: part || .15 }).observe(el);
    document.addEventListener("visibilitychange", go); still.addEventListener("change", go); go();
  }
  // The band: a second copy of each row, which works in step with the first.
  document.querySelectorAll(".track").forEach(function (row) {
    var one = [].slice.call(row.children);
    one.forEach(function (p, i) { p.dataset.key = i; });
    one.forEach(function (p) { var q = row.appendChild(p.cloneNode(true)); q.setAttribute("aria-hidden", "true"); });
    row.classList.add("twice");
  });
  document.querySelectorAll("[data-live]").forEach(function (box) {
    var panes = [].slice.call(box.querySelectorAll(".pane")), timer = 0, t = 0;
    inView(box, function (on) {
      box.classList.toggle("still", !on);
      clearInterval(timer);
      if (on) timer = setInterval(function () {
        t++;
        panes.forEach(function (p, i) { i = +(p.dataset.key || i); if (p.classList.contains("work") && (t + i * 2) % (3 + i % 3) === 0) step(p); });
        // A pane with data-turns goes through its states, each for so many beats: "work 20,need 9,work 12,done 10".
        panes.forEach(function (p) {
          if (!p.dataset.turns) return;
          var turns = p.dataset.turns.split(",").map(function (x) { return x.split(" "); }), all = turns.reduce(function (a, x) { return a + +x[1]; }, 0), at = t % all, k = 0;
          while (at >= +turns[k][1]) at -= +turns[k++][1];
          if (!p.classList.contains(turns[k][0])) {
            p.classList.remove("work", "need", "done"); p.classList.add(turns[k][0]);
            p.querySelector(".sr").textContent = { work: "works", need: "waits for you", done: "is done" }[turns[k][0]];
          }
        });
      }, 420);
    });
  });
  // The window on the Mac. A pointer closes it, the terminals go on, it opens again. Until the visitor takes over.
  document.querySelectorAll("[data-window]").forEach(function (box) {
    var mac = box.querySelector(".mac"), red = box.querySelector(".red"), again = box.querySelector(".again"), says = box.querySelector("[role=status]"), hand = box.querySelector(".hand"), timers = [], mine = false;
    function set(shut) { box.classList.toggle("shut", shut); again.textContent = shut ? "Open it again" : "Close the window"; }
    function stop() { timers.forEach(clearTimeout); timers = []; box.classList.remove("handy", "over", "press"); }
    function after(ms, what) { timers.push(setTimeout(what, ms)); }
    function point(x, y) { hand.style.setProperty("--hx", x.toFixed(1) + "px"); hand.style.setProperty("--hy", y.toFixed(1) + "px"); }
    function press() { mine = true; stop(); set(!box.classList.contains("shut")); says.textContent = box.classList.contains("shut") ? "The window is closed. The agents keep running." : "The window is open."; }
    function round() {
      stop(); set(false); point(mac.offsetWidth * .47, mac.offsetHeight * .62);
      after(1800, function () { box.classList.add("handy"); });
      after(2300, function () { point(red.offsetLeft + 4, red.offsetTop + 4); });
      after(3150, function () { box.classList.add("over"); });
      after(3800, function () { box.classList.add("press"); });
      after(3960, function () { box.classList.remove("press"); set(true); });
      after(4500, function () { box.classList.remove("handy", "over"); });
      after(10200, function () { set(false); });
      after(13000, round);
    }
    red.addEventListener("click", function () { press(); again.focus({ preventScroll: true }); });
    again.addEventListener("click", press);
    inView(mac, function (on) { if (!mine) { stop(); if (on) round(); } }, .5);
  });
})();
