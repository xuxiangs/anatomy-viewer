AV.module('layout', function (Layout) {
  'use strict';
  Layout.place = place;
  function place(all, o) {
    var W = o.W, H = o.H, cx = o.cx, box = o.box, TOPL = o.topL, TOPR = o.topR, chw = o.chw;
    var items = all.filter(function (i) { return !(box && i.x > box.l - 4 && i.y > box.t - 4); });
    var per = Math.max(4, Math.floor((H - 12 - TOPR) / 20));
    var L = items.filter(function (i) { return i.x < cx; }), R = items.filter(function (i) { return i.x >= cx; });
    function trim(arr) { arr.sort(function (a, b) { return a.rank - b.rank; }); return arr.slice(0, per); }
    L = trim(L); R = trim(R);
    var minL = Math.min.apply(null, L.map(function (i) { return i.x; }).concat([cx])), maxR = Math.max.apply(null, R.map(function (i) { return i.x; }).concat([cx]));
    var lw = function (arr) { return arr.reduce(function (m, i) { return Math.max(m, 12 + chw * i.len); }, 0); };
    var wl = Math.min(W * (W < 520 ? 0.46 : 0.36), lw(L)), wr = Math.min(W * (W < 520 ? 0.46 : 0.36), lw(R));
    var colL = Math.max(Math.min(minL - 28, cx - 40), Math.min(wl + 6, cx - 20)), colR = Math.min(Math.max(maxR + 28, cx + 40), Math.max(W - wr - 6, cx + 20));
    function stack(arr, top, bot) {
      var room = Math.max(0, Math.floor((bot - top) / 20) + 1);
      if (arr.length > room) arr.length = room;
      arr.sort(function (a, b) { return a.y - b.y; });
      for (var i = 0; i < arr.length; i++) { arr[i].ly = Math.max(arr[i].y, i ? arr[i - 1].ly + 20 : top); }
      for (var j = arr.length - 1; j >= 0; j--) { arr[j].ly = Math.min(arr[j].ly, j < arr.length - 1 ? arr[j + 1].ly - 20 : bot); }
    }
    var botL = H - 12, botR = H - 12;
    if (box && colR + wr > box.l - 6) botR = Math.min(botR, box.t - 12);
    if (box && colL > box.l - 6) botL = Math.min(botL, box.t - 12);
    stack(L, TOPL, botL); stack(R, TOPR, botR);
    return { L: L, R: R, colL: colL, colR: colR };
  }
});
