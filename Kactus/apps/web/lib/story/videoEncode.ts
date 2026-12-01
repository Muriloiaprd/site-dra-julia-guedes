/**
 * Vídeo do Story gerado quadro a quadro (WebCodecs + MP4 via mediabunny), em vez
 * de gravar a tela em tempo real com o MediaRecorder.
 *
 * Por quê: o MediaRecorder do iPhone grava "ao vivo" com o codificador em modo
 * tempo real. Com o mapa se mexendo (muito detalhe fino), ele baixa a qualidade
 * para dar conta e ainda pula quadros quando o desenho atrasa. Aqui cada quadro
 * é desenhado no tempo exato (30 fps cravados), o codificador trabalha em modo
 * "qualidade" e a taxa de bits é alta. Se o aparelho não tiver WebCodecs com
 * H.264, o gerador volta para o MediaRecorder.
 *
 * A biblioteca só é baixada na hora de gerar (import dinâmico).
 */

export const VIDEO_FPS = 30;
// 16 Mbps: 1080×1920 com mapa em movimento fica limpo; 20 s ≈ 40 MB, aceito pelo Instagram
const BITRATE = 16_000_000;

// MessageChannel e não setTimeout: em aba no fundo o setTimeout vira 1 s e a geração se arrastaria
function yieldToBrowser(): Promise<void> {
  return new Promise((resolve) => {
    const ch = new MessageChannel();
    ch.port1.onmessage = () => resolve();
    ch.port2.postMessage(0);
  });
}

/** O navegador gera MP4 H.264 nesse tamanho? (iPhone com iOS 17+, Chrome, Edge) */
export async function canEncodeStory(width: number, height: number): Promise<boolean> {
  if (typeof window === "undefined" || typeof VideoEncoder === "undefined") return false;
  try {
    const { canEncodeVideo, Quality } = await import("mediabunny");
    return await canEncodeVideo("avc", { width, height, quality: new Quality({ bitrate: BITRATE }) });
  } catch {
    return false;
  }
}

/**
 * Desenha `draw(ms)` para cada quadro, de 0 até `totalMs`, e devolve o MP4.
 * O canvas mostra o vídeo se desenhando enquanto gera (no ritmo do aparelho).
 */
export async function encodeStoryVideo(
  canvas: HTMLCanvasElement,
  totalMs: number,
  draw: (ms: number) => void,
  onProgress: (fraction: number) => void
): Promise<Blob> {
  const { BufferTarget, CanvasSource, Mp4OutputFormat, Output, Quality } = await import("mediabunny");
  const target = new BufferTarget();
  const output = new Output({ format: new Mp4OutputFormat({ fastStart: "in-memory" }), target });
  const source = new CanvasSource(canvas, {
    codec: "avc",
    quality: new Quality({ bitrate: BITRATE, bitrateMode: "variable" }),
    keyFrameInterval: 1,
    latencyMode: "quality",
  });
  output.addVideoTrack(source, { frameRate: VIDEO_FPS });
  await output.start();

  const frames = Math.max(1, Math.round((totalMs / 1000) * VIDEO_FPS));
  let lastYield = performance.now();
  try {
    for (let i = 0; i < frames; i++) {
      draw((i * 1000) / VIDEO_FPS);
      await source.add(i / VIDEO_FPS, 1 / VIDEO_FPS);
      // devolve a vez ao navegador de tempos em tempos: a barra de progresso e a prévia se atualizam
      if (performance.now() - lastYield > 60) {
        onProgress((i + 1) / frames);
        await yieldToBrowser();
        lastYield = performance.now();
      }
    }
    await output.finalize();
  } catch (e) {
    await output.cancel().catch(() => {});
    throw e;
  }
  onProgress(1);
  if (!target.buffer) throw new Error("O vídeo saiu vazio");
  return new Blob([target.buffer], { type: "video/mp4" });
}
