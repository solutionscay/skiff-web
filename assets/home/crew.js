// The crew at work: an order goes down the lines, an agent works, its result comes back. The next order is
// already on its way, so some agents work at any moment: two or three, on the phone one or two. Once in a round
// an agent needs you and gets its answer, and once a task fails and starts again; never both at the same moment.
// It moves only while the section is in view and the tab is open. Moves transform and opacity only.
(function () {
  var art = document.querySelector(".art"), still = matchMedia("(prefers-reduced-motion: reduce)"), narrow = matchMedia("(max-width: 760px)");
  if (!art || !("IntersectionObserver" in window) || !art.animate) return;
  // A round, in seconds. Each agent (Skipper, then terminal): when it starts to work, and until when.
  // `ask` and `fail` are from, to: it needs you, then works on; it failed, then the same task starts again.
  // `begin` is where the first look at the round starts.
  var WIDE = { round: 60, begin: 5, agents: [
    ["3-1", 0, 16.4], ["1-0", 6, 24, { ask: [11, 16] }], ["4-1", 12, 26], ["0-0", 18, 32], ["2-1", 24.3, 42.4],
    ["3-0", 30, 49.2, { fail: [36, 43] }], ["1-1", 35.6, 50], ["4-0", 42, 56], ["0-1", 49.6, 62], ["2-0", 54, 72.4]] };
  var PHONE = { round: 45, begin: 5, agents: [
    ["4-0", 0, 14], ["1-0", 8, 24, { ask: [13, 17.5] }], ["2-0", 13.6, 29], ["3-0", 27, 46, { fail: [32, 38.5] }], ["0-0", 31, 43]] };
  var FADE = 130, LOOP, BEGIN, run = [], seen = false, reader = 0;
  art.querySelectorAll(".term").forEach(function (term) { term.dataset.still = term.getAttribute("aria-label"); });

  /** Keyframes at their times in the loop: [ms, value]. The value before the first and after the last holds. */
  function loop(el, prop, keys, first, more) {
    keys = [[0, keys[0][1]]].concat(keys, [[LOOP, keys[keys.length - 1][1]]]);
    var frames = keys.map(function (k) { var f = { offset: Math.min(1, k[0] / LOOP), easing: k[2] || "linear" }; f[prop] = k[1]; return f; });
    // A negative delay: at the start the loop has run for a while, so the crew is at work.
    run.push(el.animate(frames, Object.assign({ duration: LOOP, iterations: Infinity, delay: first - LOOP - BEGIN }, more)));
  }

  /** One agent's part of the round. Its own clock starts when the order leaves Admiral, so that it works at `from`. */
  function order(svg, name, from, to, more) {
    var phone = svg.classList.contains("phone-art"), pace = phone ? .11 : .24, spots = [], shown = [], lit = {}, amber = {};
    var ask = more && more.ask, fail = more && more.fail, links = [name[0], name], PAUSE = 200;
    function path(link) { return svg.querySelector('.way[data-link="' + link + '"]'); }
    function takes(link) { return Math.max(750, path(link).getTotalLength() / pace); }
    var trip = takes(links[0]) + PAUSE + takes(links[1]), first = from * 1000 - trip;
    function clock(seconds) { return seconds * 1000 - first; }
    /** A dot runs along a link, and the pieces of the line turn as it passes. */
    function leg(link, at, back) {
      var way = path(link), length = way.getTotalLength(), time = takes(link), steps = Math.ceil(length / 5), i, p;
      for (i = 0; i <= steps; i++) {
        p = way.getPointAtLength(length * (back ? 1 - i / steps : i / steps));
        spots.push([at + time * i / steps, "translate(" + p.x.toFixed(2) + "px," + p.y.toFixed(2) + "px)"]);
      }
      shown.push([at, 0], [at + 100, 1], [at + time - 100, 1], [at + time, 0]);
      turn(lit, link, at, time, back, back ? 0 : 1);
      return at + time;
    }
    /** Notes that a line turns on or off, piece by piece, down from Admiral or up to it. */
    function turn(list, link, at, time, up, value) { (list[link] = list[link] || []).push([at, time, up, value]); }
    function down(at) { leg(links[1], leg(links[0], at, false) + PAUSE, false); }
    function up(at) { leg(links[0], leg(links[1], at, true) + PAUSE, true); }

    var start = clock(from), end = clock(to), parts;
    down(0);
    if (ask) {
      parts = [["work", start, clock(ask[0])], ["needs", clock(ask[0]), clock(ask[1])], ["work", clock(ask[1]), end]];
      turn(amber, links[1], parts[1][1], 300, true, 1); turn(amber, links[0], parts[1][1] + 300, 500, true, 1);
      turn(amber, links[0], parts[1][2], 500, false, 0); turn(amber, links[1], parts[1][2] + 500, 300, false, 0);
    } else if (fail) {
      parts = [["work", start, clock(fail[0])], ["failed", clock(fail[0]), clock(fail[1])], ["work", clock(fail[1]), end]];
      turn(lit, links[1], parts[1][1], 300, true, 0); turn(lit, links[0], parts[1][1] + 300, 500, true, 0);
      down(clock(fail[1]) - trip);
    } else parts = [["work", start, end]];
    up(end + 350);

    var dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    dot.setAttribute("r", phone ? 2.8 : 5);
    svg.querySelector(".dots").appendChild(dot);
    loop(dot, "transform", spots, first);
    loop(dot, "opacity", shown, first);
    // Two agents share a Skipper's line, never at once.
    [lit, amber].forEach(function (list) {
      Object.keys(list).forEach(function (link) {
        svg.querySelectorAll('.hot[data-link="' + link + '"]:not(.twin)').forEach(function (piece) {
          var a = +piece.dataset.a, b = +piece.dataset.b, keys = [];
          list[link].forEach(function (t) {
            keys.push([t[0] + t[1] * (t[2] ? 1 - b : a), 1 - t[3]], [t[0] + t[1] * (t[2] ? 1 - a : b), t[3]]);
          });
          if (list === amber) {
            piece = piece.parentNode.appendChild(piece.cloneNode());
            piece.classList.add("ask", "twin");
          }
          loop(piece, "opacity", keys, first, { composite: "add" });
        });
      });
    });

    var term = svg.querySelector('[data-card="' + name + '"]'), t, i;
    loop(term.querySelector(".done"), "opacity", [[start, 1], [start + FADE, 0], [end + FADE, 0], [end + 2 * FADE, 1]], first);
    // The mark of each state, and with needs you and failed the tint of the terminal.
    ["work", "needs", "failed"].forEach(function (state) {
      var keys = [];
      parts.forEach(function (p) { if (p[0] === state) keys.push([p[1] + FADE, 0], [p[1] + 2 * FADE, 1], [p[2], 1], [p[2] + FADE, 0]); });
      if (keys.length) term.querySelectorAll("." + state).forEach(function (el) { loop(el, "opacity", keys, first); });
    });
    // Until it is done the terminal is clear: head, name, lines and cursor. A failed one has no cursor.
    term.querySelectorAll(".q").forEach(function (part) {
      var low = +getComputedStyle(part).getPropertyValue("--low"), keys = [[start, low], [start + 2 * FADE, 1]];
      if (fail && part.classList.contains("caret")) keys.push([parts[1][1], 1], [parts[1][1] + FADE, 0], [parts[1][2], 0], [parts[1][2] + FADE, 1]);
      keys.push([end + FADE, 1], [end + 4 * FADE, low]);
      loop(part, "opacity", keys, first);
    });
    // The boat rocks and the water runs, as in the app.
    var boat = [], water = [], hold = "steps(1, end)";
    for (t = start, i = 0; t < end + FADE; t += 600, i++) boat.push([t, i % 2 ? "rotate(6deg) translateY(-2.4px)" : "rotate(-6deg)", hold]);
    for (t = start, i = 0; t < end + FADE; t += 200, i++) water.push([t, "translateX(" + -2 * (i % 3) + "px)", hold]);
    loop(term.querySelector(".boat"), "transform", boat, first);
    loop(term.querySelector(".water"), "transform", water, first);
    // Output, only while it works: the view scrolls by a line, then the new line comes in from the left. The last lines equal the first, so the loop closes.
    var view = term.querySelector(".view"), row = +view.dataset.row, bars = view.querySelectorAll(".out"), rows = +view.dataset.rows, lines = bars.length - rows, scroll = [], times = [], works = parts.filter(function (p) { return p[0] === "work"; });
    works.forEach(function (p, k) {
      var many = k ? lines - times.length : works.length > 1 ? Math.round(lines * (p[2] - p[1]) / (works[0][2] - works[0][1] + works[1][2] - works[1][1])) : lines;
      for (i = 0; i < many; i++) times.push(p[1] + 500 + i * (p[2] - p[1] - 1200) / many);
    });
    times.forEach(function (t, i) {
      scroll.push([t, "translateY(" + -i * row + "px)"], [t + 140, "translateY(" + -(i + 1) * row + "px)"]);
      loop(bars[i + rows], "transform", [[t + 140, "scaleX(0)", "steps(6, end)"], [t + 640, "scaleX(1)"]], first);
    });
    loop(view.firstElementChild, "transform", scroll, first);
  }

  function clear() {
    run.forEach(function (a) { a.cancel(); });
    run = [];
    art.querySelectorAll(".dots circle, .hot.twin").forEach(function (el) { el.remove(); });
  }

  /** The words for a screen reader, in step with the marks. */
  function say() {
    art.querySelectorAll(".term").forEach(function (term) {
      var on = function (state) { return getComputedStyle(term.querySelector(".mark ." + state)).opacity > .5; };
      var words = term.dataset.name + (on("needs") ? ": needs you" : on("failed") ? ": failed" : on("work") ? ": working" : ": done");
      if (term.getAttribute("aria-label") !== words) term.setAttribute("aria-label", words);
    });
  }

  function go() {
    var move = seen && !document.hidden;
    art.classList.toggle("rest", !move);
    run.forEach(function (a) { if (move) a.play(); else a.pause(); });
    clearInterval(reader);
    if (move && run.length) reader = setInterval(say, 1000);
  }

  function set() {
    clear();
    art.classList.toggle("live", !still.matches);
    if (still.matches) {
      clearInterval(reader);
      art.querySelectorAll(".term").forEach(function (term) { term.setAttribute("aria-label", term.dataset.still); });
      return;
    }
    var svg = art.querySelector(narrow.matches ? ".phone-art" : ".wide-art"), plan = narrow.matches ? PHONE : WIDE;
    LOOP = plan.round * 1000;
    BEGIN = plan.begin * 1000;
    plan.agents.forEach(function (agent) { order.apply(null, [svg].concat(agent)); });
    go();
  }

  new IntersectionObserver(function (entries) { seen = entries[entries.length - 1].isIntersecting; go(); }, { threshold: .3 }).observe(art);
  document.addEventListener("visibilitychange", go);
  still.addEventListener("change", set);
  narrow.addEventListener("change", set);
  set();
})();
