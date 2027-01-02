// The list and the store map at the top of the page. Items are read and sorted the way the app does it:
// the words come from Grocery/Shared/ProductLookup.swift (scripts/build-site.py puts them in #rules),
// and parse() follows QuickAdd.parse in Parsing.swift.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var RULES = JSON.parse($("rules").textContent);
  var still = matchMedia("(prefers-reduced-motion: reduce)");
  var AISLES = {
    produce: ["Produce", "#248a3d", "M12 21c-4-3-6-7-5-11 2-2 8-2 10 0 1 4-1 8-5 11ZM12 9V3M12 7c-2 0-4-1-4-3M12 7c2 0 4-1 4-3"],
    dairy: ["Dairy & Eggs", "#0068d9", "M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11Z"],
    meat: ["Meat & Seafood", "#d92d23", "M3 12c4-6 10-6 14 0-4 6-10 6-14 0ZM17 12l4-4v8Z"],
    bakery: ["Bakery", "#8a6a43", "M5 10a4 4 0 0 1 3-6h8a4 4 0 0 1 3 6v10H5Z"],
    pantry: ["Pantry", "#c06a00", "M5 3h14v18H5ZM12 3v18M9.5 11v3M14.500 11v3"],
    frozen: ["Frozen", "#0a84b0", "M12 2v20M3.500 7l17 10M20.500 7l-17 10"],
    drinks: ["Drinks", "#5250c4", "M10 2h4v4l2 4v11H8V10l2-4ZM8 13h8"],
    household: ["Household", "#137e90", "M9 14a5 5 0 1 0 .1 0ZM17 5a3 3 0 1 0 .1 0ZM18 14a2 2 0 1 0 .1 0Z"],
    pharmacy: ["Pharmacy", "#d1204a", "M9 3h6v6h6v6h-6v6H9v-6H3V9h6Z"],
    other: ["Other", "#6e6e76", "M5 8h14l1 13H4ZM9 8a3 3 0 0 1 6 0"]
  };
  // The order you walk each store in: along the front, back across the middle, along the far wall.
  var SHOPS = [
    ["produce", "bakery", "meat", "pantry", "drinks", "household", "pharmacy", "frozen", "dairy", "other"],
    ["bakery", "pharmacy", "household", "frozen", "pantry", "drinks", "dairy", "meat", "produce", "other"]
  ];
  var COLS = [80, 210, 340], WALKS = [398, 258, 118], FRONT = 446, SIDES = [15, 145, 275, 405];
  var SPOTS = [[0, 0], [1, 0], [2, 0], [2, 1], [1, 1], [0, 1], [0, 2], [1, 2], [2, 2]].map(function (s) { return [COLS[s[0]], WALKS[s[1]]]; });
  SPOTS.push([210, FRONT]);
  var DOOR = [40, FRONT], TILL = [365, FRONT];
  var START = "milk, 6 bananas, paper towels, chicken thighs, frozen peas, coffee, bread, pasta, eggs";

  var items, shop = 0, sorted = false, at = DOOR, moving = 0;

  function aisleOf(name) {
    var words = name.toLowerCase().split(/[^\p{L}]+/u).filter(Boolean);
    for (var i = 0; i < RULES.length; i++)
      if (words.some(function (w) { return RULES[i][1].some(function (k) { return w.indexOf(k) === 0; }); }))
        return AISLES[RULES[i][0]] ? RULES[i][0] : "other";
    return "other";
  }
  function parse(text) {
    return text.split(/[,;\n]/).map(function (part) {
      var words = part.trim().split(/\s+/), n = 1, m;
      if (words.length > 1 && (m = /^[x×]*(\d{1,2})[x×]*$/i.exec(words[0])) && +m[1]) { n = +m[1]; words.shift(); }
      else if (words.length > 1 && (m = /^[x×](\d{1,2})$/i.exec(words[words.length - 1])) && +m[1]) { n = +m[1]; words.pop(); }
      var name = words.join(" ");
      return name && { name: name[0].toUpperCase() + name.slice(1), n: n, aisle: aisleOf(name), got: false };
    }).filter(Boolean);
  }
  function add(text) {
    parse(text).forEach(function (one) {
      var same = items.filter(function (i) { return i.name.toLowerCase() === one.name.toLowerCase(); })[0];
      if (same) { same.n = same.got ? one.n : Math.min(99, same.n + one.n); same.got = false; } else if (items.length < 30) items.push(one);
    });
  }
  function rank(i) { return SHOPS[shop].indexOf(i.aisle); }
  function inOrder(list) { return list.map(function (i, k) { return [i, k]; }).sort(function (a, b) { return rank(a[0]) - rank(b[0]) || a[1] - b[1]; }).map(function (p) { return p[0]; }); }
  function shown() { return sorted ? inOrder(items) : items; }
  function spot(i) { return SPOTS[rank(i)]; }

  // ---- walking ----
  function leg(a, b) {
    if (a[1] === b[1]) return [b];
    var c = SIDES.reduce(function (best, x) { return Math.abs(a[0] - x) + Math.abs(x - b[0]) < Math.abs(a[0] - best) + Math.abs(best - b[0]) ? x : best; });
    return [[c, a[1]], [c, b[1]], b];
  }
  function route(from, list) {
    var p = [from];
    list.forEach(function (i) { var to = spot(i), last = p[p.length - 1]; if (to !== last) p = p.concat(leg(last, to)); });
    return p.concat(leg(p[p.length - 1], TILL));
  }
  function length(p) { for (var s = 0, i = 1; i < p.length; i++) s += Math.abs(p[i][0] - p[i - 1][0]) + Math.abs(p[i][1] - p[i - 1][1]); return s; }
  function path(p) { return "M" + p.map(function (q) { return q.join(" "); }).join("L"); }

  // ---- drawing ----
  function icon(key) { return '<path d="' + AISLES[key][2] + '" fill="none" stroke="#fff" stroke-width="2.300" stroke-linecap="round" stroke-linejoin="round"/>'; }
  function drawFloor() {
    var need = {};
    items.forEach(function (i) { need[i.aisle] = true; });
    var s = "";
    SHOPS[shop].forEach(function (key, k) {
      if (key === "other") return;
      var x = SPOTS[k][0], y = SPOTS[k][1] - 98;
      s += '<g class="unit' + (need[key] ? " on" : "") + '"><rect x="' + (x - 52) + '" y="' + y + '" width="104" height="72" rx="12"/><rect class="tile" x="' + (x - 13) + '" y="' + (y + 10) + '" width="26" height="26" rx="7" style="fill:' + AISLES[key][1] + '"/><svg x="' + (x - 9) + '" y="' + (y + 14) + '" width="18" height="18" viewBox="0 0 24 24">' + icon(key) + '</svg><text x="' + x + '" y="' + (y + 57) + '">' + AISLES[key][0].replace("&", "&amp;").replace("Meat &amp; Seafood", "Meat &amp; Fish") + "</text></g>";
    });
    s += '<path class="route" id="route"/><g id="stops"></g><text x="' + DOOR[0] + '" y="484">In</text><text x="' + TILL[0] + '" y="484">Checkout</text>';
    s += '<g id="cart"><circle r="19" fill="#2b2a35"/><path d="M-11-8h4l3 11h10l3-8H-5" fill="none" stroke="#fff" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/><circle cx="-2" cy="8" r="2.200" fill="#fff"/><circle cx="5" cy="8" r="2.200" fill="#fff"/></g>';
    $("floor").innerHTML = s;
    place(at);
  }
  function place(p) { $("cart").setAttribute("transform", "translate(" + p[0] + " " + p[1] + ")"); }
  function drawRoute(sweep) {
    var left = shown().filter(function (i) { return !i.got; }), p = route(at, left), line = $("route");
    line.setAttribute("d", path(p));
    $("stops").innerHTML = left.map(spot).filter(function (q, k, all) { return all.indexOf(q) === k; }).map(function (q) { return '<circle class="stop" cx="' + q[0] + '" cy="' + q[1] + '" r="7"/>'; }).join("");
    if (sweep && !still.matches && line.animate) {
      var l = length(p);
      line.animate([{ strokeDasharray: l + " " + l, strokeDashoffset: l }, { strokeDasharray: l + " " + l, strokeDashoffset: 0 }], { duration: 1300, easing: "ease-in-out" });
    }
  }
  function roll(to) {
    var from = at, p = [from].concat(leg(from, to)), total = length(p), id = ++moving;
    at = to;
    if (still.matches || !total) return place(to);
    var began = performance.now(), time = Math.min(900, 250 + total * 1.6);
    requestAnimationFrame(function step(now) {
      if (id !== moving) return;
      var d = Math.max(0, Math.min(1, (now - began) / time)); d = d * d * (3 - 2 * d) * total;
      for (var i = 1; i < p.length; i++) {
        var l = length([p[i - 1], p[i]]);
        if (d <= l || i === p.length - 1) { var k = l ? Math.min(1, d / l) : 1; place([p[i - 1][0] + (p[i][0] - p[i - 1][0]) * k, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * k]); break; }
        d -= l;
      }
      if (now - began < time) requestAnimationFrame(step);
    });
  }
  function drawRows(move) {
    var box = $("rows"), was = new Map(), focus = document.activeElement && document.activeElement.item;
    [].forEach.call(box.querySelectorAll(".row"), function (r) { was.set(r.item, r.getBoundingClientRect().top); });
    box.textContent = "";
    var last;
    shown().forEach(function (i) {
      if (sorted && i.aisle !== last) {
        var h = document.createElement("div");
        h.className = "head";
        h.innerHTML = '<span class="badge" style="background:' + AISLES[i.aisle][1] + '"><svg viewBox="0 0 24 24" aria-hidden="true">' + icon(i.aisle) + "</svg></span>";
        h.append(AISLES[i.aisle][0]);
        box.append(h);
        last = i.aisle;
      }
      var r = document.createElement("button"), name = document.createElement("span");
      r.type = "button"; r.className = "row"; r.item = i;
      r.setAttribute("aria-pressed", i.got);
      r.append(document.createElement("i"), name);
      name.textContent = i.name;
      if (i.n > 1) { var b = document.createElement("b"); b.textContent = "×" + i.n; r.append(b); }
      r.onclick = function () { tap(i); };
      box.append(r);
      if (i === focus) r.focus({ preventScroll: true });
      if (move && !still.matches && was.has(i) && r.animate) r.animate([{ transform: "translateY(" + (was.get(i) - r.getBoundingClientRect().top) + "px)" }, { transform: "none" }], { duration: 650, easing: "cubic-bezier(.3,.9,.3,1)" });
    });
  }
  function saving() {
    var a = length(route(DOOR, items)), b = length(route(DOOR, inOrder(items)));
    return Math.round((1 - b / a) * 100);
  }
  function words() {
    var left = shown().filter(function (i) { return !i.got; }), s = saving();
    $("next").textContent = !items.length ? "Type a few things you need." :
      !sorted ? "Here’s a list the way it comes to you." :
      left.length ? "Next: " + AISLES[left[0].aisle][0] + ". Tap things as you pick them up." : "";
    $("sort").hidden = !items.length;
    $("sort").textContent = sorted ? "Jumble it again" : "Put it in aisle order";
    $("sort").classList.toggle("quiet", sorted);
    if (!items.length) $("walk").textContent = "";
    else if (!sorted) $("walk").textContent = "This is the walk that list sends you on.";
    else if (s > 0) $("walk").innerHTML = "Same list, <strong>" + s + "% less walking</strong> on this map.";
    else $("walk").textContent = "That list was already in order. Nice.";
    var over = items.length > 0 && !left.length;
    $("done").parentNode.classList.toggle("over", over);
    if (over && $("done").hidden) {
      $("saved").textContent = sorted && s > 0 ? "One loop, and nothing left behind. The app does this for every store you shop at, with the aisles in the order you walk them."
        : "That was the long way around. The app puts the list in the order you walk, for every store you shop at.";
      $("done").hidden = false;
      $("praise").focus({ preventScroll: true });
      if (innerWidth < 1024) $("done").scrollIntoView({ block: "end" });
    }
    if (!over) $("done").hidden = true;
    [$("rows"), $("add"), $("sort"), $("next")].forEach(function (e) { e.inert = over; });
  }
  function tap(i) {
    i.got = !i.got;
    if (i.got) roll(items.every(function (x) { return x.got; }) ? TILL : spot(i));
    drawRows(); drawRoute(); words();
  }
  function redraw(move) { drawFloor(); drawRows(move); drawRoute(true); words(); }
  function reset() { moving++; items = parse(START); sorted = false; at = DOOR; redraw(); }

  $("sort").onclick = function () {
    sorted = !sorted; moving++; at = DOOR;
    items.forEach(function (i) { i.got = false; });
    $("rows").scrollTop = 0;
    redraw(true);
  };
  $("again").onclick = function () { reset(); $("sort").focus({ preventScroll: true }); };
  $("add").onsubmit = function (e) { e.preventDefault(); add($("what").value); $("what").value = ""; redraw(true); };
  document.querySelectorAll("[data-shop]").forEach(function (b) {
    b.onclick = function () {
      shop = +b.dataset.shop; moving++; at = DOOR;
      items.forEach(function (i) { i.got = false; });
      document.querySelectorAll("[data-shop]").forEach(function (o) { o.setAttribute("aria-pressed", o === b); });
      redraw(true);
    };
  });
  reset();

  // The button that follows you down the page, whenever no other one is in sight.
  var bar = $("bar");
  if (bar && "IntersectionObserver" in window) {
    var seen = new Set();
    var watch = new IntersectionObserver(function (all) {
      all.forEach(function (e) { e.isIntersecting ? seen.add(e.target) : seen.delete(e.target); });
      bar.classList.toggle("up", !seen.size);
    });
    document.querySelectorAll(".buy, .demo").forEach(function (e) { if (!bar.contains(e)) watch.observe(e); });
  }
})();
