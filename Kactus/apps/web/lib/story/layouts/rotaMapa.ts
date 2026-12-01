import type { ActivityDetail, ActivityPoint } from "@/lib/api";
import { activeSeconds, distanceParts, formatDuration, formatPaceShort, isBikeSport } from "@/lib/utils";
import { STORY_H, STORY_W } from "../engine";
import { loadArt } from "../art";
import { dayLabel, DISPLAY, drawBackdrop, drawBrand, percentile, rgba, SANS, smooth, speedSeries, startDate, txt, WORDMARK } from "../draw";
import { drawMosaic, drawTiles, loadMosaic, loadTiles, MAP_ATTRIBUTION, metersPerWorld, pickZoom, TILE_MAX_ZOOM, TILE_PX, tilesIn, worldXY, type MapMosaic, type TileSet, type WorldBounds } from "../mapBase";
import type { StoryLayout, StoryLayoutData } from "../types";
import { FAST, ramp, SLOW } from "./rotaRitmo";

/**
 * "Rota no mapa": o treino sobre o mapa real (OpenStreetMap escurecido). No vídeo,
 * a câmera vem perto, seguindo o ponto por onde o atleta passou, e no fim se afasta
 * até mostrar a rota inteira, que é também a imagem parada.
 *
 * Roteiro do vídeo (duração escolhida de 15 a 25 s; só o trecho "seguindo" estica):
 *   seguindo → afastando (ZOOM_S) → rota inteira parada (HOLD_S) → final (OUTRO_S):
 *   um cometa de luz percorre a rota, na chegada estoura uma onda verde que abre
 *   a tela da marca, e a logo entra com o traçado do treino desenhado atrás.
 */

// ponto da tela que a câmera segue (um pouco abaixo do meio: o topo tem o ritmo)
const AX = STORY_W / 2;
const AY = 1040;
// caixa da rota no quadro final (a imagem parada)
const FINAL_BOX = { w: 900, h: 860 };
const FINAL_MARGIN = 0.08;
// sem roteiro (progress solto): até 80% a linha corre com a câmera perto; nos 20% finais se afasta
const ZOOM_OUT_AT = 0.8;
const BUCKETS = 16;
// roteiro do vídeo, em segundos
const ZOOM_S = 2.4;
const HOLD_S = 0.9;
const OUTRO_S = 3.6;
const MIN_FOLLOW_S = 4;
// tempos dentro do final (segundos desde o começo dele)
const COMET_END = 1.1;
const WAVE_START = 1.0;
const WAVE_S = 0.75;
const WAVE_LAG = 0.15; // a abertura preta vem logo atrás da onda verde
const LOGO_START = 1.25;
// as duas cores do símbolo do Kactus
const BRAND_DARK = "#12B06A";
const BRAND_LIME = "#C6E41C";
const SYMBOL = "/brand/kactus-simbolo.png";
let symbol: HTMLImageElement | null = null;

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

interface RouteMap { overview: MapMosaic | null; detail: TileSet | null }

// câmera perto: no máximo esse tanto de tiles (cada um vira um canvas de 256 KB; o iPhone tem limite de memória de canvas)
const DETAIL_MAX_TILES = 240;
// ampliação máxima do tile na câmera perto antes de afastar a câmera (acima disso o mapa borra)
const DETAIL_MAX_UPSCALE = 1.5;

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
 * Baixa o mapa: o mosaico "geral" cobre o quadro final (rota inteira) e, para a
 * câmera perto, tiles soltos no zoom em que o tile fica quase em tamanho natural,
 * só os que a câmera vai mostrar ao longo do percurso (simulando a câmera).
 * Rota muito longa passa do limite de tiles: aí desce um zoom e, se o tile
 * ficaria ampliado demais, a câmera perto se afasta um pouco.
 */
async function buildMap(a: ActivityDetail): Promise<void> {
  const t = track(a);
  if (!t) return;
  const overviewBounds = viewBounds(t.center[0], t.center[1], t.sFinal, 1.2);
  const overviewZoom = pickZoom(overviewBounds, t.sFinal, 70, 1, 1.5);

  // zoom em que o tile fica entre 0,7× e 1,4× do tamanho natural na câmera perto
  let z = Math.min(TILE_MAX_ZOOM, Math.round(Math.log2(t.sFollow / TILE_PX)));
  let keys = new Set<string>();
  for (; z > overviewZoom; z--) {
    const upscale = t.sFollow / (TILE_PX * 2 ** z);
    if (upscale > DETAIL_MAX_UPSCALE) t.sFollow = TILE_PX * 2 ** z * DETAIL_MAX_UPSCALE;
    keys = detailTiles(t, z);
    if (keys.size <= DETAIL_MAX_TILES) break;
  }
  // sem detalhe (rota pequena: o geral já está no zoom máximo), a câmera perto não amplia o geral demais
  if (z <= overviewZoom) {
    t.sFollow = Math.max(t.sFinal * 1.6, Math.min(t.sFollow, TILE_PX * 2 ** overviewZoom * DETAIL_MAX_UPSCALE));
  }

  const [overview, detail] = await Promise.all([
    loadMosaic(overviewBounds, overviewZoom),
    z > overviewZoom ? loadTiles(z, keys) : Promise.resolve(null),
  ]);
  mapCache.set(a, { overview, detail });
}

/** Tiles do zoom `z` que aparecem em algum quadro enquanto o detalhe está visível. */
function detailTiles(t: Track, z: number): Set<string> {
  const keys = new Set<string>();
  const add = (cam: { cx: number; cy: number; scale: number }) => tilesIn(viewBounds(cam.cx, cam.cy, cam.scale, 1.04), z, keys);
  // seguindo: um quadro a cada ~1/6 de tela andada
  const total = t.cum[t.cum.length - 1];
  const steps = Math.min(2000, Math.max(60, Math.ceil((total * t.sFollow) / (STORY_W / 6))));
  for (let i = 0; i <= steps; i++) add(camera(t, i / steps, 0));
  // afastando, até o detalhe sumir
  for (let i = 1; i <= 60; i++) {
    const cam = camera(t, 1, i / 60);
    if (detailAlpha(t, cam.scale) <= 0) break;
    add(cam);
  }
  return keys;
}

/** Opacidade do detalhe: inteiro com a câmera perto, some no começo do afastamento (o geral assume). */
function detailAlpha(t: Track, scale: number): number {
  const k = Math.log(scale / t.sFinal) / Math.log(t.sFollow / t.sFinal); // 1 perto, 0 no quadro final
  return clamp((k - 0.45) / 0.35, 0, 1);
}

const easeInOut = (u: number) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
const easeOut = (u: number) => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
const backOut = (u: number) => { const c = 1.70158, v = clamp(u, 0, 1) - 1; return 1 + (c + 1) * v * v * v + c * v * v; };

/**
 * Em que ponto do roteiro o quadro está: `r` = quanto da rota já foi (0..1),
 * `z` = quanto a câmera já se afastou (1 = quadro final), `outro` = segundos
 * dentro do final com a logo (null = ainda não chegou).
 */
function timeline(data: StoryLayoutData): { r: number; z: number; outro: number | null } {
  if (data.video) {
    const { t, total } = data.video;
    const follow = Math.max(MIN_FOLLOW_S, total - OUTRO_S - HOLD_S - ZOOM_S);
    if (t < follow) return { r: 0.5 - Math.cos((Math.PI * t) / follow) / 2, z: 0, outro: null };
    if (t < follow + ZOOM_S) return { r: 1, z: (t - follow) / ZOOM_S, outro: null };
    const o = t - follow - ZOOM_S - HOLD_S;
    return { r: 1, z: 1, outro: o >= 0 ? o : null };
  }
  const p = clamp(data.progress ?? 1, 0, 1);
  if (p >= 1) return { r: 1, z: 1, outro: null };
  return { r: Math.min(1, p / ZOOM_OUT_AT), z: p <= ZOOM_OUT_AT ? 0 : (p - ZOOM_OUT_AT) / (1 - ZOOM_OUT_AT), outro: null };
}

/** Câmera do quadro: centro (mundo) e escala. `r` = rota percorrida, `z` = afastamento (1 = quadro final). */
function camera(t: Track, r: number, z: number): { cx: number; cy: number; scale: number; head: number } {
  const n = t.world.length;
  const head = clamp(r, 0, 1) * (n - 1);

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

  if (z >= 1) return { cx: t.center[0], cy: t.center[1], scale: t.sFinal, head };
  if (z <= 0) return { cx: fx, cy: fy, scale: t.sFollow, head };
  // afastando: escala em log (velocidade de zoom constante) e centro indo para o meio da rota
  const e = easeInOut(z);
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
    // o detalhe (mais nítido) cobre a câmera perto; some no começo do afastamento, sem emenda
    const alpha = detailAlpha(t, cam.scale);
    if (alpha > 0) {
      ctx.save();
      ctx.globalAlpha = alpha;
      drawTiles(ctx, map.detail, c, { w: STORY_W, h: STORY_H });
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

function drawTrack(ctx: CanvasRenderingContext2D, t: Track, cam: { cx: number; cy: number; scale: number; head: number }, color: string, done: boolean) {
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

  const rings = done ? [pts[0], pts[n - 1]] : [pts[0]];
  for (const [x, y] of rings) {
    ctx.save();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(x, y, 20, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  if (!done) {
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

/** Índice e fração do ponto que está a `d` (unidades de mundo) do começo da rota. */
function at(t: Track, d: number): { i: number; f: number } {
  let lo = 0, hi = t.cum.length - 1;
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1;
    if (t.cum[m] <= d) lo = m; else hi = m;
  }
  const seg = t.cum[hi] - t.cum[lo];
  return { i: lo, f: seg > 0 ? clamp((d - t.cum[lo]) / seg, 0, 1) : 0 };
}

/** Pedaço da rota (em tela) entre as distâncias d0 e d1, com as pontas interpoladas. */
function slice(t: Track, pts: [number, number][], d0: number, d1: number): [number, number][] {
  const a = at(t, d0), b = at(t, d1);
  const lerp = (p: { i: number; f: number }): [number, number] => {
    const j = Math.min(pts.length - 1, p.i + 1);
    return [pts[p.i][0] + (pts[j][0] - pts[p.i][0]) * p.f, pts[p.i][1] + (pts[j][1] - pts[p.i][1]) * p.f];
  };
  const out = [lerp(a)];
  for (let i = a.i + 1; i <= b.i; i++) out.push(pts[i]);
  out.push(lerp(b));
  return out;
}

function strokePath(ctx: CanvasRenderingContext2D, line: [number, number][]) {
  ctx.beginPath();
  line.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  ctx.stroke();
}

/** Final 1: um cometa de luz percorre a rota inteira, da largada até a chegada. */
function drawComet(ctx: CanvasRenderingContext2D, t: Track, pts: [number, number][], o: number, color: string) {
  const u = clamp(o / COMET_END, 0, 1);
  if (u <= 0) return;
  const total = t.cum[t.cum.length - 1];
  const head = total * (u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2);
  const tail = total * 0.22;
  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.globalCompositeOperation = "lighter";
  // rastro: pedaços cada vez mais fortes e grossos até a ponta
  const K = 10;
  for (let k = 0; k < K; k++) {
    const a = Math.max(0, head - tail * (1 - k / K));
    const b = Math.max(0, head - tail * (1 - (k + 1) / K));
    if (b <= a) continue;
    const w = (k + 1) / K;
    ctx.strokeStyle = rgba("#FFFFFF", 0.1 + 0.55 * w);
    ctx.lineWidth = 6 + 10 * w;
    strokePath(ctx, slice(t, pts, a, b));
  }
  // ponta brilhante; some ao chegar, quando a onda estoura
  const fade = 1 - clamp((o - COMET_END + 0.1) / 0.2, 0, 1);
  if (fade > 0) {
    const [x, y] = slice(t, pts, head, head)[0];
    ctx.globalAlpha = fade;
    ctx.shadowColor = color;
    ctx.shadowBlur = 60;
    ctx.fillStyle = "#fff";
    ctx.beginPath(); ctx.arc(x, y, 22, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}

// brilho passando pelo símbolo: desenhado num canvas à parte, recortado no formato da logo
let shineCanvas: HTMLCanvasElement | null = null;
function drawShine(ctx: CanvasRenderingContext2D, img: HTMLImageElement, x: number, y: number, w: number, h: number, u: number) {
  const cw = Math.ceil(w), ch = Math.ceil(h);
  if (!shineCanvas) shineCanvas = document.createElement("canvas");
  const c = shineCanvas;
  if (c.width !== cw || c.height !== ch) { c.width = cw; c.height = ch; }
  const g = c.getContext("2d");
  if (!g) return;
  g.globalCompositeOperation = "source-over";
  g.clearRect(0, 0, cw, ch);
  g.drawImage(img, 0, 0, cw, ch);
  g.globalCompositeOperation = "source-in";
  const band = -cw + cw * 3 * u;
  const grad = g.createLinearGradient(band, 0, band + cw * 0.6, ch * 0.4);
  grad.addColorStop(0, "rgba(255,255,255,0)");
  grad.addColorStop(0.5, "rgba(255,255,255,0.85)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grad;
  g.fillRect(0, 0, cw, ch);
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.drawImage(c, x, y, w, h);
  ctx.restore();
}

/** Tela da marca (preto, brilho verde, traçado do treino atrás e a logo entrando). `l` = segundos desde que ela começa. */
function drawLogoScene(ctx: CanvasRenderingContext2D, t: Track | null, data: StoryLayoutData, l: number) {
  const cy = 860;
  ctx.fillStyle = "#050505";
  ctx.fillRect(0, 0, STORY_W, STORY_H);
  const glow = ctx.createRadialGradient(540, cy, 0, 540, cy, 900);
  glow.addColorStop(0, rgba(BRAND_DARK, 0.26 * easeOut(l / 0.8)));
  glow.addColorStop(1, rgba(BRAND_DARK, 0));
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, STORY_W, STORY_H);

  // o traçado do treino se desenhando atrás da logo, como uma assinatura
  if (t) {
    const box = 820;
    const sx = t.bounds.x1 - t.bounds.x0 || 1e-9, sy = t.bounds.y1 - t.bounds.y0 || 1e-9;
    const s = Math.min(box / sx, box / sy);
    const pts = t.world.map(([x, y]): [number, number] => [540 + (x - t.center[0]) * s, cy + (y - t.center[1]) * s]);
    const total = t.cum[t.cum.length - 1];
    const u = easeOut(l / 1.1);
    if (u > 0) {
      const line = slice(t, pts, 0, total * u);
      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = rgba("#FFFFFF", 0.16);
      ctx.lineWidth = 7;
      strokePath(ctx, line);
      if (u < 0.999) {
        const [x, y] = line[line.length - 1];
        ctx.shadowColor = BRAND_LIME;
        ctx.shadowBlur = 30;
        ctx.fillStyle = BRAND_LIME;
        ctx.beginPath(); ctx.arc(x, y, 9, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
    }
  }

  // símbolo: cresce passando um pouco do tamanho (backOut) e depois um brilho corre por ele
  const sym = symbol;
  const ls = (l - 0.35) / 0.65;
  if (sym?.width && ls > 0) {
    const h = 400 * (0.55 + 0.45 * backOut(ls));
    const w = (sym.width / sym.height) * h;
    ctx.save();
    ctx.globalAlpha = clamp(ls * 2, 0, 1);
    ctx.drawImage(sym, 540 - w / 2, cy - h / 2, w, h);
    ctx.restore();
    const shine = (l - 1.1) / 0.55;
    if (shine > 0 && shine < 1) drawShine(ctx, sym, 540 - w / 2, cy - h / 2, w, h, shine);
  }

  // nome KACTUS abrindo do meio para os lados
  const lw = (l - 0.8) / 0.5;
  if (data.art.width && lw > 0) {
    const h = 92;
    const w = (data.art.width / data.art.height) * h;
    const open = easeOut(lw);
    ctx.save();
    ctx.beginPath();
    ctx.rect(540 - (w / 2 + 10) * open, 1110, (w + 20) * open, h + 20);
    ctx.clip();
    ctx.globalAlpha = clamp(lw * 1.5, 0, 1);
    drawBrand(ctx, data.art, 540, 1120, h);
    ctx.restore();
  }

  // o resumo do treino fechando a cena
  const lt = (l - 1.2) / 0.4;
  if (lt > 0) {
    const a = data.activity;
    const dist = distanceParts(a.distance_m);
    const e = easeOut(lt);
    ctx.save();
    ctx.globalAlpha = e;
    txt(ctx, `${dist.value} ${dist.unit}  ·  ${formatDuration(activeSeconds(a))}`, 540, 1330 - 14 * (1 - e), { font: `700 40px ${SANS}`, color: "rgba(255,255,255,0.85)", align: "center" });
    txt(ctx, dayLabel(startDate(a)), 540, 1385 - 14 * (1 - e), { font: `500 26px ${SANS}`, color: "rgba(255,255,255,0.5)", align: "center", tracking: 4 });
    ctx.restore();
  }
}

/**
 * Final do vídeo, por cima do quadro da rota inteira: cometa → onda verde saindo
 * da chegada → a tela da marca aparece por dentro da onda e toma a tela toda.
 */
function drawOutro(ctx: CanvasRenderingContext2D, t: Track | null, cam: { cx: number; cy: number; scale: number } | null, data: StoryLayoutData, o: number) {
  let origin: [number, number] = [AX, AY];
  if (t && cam) {
    const pts = t.world.map(([x, y]): [number, number] => [AX + (x - cam.cx) * cam.scale, AY + (y - cam.cy) * cam.scale]);
    if (o < COMET_END + 0.2) drawComet(ctx, t, pts, o, data.color);
    origin = pts[pts.length - 1];
  }
  const [ox, oy] = origin;
  const corners: [number, number][] = [[0, 0], [STORY_W, 0], [0, STORY_H], [STORY_W, STORY_H]];
  const far = Math.max(...corners.map(([x, y]) => Math.hypot(x - ox, y - oy))) + 60;
  const radius = (start: number) => far * easeInOut(clamp((o - start) / WAVE_S, 0, 1));
  const rWave = radius(WAVE_START);
  const rHole = radius(WAVE_START + WAVE_LAG);
  if (rWave <= 0) return;

  // onda verde (as cores do símbolo), com uma borda clara na frente
  if (rHole < far) {
    ctx.save();
    const g = ctx.createLinearGradient(0, STORY_H, STORY_W, 0);
    g.addColorStop(0, BRAND_DARK);
    g.addColorStop(1, BRAND_LIME);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(ox, oy, rWave, 0, Math.PI * 2);
    if (rHole > 0) ctx.arc(ox, oy, rHole, 0, Math.PI * 2, true);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.8)";
    ctx.lineWidth = 4;
    ctx.beginPath(); ctx.arc(ox, oy, rWave, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  // por dentro da onda, a tela da marca
  if (rHole > 0) {
    ctx.save();
    if (rHole < far) {
      ctx.beginPath();
      ctx.arc(ox, oy, rHole, 0, Math.PI * 2);
      ctx.clip();
    }
    drawLogoScene(ctx, t, data, o - LOGO_START);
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
  // o atleta escolhe quanto o vídeo dura; só o trecho com a câmera seguindo estica
  video: { options: [15, 20, 25], default: 20 },
  available: ({ routePoints }) => routePoints.length >= 30,
  prepare({ activity }) {
    // o símbolo da marca, para o final do vídeo (sem ele, o final mostra só o nome)
    const sym = symbol ? Promise.resolve() : loadArt(SYMBOL).then((img) => { symbol = img; }, () => {});
    if (mapCache.has(activity)) return sym;
    let p = mapPending.get(activity);
    if (!p) {
      p = buildMap(activity).catch(() => { mapCache.set(activity, { overview: null, detail: null }); });
      mapPending.set(activity, p);
    }
    return Promise.all([p, sym]).then(() => {});
  },
  draw(ctx, data: StoryLayoutData) {
    const { activity: a, color } = data;
    const { r, z, outro } = timeline(data);
    const done = z >= 1;
    const bike = isBikeSport(a.sport);
    const t = track(a);

    // na tela da marca (a onda já cobriu tudo) não precisa desenhar o mapa embaixo
    if (outro != null && outro >= WAVE_START + WAVE_LAG + WAVE_S) {
      drawLogoScene(ctx, t, data, outro - LOGO_START);
      return;
    }

    // fundo: o mapa; com foto ou fundo transparente, a escolha do atleta vale mais que o mapa
    let mapped = false;
    const cam = t ? camera(t, r, z) : null;
    if (t && cam && !data.photo && !data.transparent) mapped = drawMap(ctx, mapCache.get(a), cam, t);
    if (!mapped) drawBackdrop(ctx, data, { veil: 0.6, glow: { x: 540, y: 1040, r: 800 } });
    if (!data.transparent) drawVeils(ctx);

    if (t && cam) drawTrack(ctx, t, cam, color, done);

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
    if (t && r < 1 && cam) {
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

    if (outro != null) drawOutro(ctx, t, cam, data, outro);
  },
};
