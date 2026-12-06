const canvas = document.getElementById('simCanvas');
const ctx = canvas.getContext('2d');

const ui = {
  btnAuto: document.getElementById('btnAuto'),
  btnManual: document.getElementById('btnManual'),
  sliderL: document.getElementById('sliderL'),
  sliderR: document.getElementById('sliderR'),
  sliderML: document.getElementById('sliderML'),
  sliderMR: document.getElementById('sliderMR'),
  chkVectors: document.getElementById('chkVectors'),
  valL: document.getElementById('valL'),
  valR: document.getElementById('valR'),
  valML: document.getElementById('valML'),
  valMR: document.getElementById('valMR'),
  statusPill: document.getElementById('statusPill'),
  outAlphaL: document.getElementById('outAlphaL'),
  outAlphaR: document.getElementById('outAlphaR'),
  outTensions: document.getElementById('outTensions'),
  outArmRatio: document.getElementById('outArmRatio'),
  outMA: document.getElementById('outMA'),
  ui.outMA_legend: document.getElementById('ui.outMA-legend'),
  outTheta: document.getElementById('outTheta')
};

function updateControls() {
  sim.L = parseFloat(ui.sliderL.value);
  sim.R = parseFloat(ui.sliderR.value);
  sim.ML = parseFloat(ui.sliderML.value);

  const trig = computeEquilibriumMR(sim.L, sim.R, sim.ML);

  if (sim.autoBalance) {
    sim.MR = trig.MR_eq;
    ui.sliderMR.value = sim.MR.toFixed(2);
  } else {
    sim.MR = parseFloat(ui.sliderMR.value);
  }

  ui.valL.textContent = sim.L.toFixed(2) + ' m';
  ui.valR.textContent = sim.R.toFixed(2) + ' m';
  ui.valML.textContent = sim.ML.toFixed(2) + ' kg';
  ui.valMR.textContent = sim.MR.toFixed(2) + ' kg';

  ui.outAlphaL.textContent = ((trig.alphaL * 180) / Math.PI).toFixed(1) + '°';
  ui.outAlphaR.textContent = ((trig.alphaR * 180) / Math.PI).toFixed(1) + '°';

  const actualTL = sim.ML / Math.sin(trig.alphaL);
  const actualTR = sim.MR / Math.sin(trig.alphaR);
  ui.outTensions.textContent = `${actualTL.toFixed(2)}g / ${actualTR.toFixed(2)}g`;

  ui.outArmRatio.textContent = (sim.R / sim.L).toFixed(2);
  ui.outMA.textContent = (sim.ML / sim.MR).toFixed(2);
  ui.outMA_legend.textContent = outMA.textContent
}

ui.btnAuto.addEventListener('click', () => {
  sim.autoBalance = true;
  ui.btnAuto.classList.add('active');
  ui.btnManual.classList.remove('active');
  ui.sliderMR.disabled = true;
  updateControls();
});

ui.btnManual.addEventListener('click', () => {
  sim.autoBalance = false;
  ui.btnManual.classList.add('active');
  ui.btnAuto.classList.remove('active');
  ui.sliderMR.disabled = false;
  updateControls();
});

[ui.sliderL, ui.sliderR, ui.sliderML, ui.sliderMR].forEach(el => {
  el.addEventListener('input', updateControls);
});

function resizeCanvas() {
  const rect = canvas.parentElement.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
window.addEventListener('resize', resizeCanvas);

function render(deg, hitStop) {
  const w = canvas.width / (window.devicePixelRatio || 1);
  const h = canvas.height / (window.devicePixelRatio || 1);
  ctx.clearRect(0, 0, w, h);

  const scale = Math.min(w / 4.8, h / 2.6);
  const ox = w * 0.5;
  const oy = h * 0.56;
  const cosT = Math.cos(sim.theta);
  const sinT = Math.sin(sim.theta);

  const ux = ox + sim.U * scale * sinT;
  const uy = oy - sim.U * scale * cosT;
  const lx = ox - sim.L * scale * cosT;
  const ly = oy - sim.L * scale * sinT;
  const rx = ox + sim.R * scale * cosT;
  const ry = oy + sim.R * scale * sinT;

  // Reference lines
  ctx.save();
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.2)';
  ctx.setLineDash([5, 5]);
  ctx.beginPath();
  ctx.moveTo(ox - 2.2 * scale, oy);
  ctx.lineTo(ox + 2.2 * scale, oy);
  ctx.moveTo(ox, oy - 1.3 * scale);
  ctx.lineTo(ox, oy + 0.3 * scale);
  ctx.stroke();
  ctx.restore();

  drawMagnifiedScale(ctx, ox, oy + h * 0.28, Math.min(w * 0.36, 260), deg, hitStop);

  // Strings
  ctx.save();
  ctx.strokeStyle = '#fbbf24';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(lx, ly);
  ctx.lineTo(ux, uy);
  ctx.lineTo(rx, ry);
  ctx.stroke();
  ctx.restore();

  // Rigid arms
  ctx.save();
  ctx.strokeStyle = '#cbd5e1';
  ctx.lineWidth = 8;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(lx, ly);
  ctx.lineTo(ox, oy);
  ctx.lineTo(rx, ry);
  ctx.moveTo(ox, oy);
  ctx.lineTo(ux, uy);
  ctx.stroke();
  ctx.strokeStyle = '#334155';
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();

  // Pivot
  ctx.save();
  ctx.fillStyle = '#475569';
  ctx.beginPath();
  ctx.moveTo(ox, oy);
  ctx.lineTo(ox - 18, oy + 32);
  ctx.lineTo(ox + 18, oy + 32);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = '#f8fafc';
  ctx.beginPath();
  ctx.arc(ox, oy, 6, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  drawMass(ctx, lx, ly, sim.ML, 'M_L');
  drawMass(ctx, rx, ry, sim.MR, 'M_R');

  if (ui.chkVectors.checked) {
    const trig = computeEquilibriumMR(sim.L, sim.R, sim.ML);
    const vecScale = 14;
    drawArrow(ctx, lx, ly, lx, ly + Math.min(sim.ML * vecScale, 110), '#f43f5e', 2.5);
    drawArrow(ctx, rx, ry, rx, ry + Math.min(sim.MR * vecScale, 110), '#f43f5e', 2.5);

    const tLenL = Math.min((sim.ML / Math.sin(trig.alphaL)) * vecScale, 130);
    const tLenR = Math.min((sim.MR / Math.sin(trig.alphaR)) * vecScale, 130);
    const distLU = Math.hypot(ux - lx, uy - ly);
    const distRU = Math.hypot(ux - rx, uy - ry);
    drawArrow(ctx, lx, ly, lx + ((ux - lx) / distLU) * tLenL, ly + ((uy - ly) / distLU) * tLenL, '#fbbf24', 2.5);
    drawArrow(ctx, rx, ry, rx + ((ux - rx) / distRU) * tLenR, ry + ((uy - ry) / distRU) * tLenR, '#fbbf24', 2.5);

    const cLenL = Math.min((sim.ML / Math.tan(trig.alphaL)) * vecScale, 110);
    const cLenR = Math.min((sim.MR / Math.tan(trig.alphaR)) * vecScale, 110);
    drawArrow(ctx, lx, ly, lx - cosT * cLenL, ly - sinT * cLenL, '#38bdf8', 2);
    drawArrow(ctx, rx, ry, rx + cosT * cLenR, ry + sinT * cLenR, '#38bdf8', 2);
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 13px system-ui';
  ctx.textAlign = 'center';
  ctx.fillText(`U = ${sim.U.toFixed(1)}m`, ux, uy - 14);
  ctx.fillText(`L = ${sim.L.toFixed(2)}m`, (ox + lx) / 2, (oy + ly) / 2 - 12);
  ctx.fillText(`R = ${sim.R.toFixed(2)}m`, (ox + rx) / 2, (oy + ry) / 2 - 12);
}

let lastTime = performance.now();

function loop(now) {
  const dt = Math.min((now - lastTime) / 1000, 0.05);
  lastTime = now;

  const imbalance = sim.MR * sim.R - sim.ML * sim.L;
  const MOI = 0.8 + sim.ML * sim.L * sim.L + sim.MR * sim.R * sim.R;
  const angularAccel = (3.2 * imbalance - 18.0 * sim.theta - 5.5 * sim.omega) / MOI;

  sim.omega += angularAccel * dt;
  sim.theta += sim.omega * dt;

  let hitStop = false;
  if (sim.theta > MAX_ANGLE_RAD) {
    sim.theta = MAX_ANGLE_RAD;
    if (sim.omega > 0) sim.omega = 0;
    hitStop = true;
  } else if (sim.theta < -MAX_ANGLE_RAD) {
    sim.theta = -MAX_ANGLE_RAD;
    if (sim.omega < 0) sim.omega = 0;
    hitStop = true;
  }

  const deg = (sim.theta * 180) / Math.PI;
  ui.outTheta.textContent = `${deg >= 0 ? '+' : ''}${deg.toFixed(2)}°${hitStop ? ' (LIMIT)' : ''}`;

  if (Math.abs(imbalance) < 0.015) {
    ui.statusPill.textContent = 'SYSTEM IN STATIC EQUILIBRIUM';
    ui.statusPill.classList.remove('unbalanced');
  } else {
    const dir = imbalance > 0 ? 'CLOCKWISE (M_R TOO HEAVY)' : 'COUNTER-CLOCKWISE (M_L TOO HEAVY)';
    ui.statusPill.textContent = `IMBALANCE: ${dir}`;
    ui.statusPill.classList.add('unbalanced');
  }

  render(deg, hitStop);
  requestAnimationFrame(loop);
}

resizeCanvas();
updateControls();
requestAnimationFrame(loop);
