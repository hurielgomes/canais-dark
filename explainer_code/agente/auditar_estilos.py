#!/usr/bin/env python3
"""Auditoria estatica da biblioteca Explainer Code.

Verifica a integridade dos 132 pacotes de estilo e compatibilidade estrutural
com o runtime local. Nao substitui o QA visual em Chromium.
Uso: python explainer_code/agente/auditar_estilos.py [--json relatorio.json]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STYLES = ROOT / "estilos"


def audit_style(folder: Path) -> dict:
    slug = folder.name
    issues: list[str] = []
    required = ("skill.md", "STYLE.md", "style.json", "demo.html")
    for name in required:
        if not (folder / name).is_file():
            issues.append(f"arquivo obrigatorio ausente: {name}")

    try:
        meta = json.loads((folder / "style.json").read_text(encoding="utf-8"))
    except Exception as exc:
        meta = {}
        issues.append(f"style.json invalido: {exc}")

    demo_path = folder / "demo.html"
    demo = demo_path.read_text(encoding="utf-8", errors="replace") if demo_path.is_file() else ""
    if not re.search(r"/core/runtime/stage\.js", demo):
        issues.append("demo nao importa o runtime local ExplainerStage")
    if not re.search(r"new\s+ExplainerStage\s*\(", demo):
        issues.append("demo nao instancia ExplainerStage")
    if not re.search(r"\.\s*start\s*\(", demo):
        issues.append("demo nao chama .start(...)")
    if not re.search(r"<script\b[^>]*type=[\"']module[\"']", demo, re.I):
        issues.append("demo sem script module")
    uses_three = bool(re.search(r"from\s*[\"']three[\"']|import\s*\(\s*[\"']three[\"']", demo))
    has_importmap = bool(re.search(r"<script\b[^>]*type=[\"']importmap[\"']", demo, re.I))
    if uses_three and not has_importmap:
        issues.append("importa Three.js sem importmap local")
    supports = set(meta.get("supports") or [])
    if not {"16:9", "9:16"}.issubset(supports):
        issues.append(f"metadados sem suporte declarado aos dois formatos: {sorted(supports)}")
    if meta.get("id") and meta["id"] != slug:
        issues.append(f"ID do style.json ({meta['id']}) diferente do slug da pasta ({slug})")
    if demo and not re.search(r"</html>\s*$", demo, re.I):
        issues.append("demo HTML nao termina em </html>")

    size = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
    if size > 30 * 1024 * 1024:
        issues.append(f"referencias do estilo excedem o limite total de upload do Bridge: {size / 1024 / 1024:.1f} MB")
    for p in folder.rglob("*"):
        if p.is_file() and p.stat().st_size > 12 * 1024 * 1024:
            issues.append(f"arquivo excede limite individual de upload do Bridge: {p.name} ({p.stat().st_size / 1024 / 1024:.1f} MB)")

    return {
        "slug": slug,
        "title": meta.get("titleEn", slug),
        "uses_three": uses_three,
        "has_importmap": has_importmap,
        "supports": sorted(supports),
        "size_bytes": size,
        "ok": not issues,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", dest="json_path")
    args = parser.parse_args()
    results = [audit_style(p) for p in sorted(STYLES.iterdir()) if p.is_dir() and (p / "demo.html").exists()]
    failures = [r for r in results if not r["ok"]]
    report = {
        "styles_found": len(results),
        "styles_passed": len(results) - len(failures),
        "styles_failed": len(failures),
        "visual_qa_performed": False,
        "results": results,
    }
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, ensure_ascii=False, indent=2))
    for item in failures:
        print(f"\n[FAIL] {item['slug']}: " + "; ".join(item["issues"]))
    if args.json_path:
        out = Path(args.json_path).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nRelatorio completo: {out}")
    if not failures:
        print("\nTodos os estilos passaram na auditoria estrutural. Isso nao equivale a aprovacao visual.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
