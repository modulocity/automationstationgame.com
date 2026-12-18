// Start each silent loop once it comes into view. Leave manual playback alone.
if ('IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      const video = entry.target;
      observer.unobserve(video);
      video.play().catch(() => {
        // The browser may require a tap. Native controls remain available.
      });
    }
  });
  document.querySelectorAll('.gameplay video').forEach(video => observer.observe(video));
}
