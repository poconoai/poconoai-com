// The poster links directly to the MP4 without JavaScript or when opened in a new tab.
document.querySelectorAll('.edition-intro').forEach(function (card) {
  const cover = card.querySelector('.edition-intro__screen a');
  const problem = card.querySelector('[role="status"]');
  // Keep the floating pilot invitation clear of the play button and controls.
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(function ([entry]) {
      document.body.classList.toggle('edition-screen-visible', entry.isIntersecting);
    });
    observer.observe(cover.parentElement);
  }
  cover.addEventListener('click', function (event) {
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const video = document.createElement('video');
    video.controls = true;
    video.playsInline = true;
    video.poster = cover.querySelector('img').src;
    video.setAttribute('aria-labelledby', card.getAttribute('aria-labelledby'));
    video.addEventListener('error', function () { problem.hidden = false; });
    video.addEventListener('playing', function () { problem.hidden = true; });
    video.src = cover.href;
    cover.replaceWith(video);
    video.play().catch(function (error) {
      if (error.name !== 'AbortError') problem.hidden = false;
    });
    video.focus({preventScroll: true});
    const bounds = video.getBoundingClientRect();
    if (bounds.top < 100 || bounds.bottom > window.innerHeight) {
      video.parentElement.scrollIntoView({block: 'nearest'});
    }
  });
});
