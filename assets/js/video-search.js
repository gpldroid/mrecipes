(function () {
  "use strict";
  var API_KEY = window.MRECIPES_YOUTUBE_API_KEY || "";
  var form = document.getElementById("youtube-video-search-form");
  var input = document.getElementById("youtube-video-query");
  var title = document.getElementById("video-search-title");
  var status = document.getElementById("video-search-status");
  var results = document.getElementById("youtube-video-results");
  var more = document.getElementById("youtube-load-more");
  var params = new URLSearchParams(window.location.search);
  var query = (params.get("q") || "").trim();
  var nextPageToken = "";
  var loading = false;
  if (query) {
    input.value = query;
    title.textContent = "Video results for “" + query + "”";
  } else {
    query = "cooking recipes";
    title.textContent = "Latest cooking videos";
  }

  function setStatus(message) { status.textContent = message; }
  function createVideoCard(item) {
    var card = document.createElement("article");
    card.className = "recipe-card video-recipe-card";
    var media = document.createElement("div");
    media.className = "video-card-media";
    var frame = document.createElement("div");
    frame.className = "video-frame";
    var thumbnail = document.createElement("img");
    thumbnail.src = item.snippet.thumbnails.high && item.snippet.thumbnails.high.url ||
      item.snippet.thumbnails.medium && item.snippet.thumbnails.medium.url ||
      item.snippet.thumbnails.default && item.snippet.thumbnails.default.url || "";
    thumbnail.alt = "Video thumbnail: " + item.snippet.title;
    thumbnail.loading = "lazy";
    thumbnail.decoding = "async";
    var play = document.createElement("button");
    play.type = "button";
    play.className = "video-search-play-button";
    play.textContent = "Play video";
    play.setAttribute("aria-label", "Play " + item.snippet.title + " on MRecipes");
    play.addEventListener("click", function () {
      var player = document.createElement("iframe");
      player.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(item.id.videoId) + "?rel=0";
      player.title = item.snippet.title;
      player.loading = "lazy";
      player.referrerPolicy = "strict-origin-when-cross-origin";
      player.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      player.allowFullscreen = true;
      frame.replaceChildren(player);
    });
    frame.append(thumbnail, play);
    media.appendChild(frame);
    var content = document.createElement("div");
    content.className = "recipe-content";
    var meta = document.createElement("div");
    meta.className = "recipe-meta";
    var badge = document.createElement("span");
    badge.textContent = "YouTube cooking video";
    meta.appendChild(badge);
    var heading = document.createElement("h2");
    heading.textContent = item.snippet.title;
    var credit = document.createElement("p");
    credit.className = "video-credit";
    credit.textContent = "By " + (item.snippet.channelTitle || "YouTube creator");
    var actions = document.createElement("div");
    actions.className = "video-card-actions";
    var watch = document.createElement("span");
    watch.className = "video-watch-link";
    watch.textContent = "Watch on this page";
    actions.appendChild(watch);
    content.append(meta, heading, credit, actions);
    card.append(media, content);
    return card;
  }

  function showNoResults() {
    results.replaceChildren();
    var empty = document.createElement("p");
    empty.className = "video-search-empty";
    empty.textContent = "No videos found for this recipe. Try another search.";
    results.appendChild(empty);
    more.hidden = true;
    setStatus("No videos found. Please try another search.");
  }

  async function loadVideos(append) {
    if (loading) return;
    if (!API_KEY) {
      showNoResults();
      return;
    }
    loading = true;
    more.disabled = true;
    more.textContent = "Loading…";
    setStatus(append ? "Loading more cooking videos…" : "Searching YouTube for the latest cooking videos…");
    try {
      var url = new URL("https://www.googleapis.com/youtube/v3/search");
      url.searchParams.set("part", "snippet");
      url.searchParams.set("type", "video");
      url.searchParams.set("q", query);
      url.searchParams.set("maxResults", "5");
      url.searchParams.set("order", "date");
      url.searchParams.set("safeSearch", "strict");
      url.searchParams.set("videoEmbeddable", "true");
      url.searchParams.set("videoSyndicated", "true");
      url.searchParams.set("key", API_KEY);
      if (append && nextPageToken) url.searchParams.set("pageToken", nextPageToken);
      var response = await fetch(url.toString(), { headers: { "Accept": "application/json" } });
      var data = await response.json();
      if (!response.ok) {
        var apiMessage = data.error && data.error.message ? data.error.message : "YouTube API request failed.";
        throw new Error(apiMessage);
      }
      var items = Array.isArray(data.items) ? data.items : [];
      if (!append) results.replaceChildren();
      items.forEach(function (item) {
        if (item.id && item.id.videoId && /^[A-Za-z0-9_-]{11}$/.test(item.id.videoId) && item.snippet) {
          results.appendChild(createVideoCard(item));
        }
      });
      nextPageToken = data.nextPageToken || "";
      more.hidden = !nextPageToken;
      more.disabled = false;
      more.textContent = "Loading More";
      if (!results.children.length) {
        showNoResults();
      }
      if (results.querySelectorAll(".video-recipe-card").length) {
        setStatus("Showing " + results.querySelectorAll(".video-recipe-card").length + " videos. Select Play video to watch here on MRecipes.");
      }
    } catch (error) {
      console.error("YouTube Data API search failed:", error);
      showNoResults();
    } finally {
      loading = false;
      more.disabled = false;
      if (!more.hidden) more.textContent = "Loading More";
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var nextQuery = input.value.trim();
    if (!nextQuery) return;
    window.location.href = "/video-search.html?q=" + encodeURIComponent(nextQuery);
  });
  more.addEventListener("click", function () { if (nextPageToken) loadVideos(true); });
  loadVideos(false);
})();
