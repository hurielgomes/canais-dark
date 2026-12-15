// [explainer_code] Python portatil: EXPLAINER_PYTHON (definido pela Fabrica) > python no Windows > python3.
import os from "node:os";
export const PY = process.env.EXPLAINER_PYTHON || (os.platform() === "win32" ? "python" : "python3");
