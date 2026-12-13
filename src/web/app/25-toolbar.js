AV.module('toolbar', function () {
  'use strict';
  var $ = AV.$, bar = $('tools'), more = $('tools-more');
  function setOpen(open) {
    more.setAttribute('aria-expanded', String(open));
    bar.classList.toggle('open', open);
  }
  more.onclick = function () { setOpen(more.getAttribute('aria-expanded') !== 'true'); };
});
