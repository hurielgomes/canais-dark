// [explainer_code] Detecta "rodado pela linha de comando" de forma portatil.
// O original comparava import.meta.url com `file://${process.argv[1]}`, que nunca e verdadeiro no Windows
// (file:///C:/... vs C:\...) e fazia o CLI sair em silencio sem gerar nada.
import { pathToFileURL } from "node:url";
export const isMain = (metaUrl) => {
  try { return Boolean(process.argv[1]) && pathToFileURL(process.argv[1]).href === metaUrl; } catch { return false; }
};
