"""Executa o smoke test Ricksclips pela fila da Fábrica e empacota um MP4 silencioso.

Esta etapa valida o caminho Fábrica -> adaptador -> renderer original -> MP4.
Ainda NÃO converte o tema/roteiro do job em cenas novas e não gera voz/legendas.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import json
import unicodedata
from pathlib import Path


def emit(msg: str) -> None:
    print(msg, flush=True)


def run(cmd: list[str], cwd: Path, env=None) -> None:
    emit("$ " + subprocess.list2cmdline(cmd))
    proc = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    assert proc.stdout is not None
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            emit(line)
    code = proc.wait()
    if code:
        raise RuntimeError(f"Comando terminou com código {code}: {cmd[0]}")


def safe_slug(value: str, fallback: str = "stickman") -> str:
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_-").lower()
    return (value[:48] or fallback)


def create_delivery(projects_root: Path, canal: str, tema: str, job_id: str,
                    source_mp4: Path, categoria: str = "curiosidades") -> tuple[Path, Path]:
    """Publica o MP4 no contrato de pastas consumido por app.lista_videos()."""
    canal = str(canal or "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", canal):
        raise ValueError("Nome de canal inválido para registrar o vídeo.")
    projects_root = projects_root.resolve()
    channel_root = (projects_root / canal).resolve()
    if projects_root not in channel_root.parents:
        raise ValueError("Pasta de canal fora de projetos/.")
    if not source_mp4.is_file() or source_mp4.stat().st_size < 100_000:
        raise ValueError("MP4 de origem ausente ou inválido.")
    title = str(tema or "Demonstração Stickman Ricksclips").strip()[:160]
    suffix = safe_slug(str(job_id), "job")[-12:]
    folder = channel_root / f"stickman_{safe_slug(title)}_{suffix}"
    folder.mkdir(parents=True, exist_ok=True)
    output_dir = folder / "saida"
    output_dir.mkdir(exist_ok=True)
    filename = f"{safe_slug(title, 'stickman')}_9x16.mp4"
    destination = output_dir / filename
    shutil.copy2(source_mp4, destination)
    metadata = {
        "titulo": title,
        "descricao": "Demonstração beta do motor visual Stickman Ricksclips. História original de demonstração do kit.",
        "tags": ["stickman", "ricksclips", "beta"],
        "categoria": categoria,
        "motor": "stickman",
        "formato": "9x16",
        "job_id": str(job_id),
    }
    (folder / "roteiro.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "publicacao.txt").write_text(
        f"Demonstração beta Stickman Ricksclips\nTítulo do job: {title}\n"
        "Atenção: o vídeo ainda utiliza a história fixa de demonstração do kit.\n",
        encoding="utf-8",
    )
    return folder, destination


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--job-id", default="teste")
    ap.add_argument("--canal", default="")
    ap.add_argument("--tema", default="")
    ap.add_argument("--categoria", default="curiosidades")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    root = Path(__file__).resolve().parents[2]
    allowed = (root / "projetos" / "stickman_ricks").resolve()
    if allowed not in project.parents or not (project / "web" / "story.js").is_file():
        emit("ERRO: projeto de demonstração não encontrado. Execute prepare_project.py --slug teste-stickman --overwrite e instale Playwright nessa pasta.")
        return 2
    node = shutil.which("node")
    ffmpeg = shutil.which("ffmpeg")
    if not node:
        emit("ERRO: Node.js não encontrado no PATH.")
        return 2
    if not ffmpeg:
        emit("ERRO: FFmpeg não encontrado no PATH.")
        return 2
    if not (project / "node_modules" / "playwright").is_dir():
        emit("ERRO: Playwright não está instalado no projeto-demo. Abra a pasta teste-stickman e execute: npm install playwright")
        return 2

    story = (project / "web" / "story.js").read_text(encoding="utf-8")
    match = re.search(r"\bTOTAL\s*=\s*(\d+)", story)
    if not match:
        emit("ERRO: não consegui identificar TOTAL de frames em web/story.js.")
        return 2
    total = int(match.group(1))
    if total < 2 or total > 20000:
        emit(f"ERRO: quantidade de frames fora do limite de segurança: {total}.")
        return 2

    frames = project / "frames"
    frames.mkdir(exist_ok=True)
    for old in frames.glob("f*.jpg"):
        old.unlink()
    render_dir = project / "Rendered"
    render_dir.mkdir(exist_ok=True)
    job_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.job_id).strip("_")[:40] or "teste"
    output = render_dir / f"stickman_ricks_demo_{job_slug}.mp4"

    emit("[1/5] Stickman Ricksclips — teste beta da Fábrica")
    emit(f"Canal: {args.canal} | Tema solicitado: {args.tema}")
    emit("AVISO: o tema é registrado no job, mas esta demonstração usa a história fixa original do kit.")
    emit(f"Projeto: {project}")
    emit("[2/5] Limpando frames antigos e preparando renderização")
    emit(f"[3/5] Renderizando {total} frames pela engine original (9:16)")
    env = dict(os.environ)
    run([node, "render_pc.mjs", "frames", f"0-{total - 1}"], project, env)
    missing = [i for i in range(total) if not (frames / f"f{i:04d}.jpg").is_file()]
    if missing:
        emit(f"ERRO: render incompleto; faltam {len(missing)} frames. Primeiro ausente: {missing[0]}.")
        return 2
    emit("[4/5] Montando MP4 de demonstração (sem narração/legendas nesta fase)")
    run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "30",
         "-start_number", "0", "-i", str(frames / "f%04d.jpg"), "-frames:v", str(total),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", "-an", str(output)], project)
    if not output.is_file() or output.stat().st_size < 100_000:
        emit("ERRO: MP4 não foi criado corretamente.")
        return 2
    emit("[5/5] Registrando entrega na biblioteca de Vídeos Prontos")
    channel_file = root / "canais" / args.canal / "canal.json"
    if not channel_file.is_file():
        emit(f"ERRO: canal '{args.canal}' não existe em canais/.")
        return 2
    delivery_folder, delivery_mp4 = create_delivery(
        root / "projetos", args.canal, args.tema, args.job_id, output, args.categoria
    )
    # O worker da Fábrica usa esta linha para vincular o job à pasta do projeto.
    emit(f"Projeto: {delivery_folder}")
    thumbnail = delivery_folder / "miniatura.jpg"
    thumb_cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(delivery_mp4),
                 "-frames:v", "1", "-q:v", "2", str(thumbnail)]
    thumb = subprocess.run(thumb_cmd, cwd=str(project), capture_output=True, text=True)
    if thumb.returncode != 0 or not thumbnail.is_file():
        emit("AVISO: não foi possível gerar miniatura; o vídeo foi registrado mesmo assim.")
    emit(f"Saída: {delivery_mp4}")
    emit(f"Duração aproximada: {total / 30:.1f}s | Resolução: 1080x1920 | Áudio: ainda não integrado")
    emit("Vídeo registrado em Vídeos Prontos.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        emit(f"ERRO: {exc}")
        raise SystemExit(2)
