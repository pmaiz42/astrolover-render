(() => {
  function maskCards(host, layerSelector, cardsSelector) {
    const layer = host.querySelector(layerSelector);
    const cards = host.querySelectorAll(cardsSelector);
    function updateMask() {
      const base = layer.getBoundingClientRect();
      if (!base.width || !base.height) return;
      const body = Array.from(cards, card => {
        const r = card.getBoundingClientRect();
        const radius = parseFloat(getComputedStyle(card).borderTopLeftRadius);
        return `<rect x="${r.left-base.left}" y="${r.top-base.top}" width="${r.width}" height="${r.height}" rx="${radius}"/>`;
      }).join('');
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${base.width}" height="${base.height}">${body}</svg>`;
      layer.style.maskImage = `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;
      layer.style.maskSize = '100% 100%';
      layer.style.maskRepeat = 'no-repeat';
      if (layer.matches('.solar-photo-layer')) {
        // Centre lumineux mesuré sur le JPEG natif de 1200 × 1600.
        const slot = host.querySelector('.recommendation-card').getBoundingClientRect();
        const zoom = parseFloat(getComputedStyle(layer).getPropertyValue('--solar-bg-zoom'));
        const scale = base.width * zoom / 1200;
        const targetY = slot.top - base.top + slot.height / 3;
        layer.style.setProperty('--solar-x', `calc(var(--solar-bg-pos-x) * ${Math.min(1, base.width / 930)})`);
        layer.style.setProperty('--solar-y', `${targetY - 1023.5 * scale}px`);
        layer.style.visibility = 'visible';
      }
    }
    updateMask();
    if ('ResizeObserver' in window) {
      const observer = new ResizeObserver(updateMask);
      observer.observe(layer);
      cards.forEach(card => observer.observe(card));
    } else {
      window.addEventListener('resize', updateMask);
    }
  }
  maskCards(document.querySelector('.panel'), '.solar-photo-layer',
    '.selection-card, .recommendation-card, .search-card, .forecast-section');
  maskCards(document.querySelector('.content-space'), '.moon-photo-layer', '.calendar, .sky-card');
})();
