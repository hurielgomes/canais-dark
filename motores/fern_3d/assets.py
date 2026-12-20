"""assets.py - satelite Esri e fotos de arquivo do Wikimedia Commons, com fallback total (sem rede o video sai igual).

Fotos: so licencas livres (dominio publico, CC0, CC BY, CC BY-SA). Autor/licenca vao para creditos_fotos.txt e para a
descricao da publicacao (CC BY e BY-SA EXIGEM atribuicao). Nunca use foto sem conferir: o relatorio lista cada uma.
"""
from __future__ import annotations

import concurrent.futures
import io
import json
import math
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "CanaisDarkFern3D/1.0 (documentary video tool; contact: local)"
_REDE = {"ok": None}


def _rede_ok() -> bool:
    if _REDE["ok"] is None:
        try:
            urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?action=query&format=json", headers={"User-Agent": UA}), timeout=6).read(10)
            _REDE["ok"] = True
        except Exception:  # noqa: BLE001
            _REDE["ok"] = False
    return _REDE["ok"]


def _latlon_tile(lat, lon, z):
    n = 2.0 ** z
    xt = (lon + 180.0) / 360.0 * n
    yt = (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n
    return xt, yt


def _tile(z, x, y):
    url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for k in range(3):
        try:
            from PIL import Image
            with urllib.request.urlopen(req, timeout=15) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception:  # noqa: BLE001
            time.sleep(0.4 * (k + 1))
    return None


def baixar_satelite(lat: float, lon: float, zoom: int, destino: Path, log=print, cols=5, rows=4) -> Path | None:
    """Mosaico 5x4 de tiles Esri World_Imagery. Devolve None se a rede falhar (o runtime desenha um mapa procedural)."""
    if not _rede_ok():
        log("   sem rede: o mapa de satelite sera procedural.")
        return None
    from PIL import Image
    cx, cy = _latlon_tile(lat, lon, zoom)
    x0, y0 = int(cx) - cols // 2, int(cy) - rows // 2
    canvas = Image.new("RGB", (cols * 256, rows * 256), (10, 14, 20))
    falhas = 0
    jobs = [(ix, iy, x0 + ix, y0 + iy) for iy in range(rows) for ix in range(cols)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(_tile, zoom, tx, ty): (ix, iy) for ix, iy, tx, ty in jobs}
        for f in concurrent.futures.as_completed(futs):
            ix, iy = futs[f]
            im = f.result()
            if im is None:
                falhas += 1
            else:
                canvas.paste(im, (ix * 256, iy * 256))
    if falhas > len(jobs) // 3:
        log(f"   satelite: {falhas}/{len(jobs)} tiles falharam; usando mapa procedural.")
        return None
    destino.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(destino, quality=92)
    return destino


LIC_OK = re.compile(r"^(public domain|pd\b|cc0|cc[- ]by|attribution|no restrictions|no known|copyrighted free use|free art)", re.I)
LIC_NO = re.compile(r"(\bnc\b|\bnd\b|non-?commercial|no derivat|fair use|non-?free|gfdl-only)", re.I)
TITULO_RUIM = re.compile(r"(logo|flag of|locator|icon|diagram|coat of arms|\.svg|mugshot|selfie|screenshot|poster|stamp)", re.I)
TITULO_PESSOA_RUIM = re.compile(r"(statue|monument|grave|tomb|caricature|cartoon)", re.I)


def _limpa(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def _get(url: str, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _variantes(consulta: str) -> list[str]:
    """consulta completa e depois versoes cada vez mais curtas (a busca do Commons exige TODAS as palavras)."""
    pal = [w for w in re.split(r"\s+", consulta.strip()) if w]
    vs = [" ".join(pal)]
    for n in (4, 3, 2):
        if len(pal) > n:
            vs.append(" ".join(pal[:n]))
    return list(dict.fromkeys(v for v in vs if v))


def _avaliar(info: dict, titulo: str, pessoa: bool):
    """(ok, motivo)."""
    meta = info.get("extmetadata") or {}
    lic = _limpa((meta.get("LicenseShortName") or {}).get("value", ""))
    if info.get("mime") not in ("image/jpeg", "image/png"):
        return False, "formato", lic
    if int(info.get("width", 0)) < 600 or int(info.get("height", 0)) < 400:
        return False, "pequena", lic
    if TITULO_RUIM.search(titulo) or (pessoa and TITULO_PESSOA_RUIM.search(titulo)):
        return False, "titulo", lic
    if not lic:
        return False, "sem_licenca", lic
    if LIC_NO.search(lic) or not LIC_OK.search(lic):
        return False, "licenca:" + lic[:24], lic
    return True, "", lic


def _baixar(info: dict, titulo: str, lic: str, destino: Path, usadas):
    url = info.get("thumburl") or info.get("url")
    if not url or (usadas is not None and url in usadas):
        return None
    from PIL import Image
    im = Image.open(io.BytesIO(_get(url, 30))).convert("RGB")
    if im.width < 500:
        return None
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino, quality=90)
    if usadas is not None:
        usadas.add(url)
    meta = info.get("extmetadata") or {}
    return {"arquivo": destino.name, "titulo": titulo.replace("File:", ""), "autor": _limpa((meta.get("Artist") or {}).get("value", "")) or "autor desconhecido",
            "licenca": lic, "url": info.get("descriptionurl") or url}


def _commons_busca(q: str):
    params = urllib.parse.urlencode({
        "action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": "6", "gsrlimit": "20",
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1280", "format": "json"})
    data = json.loads(_get(f"https://commons.wikimedia.org/w/api.php?{params}").decode("utf-8"))
    return sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))


def _wikipedia_imagens(q: str) -> list[str]:
    """Nome do arquivo da imagem principal dos artigos da Wikipedia (en e pt) que casam com a consulta."""
    nomes: list[str] = []
    for lang in ("en", "pt"):
        try:
            params = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": q, "gsrlimit": "4", "prop": "pageimages",
                                             "piprop": "name", "format": "json"})
            data = json.loads(_get(f"https://{lang}.wikipedia.org/w/api.php?{params}").decode("utf-8"))
            for pg in sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 99)):
                if pg.get("pageimage") and pg["pageimage"] not in nomes:
                    nomes.append(pg["pageimage"])
        except Exception:  # noqa: BLE001
            continue
    return nomes


def _commons_arquivo(nome: str):
    params = urllib.parse.urlencode({"action": "query", "titles": "File:" + nome, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1280", "format": "json"})
    data = json.loads(_get(f"https://commons.wikimedia.org/w/api.php?{params}").decode("utf-8"))
    return list((data.get("query") or {}).get("pages", {}).values())


def buscar_foto(consulta: str, destino: Path, log=print, usadas: set | None = None, pessoa: bool = False, diag: list | None = None) -> dict | None:
    """Baixa 1 foto livre. Ordem: Commons (consulta completa -> mais curtas) -> imagem principal de artigos da Wikipedia.
    pessoa=True so para figura historica falecida e amplamente documentada (a IA precisa marcar)."""
    d = diag if diag is not None else []
    if not consulta or not _rede_ok():
        d.append(f"'{consulta}': sem rede ou consulta vazia")
        return None
    for q in _variantes(consulta):
        try:
            paginas = _commons_busca(q)
        except Exception as e:  # noqa: BLE001
            d.append(f"commons '{q}': erro {str(e)[:70]}"); continue
        motivos: dict[str, int] = {}
        for pg in paginas:
            info = (pg.get("imageinfo") or [{}])[0]
            ok, motivo, lic = _avaliar(info, pg.get("title", ""), pessoa)
            if not ok:
                motivos[motivo] = motivos.get(motivo, 0) + 1; continue
            try:
                r = _baixar(info, pg.get("title", ""), lic, destino, usadas)
            except Exception as e:  # noqa: BLE001
                motivos["download"] = motivos.get("download", 0) + 1; continue
            if r:
                d.append(f"commons '{q}': OK -> {r['titulo']} ({r['licenca']})")
                return r
        d.append(f"commons '{q}': {len(paginas)} resultado(s), recusados: {motivos or 'nenhum'}")
    for q in _variantes(consulta)[:3]:
        for nome in _wikipedia_imagens(q):
            try:
                for pg in _commons_arquivo(nome):
                    info = (pg.get("imageinfo") or [{}])[0]
                    ok, motivo, lic = _avaliar(info, pg.get("title", ""), pessoa)
                    if not ok:
                        d.append(f"wikipedia '{q}' -> {nome}: recusada ({motivo})"); continue
                    r = _baixar(info, pg.get("title", ""), lic, destino, usadas)
                    if r:
                        d.append(f"wikipedia '{q}': OK -> {r['titulo']} ({r['licenca']})")
                        return r
            except Exception as e:  # noqa: BLE001
                d.append(f"wikipedia '{q}' -> {nome}: erro {str(e)[:60]}")
    log(f"   foto '{consulta}': nada utilizavel; usando recorte do mapa no lugar.")
    return None
