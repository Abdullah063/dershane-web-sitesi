(function () {
  const month = new Date().getMonth();
  if (month > 1 && month < 11) return;

  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  canvas.className = 'kuantum-snow';
  canvas.setAttribute('aria-hidden', 'true');
  document.body.appendChild(canvas);

  const random = (min, max) => min + Math.random() * (max - min);
  const turn = 2 * Math.PI;

  // Paint each crystal once. Six similar arms give it structure, with small
  // differences in length and branching from one crystal to the next.
  function makeCrystal() {
    const sprite = document.createElement('canvas');
    sprite.width = sprite.height = 72;
    const brush = sprite.getContext('2d');
    brush.translate(36, 36);
    const length = random(27, 31);
    const branches = Math.floor(random(2, 5));
    const spread = random(0.5, 0.9);
    brush.beginPath();
    for (let arm = 0; arm < 6; arm++) {
      const tip = length * random(0.89, 1.05);
      brush.moveTo(0, 0);
      brush.lineTo(0, -tip);
      for (let i = 1; i <= branches; i++) {
        const stem = tip * (0.15 + 0.67 * i / (branches + 1));
        const twig = (tip - stem) * random(0.52, 0.73);
        brush.moveTo(-twig * spread, -stem - twig);
        brush.lineTo(0, -stem);
        brush.lineTo(twig * spread, -stem - twig);
      }
      brush.rotate(turn / 6);
    }
    brush.lineCap = brush.lineJoin = 'round';
    brush.strokeStyle = 'rgba(83, 124, 152, .78)';
    brush.lineWidth = 5;
    brush.stroke();
    brush.strokeStyle = '#f5fcff';
    brush.lineWidth = 2.9;
    brush.stroke();
    return sprite;
  }

  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const flakes = [];
  const crystals = [];
  let width, height, frame, lastTime;

  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    const scale = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.imageSmoothingQuality = 'medium';
    if (!crystals.length) {
      for (let i = 0; i < 8; i++) crystals.push(makeCrystal());
    }
    const count = Math.min(140, Math.ceil(width * height / 9000));
    flakes.length = 0;
    for (let i = 0; i < count; i++) {
      const depth = Math.random();
      flakes.push({
        x: random(0, width), y: random(0, height), depth,
        size: 3 + 17 * depth * depth,
        speed: 20 + 44 * depth + random(0, 12),
        phase: random(0, turn), angle: random(0, turn), spin: random(-0.7, 0.7),
        sprite: crystals[i % crystals.length]
      });
    }
  }

  function draw(time) {
    frame = requestAnimationFrame(draw);
    const elapsed = time - lastTime;
    if (elapsed < 30) return;
    const dt = Math.min(elapsed / 1000, 0.08);
    lastTime = time;
    const wind = Math.sin(time / 5300) * 7;
    ctx.clearRect(0, 0, width, height);
    for (const f of flakes) {
      f.phase += dt * (0.65 + f.depth);
      f.angle += dt * f.spin;
      f.x += dt * (6 + wind + Math.sin(f.phase) * (8 + f.depth * 14));
      f.y += dt * f.speed;
      if (f.y > height + f.size) {
        f.y = -f.size;
        f.x = random(0, width);
      }
      if (f.x > width + f.size) f.x = -f.size;
      if (f.x < -f.size) f.x = width + f.size;
      ctx.save();
      ctx.translate(f.x, f.y);
      ctx.rotate(f.angle);
      ctx.scale(0.78 + 0.22 * Math.cos(f.phase), 1);
      ctx.globalAlpha = 0.48 + 0.48 * f.depth;
      ctx.drawImage(f.sprite, -f.size / 2, -f.size / 2, f.size, f.size);
      ctx.restore();
    }
  }

  function update() {
    cancelAnimationFrame(frame);
    if (document.hidden || reducedMotion.matches) return;
    resize();
    lastTime = performance.now() - 32;
    draw(performance.now());
  }

  reducedMotion.addEventListener('change', update);
  document.addEventListener('visibilitychange', update);
  window.addEventListener('resize', update);
  update();
})();
