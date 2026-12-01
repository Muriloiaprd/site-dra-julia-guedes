import L from "leaflet";

/**
 * Tiles escuros (Stadia Maps "Alidade Smooth Dark", sobre dados OpenStreetMap).
 * Sem chave, a Stadia so libera localhost: pelo iPhone (Tailscale, *.ts.net)
 * ela responde 401 com uma IMAGEM de erro ("401 Error" + QR code). O navegador
 * mostra essa imagem como se fosse o mapa e o "tileerror" do Leaflet nunca
 * dispara, entao o fallback por erro sozinho nao resolve.
 * Por isso: fora do localhost e sem NEXT_PUBLIC_STADIA_API_KEY, vai direto no
 * OSM escurecido; com chave (ou no localhost), um teste unico com fetch confere
 * o status de verdade e troca para o OSM se a Stadia recusar.
 * O antigo CARTO passou a exigir chave (tambem devolve imagem de erro com 200).
 */
const STADIA_KEY = process.env.NEXT_PUBLIC_STADIA_API_KEY;
const STADIA_QS = STADIA_KEY ? `?api_key=${STADIA_KEY}` : "";

export const DARK_TILES = `https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png${STADIA_QS}`;
export const DARK_TILES_NO_LABELS = `https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png${STADIA_QS}`;
export const TILE_ATTRIBUTION =
  '&copy; <a href="https://stadiamaps.com/" target="_blank">Stadia Maps</a> ' +
  '&copy; <a href="https://openmaptiles.org/" target="_blank">OpenMapTiles</a> ' +
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OSM</a>';

/** Fallback sem chave nenhuma: OSM padrao (claro), escurecido via filtro CSS (.od-map-osm-dark). */
export const FALLBACK_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
export const FALLBACK_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a>';

const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]", "::1"]);

/** A Stadia sem chave so atende localhost; com chave, atende qualquer endereco liberado no painel dela. */
function stadiaMayWork(): boolean {
  if (STADIA_KEY) return true;
  return typeof window !== "undefined" && LOCAL_HOSTS.has(window.location.hostname);
}

// um teste por carregamento da pagina, compartilhado por todos os mapas
let stadiaProbe: Promise<boolean> | null = null;

/** Pede um tile de verdade e olha o status (a Stadia libera CORS). Erro de rede conta como recusa. */
function probeStadia(): Promise<boolean> {
  if (!stadiaProbe) {
    stadiaProbe = fetch(`https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/0/0/0.png${STADIA_QS}`, { cache: "force-cache" })
      .then((r) => r.ok)
      .catch(() => false);
  }
  return stadiaProbe;
}

/**
 * Adiciona a camada de tiles: Stadia escuro quando ela atende este endereco,
 * senao OSM padrao escurecido via CSS, sem nunca mostrar a imagem de erro.
 */
export function addBaseLayer(map: L.Map, containerEl: HTMLElement, noLabels = false): L.TileLayer {
  if (!stadiaMayWork()) {
    containerEl.classList.add("od-map-osm-dark");
    return L.tileLayer(FALLBACK_TILES, { attribution: FALLBACK_ATTRIBUTION, maxZoom: 19 }).addTo(map);
  }

  const layer = L.tileLayer(noLabels ? DARK_TILES_NO_LABELS : DARK_TILES, { attribution: TILE_ATTRIBUTION, maxZoom: 19 }).addTo(map);
  let switched = false;
  const useFallback = () => {
    // o mapa pode ter sido fechado antes de o teste responder
    if (switched || !map.hasLayer(layer)) return;
    switched = true;
    containerEl.classList.add("od-map-osm-dark");
    layer.setUrl(FALLBACK_TILES);
    map.attributionControl.removeAttribution(TILE_ATTRIBUTION);
    map.attributionControl.addAttribution(FALLBACK_ATTRIBUTION);
  };
  layer.once("tileerror", useFallback);
  probeStadia().then((ok) => { if (!ok) useFallback(); });
  return layer;
}

/** Desenha a rota com um "glow" (polyline larga e translucida por baixo). */
export function addGlowRoute(map: L.Map, coords: [number, number][], color = "#00FF66", weight = 3): L.Polyline {
  L.polyline(coords, { color, weight: weight * 4, opacity: 0.12, lineCap: "round", lineJoin: "round", interactive: false }).addTo(map);
  L.polyline(coords, { color, weight: weight * 2, opacity: 0.22, lineCap: "round", lineJoin: "round", interactive: false }).addTo(map);
  return L.polyline(coords, { color, weight, opacity: 1, lineCap: "round", lineJoin: "round" }).addTo(map);
}

export function routeMarker(color: string, size = 12, ring = "#0A0A0A"): L.DivIcon {
  return L.divIcon({
    className: "",
    html: `<div style="width:${size}px;height:${size}px;border-radius:50%;background:${color};border:2px solid ${ring};box-shadow:0 0 0 3px ${color}40,0 0 12px ${color}"></div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}
