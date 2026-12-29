/* Native window region. Keep coordinates in the case SVG's viewBox, including
   the small transparent margins. Only the exterior metal belongs to the mask. */
(() => {
  'use strict';
  const cache = new Map();
  const scale = 4;

  // Outer paths and their stroke widths from skins.js. The slider, hinge and
  // side switches overlap the body; a convex hull would fill their notches.
  const cases = {
    nokia: [340, 800, (rect) => {
      rect(7, 8, 326, 788, 36, 1.3);
      rect(5.5, 3, 329, 793, 36, 1.2);
      rect(3.6, 47, 5, 134, 2, .9);
      rect(331, 190, 7, 92, 2, 1);
      rect(331, 284, 7, 89, 2, 1);
    }],
    n95: [392, 920, (rect, path) => {
      const cover = 'M46 4H346Q383 4 385 43V654Q384 690 351 691H41Q8 690 7 654V43Q9 4 46 4Z';
      rect(12, 422, 368, 494, 31, 1.6);
      rect(382, 118, 8, 120, 3, 1.2);
      rect(382, 445, 8, 36, 2, 1.1);
      rect(382, 506, 8, 66, 3, 1.2);
      rect(2, 386, 9, 72, 2, 1.2);
      path(cover, 1.9, 4);
      path(cover, 1.6);
    }],
    n96: [388, 948, rect => {
      rect(13, 460, 362, 484, 46, 1.8);
      rect(377, 130, 9, 114, 3, 1.2);
      rect(377, 496, 8, 57, 3, 1.1);
      rect(377, 570, 9, 63, 3, 1.2);
      rect(2, 262, 9, 108, 3, 1);
      rect(7, 4, 374, 711, 61, 1.8);
    }],
    samsung: [320, 826, (rect, path) => {
      const top = 'M50 4H270Q311 4 313 44L315 476V533Q315 573 271 580Q160 598 49 580Q5 573 5 533V476L7 44Q9 4 50 4Z';
      rect(12, 332, 296, 489, 36, 1.5);
      rect(1.8, 181, 7.5, 123, 3, 1);
      rect(311, 338, 7, 62, 2.6, 1);
      path(top, 1.9, 4);
      path(top, 1.5);
    }],
    moto: [344, 910, (rect, path) => {
      path('M13 480Q9 457 27 457L317 457Q335 457 331 480L337 806Q342 881 292 894Q263 906 172 906Q81 906 52 894Q2 881 7 806Z', 1.6);
      rect(5, 540, 7, 88, 2.2, .9);
      rect(332, 537, 7, 53, 2.2, .9);
      path('M14 438L7 88Q6 35 39 18Q70 3 172 3Q274 3 305 18Q338 35 337 88L330 438L290 457H54Z', 1.5);
      path('M13 443C52 436 74 439 120 443L224 443Q276 438 331 443V482Q285 483 231 487Q169 500 113 487Q63 483 13 482Z', 1.4);
      rect(8, 441, 328, 42, 15, 1.6);
      rect(20, 440, 42, 47, 8, 1.2);
      rect(282, 440, 42, 47, 8, 1.2);
    }]
  };

  // Simplify one monotone edge at a time. The tolerance is measured in SVG
  // units, so a long straight side costs two points at any desktop DPI.
  function simplify(edge, first, last, result) {
    const [x, y] = edge[first], [u, v] = edge[last];
    const dx = u - x, dy = v - y;
    let limit = .12 * Math.hypot(dx, dy), split = -1;
    for (let i = first + 1; i < last; ++i) {
      const [px, py] = edge[i];
      const distance = Math.abs((px - x) * dy - (py - y) * dx);
      if (distance > limit) { limit = distance; split = i; }
    }
    if (split >= 0) {
      simplify(edge, first, split, result);
      simplify(edge, split, last, result);
    } else {
      result.push([Math.round(x * 1000) / 1000, y]);
    }
  }

  function trace([width, height, draw]) {
    const w = width * scale, h = height * scale;
    const canvas = document.createElement('canvas');
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext('2d', {willReadFrequently: true});
    ctx.scale(scale, scale);
    ctx.lineJoin = 'round';
    function shape(p, stroke, dy = 0) {
      ctx.translate(0, dy);
      ctx.lineWidth = stroke;
      ctx.fill(p);
      ctx.stroke(p);
      ctx.translate(0, -dy);
    }
    draw((x, y, w, h, radius, stroke) => {
      const p = new Path2D();
      p.roundRect(x, y, w, h, radius);
      shape(p, stroke);
    }, (d, stroke, dy) => shape(new Path2D(d), stroke, dy));

    // Each shell has one solid horizontal span in every occupied row.
    // Recover fractional X from coverage at the edge. Read strips to keep the
    // temporary JS pixel buffer below 1 MiB even on the tallest model.
    const right = [], left = [], points = [];
    for (let top = 0; top < h; top += 128) {
      const rows = Math.min(h - top, 128);
      const data = ctx.getImageData(0, top, w, rows).data;
      for (let row = 0; row < rows; ++row) {
        const start = row * w * 4 + 3;
        let a = 0, b = w - 1;
        while (a < w && !data[start + a * 4]) ++a;
        if (a === w) continue;
        while (!data[start + b * 4]) --b;
        const y = (top + row + .5) / scale;
        left.push([(a + 1 - data[start + a * 4] / 255) / scale, y]);
        right.push([(b + data[start + b * 4] / 255) / scale, y]);
      }
    }
    canvas.width = canvas.height = 0;
    for (const edge of [right, left.reverse()]) {
      simplify(edge, 0, edge.length - 1, points);
      points.push([Math.round(edge.at(-1)[0] * 1000) / 1000, edge.at(-1)[1]]);
    }
    return {width, height, points};
  }

  // Win32 closes the clockwise polygon. Return a copy so callers may scale
  // and round their own point array without corrupting a later resize.
  window.phoneOutline = model => {
    if (!Object.prototype.hasOwnProperty.call(cases, model)) throw new RangeError('Unknown handset');
    if (!cache.has(model)) cache.set(model, trace(cases[model]));
    const {width, height, points} = cache.get(model);
    return {width, height, points: points.map(p => p.slice())};
  };
})();
