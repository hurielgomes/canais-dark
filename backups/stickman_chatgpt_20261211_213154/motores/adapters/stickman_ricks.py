from __future__ import annotations

from pathlib import Path
from typing import Any

from engine_interface import VisualEngine


class StickmanRicksEngine(VisualEngine):
    """Stickman Ricks: roteiro e direção pelo MyHub, voz local, kit original no Blender."""
    engine_id = "stickman"
    supports_independent_deliverables = True

    def validate_job(self, job: dict[str, Any]) -> None:
        if not str(job.get("canal") or "").strip() or not str(job.get("tema") or "").strip():
            raise ValueError("Canal e tema são obrigatórios.")
        formatos = [x.strip() for x in str(job.get("formatos") or "").split(",") if x.strip()]
        if "9x16" not in formatos or job.get("entrega_format") == "16x9":
            raise ValueError("O motor Stickman Ricks faz somente 9:16.")

    def build_command(self, job: dict[str, Any], root: Path, python_executable: str) -> list[str]:
        self.validate_job(job)
        command = [python_executable, "-u", str(Path(root) / "criar_stickman.py"), str(job["canal"]), str(job["tema"])]
        if int(job.get("duracao") or 0):
            command += ["--duracao", str(int(job["duracao"]))]
        if job.get("revisar"):
            command.append("--revisar")
        if job.get("simular"):
            command.append("--simular")
        pasta = str(job.get("pasta") or "").strip()
        if pasta:
            projetos = (Path(root) / "projetos").resolve()
            alvo = (projetos / pasta).resolve()
            if projetos not in alvo.parents or not alvo.is_dir():
                raise ValueError("A pasta salva para retomada não existe ou está fora de projetos/.")
            command += ["--projeto", str(alvo)]
        return command
