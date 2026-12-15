from __future__ import annotations

from pathlib import Path
from typing import Any

from engine_interface import VisualEngine

def estilos_validos() -> set[str]:
    try:
        import agente_explainer
        return set(agente_explainer.listar_estilos()) | {"corkboard"}
    except Exception:
        return {"corkboard"}


DIRETORES_VALIDOS = {"auto", "local", "myhub", "agente"}


class ExplainerCodeEngine(VisualEngine):
    """Motor explainer_code: cenas em codigo (Three.js/Canvas) renderizadas no Chromium -> criar_explainer.py."""
    engine_id = "explainer_code"
    supports_independent_deliverables = True

    def validate_job(self, job: dict[str, Any]) -> None:
        canal = str(job.get("canal", ""))
        tema = str(job.get("tema", "")).strip()
        formatos = [x.strip() for x in str(job.get("formatos") or "").split(",") if x.strip()]
        if not canal or not tema:
            raise ValueError("Canal e tema sao obrigatorios.")
        if not formatos or any(x not in ("16x9", "9x16") for x in formatos):
            raise ValueError("O motor explainer_code aceita apenas os formatos 16x9 e 9x16.")
        estilo = str(job.get("estilo") or "magnates-corkboard")
        validos = estilos_validos()
        if estilo not in validos:
            raise ValueError(f"Estilo explainer_code invalido: {estilo}. Opcoes: {', '.join(sorted(validos))}.")
        if str(job.get("diretor") or "agente") not in DIRETORES_VALIDOS:
            raise ValueError(f"Diretor invalido. Opcoes: {', '.join(sorted(DIRETORES_VALIDOS))}.")

    def build_command(self, job: dict[str, Any], root: Path, python_executable: str) -> list[str]:
        self.validate_job(job)
        command = [python_executable, "-u", str(root / "criar_explainer.py"),
                   job["canal"], job["tema"], "--formatos", job["formatos"],
                   "--categoria", str(job.get("categoria") or "curiosidades"),
                   "--estilo", str(job.get("estilo") or "magnates-corkboard"),
                   "--diretor", str(job.get("diretor") or "agente")]
        if int(job.get("duracao") or 0):
            command += [str(x) for x in ("--duracao", int(job["duracao"]))]
        if job.get("entrega_format"):
            command += ["--entrega-format", str(job["entrega_format"])]
        if job.get("perfil"):
            command += ["--perfil", str(job["perfil"])]
        if job.get("revisar"):
            command.append("--revisar")
        if job.get("simular"):
            command.append("--simular")
        relative_project = str(job.get("pasta") or "").strip()
        if relative_project:
            project_dir = (root / "projetos" / relative_project).resolve()
            projects_root = (root / "projetos").resolve()
            if projects_root not in project_dir.parents or not project_dir.is_dir():
                raise ValueError("A pasta salva para retomada nao existe ou esta fora de projetos/.")
            command += ["--projeto", str(project_dir)]
        return command
