const MAX_ANGLE_DEG = 10;
const MAX_ANGLE_RAD = (MAX_ANGLE_DEG * Math.PI) / 180;

const sim = {
  U: 1.0,
  L: 1.0,
  R: 1.5,
  ML: 3.0,
  MR: 2.0,
  autoBalance: true,
  theta: 0,
  omega: 0
};

function computeEquilibriumMR(L_val, R_val, ML_val) {
  const lenSL = Math.hypot(L_val, sim.U);
  const lenSR = Math.hypot(R_val, sim.U);

  const sinAlphaL = sim.U / lenSL;
  const sinPhiL = L_val / lenSL;
  const sinAlphaR = sim.U / lenSR;
  const sinPhiR = R_val / lenSR;

  const TL_over_g = ML_val / sinAlphaL;
  const TR_over_g = TL_over_g * (sinPhiL / sinPhiR);
  const MR_eq = TR_over_g * sinAlphaR;

  return {
    MR_eq,
    alphaL: Math.asin(sinAlphaL),
    alphaR: Math.asin(sinAlphaR)
  };
}

function drawArrow(ctx, x1, y1, x2, y2, color, width = 2) {
  const headLen = 9;
  const dx = x2 - x1;
  const dy = y2 - y1;
  if (Math.hypot(dx, dy) < 2) return;
  const angle = Math.atan2(dy, dx);

  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = width;

  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - headLen * Math.cos(angle - Math.PI / 6), y2 - headLen * Math.sin(angle - Math.PI / 6));
  ctx.lineTo(x2 - headLen * Math.cos(angle + Math.PI / 6), y2 - headLen * Math.sin(angle + Math.PI / 6));
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawMass(ctx, x, y, mass, label) {
  const hangerLen = 28;
  const radius = 14 + Math.sqrt(mass) * 4.5;

  ctx.save();
  ctx.strokeStyle = '#94a3b8';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x, y + hangerLen);
  ctx.stroke();

  ctx.fillStyle = '#f8fafc';
  ctx.beginPath();
  ctx.arc(x, y, 4.5, 0, Math.PI * 2);
  ctx.fill();

  const cy = y + hangerLen + radius;
  ctx.fillStyle = '#1e293b';
  ctx.strokeStyle = '#f43f5e';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.arc(x, cy, radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = '#f8fafc';
  ctx.font = '600 12px system-ui';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(`${mass.toFixed(1)}kg`, x, cy);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '500 11px system-ui';
  ctx.fillText(label, x, cy + radius + 12);
  ctx.restore();
}

function drawMagnifiedScale(ctx, cx, cy, halfWidth, deg, hitStop) {
  ctx.save();
  ctx.fillStyle = 'rgba(15, 23, 42, 0.75)';
  ctx.strokeStyle = '#334155';
  ctx.lineWidth = 1;
  const boxW = halfWidth * 2 + 60;
  ctx.beginPath();
  ctx.roundRect(cx - boxW / 2, cy - 22, boxW, 56, 8);
  ctx.fill();
  ctx.stroke();

  ctx.strokeStyle = '#64748b';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(cx - halfWidth, cy + 8);
  ctx.lineTo(cx + halfWidth, cy + 8);
  ctx.stroke();

  ctx.font = '10px system-ui';
  ctx.textAlign = 'center';
  for (let d = -10; d <= 10; d += 1) {
    const tx = cx + (d / 10) * halfWidth;
    const isMajor = d % 5 === 0;
    const tickH = isMajor ? 10 : 5;

    ctx.strokeStyle = d === 0 ? '#22c55e' : '#64748b';
    ctx.lineWidth = d === 0 ? 2 : 1;
    ctx.beginPath();
    ctx.moveTo(tx, cy + 8 - tickH);
    ctx.lineTo(tx, cy + 8 + tickH);
    ctx.stroke();

    if (isMajor) {
      ctx.fillStyle = d === 0 ? '#22c55e' : '#94a3b8';
      ctx.fillText(`${d > 0 ? '+' : ''}${d}°`, tx, cy + 26);
    }
  }

  ctx.fillStyle = '#f43f5e';
  ctx.font = 'bold 9px system-ui';
  ctx.fillText('STOP', cx - halfWidth, cy - 8);
  ctx.fillText('STOP', cx + halfWidth, cy - 8);

  const px = cx + (deg / 10) * halfWidth;
  ctx.fillStyle = Math.abs(deg) < 0.08 ? '#22c55e' : hitStop ? '#f43f5e' : '#38bdf8';

  ctx.beginPath();
  ctx.moveTo(px, cy + 4);
  ctx.lineTo(px - 6, cy - 10);
  ctx.lineTo(px + 6, cy - 10);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 10px system-ui';
  ctx.fillText('MAGNIFIED TILT ERROR SCALE (±10° HARD LIMIT)', cx, cy - 13);
  ctx.restore();
}
