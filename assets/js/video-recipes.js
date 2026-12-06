(function () {
  "use strict";
  var cards = Array.from(document.querySelectorAll("[data-video-card]"));
  var button = document.querySelector("[data-load-more-videos]");
  var pageSize = 8;
  var visible = pageSize;
  function update() {
    cards.forEach(function (card, index) { card.hidden = index >= visible; });
    if (button) {
      button.hidden = visible >= cards.length;
      button.textContent = "Load More Videos";
    }
    var count = document.querySelector("[data-video-count]");
    if (count) count.textContent = "Showing " + Math.min(visible, cards.length) + " of " + cards.length + " recipes";
  }
  if (button) button.addEventListener("click", function () {
    visible = Math.min(visible + pageSize, cards.length);
    update();
  });
  update();
})();
