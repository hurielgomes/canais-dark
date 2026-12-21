from __future__ import annotations

from pathlib import Path
from typing import Any

from engine_interface import VisualEngine


class ZackStyleEngine(VisualEngine):
    """Zack Style 3D: historia "o que acontece se..." e direcao 3D em JSON pelo MyHub, voz local, runtime Three.js fixo no Chromium."""
    engine_id = "zack_style"
    supports_independent_deliverables = True

    def validate_job(self, job: dict[str, Any]) -> None:
        if not str(job.get("canal") or "").strip() or not str(job.get("tema") or "").strip():
            raise ValueError("Canal e tema sao obrigatorios.")
        formatos = [x.strip() for x in str(job.get("formatos") or "").split(",") if x.strip()]
        if not formatos or any(x not in ("16x9", "9x16") for x in formatos):
            raise ValueError("O motor Zack Style aceita apenas os formatos 16x9 e 9x16.")

    def build_command(self, job: dict[str, Any], root: Path, python_executable: str) -> list[str]:
        self.validate_job(job)
        command = [python_executable, "-u", str(Path(root) / "criar_zack.py"), str(job["canal"]), str(job["tema"]),
                   "--formatos", str(job["formatos"]), "--categoria", str(job.get("categoria") or "curiosidades")]
        if int(job.get("duracao") or 0):
            command += ["--duracao", str(int(job["duracao"]))]
        if job.get("entrega_format"):
            command += ["--entrega-format", str(job["entrega_format"])]
        if job.get("perfil"):
            command += ["--perfil", str(job["perfil"])]
        if job.get("revisar"):
            command.append("--revisar")
        if job.get("simular"):
            command.append("--simular")
        pasta = str(job.get("pasta") or "").strip()
        if pasta:
            projetos = (Path(root) / "projetos").resolve()
            alvo = (projetos / pasta).resolve()
            if projetos not in alvo.parents or not alvo.is_dir():
                raise ValueError("A pasta salva para retomada nao existe ou esta fora de projetos/.")
            command += ["--projeto", str(alvo)]
        return command
