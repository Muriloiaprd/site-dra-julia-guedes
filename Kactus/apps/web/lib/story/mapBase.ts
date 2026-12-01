/**
 * Mapa real para os Stories: tiles do OpenStreetMap (grátis, sem chave, com CORS
 * liberado, então o canvas continua exportável para PNG e para a gravação do
 * vídeo) montados num mosaico e escurecidos uma vez, no mesmo tom do mapa do app
 * (o filtro .od-map-osm-dark: invert + hue-rotate(180°) + brilho + saturação).
 *
 * Coordenadas "mundo": Web Mercator normalizado, de 0 a 1 nos dois eixos, igual
 * ao que os tiles usam. Quem desenha a rota projeta pelos mesmos números, então
 * o traçado cai em cima das ruas.
 *
 * Política de uso do OSM: uso pessoal e leve, com o crédito "© OpenStreetMap"
 * visível na imagem. O navegador guarda os tiles em cache (Cache-Control do OSM).
 */

const TILE = 256;
const TILE_URL = (z: number, x: number, y: number) => `https://tile.openstreetmap.org/${z}/${x}/${y}.png`;
export const MAP_ATTRIBUTION = "© OpenStreetMap";
// o OSM serve até o zoom 19 (útil na câmera perto em percurso compacto, como pista)
const MAX_ZOOM = 19;
export const TILE_PX = TILE;
export const TILE_MAX_ZOOM = MAX_ZOOM;
// o Safari do iPhone recusa canvas acima de ~16,7 Mpx; folga para os outros canvas do gerador
const MAX_SIDE = 4096;
const MAX_AREA = 12_000_000;
const PARALLEL = 6;
const TILE_TIMEOUT_MS = 12_000;

export interface WorldBounds { x0: number; y0: number; x1: number; y1: number }

/** Mosaico pronto: `canvas` cobre exatamente `bounds` (em coordenadas mundo). */
export interface MapMosaic { canvas: HTMLCanvasElement; bounds: WorldBounds }

export function worldXY(lat: number, lon: number): [number, number] {
  const s = Math.sin((Math.max(-85, Math.min(85, lat)) * Math.PI) / 180);
  return [(lon + 180) / 360, 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)];
}

/** Metros por unidade de mundo na latitude dada (a circunferência da Terra encolhe com o cosseno). */
export function metersPerWorld(lat: number): number {
  return 40_075_016.686 * Math.cos((lat * Math.PI) / 180);
}

function tileRange(b: WorldBounds, z: number) {
  const n = 2 ** z;
  const tx0 = Math.max(0, Math.floor(b.x0 * n));
  const ty0 = Math.max(0, Math.floor(b.y0 * n));
  const tx1 = Math.min(n - 1, Math.floor(b.x1 * n));
  const ty1 = Math.min(n - 1, Math.floor(b.y1 * n));
  return { tx0, ty0, tx1, ty1, count: (tx1 - tx0 + 1) * (ty1 - ty0 + 1) };
}

/**
 * Maior zoom de tile que cabe nos limites de memória e de quantidade de tiles,
 * sem passar de `targetScale` (pixels de canvas por unidade de mundo no quadro mais
 * aproximado). Ampliar um tile até `maxUpscale` (padrão 1,6×) ainda fica nítido;
 * acima disso, sobe um zoom.
 */
export function pickZoom(b: WorldBounds, targetScale: number, maxTiles: number, minZoom = 1, maxUpscale = 1.6): number {
  let z = Math.min(MAX_ZOOM, Math.max(minZoom, Math.ceil(Math.log2(targetScale / maxUpscale / TILE))));
  for (; z > minZoom; z--) {
    const w = (b.x1 - b.x0) * TILE * 2 ** z;
    const h = (b.y1 - b.y0) * TILE * 2 ** z;
    if (w <= MAX_SIDE && h <= MAX_SIDE && w * h <= MAX_AREA && tileRange(b, z).count <= maxTiles) break;
  }
  return z;
}

// um tile pedido uma vez por sessão, mesmo que dois mosaicos o usem
const tileCache = new Map<string, Promise<HTMLImageElement | null>>();
let active = 0;
const queue: (() => void)[] = [];

function slot(): Promise<() => void> {
  return new Promise((resolve) => {
    const go = () => {
      active++;
      resolve(() => {
        active--;
        queue.shift()?.();
      });
    };
    if (active < PARALLEL) go();
    else queue.push(go);
  });
}

function loadTile(z: number, x: number, y: number): Promise<HTMLImageElement | null> {
  const url = TILE_URL(z, x, y);
  let p = tileCache.get(url);
  if (!p) {
    p = slot().then(
      (release) =>
        new Promise<HTMLImageElement | null>((resolve) => {
          const img = new Image();
          img.crossOrigin = "anonymous"; // sem isso o canvas fica "sujo" e o PNG/vídeo falham
          const done = (ok: boolean) => {
            clearTimeout(timer);
            release();
            resolve(ok ? img : null);
          };
          const timer = setTimeout(() => done(false), TILE_TIMEOUT_MS);
          img.onload = () => done(true);
          img.onerror = () => done(false);
          img.src = url;
        })
    );
    // tile que falhou pode tentar de novo na próxima abertura
    p.then((img) => { if (!img) tileCache.delete(url); });
    tileCache.set(url, p);
  }
  return p;
}

/**
 * Escurece no mesmo tom do mapa do app. Feito pixel a pixel (e não com ctx.filter)
 * porque o filtro de canvas não existe em todo Safari do iPhone.
 * invert → hue-rotate(180°) → brightness → saturate(0.3), cada passo limitado a 0..255
 * como no CSS.
 */
function darken(canvas: HTMLCanvasElement, brightness: number): void {
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) return;
  const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const d = img.data;
  const c = (v: number) => (v < 0 ? 0 : v > 255 ? 255 : v);
  for (let i = 0; i < d.length; i += 4) {
    const r = 255 - d[i], g = 255 - d[i + 1], b = 255 - d[i + 2];
    // hue-rotate(180deg)
    const hr = c(-0.574 * r + 1.43 * g + 0.144 * b);
    const hg = c(0.426 * r + 0.43 * g + 0.144 * b);
    const hb = c(0.426 * r + 1.43 * g - 0.856 * b);
    const br = c(hr * brightness), bg = c(hg * brightness), bb = c(hb * brightness);
    // saturate(0.3)
    d[i] = c(0.4491 * br + 0.5005 * bg + 0.0504 * bb);
    d[i + 1] = c(0.1491 * br + 0.8005 * bg + 0.0504 * bb);
    d[i + 2] = c(0.1491 * br + 0.5005 * bg + 0.3504 * bb);
  }
  ctx.putImageData(img, 0, 0);
}

/**
 * Monta o mosaico que cobre `bounds` no zoom `z`, já escurecido. Devolve null se
 * metade ou mais dos tiles não vierem (sem internet, OSM fora): aí o modelo
 * desenha sem mapa em vez de um quadriculado com buracos.
 */
export async function loadMosaic(bounds: WorldBounds, z: number, brightness = 0.8): Promise<MapMosaic | null> {
  const n = 2 ** z;
  const { tx0, ty0, tx1, ty1, count } = tileRange(bounds, z);
  const px0 = bounds.x0 * n * TILE, py0 = bounds.y0 * n * TILE;
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round((bounds.x1 - bounds.x0) * n * TILE));
  canvas.height = Math.max(1, Math.round((bounds.y1 - bounds.y0) * n * TILE));
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;
  ctx.fillStyle = "#f2efe9"; // fundo claro do OSM: vira o cinza-escuro do mapa depois do darken
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  const jobs: Promise<boolean>[] = [];
  for (let ty = ty0; ty <= ty1; ty++) {
    for (let tx = tx0; tx <= tx1; tx++) {
      jobs.push(
        loadTile(z, tx, ty).then((img) => {
          if (!img) return false;
          ctx.drawImage(img, Math.round(tx * TILE - px0), Math.round(ty * TILE - py0), TILE, TILE);
          return true;
        })
      );
    }
  }
  const ok = (await Promise.all(jobs)).filter(Boolean).length;
  if (ok < count / 2) return null;
  darken(canvas, brightness);
  return { canvas, bounds };
}

/**
 * Tiles soltos de um zoom, já escurecidos, só os que a câmera vai mostrar. Serve
 * para a câmera perto: um mosaico único cobrindo a rota inteira estoura o limite
 * de canvas do iPhone em rota longa e obrigava a baixar o zoom (mapa borrado).
 */
export interface TileSet { z: number; tiles: Map<string, HTMLCanvasElement> }

const tileKey = (x: number, y: number) => `${x},${y}`;

/** Tiles do zoom `z` que cobrem a área `b` (para juntar num Set antes de baixar). */
export function tilesIn(b: WorldBounds, z: number, into: Set<string>): void {
  const { tx0, ty0, tx1, ty1 } = tileRange(b, z);
  for (let y = ty0; y <= ty1; y++) for (let x = tx0; x <= tx1; x++) into.add(tileKey(x, y));
}

/** Baixa e escurece os tiles pedidos. null se metade ou mais falhar. */
export async function loadTiles(z: number, keys: Set<string>, brightness = 0.8): Promise<TileSet | null> {
  const tiles = new Map<string, HTMLCanvasElement>();
  await Promise.all(
    [...keys].map(async (k) => {
      const [x, y] = k.split(",").map(Number);
      const img = await loadTile(z, x, y);
      if (!img) return;
      const c = document.createElement("canvas");
      c.width = TILE;
      c.height = TILE;
      const g = c.getContext("2d");
      if (!g) return;
      g.drawImage(img, 0, 0, TILE, TILE);
      darken(c, brightness);
      tiles.set(k, c);
    })
  );
  if (tiles.size < keys.size / 2) return null;
  return { z, tiles };
}

/**
 * Desenha os tiles visíveis na câmera dada (mesma convenção do drawMosaic). As
 * bordas de cada tile caem em pixel inteiro, para não aparecer fresta entre eles.
 */
export function drawTiles(
  ctx: CanvasRenderingContext2D,
  set: TileSet,
  cam: { cx: number; cy: number; scale: number; ax: number; ay: number },
  view: { w: number; h: number }
): void {
  const n = 2 ** set.z;
  const wx = (px: number) => cam.cx + (px - cam.ax) / cam.scale;
  const wy = (py: number) => cam.cy + (py - cam.ay) / cam.scale;
  const tx0 = Math.floor(wx(0) * n), tx1 = Math.floor(wx(view.w) * n);
  const ty0 = Math.floor(wy(0) * n), ty1 = Math.floor(wy(view.h) * n);
  const sx = (tx: number) => Math.round(cam.ax + (tx / n - cam.cx) * cam.scale);
  const sy = (ty: number) => Math.round(cam.ay + (ty / n - cam.cy) * cam.scale);
  ctx.save();
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  for (let ty = ty0; ty <= ty1; ty++) {
    for (let tx = tx0; tx <= tx1; tx++) {
      const c = set.tiles.get(tileKey(tx, ty));
      if (!c) continue;
      const x = sx(tx), y = sy(ty);
      ctx.drawImage(c, x, y, sx(tx + 1) - x, sy(ty + 1) - y);
    }
  }
  ctx.restore();
}

/**
 * Desenha o mosaico na câmera dada: o ponto de mundo (cx, cy) fica em (ax, ay)
 * do canvas, com `scale` pixels por unidade de mundo. Desenha a imagem inteira
 * deslocada (e não um recorte da origem), porque recorte fora da imagem some no
 * Safari antigo; o próprio canvas corta o que sobra.
 */
export function drawMosaic(
  ctx: CanvasRenderingContext2D,
  m: MapMosaic,
  cam: { cx: number; cy: number; scale: number; ax: number; ay: number }
): void {
  const { bounds: b } = m;
  const x = cam.ax + (b.x0 - cam.cx) * cam.scale;
  const y = cam.ay + (b.y0 - cam.cy) * cam.scale;
  const w = (b.x1 - b.x0) * cam.scale;
  const h = (b.y1 - b.y0) * cam.scale;
  ctx.save();
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(m.canvas, x, y, w, h);
  ctx.restore();
}
