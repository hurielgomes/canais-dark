from __future__ import annotations

from pathlib import Path
from typing import Any

from engine_interface import VisualEngine


class StickmanRicksEngine(VisualEngine):
    """Motor Ricksclips: roteiro próprio, elenco/cartões Ricks e sets Blender toon."""
    engine_id = "stickman"
    supports_independent_deliverables = True

    def validate_job(self, job: dict[str, Any]) -> None:
        if not str(job.get("canal") or "").strip():
            raise ValueError("Canal não informado.")
        if not str(job.get("tema") or "").strip():
            raise ValueError("Tema não informado.")
        formatos = [x.strip() for x in str(job.get("formatos") or "").split(",") if x.strip()]
        if formatos != ["9x16"]:
            raise ValueError("O motor Stickman Ricksclips está disponível somente em 9:16 nesta integração.")

    def build_command(self, job: dict[str, Any], root: Path, python_executable: str) -> list[str]:
        self.validate_job(job)
        runner = (Path(root) / "motores" / "stickman_ricks" / "runtime" / "run_dynamic_story.py").resolve()
        command = [
            python_executable, "-u", str(runner),
            "--job-id", str(job.get("id") or "stickman"),
            "--canal", str(job.get("canal") or ""),
            "--tema", str(job.get("tema") or ""),
            "--categoria", str(job.get("categoria") or "curiosidades"),
        ]
        if int(job.get("duracao") or 0): command += ["--duracao", str(int(job["duracao"]))]
        if job.get("simular"): command.append("--simular")
        mode=str(job.get("render_mode") or "both").lower()
        if mode not in ("browser","blender","both"): raise ValueError("render_mode deve ser browser, blender ou both.")
        command += ["--render-mode", mode]
        return command

    def capabilities(self) -> dict[str, Any]:
        return {
            "engine_id": self.engine_id,
            "formats": ["9x16"],
            "supports_independent_deliverables": True,
            "mode": "dynamic_ricksclips",
            "audio": "voicebox_kokoro",
            "dynamic_story_generation": True,
            "world_renderer": ["browser_canvas_preview", "blender_eevee"],
            "render_modes": ["browser", "blender", "both"],
        }
