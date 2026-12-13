AV.module('look', function () {
  // ---------- 外观 ----------
  'use strict';
  var Shaders = AV.use('shaders');
  AV.on('step', function (s) { setLook(s.look || userLook); });
  var look = 'real', userLook = 'real';
  function setLook(l) {
    look = l; Shaders.TEX.value = l === 'real' ? 1 : 0; AV.redraw();
    Array.prototype.forEach.call(document.querySelectorAll('[data-look]'), function (b) { b.setAttribute('aria-pressed', String(b.dataset.look === l)); });
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-look]'), function (b) {
    b.onclick = function () { userLook = b.dataset.look; setLook(userLook); };
  });

});
