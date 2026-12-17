/**
 * Fondo interactivo con símbolos sueltos de PlayStation y Xbox.
 * Deriva lenta por defecto + repulsión suave al paso del mouse y entre partículas.
 */
(function () {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  const canvas = document.createElement('canvas');
  canvas.id = 'bg-symbols';
  canvas.setAttribute('aria-hidden', 'true');
  Object.assign(canvas.style, {
    position: 'fixed',
    inset: '0',
    width: '100vw',
    height: '100vh',
    pointerEvents: 'none',
    zIndex: '0',
  });
  document.body.prepend(canvas);

  const ctx = canvas.getContext('2d');
  let W = 0;
  let H = 0;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);

  function resize() {
    W = window.innerWidth;
    H = window.innerHeight;
    canvas.width = Math.floor(W * dpr);
    canvas.height = Math.floor(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize();
  window.addEventListener('resize', resize);

  const mouse = { x: -9999, y: -9999, vx: 0, vy: 0, active: false };
  window.addEventListener('mousemove', (e) => {
    mouse.vx = e.clientX - mouse.x;
    mouse.vy = e.clientY - mouse.y;
    mouse.x = e.clientX;
    mouse.y = e.clientY;
    mouse.active = true;
  }, { passive: true });
  window.addEventListener('mouseleave', () => { mouse.active = false; });

  // Símbolos PlayStation (△ ○ ✕ □) y Xbox (esfera X, A, B, Y)
  const KINDS = [
    { type: 'tri', color: '52, 211, 153' },    // PlayStation Triángulo verde
    { type: 'cir', color: '255, 107, 74' },    // PlayStation Círculo coral/rojo
    { type: 'cross', color: '96, 165, 250' },  // PlayStation Equis azul
    { type: 'sq', color: '192, 132, 252' },    // PlayStation Cuadrado violeta
    { type: 'xbox', color: '34, 197, 94' },    // Xbox esfera verde
    { type: 'btnA', color: '74, 222, 128' },   // Xbox A
    { type: 'btnB', color: '248, 113, 113' },  // Xbox B
    { type: 'btnY', color: '250, 204, 21' },   // Xbox Y
  ];

  const COUNT = Math.min(54, Math.max(28, Math.floor((window.innerWidth * window.innerHeight) / 26000)));
  const items = Array.from({ length: COUNT }, (_, i) => {
    const spec = KINDS[i % KINDS.length];
    const baseVx = (Math.random() - 0.5) * 0.28;
    const baseVy = (Math.random() - 0.5) * 0.28;
    return {
      ...spec,
      x: Math.random() * W,
      y: Math.random() * H,
      vx: baseVx,
      vy: baseVy,
      baseVx,
      baseVy,
      size: 11 + Math.random() * 11,
      angle: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 0.005,
      boost: 0,
    };
  });

  function drawSymbol(it, alpha) {
    const r = it.size;
    ctx.save();
    ctx.translate(it.x, it.y);
    ctx.rotate(it.angle);
    ctx.strokeStyle = `rgba(${it.color}, ${alpha})`;
    ctx.fillStyle = `rgba(${it.color}, ${alpha})`;
    ctx.lineWidth = 1.9;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    if (it.type === 'tri') {
      ctx.beginPath();
      ctx.moveTo(0, -r * 0.9);
      ctx.lineTo(r * 0.85, r * 0.65);
      ctx.lineTo(-r * 0.85, r * 0.65);
      ctx.closePath();
      ctx.stroke();
    } else if (it.type === 'cir') {
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.78, 0, Math.PI * 2);
      ctx.stroke();
    } else if (it.type === 'cross') {
      const k = r * 0.65;
      ctx.beginPath();
      ctx.moveTo(-k, -k); ctx.lineTo(k, k);
      ctx.moveTo(k, -k); ctx.lineTo(-k, k);
      ctx.stroke();
    } else if (it.type === 'sq') {
      const k = r * 0.7;
      ctx.strokeRect(-k, -k, k * 2, k * 2);
    } else if (it.type === 'xbox') {
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.88, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(-r * 0.5, -r * 0.48);
      ctx.quadraticCurveTo(0, 0, r * 0.5, r * 0.48);
      ctx.moveTo(r * 0.5, -r * 0.48);
      ctx.quadraticCurveTo(0, 0, -r * 0.5, r * 0.48);
      ctx.stroke();
    } else {
      const letter = it.type.slice(3);
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.82, 0, Math.PI * 2);
      ctx.stroke();
      ctx.font = `600 ${Math.round(r * 0.95)}px "Space Grotesk", sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(letter, 0, 1);
    }
    ctx.restore();
  }

  function step() {
    ctx.clearRect(0, 0, W, H);

    for (let i = 0; i < items.length; i++) {
      const a = items[i];

      // Repulsión suave e impulso con el paso del mouse
      if (mouse.active) {
        const dx = a.x - mouse.x;
        const dy = a.y - mouse.y;
        const dist = Math.hypot(dx, dy);
        const radius = 165;
        if (dist > 0 && dist < radius) {
          const force = (1 - dist / radius);
          const nx = dx / dist;
          const ny = dy / dist;
          const speedPush = 0.65 + Math.min(2.2, Math.hypot(mouse.vx, mouse.vy) * 0.04);
          a.vx += nx * force * speedPush;
          a.vy += ny * force * speedPush;
          a.spin += (nx - ny) * force * 0.004;
          a.boost = Math.max(a.boost, force);
        }
      }

      // Colisión suave entre símbolos cercanos (unos empujan a otros)
      for (let j = i + 1; j < items.length; j++) {
        const b = items[j];
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const minDist = a.size + b.size + 14;
        const d = Math.hypot(dx, dy);
        if (d > 0 && d < minDist) {
          const nx = dx / d;
          const ny = dy / d;
          const overlap = (minDist - d) * 0.015;
          a.vx -= nx * overlap;
          a.vy -= ny * overlap;
          b.vx += nx * overlap;
          b.vy += ny * overlap;
        }
      }

      // Retorno suave a velocidad de deriva lenta
      a.vx += (a.baseVx - a.vx) * 0.025;
      a.vy += (a.baseVy - a.vy) * 0.025;
      a.spin *= 0.985;
      if (Math.abs(a.spin) < 0.002) a.spin += (a.baseVx > 0 ? 0.0001 : -0.0001);
      a.boost *= 0.94;

      a.x += a.vx;
      a.y += a.vy;
      a.angle += a.spin;

      // Wrap-around limpio por los bordes
      const pad = 34;
      if (a.x < -pad) a.x = W + pad;
      if (a.x > W + pad) a.x = -pad;
      if (a.y < -pad) a.y = H + pad;
      if (a.y > H + pad) a.y = -pad;

      const alpha = 0.14 + a.boost * 0.34;
      drawSymbol(a, alpha);
    }

    requestAnimationFrame(step);
  }

  requestAnimationFrame(step);
})();
