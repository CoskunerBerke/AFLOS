import React, { useEffect, useRef } from 'react';

interface CorridorHub {
  readonly code: string;
  readonly nx: number;
  readonly ny: number;
  readonly nz: number;
  readonly priority: 'critical' | 'hub';
  readonly align: 'right' | 'left';
}

interface SupplyRoute {
  readonly from: number;
  readonly to: number;
  readonly priority: 'critical' | 'hub';
  readonly lift: number;
  readonly speed: number;
  readonly phase: number;
}

interface AmbientNode {
  readonly nx: number;
  readonly ny: number;
  readonly nz: number;
  readonly driftRadius: number;
  readonly driftSpeed: number;
  readonly phase: number;
}

interface ProjectedPoint {
  readonly x: number;
  readonly y: number;
  readonly scale: number;
}

interface SignalPalette {
  readonly arcGlow: string;
  readonly arcCore: string;
  readonly pulseHalo: string;
  readonly pulseHead: string;
  readonly tailRgb: string;
  readonly ringRgb: string;
  readonly ringAlphaPeak: number;
  readonly hubHalo: string;
  readonly hubCore: string;
  readonly hubBorder: string;
  readonly labelColor: string;
}

const TWO_PI = Math.PI * 2;
const ARC_SEGMENTS = 20;
const TAIL_STEPS = 8;

const CRITICAL_PALETTE: SignalPalette = {
  arcGlow: 'rgba(229, 57, 53, 0.09)',
  arcCore: 'rgba(229, 57, 53, 0.42)',
  pulseHalo: 'rgba(229, 57, 53, 0.28)',
  pulseHead: '#FCA5A5',
  tailRgb: '248, 113, 113',
  ringRgb: '229, 57, 53',
  ringAlphaPeak: 0.5,
  hubHalo: 'rgba(229, 57, 53, 0.22)',
  hubCore: '#E53935',
  hubBorder: 'rgba(254, 202, 202, 0.7)',
  labelColor: 'rgba(250, 249, 246, 0.78)',
};

const HUB_PALETTE: SignalPalette = {
  arcGlow: 'rgba(226, 232, 240, 0.06)',
  arcCore: 'rgba(250, 249, 246, 0.22)',
  pulseHalo: 'rgba(250, 249, 246, 0.22)',
  pulseHead: '#FAF9F6',
  tailRgb: '250, 249, 246',
  ringRgb: '250, 249, 246',
  ringAlphaPeak: 0.34,
  hubHalo: 'rgba(250, 249, 246, 0.14)',
  hubCore: '#FAF9F6',
  hubBorder: 'rgba(255, 255, 255, 0.45)',
  labelColor: 'rgba(250, 249, 246, 0.62)',
};

const CORRIDOR_HUBS: readonly CorridorHub[] = [
  { code: 'ADANA · HUB', nx: 0.48, ny: 0.57, nz: 0.18, priority: 'hub', align: 'right' },
  { code: 'HATAY · ANTAKYA', nx: 0.58, ny: 0.78, nz: 0.06, priority: 'critical', align: 'right' },
  { code: 'GAZİANTEP · NURDAĞI', nx: 0.73, ny: 0.54, nz: 0.24, priority: 'hub', align: 'right' },
  { code: 'K.MARAŞ · ONİKİŞUBAT', nx: 0.77, ny: 0.34, nz: 0.36, priority: 'critical', align: 'right' },
  { code: 'MALATYA · YEŞİLYURT', nx: 0.9, ny: 0.21, nz: 0.52, priority: 'critical', align: 'left' },
];

const SUPPLY_ROUTES: readonly SupplyRoute[] = [
  { from: 0, to: 1, priority: 'critical', lift: 0.26, speed: 0.21, phase: 0.12 },
  { from: 0, to: 2, priority: 'hub', lift: 0.24, speed: 0.17, phase: 0.41 },
  { from: 0, to: 3, priority: 'hub', lift: 0.32, speed: 0.15, phase: 0.68 },
  { from: 2, to: 1, priority: 'critical', lift: 0.2, speed: 0.23, phase: 0.54 },
  { from: 2, to: 3, priority: 'hub', lift: 0.18, speed: 0.19, phase: 0.24 },
  { from: 3, to: 4, priority: 'critical', lift: 0.25, speed: 0.2, phase: 0.79 },
  { from: 2, to: 4, priority: 'hub', lift: 0.3, speed: 0.14, phase: 0.05 },
];

const AMBIENT_NODES: readonly AmbientNode[] = Array.from({ length: 20 }, (_, i) => {
  const seed = i + 1;
  const nx = 0.14 + ((seed * 0.61803398875) % 0.84);
  const ny = 0.14 + ((seed * 0.38196601125 + Math.sin(seed * 1.7) * 0.08 + 0.08) % 0.74);
  const nz = 0.08 + ((seed * 0.75487766625) % 0.78);
  const driftRadius = 0.004 + (i % 4) * 0.0022;
  const driftSpeed = 0.24 + (i % 5) * 0.07;
  return { nx, ny, nz, driftRadius, driftSpeed, phase: seed * 1.13 };
});

function getPalette(priority: 'critical' | 'hub'): SignalPalette {
  return priority === 'critical' ? CRITICAL_PALETTE : HUB_PALETTE;
}

function resolveCanvasSize(canvas: HTMLCanvasElement): { width: number; height: number } {
  const rect = canvas.getBoundingClientRect();
  return {
    width: rect.width > 0 ? rect.width : canvas.clientWidth || 1280,
    height: rect.height > 0 ? rect.height : canvas.clientHeight || 720,
  };
}

function project3D(
  nx: number,
  ny: number,
  nz: number,
  width: number,
  height: number,
  parallaxX: number,
  parallaxY: number
): ProjectedPoint {
  const scale = 1 / (1 + nz * 0.38);
  const anchorX = width * 0.64;
  const anchorY = height * 0.46;
  const parallaxFactor = (1.15 - nz * 0.72) * 20;
  return {
    x: anchorX + (nx * width - anchorX) * scale + parallaxX * parallaxFactor,
    y: anchorY + (ny * height - anchorY) * scale + parallaxY * parallaxFactor * 0.65,
    scale,
  };
}

function quadraticPoint(
  p0: ProjectedPoint,
  cpX: number,
  cpY: number,
  p1: ProjectedPoint,
  t: number
): { x: number; y: number } {
  const inv = 1 - t;
  return {
    x: inv * inv * p0.x + 2 * inv * t * cpX + t * t * p1.x,
    y: inv * inv * p0.y + 2 * inv * t * cpY + t * t * p1.y,
  };
}

function paintSoftGlow(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  radius: number,
  innerColor: string
): void {
  const gradient = ctx.createRadialGradient?.(x, y, 0, x, y, radius);
  if (!gradient) return;
  gradient.addColorStop(0, innerColor);
  gradient.addColorStop(1, 'rgba(11, 13, 18, 0)');
  ctx.fillStyle = gradient;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, TWO_PI);
  ctx.fill();
}

function drawPerspectiveGrid(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  parallaxX: number,
  parallaxY: number
): void {
  ctx.lineWidth = 1;

  for (let i = 0; i <= 10; i += 1) {
    const nx = 0.04 + i * 0.1;
    const nearPt = project3D(nx, 0.9, 0.02, width, height, parallaxX, parallaxY);
    const farPt = project3D(nx, 0.16, 0.94, width, height, parallaxX, parallaxY);
    const alpha = 0.02 + Math.sin((i / 10) * Math.PI) * 0.032;
    ctx.strokeStyle = `rgba(250, 249, 246, ${alpha.toFixed(3)})`;
    ctx.beginPath();
    ctx.moveTo(nearPt.x, nearPt.y);
    ctx.lineTo(farPt.x, farPt.y);
    ctx.stroke();
  }

  for (let row = 0; row <= 7; row += 1) {
    const depth = row / 7;
    const ny = 0.9 - depth * 0.74;
    const nz = 0.02 + depth * 0.92;
    const leftPt = project3D(0.04, ny, nz, width, height, parallaxX, parallaxY);
    const rightPt = project3D(1.04, ny, nz, width, height, parallaxX, parallaxY);
    const alpha = 0.052 * (1 - depth * 0.65);
    ctx.strokeStyle = `rgba(250, 249, 246, ${alpha.toFixed(3)})`;
    ctx.beginPath();
    ctx.moveTo(leftPt.x, leftPt.y);
    ctx.lineTo(rightPt.x, rightPt.y);
    ctx.stroke();
  }
}

function drawAmbientMesh(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  elapsed: number,
  parallaxX: number,
  parallaxY: number
): void {
  const projected = AMBIENT_NODES.map((node) => {
    const angle = elapsed * node.driftSpeed + node.phase;
    const nx = node.nx + Math.cos(angle) * node.driftRadius;
    const ny = node.ny + Math.sin(angle * 0.85) * node.driftRadius;
    return project3D(nx, ny, node.nz, width, height, parallaxX, parallaxY);
  });

  const maxDist = Math.min(width, height) * 0.25;
  ctx.lineWidth = 0.8;

  for (let i = 0; i < projected.length; i += 1) {
    const a = projected[i];
    for (let j = i + 1; j < projected.length; j += 1) {
      const b = projected[j];
      const dist = Math.hypot(a.x - b.x, a.y - b.y);
      if (dist < maxDist) {
        const alpha = (1 - dist / maxDist) * 0.075;
        ctx.strokeStyle = `rgba(226, 232, 240, ${alpha.toFixed(3)})`;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
    }
  }

  for (const pt of projected) {
    ctx.fillStyle = `rgba(226, 232, 240, ${(0.22 * pt.scale).toFixed(3)})`;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, 1.25 * pt.scale, 0, TWO_PI);
    ctx.fill();
  }
}

function strokeQuadraticArc(
  ctx: CanvasRenderingContext2D,
  p0: ProjectedPoint,
  cpX: number,
  cpY: number,
  p1: ProjectedPoint,
  strokeStyle: string,
  lineWidth: number
): void {
  ctx.strokeStyle = strokeStyle;
  ctx.lineWidth = lineWidth;
  ctx.beginPath();
  ctx.moveTo(p0.x, p0.y);
  for (let s = 1; s <= ARC_SEGMENTS; s += 1) {
    const pt = quadraticPoint(p0, cpX, cpY, p1, s / ARC_SEGMENTS);
    ctx.lineTo(pt.x, pt.y);
  }
  ctx.stroke();
}

function drawRouteArc(
  ctx: CanvasRenderingContext2D,
  p0: ProjectedPoint,
  p1: ProjectedPoint,
  route: SupplyRoute,
  elapsed: number
): void {
  const span = Math.hypot(p1.x - p0.x, p1.y - p0.y);
  const cpX = (p0.x + p1.x) * 0.5;
  const cpY = (p0.y + p1.y) * 0.5 - span * route.lift - 22;
  const palette = getPalette(route.priority);

  ctx.strokeStyle = 'rgba(250, 249, 246, 0.035)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(p0.x, p0.y);
  ctx.lineTo(p1.x, p1.y);
  ctx.stroke();

  strokeQuadraticArc(ctx, p0, cpX, cpY, p1, palette.arcGlow, 5);
  strokeQuadraticArc(ctx, p0, cpX, cpY, p1, palette.arcCore, 1.2);

  const pulseT = (elapsed * route.speed + route.phase) % 1;
  const tailStart = Math.max(0, pulseT - 0.16);
  for (let step = 0; step < TAIL_STEPS; step += 1) {
    const t0 = tailStart + ((pulseT - tailStart) * step) / TAIL_STEPS;
    const t1 = tailStart + ((pulseT - tailStart) * (step + 1)) / TAIL_STEPS;
    const a = quadraticPoint(p0, cpX, cpY, p1, t0);
    const b = quadraticPoint(p0, cpX, cpY, p1, t1);
    const ratio = (step + 1) / TAIL_STEPS;
    ctx.strokeStyle = `rgba(${palette.tailRgb}, ${(ratio * 0.72).toFixed(3)})`;
    ctx.lineWidth = 1.2 + ratio * 1.4;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }

  const head = quadraticPoint(p0, cpX, cpY, p1, pulseT);
  ctx.fillStyle = palette.pulseHalo;
  ctx.beginPath();
  ctx.arc(head.x, head.y, 7, 0, TWO_PI);
  ctx.fill();

  ctx.fillStyle = palette.pulseHead;
  ctx.beginPath();
  ctx.arc(head.x, head.y, 2.2, 0, TWO_PI);
  ctx.fill();
}

function drawCorridorHubs(
  ctx: CanvasRenderingContext2D,
  hubPoints: readonly ProjectedPoint[],
  elapsed: number
): void {
  ctx.font = '500 10px "JetBrains Mono", ui-monospace, monospace';

  for (let i = 0; i < CORRIDOR_HUBS.length; i += 1) {
    const hub = CORRIDOR_HUBS[i];
    const pt = hubPoints[i];
    const palette = getPalette(hub.priority);
    const ringPhase = (elapsed * 0.38 + i * 0.21) % 1;
    const ringRadius = (7 + ringPhase * 22) * pt.scale;
    const ringAlpha = (1 - ringPhase) * palette.ringAlphaPeak;

    ctx.strokeStyle = `rgba(${palette.ringRgb}, ${ringAlpha.toFixed(3)})`;
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, ringRadius, 0, TWO_PI);
    ctx.stroke();

    ctx.fillStyle = palette.hubHalo;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, 9.5 * pt.scale, 0, TWO_PI);
    ctx.fill();

    ctx.fillStyle = palette.hubCore;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, 3.6 * pt.scale, 0, TWO_PI);
    ctx.fill();

    ctx.strokeStyle = palette.hubBorder;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, 6.2 * pt.scale, 0, TWO_PI);
    ctx.stroke();

    const isLeft = hub.align === 'left';
    ctx.textAlign = isLeft ? 'right' : 'left';
    ctx.fillStyle = palette.labelColor;
    ctx.fillText?.(hub.code, pt.x + (isLeft ? -13 : 13), pt.y + 3);
  }
}

function renderNetworkFrame(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  elapsed: number,
  parallaxX: number,
  parallaxY: number
): void {
  ctx.clearRect(0, 0, width, height);

  const majorSpan = Math.max(width, height);
  paintSoftGlow(ctx, width * 0.74, height * 0.36, majorSpan * 0.44, 'rgba(30, 41, 66, 0.34)');
  paintSoftGlow(ctx, width * 0.62, height * 0.68, majorSpan * 0.32, 'rgba(200, 30, 30, 0.14)');

  drawPerspectiveGrid(ctx, width, height, parallaxX, parallaxY);
  drawAmbientMesh(ctx, width, height, elapsed, parallaxX, parallaxY);

  const hubPoints = CORRIDOR_HUBS.map((hub) =>
    project3D(hub.nx, hub.ny, hub.nz, width, height, parallaxX, parallaxY)
  );

  for (const route of SUPPLY_ROUTES) {
    drawRouteArc(ctx, hubPoints[route.from], hubPoints[route.to], route, elapsed);
  }

  drawCorridorHubs(ctx, hubPoints, elapsed);
}

export const HeroCanvas: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;

    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    let size = { width: 1280, height: 720 };
    let rafId: number | null = null;
    let lastElapsed = 0.35;
    const pointer = { x: 0, y: 0, targetX: 0, targetY: 0 };

    const prefersReducedMotion =
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const resize = () => {
      size = resolveCanvasSize(canvas);
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(size.width * dpr);
      canvas.height = Math.round(size.height * dpr);
      ctx.setTransform?.(dpr, 0, 0, dpr, 0, 0);
      renderNetworkFrame(ctx, size.width, size.height, lastElapsed, pointer.x, pointer.y);
    };

    const handlePointerMove = (event: MouseEvent) => {
      pointer.targetX = (event.clientX / Math.max(window.innerWidth, 1) - 0.5) * 2;
      pointer.targetY = (event.clientY / Math.max(window.innerHeight, 1) - 0.5) * 2;
    };

    resize();

    const startTime = performance.now();
    const tick = (now: number) => {
      pointer.x += (pointer.targetX - pointer.x) * 0.06;
      pointer.y += (pointer.targetY - pointer.y) * 0.06;
      lastElapsed = 0.35 + (now - startTime) * 0.001;
      renderNetworkFrame(ctx, size.width, size.height, lastElapsed, pointer.x, pointer.y);
      rafId = window.requestAnimationFrame(tick);
    };

    const observer = typeof ResizeObserver === 'function' ? new ResizeObserver(resize) : null;
    observer?.observe(canvas);
    window.addEventListener('resize', resize, { passive: true });

    if (!prefersReducedMotion) {
      window.addEventListener('mousemove', handlePointerMove, { passive: true });
      rafId = window.requestAnimationFrame(tick);
    }

    return () => {
      if (rafId !== null) {
        window.cancelAnimationFrame(rafId);
      }
      observer?.disconnect();
      window.removeEventListener('resize', resize);
      if (!prefersReducedMotion) {
        window.removeEventListener('mousemove', handlePointerMove);
      }
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="absolute inset-0 w-full h-full pointer-events-none"
    />
  );
};
