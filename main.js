// שמירת snapshot לתחושה “מידית”
try {
  if (Array.isArray(window.__MOVIES__) && window.__MOVIES__.length) {
    localStorage.setItem('last_now_playing', JSON.stringify({ ts: Date.now(), movies: window.__MOVIES__ }));
  }
} catch(e){}

// Fade-in ללייזי
const lazyImgs = document.querySelectorAll('img[loading="lazy"]');
if ('IntersectionObserver' in window && lazyImgs.length) {
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      const img = e.target;
      img.style.opacity = '0';
      img.onload = () => { img.style.transition = 'opacity .25s'; img.style.opacity = '1'; };
      io.unobserve(img);
    });
  }, { rootMargin: '160px' });
  lazyImgs.forEach(i => io.observe(i));
} 