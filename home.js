// Draws Indra's net behind the home page hero: jewels at the knots of a
// net, joined by threads. Hovering over (or tapping) a jewel lights its
// threads and the jewels it reflects.
(function () {
    "use strict";
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.querySelector("svg.net");
    if (!svg) {
        return;
    }
    var W = 1200, H = 560, COLS = 15, ROWS = 8;
    var dx = W / (COLS - 1), dy = H / (ROWS - 1);

    // A seeded random generator, so the net looks the same on every visit.
    var seed = 7;
    function rand() {
        seed = (seed * 16807) % 2147483647;
        return (seed - 1) / 2147483646;
    }

    function el(name, attrs) {
        var node = document.createElementNS(NS, name);
        Object.keys(attrs).forEach(function (k) {
            node.setAttribute(k, attrs[k]);
        });
        return node;
    }

    // Knots on a staggered lattice, nudged a little so it looks hand-made.
    var knots = [];
    for (var r = 0; r < ROWS; r++) {
        for (var c = 0; c < COLS; c++) {
            var x = c * dx + (r % 2 ? dx / 2 : 0) + (rand() - .5) * dx * .35;
            var y = r * dy + (rand() - .5) * dy * .35;
            knots.push({x: x, y: y, r: r, c: c, lines: [], peers: []});
        }
    }
    function knot(r, c) {
        if (r < 0 || r >= ROWS || c < 0 || c >= COLS) {
            return null;
        }
        return knots[r * COLS + c];
    }

    var lines = el("g", {});
    var jewels = el("g", {});
    svg.appendChild(lines);
    svg.appendChild(jewels);

    function join(a, b) {
        if (!b) {
            return;
        }
        var line = el("line", {x1: a.x, y1: a.y, x2: b.x, y2: b.y});
        lines.appendChild(line);
        a.lines.push(line);
        b.lines.push(line);
        a.peers.push(b);
        b.peers.push(a);
    }
    knots.forEach(function (k) {
        var shift = k.r % 2 ? 1 : 0;  // odd rows sit half a cell right
        join(k, knot(k.r, k.c + 1));
        join(k, knot(k.r + 1, k.c - 1 + shift));
        join(k, knot(k.r + 1, k.c + shift));
    });

    var lit = [];
    function clear() {
        lit.forEach(function (node) {
            node.classList.remove("lit");
        });
        lit = [];
    }
    function light(node) {
        node.classList.add("lit");
        lit.push(node);
    }

    knots.forEach(function (k) {
        var size = 2.2 + rand() * 2.6;
        var jewel = el("circle", {cx: k.x, cy: k.y, r: size});
        jewel.style.animationDelay = (-rand() * 5).toFixed(2) + "s";
        k.jewel = jewel;
        jewels.appendChild(jewel);
        // a larger invisible target makes small jewels easy to hover
        var target = el("circle", {cx: k.x, cy: k.y, r: dx / 3,
                                   "class": "hit"});
        function show() {
            clear();
            light(k.jewel);
            k.lines.forEach(light);
            k.peers.forEach(function (p) {
                light(p.jewel);
            });
        }
        target.addEventListener("mouseenter", show);
        target.addEventListener("touchstart", show, {passive: true});
        jewels.appendChild(target);
    });
    svg.addEventListener("mouseleave", clear);
}());
