// SmartSheti AI — Main JavaScript

document.addEventListener('DOMContentLoaded', function () {

  // Hide loader
  const loader = document.getElementById('loader');
  if (loader) {
    setTimeout(function () {
      loader.classList.add('hide');
    }, 800);
  }

  // Scroll fade-up animation
  const fadeEls = document.querySelectorAll('.fade-up');
  if (fadeEls.length > 0) {
    const observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add('in-view');
        }
      });
    }, { threshold: 0.12 });
    fadeEls.forEach(function (el) { observer.observe(el); });
  }

  // Auto-dismiss flash messages after 4 seconds
  document.querySelectorAll('.flash').forEach(function (el) {
    setTimeout(function () { el.style.opacity = '0'; }, 4000);
    setTimeout(function () { el.remove(); }, 4500);
  });

  // Typing animation on hero section
  const typedEl = document.getElementById('typed');
  if (typedEl) {
    const words = ['Rice', 'Wheat', 'Maize', 'Cotton', 'Sugarcane', 'Soybean'];
    let i = 0, charIdx = 0, deleting = false;

    function type() {
      const word = words[i];
      if (deleting) {
        typedEl.textContent = word.slice(0, charIdx--);
      } else {
        typedEl.textContent = word.slice(0, charIdx++);
      }
      if (!deleting && charIdx > word.length) {
        deleting = true;
        setTimeout(type, 1200);
        return;
      }
      if (deleting && charIdx < 0) {
        deleting = false;
        i = (i + 1) % words.length;
      }
      setTimeout(type, deleting ? 60 : 110);
    }
    type();
  }

  // Counter animation for stats (targets [data-count] directly,
  // so it does not depend on a .stats-strip wrapper existing)
  function animateCounter(el) {
    const target = parseInt(el.dataset.count, 10);
    if (isNaN(target)) return;
    const suffix = el.dataset.suffix || '';
    let current = 0;
    const step = Math.max(1, Math.ceil(target / 60));
    const interval = setInterval(function () {
      current = Math.min(current + step, target);
      el.textContent = current.toLocaleString() + suffix;
      if (current >= target) clearInterval(interval);
    }, 30);
  }

  const counterEls = document.querySelectorAll('[data-count]');
  if (counterEls.length > 0) {
    const counterObserver = new IntersectionObserver(function (entries, obs) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          animateCounter(entry.target);
          obs.unobserve(entry.target); // run only once
        }
      });
    }, { threshold: 0.1 });
    counterEls.forEach(function (el) { counterObserver.observe(el); });
  }

  // Progress bar animation
  document.querySelectorAll('.progress-bar .fill').forEach(function (bar) {
    const width = bar.dataset.width || '0';
    setTimeout(function () {
      bar.style.width = width + '%';
    }, 400);
  });

  // Confidence bar on recommendation result page
  const confBar = document.getElementById('conf-bar');
  if (confBar) {
    const val = confBar.dataset.confidence || 0;
    setTimeout(function () {
      confBar.style.width = val + '%';
    }, 600);
  }

  // How It Works modal: close on overlay click
  const overlay = document.getElementById('howItWorksModal');
  if (overlay) {
    overlay.addEventListener('click', function (e) {
      if (e.target === this) closeHowItWorksModal();
    });
  }

  // Close modal with Escape key
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeHowItWorksModal();
  });
});

function openHowItWorksModal() {
  const modal = document.getElementById('howItWorksModal');
  if (!modal) return;
  modal.classList.add('active');
  document.body.style.overflow = 'hidden';
}

function closeHowItWorksModal() {
  const modal = document.getElementById('howItWorksModal');
  if (!modal) return;
  modal.classList.remove('active');
  document.body.style.overflow = '';
  const video = document.getElementById('howItWorksVideo');
  if (video) {
    video.pause();
    video.currentTime = 0;
  }
}