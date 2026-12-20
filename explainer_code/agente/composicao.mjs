// QA de composicao: mede quanto do quadro os desenhos ocupam (desenhos pequenos = muito branco).
// Calibrado com o demo oficial do estilo pharma-moa-whiteboard: mediana de "ocupacao" 29% em 9:16 e 44% em 16:9.

/** Fracao de pixels de "tinta" (diferentes do fundo) na area central do quadro, sem a faixa do titulo e da marca d'agua. */
export function composicaoQuadro(data, w, h, aspect = "9:16") {
  const hist = new Map();
  for (let i = 0; i < data.length; i += 4) {
    const k = ((data[i] >> 4) << 8) | ((data[i + 1] >> 4) << 4) | (data[i + 2] >> 4);
    hist.set(k, (hist.get(k) || 0) + 1);
  }
  let bgK = 0, best = -1;
  for (const [k, n] of hist) if (n > best) { best = n; bgK = k; }
  const bg = [((bgK >> 8) & 15) * 16 + 8, ((bgK >> 4) & 15) * 16 + 8, (bgK & 15) * 16 + 8];
  const top = Math.round(h * (aspect === "9:16" ? 0.15 : 0.20)), bot = Math.round(h * 0.90);
  let ink = 0, area = 0;
  for (let y = top; y < bot; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4; area++;
    if (Math.max(Math.abs(data[i] - bg[0]), Math.abs(data[i + 1] - bg[1]), Math.abs(data[i + 2] - bg[2])) > 48) ink++;
  }
  return area ? ink / area : 0;
}

const REF = { "9:16": 29, "16:9": 44 };
const MIN_CENA = { "9:16": 0.09, "16:9": 0.13 };

/** ocupacoes: uma por cena (amostra no fim da revelacao). Devolve o texto do problema ou null. */
export function avaliarComposicao(ocupacoes, aspect) {
  if (!ocupacoes.length) return null;
  const min = MIN_CENA[aspect] ?? 0.09;
  const ord = [...ocupacoes].sort((a, b) => a - b);
  const mediana = ord[Math.floor(ord.length / 2)];
  const fracas = ocupacoes.map((o, i) => (o < min ? i + 1 : 0)).filter(Boolean);
  if (fracas.length <= ocupacoes.length * 0.25 && mediana >= min * 1.35) return null;
  return `Composicao fraca: os desenhos ocupam so ${(mediana * 100).toFixed(0)}% do quadro (o demo do estilo ocupa ~${REF[aspect] ?? 29}%) ` +
    `e as cenas ${fracas.slice(0, 8).join(", ") || "-"} estao quase vazias. Aumente a ESCALA do desenho principal ` +
    `(em 9:16 use cerca de 1.8x a 2.6x sobre o tamanho do kit), desenhe o contexto inteiro (corpo/orgao grande e detalhado), ` +
    `e some 3 ou mais elementos animados por cena (particulas, setas que se desenham, marcadores) distribuidos na area segura.`;
}
