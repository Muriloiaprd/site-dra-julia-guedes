import type { ActivityDetail, ActivityPoint } from "@/lib/api";
import { activeSeconds, distanceParts, formatDuration, formatPaceShort, isBikeSport } from "@/lib/utils";
import { STORY_H, STORY_W } from "../engine";
import { dayLabel, DISPLAY, drawBackdrop, drawBrand, percentile, rgba, SANS, smooth, speedSeries, startDate, txt, WORDMARK } from "../draw";
import { drawMosaic, loadMosaic, MAP_ATTRIBUTION, metersPerWorld, pickZoom, worldXY, type MapMosaic, type WorldBounds } from "../mapBase";
import type { StoryLayout, StoryLayoutData } from "../types";
import { FAST, ramp, SLOW } from "./rotaRitmo";

/**
 * "Rota no mapa": o treino sobre o mapa real (OpenStreetMap escurecido). No vídeo,
 * a câmera vem perto, seguindo o ponto por onde o atleta passou, e no fim se afasta
 * até mostrar a rota inteira, que é também a imagem parada.
 */

// ponto da tela que a câmera segue (um pouco abaixo do meio: o topo tem o ritmo)
const AX = STORY_W / 2;
const AY = 1040;
// caixa da rota no quadro final (a imagem parada)
const FINAL_BOX = { w: 900, h: 860 };
const FINAL_MARGIN = 0.08;
// até 80% do vídeo a linha corre com a câmera perto; nos 20% finais a câmera se afasta
const ZOOM_OUT_AT = 0.8;
const BUCKETS = 16;

interface Track {
  world: [number, number][];
  points: ActivityPoint[];
  /** distância acumulada em unidades de mundo (para a câmera andar suave) */
  cum: number[];
  /** 0..1 da rampa de ritmo, por ponto; null = sem velocidade */
  pace: (number | null)[];
  lo: number;
  hi: number;
  hasSpeed: boolean;
  kmMarks: { i: number; km: number }[];
  bounds: WorldBounds;
  center: [number, number];
  /** pixels de canvas por unidade de mundo: quadro final (rota inteira) e câmera perto */
  sFinal: number;
  sFollow: number;
}

interface RouteMap { overview: MapMosaic | null; detail: MapMosaic | null }

const trackCache = new WeakMap<ActivityDetail, Track | null>();
const mapCache = new WeakMap<ActivityDetail, RouteMap>();
const mapPending = new WeakMap<ActivityDetail, Promise<void>>();

function clamp(v: number, a: number, b: number) {
  return v < a ? a : v > b ? b : v;
}

/** Área em volta da câmera que aparece na tela, em unidades de mundo, com folga. */
function viewBounds(cx: number, cy: number, s: number, pad = 1.12): WorldBounds {
  return {
    x0: cx - (AX / s) * pad,
    x1: cx + ((STORY_W - AX) / s) * pad,
    y0: cy - (AY / s) * pad,
    y1: cy + ((STORY_H - AY) / s) * pad,
  };
}

function track(a: ActivityDetail): Track | null {
  const hit = trackCache.get(a);
  if (hit !== undefined) return hit;

  const all = a.points;
  const speeds = smooth(speedSeries(all), Math.max(15, Math.round(all.length / 300)));
  const geo = all.map((p, i) => ({ p, s: speeds[i] })).filter((g) => g.p.lat != null && g.p.lon != null);
  if (geo.length < 2) {
    trackCache.set(a, null);
    return null;
  }
  const step = Math.max(1, Math.floor(geo.length / 1200));
  const sample = geo.filter((_, i) => i % step === 0 || i === geo.length - 1);
  const world = sample.map((g) => worldXY(g.p.lat!, g.p.lon!));

  const xs = world.map((w) => w[0]), ys = world.map((w) => w[1]);
  const bounds = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
  const spanX = bounds.x1 - bounds.x0 || 1e-9, spanY = bounds.y1 - bounds.y0 || 1e-9;
  const center: [number, number] = [(bounds.x0 + bounds.x1) / 2, (bounds.y0 + bounds.y1) / 2];
  const lat = sample[Math.floor(sample.length / 2)].p.lat!;
  const mpw = metersPerWorld(lat);

  const sFinal = Math.min((FINAL_BOX.w * (1 - 2 * FINAL_MARGIN)) / spanX, (FINAL_BOX.h * (1 - 2 * FINAL_MARGIN)) / spanY);
  // perto = a largura do Story mostra ~1/3 do percurso, entre 700 m e 3 km
  const followMeters = clamp((Math.max(spanX, spanY) * mpw) / 3, 700, 3000);
  const sFollow = Math.max(STORY_W / (followMeters / mpw), sFinal * 2.2);

  const cum = [0];
  for (let i = 1; i < world.length; i++) cum.push(cum[i - 1] + Math.hypot(world[i][0] - world[i - 1][0], world[i][1] - world[i - 1][1]));

  const valid = sample.map((g) => g.s).filter((s): s is number => s != null && s > 0.5);
  const lo = percentile(valid, 0.1), hi = percentile(valid, 0.9);
  const pace = sample.map((g) => (g.s == null ? null : clamp((g.s - lo) / (hi - lo || 1), 0, 1)));

  // marcadores de km (todos até 15 km, depois de 5 em 5); o que cairia em cima de outro no quadro final não aparece
  const every = (a.distance_m ?? 0) / 1000 <= 15 ? 1 : 5;
  const kmMarks: Track["kmMarks"] = [];
  let nextKm = every;
  sample.forEach((g, i) => {
    const d = g.p.distance_m;
    if (d == null || d / 1000 < nextKm) return;
    const near = kmMarks.some((m) => Math.hypot(world[m.i][0] - world[i][0], world[m.i][1] - world[i][1]) * sFinal < 44);
    if (!near) kmMarks.push({ i, km: nextKm });
    nextKm += every;
  });

  const t: Track = {
    world, points: sample.map((g) => g.p), cum, pace, lo, hi, hasSpeed: valid.length > 0, kmMarks,
    bounds, center, sFinal, sFollow,
  };
  trackCache.set(a, t);
  return t;
}

/**
 * Baixa os dois mosaicos: o "geral" cobre o quadro final (rota inteira) e o
 * "detalhe", em zoom maior, cobre o percurso com folga para a câmera perto.
 * Se o detalhe ficaria grande demais, a câmera perto aproxima menos.
 */
async function buildMap(a: ActivityDetail): Promise<void> {
  const t = track(a);
  if (!t) return;
  const overviewBounds = viewBounds(t.center[0], t.center[1], t.sFinal, 1.2);
  const overviewZoom = pickZoom(overviewBounds, t.sFinal, 70, 1, 1.5);

  let s = t.sFollow;
  let detailBounds: WorldBounds = t.bounds;
  let detailZoom = overviewZoom;
  for (let pass = 0; pass < 3; pass++) {
    const m = viewBounds(0, 0, s);
    detailBounds = { x0: t.bounds.x0 + m.x0, x1: t.bounds.x1 + m.x1, y0: t.bounds.y0 + m.y0, y1: t.bounds.y1 + m.y1 };
    detailZoom = pickZoom(detailBounds, s, 120, overviewZoom, 2);
    // não ampliar o tile mais de 2,2×: fica borrado; melhor aproximar menos
    const sharp = 256 * 2 ** detailZoom * 2.2;
    const next = Math.max(t.sFinal * 1.6, Math.min(s, sharp));
    if (next === s) break;
    s = next;
  }
  t.sFollow = s;

  const [overview, detail] = await Promise.all([
    loadMosaic(overviewBounds, overviewZoom),
    detailZoom > overviewZoom ? loadMosaic(detailBounds, detailZoom) : Promise.resolve(null),
  ]);
  mapCache.set(a, { overview, detail });
}

/** Câmera do quadro: centro (mundo) e escala. `progress` 1 = quadro final. */
function camera(t: Track, progress: number): { cx: number; cy: number; scale: number; head: number } {
  const n = t.world.length;
  const r = progress >= 1 ? 1 : Math.min(1, progress / ZOOM_OUT_AT);
  const head = r * (n - 1);

  // centro da câmera = média dos pontos numa janela em volta da ponta: segue sem tremer nas curvas
  const i0 = Math.floor(head);
  const i1 = Math.min(n - 1, i0 + 1);
  const f = head - i0;
  const hd = t.cum[i0] + (t.cum[i1] - t.cum[i0]) * f;
  const win = (STORY_W / t.sFollow) * 0.12;
  let sx = 0, sy = 0, k = 0;
  for (let i = i0; i >= 0 && hd - t.cum[i] <= win; i--) { sx += t.world[i][0]; sy += t.world[i][1]; k++; }
  for (let i = i0 + 1; i < n && t.cum[i] - hd <= win; i++) { sx += t.world[i][0]; sy += t.world[i][1]; k++; }
  const hx = t.world[i0][0] + (t.world[i1][0] - t.world[i0][0]) * f;
  const hy = t.world[i0][1] + (t.world[i1][1] - t.world[i0][1]) * f;
  const fx = k ? (sx / k) * 0.6 + hx * 0.4 : hx;
  const fy = k ? (sy / k) * 0.6 + hy * 0.4 : hy;

  if (progress >= 1) return { cx: t.center[0], cy: t.center[1], scale: t.sFinal, head };
  if (progress <= ZOOM_OUT_AT) return { cx: fx, cy: fy, scale: t.sFollow, head };
  // afastando: escala em log (velocidade de zoom constante) e centro indo para o meio da rota
  const u = (progress - ZOOM_OUT_AT) / (1 - ZOOM_OUT_AT);
  const e = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  const scale = Math.exp(Math.log(t.sFollow) + (Math.log(t.sFinal) - Math.log(t.sFollow)) * e);
  return { cx: fx + (t.center[0] - fx) * e, cy: fy + (t.center[1] - fy) * e, scale, head };
}

const bucketColors = new Map<string, string[]>();
function colorsFor(color: string): string[] {
  let c = bucketColors.get(color);
  if (!c) {
    c = Array.from({ length: BUCKETS }, (_, i) => ramp(i / (BUCKETS - 1), color));
    bucketColors.set(color, c);
  }
  return c;
}

function drawMap(ctx: CanvasRenderingContext2D, map: RouteMap | undefined, cam: { cx: number; cy: number; scale: number }, t: Track): boolean {
  if (!map?.overview) return false;
  const c = { ...cam, ax: AX, ay: AY };
  drawMosaic(ctx, map.overview, c);
  if (map.detail) {
    // o detalhe (mais nítido) aparece conforme a câmera chega perto; no quadro final some, sem emenda
    const alpha = clamp((cam.scale / t.sFinal - 1) / 0.8, 0, 1);
    if (alpha > 0) {
      ctx.save();
      ctx.globalAlpha = alpha;
      drawMosaic(ctx, map.detail, c);
      ctx.restore();
    }
  }
  return true;
}

function drawVeils(ctx: CanvasRenderingContext2D) {
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.12)";
  ctx.fillRect(0, 0, STORY_W, STORY_H);
  const top = ctx.createLinearGradient(0, 0, 0, 700);
  top.addColorStop(0, "rgba(0,0,0,0.88)");
  top.addColorStop(0.55, "rgba(0,0,0,0.55)");
  top.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = top;
  ctx.fillRect(0, 0, STORY_W, 700);
  const bottom = ctx.createLinearGradient(0, 1340, 0, STORY_H);
  bottom.addColorStop(0, "rgba(0,0,0,0)");
  bottom.addColorStop(0.4, "rgba(0,0,0,0.7)");
  bottom.addColorStop(1, "rgba(0,0,0,0.95)");
  ctx.fillStyle = bottom;
  ctx.fillRect(0, 1340, STORY_W, STORY_H - 1340);
  ctx.restore();
}

function drawTrack(ctx: CanvasRenderingContext2D, t: Track, cam: { cx: number; cy: number; scale: number; head: number }, color: string, progress: number) {
  const P = ([x, y]: [number, number]): [number, number] => [AX + (x - cam.cx) * cam.scale, AY + (y - cam.cy) * cam.scale];
  const pts = t.world.map(P);
  const n = pts.length;
  const i0 = Math.floor(cam.head);
  const i1 = Math.min(n - 1, i0 + 1);
  const f = cam.head - i0;
  const headPt: [number, number] = [pts[i0][0] + (pts[i1][0] - pts[i0][0]) * f, pts[i0][1] + (pts[i1][1] - pts[i0][1]) * f];
  const upto = i0 + 1; // pontos inteiros já percorridos

  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  // trilho do percurso inteiro, bem apagado: mostra por onde a linha vai
  ctx.beginPath();
  pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  ctx.strokeStyle = "rgba(255,255,255,0.16)";
  ctx.lineWidth = 12;
  ctx.stroke();

  // contorno escuro embaixo do traço percorrido: separa a linha das ruas do mapa
  const traveled = () => {
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < upto; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.lineTo(headPt[0], headPt[1]);
  };
  traveled();
  ctx.strokeStyle = "rgba(0,0,0,0.55)";
  ctx.lineWidth = 22;
  ctx.stroke();

  // traço pela cor do ritmo, em trechos da mesma faixa de cor (poucos strokes por quadro: o vídeo é 30 fps)
  const colors = colorsFor(color);
  const bucketOf = (i: number) => {
    const v = t.pace[i];
    return v == null ? Math.round((BUCKETS - 1) / 2) : Math.round(v * (BUCKETS - 1));
  };
  ctx.lineWidth = 11;
  let start = 0;
  for (let i = 1; i <= upto; i++) {
    const end = i === upto;
    if (!end && bucketOf(i) === bucketOf(start)) continue;
    ctx.beginPath();
    ctx.moveTo(pts[start][0], pts[start][1]);
    for (let j = start + 1; j <= Math.min(i, upto - 1); j++) ctx.lineTo(pts[j][0], pts[j][1]);
    if (end) ctx.lineTo(headPt[0], headPt[1]);
    ctx.strokeStyle = colors[bucketOf(start)];
    ctx.stroke();
    start = Math.min(i, upto - 1);
  }
  ctx.restore();

  for (const m of t.kmMarks) {
    if (m.i >= upto) continue;
    const [x, y] = pts[m.i];
    ctx.save();
    ctx.fillStyle = "#0A0A0A";
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(x, y, 17, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.restore();
    txt(ctx, String(m.km), x, y + 1, { font: `800 18px ${DISPLAY}`, color: "#fff", align: "center", baseline: "middle" });
  }

  const rings = progress >= 1 ? [pts[0], pts[n - 1]] : [pts[0]];
  for (const [x, y] of rings) {
    ctx.save();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(x, y, 20, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  if (progress < 1) {
    const hc = colors[bucketOf(i0)];
    ctx.save();
    ctx.fillStyle = rgba("#FFFFFF", 0.2);
    ctx.beginPath(); ctx.arc(headPt[0], headPt[1], 36, 0, Math.PI * 2); ctx.fill();
    ctx.shadowColor = hc;
    ctx.shadowBlur = 40;
    ctx.fillStyle = "#fff";
    ctx.beginPath(); ctx.arc(headPt[0], headPt[1], 16, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
}

export const rotaMapa: StoryLayout = {
  id: "rota-mapa",
  label: "Rota no mapa",
  art: WORDMARK,
  isNew: true,
  animated: true,
  // o mapa ocupa o Story inteiro: no Feed 4:5 o recorte cortaria o mapa
  feed: false,
  available: ({ routePoints }) => routePoints.length >= 30,
  prepare({ activity }) {
    if (mapCache.has(activity)) return Promise.resolve();
    let p = mapPending.get(activity);
    if (!p) {
      p = buildMap(activity).catch(() => { mapCache.set(activity, { overview: null, detail: null }); });
      mapPending.set(activity, p);
    }
    return p;
  },
  draw(ctx, data: StoryLayoutData) {
    const { activity: a, color } = data;
    const progress = Math.min(1, Math.max(0, data.progress ?? 1));
    const bike = isBikeSport(a.sport);
    const t = track(a);

    // fundo: o mapa; com foto ou fundo transparente, a escolha do atleta vale mais que o mapa
    let mapped = false;
    const cam = t ? camera(t, progress) : null;
    if (t && cam && !data.photo && !data.transparent) mapped = drawMap(ctx, mapCache.get(a), cam, t);
    if (!mapped) drawBackdrop(ctx, data, { veil: 0.6, glow: { x: 540, y: 1040, r: 800 } });
    if (!data.transparent) drawVeils(ctx);

    if (t && cam) drawTrack(ctx, t, cam, color, progress);

    // topo: ritmo (ou velocidade) médio
    const avg = bike
      ? a.avg_speed_kmh != null ? { v: a.avg_speed_kmh.toFixed(1).replace(".", ","), u: " km/h", l: "VELOCIDADE MÉDIA" } : null
      : a.avg_pace_s_per_km != null ? { v: formatPaceShort(a.avg_pace_s_per_km), u: " /km", l: "RITMO MÉDIO" } : null;
    if (avg) {
      txt(ctx, avg.l, 540, 220, { font: `600 30px ${SANS}`, color: "rgba(255,255,255,0.75)", align: "center", tracking: 6, shadow: true });
      ctx.save();
      ctx.font = `900 190px ${DISPLAY}`;
      const vw = ctx.measureText(avg.v).width;
      ctx.font = `800 54px ${DISPLAY}`;
      const uw = ctx.measureText(avg.u).width;
      ctx.restore();
      const x = 540 - (vw + uw) / 2;
      txt(ctx, avg.v, x, 420, { font: `900 190px ${DISPLAY}`, color: "#fff", tracking: -5, shadow: true });
      txt(ctx, avg.u, x + vw, 420, { font: `800 54px ${DISPLAY}`, color, shadow: true });
    }

    // legenda do ritmo
    if (t?.hasSpeed) {
      const fmt = (s: number) => (bike ? `${(s * 3.6).toFixed(1).replace(".", ",")} km/h` : `${formatPaceShort(1000 / s)}/km`);
      const bar = { x: 190, y: 1580, w: 700, h: 14 };
      ctx.save();
      const g = ctx.createLinearGradient(bar.x, 0, bar.x + bar.w, 0);
      g.addColorStop(0, SLOW);
      g.addColorStop(0.5, color);
      g.addColorStop(1, FAST);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.roundRect(bar.x, bar.y, bar.w, bar.h, 7);
      ctx.fill();
      ctx.restore();
      txt(ctx, "LENTO", bar.x, bar.y - 16, { font: `700 22px ${SANS}`, color: "rgba(255,255,255,0.65)", tracking: 4, shadow: true });
      txt(ctx, "RÁPIDO", bar.x + bar.w, bar.y - 16, { font: `700 22px ${SANS}`, color: "rgba(255,255,255,0.65)", align: "right", tracking: 4, shadow: true });
      txt(ctx, fmt(t.lo), bar.x, bar.y + 48, { font: `700 28px ${SANS}`, color: "#7AA2FF", shadow: true });
      txt(ctx, fmt(t.hi), bar.x + bar.w, bar.y + 48, { font: `700 28px ${SANS}`, color: FAST, align: "right", shadow: true });
    }

    // rodapé: no vídeo, distância e tempo correm junto com a ponta da linha
    let meters = a.distance_m;
    let seconds = activeSeconds(a);
    if (t && progress < 1 && cam) {
      const r = Math.min(1, progress / ZOOM_OUT_AT);
      const head = t.points[Math.min(t.points.length - 1, Math.floor(cam.head))];
      const last = t.points[t.points.length - 1];
      meters = head.distance_m ?? (a.distance_m ?? 0) * r;
      seconds = head.moving_s ?? activeSeconds(a) * (last.elapsed_time_s ? head.elapsed_time_s / last.elapsed_time_s : r);
    }
    const dist = distanceParts(meters);
    txt(ctx, `${dist.value} ${dist.unit}  ·  ${formatDuration(seconds)}`, 540, 1720, { font: `700 44px ${SANS}`, color: "#fff", align: "center", shadow: true });
    txt(ctx, dayLabel(startDate(a)), 540, 1770, { font: `500 28px ${SANS}`, color: rgba("#FFFFFF", 0.6), align: "center", tracking: 4, shadow: true });
    drawBrand(ctx, data.art, 540, 1805, 56);
    if (mapped) txt(ctx, MAP_ATTRIBUTION, 1052, 1898, { font: `500 20px ${SANS}`, color: "rgba(255,255,255,0.55)", align: "right" });
  },
};
