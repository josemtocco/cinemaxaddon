#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de lista M3U a partir do addon Stremio CineMax.

Fonte: https://cinemaxcloud.dpdns.org/IRGVWHOZAVlyhTuGvqMPRgek/manifest.json

Coleta canais de TV ao vivo (e opcionalmente itens de catálogos de filmes
com URL HTTP direta) e grava playlists/cinemax.m3u.
"""

from __future__ import annotations

import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

# ===================== CONFIG =====================
MANIFEST_URL = (
    "https://cinemaxcloud.dpdns.org/IRGVWHOZAVlyhTuGvqMPRgek/manifest.json"
)
BASE_URL = MANIFEST_URL.rsplit("/", 1)[0]

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

# Incluir catálogos de filmes (só entradas com URL HTTP/HLS direta)?
INCLUDE_MOVIES = False

# Paralelismo na coleta de streams
MAX_WORKERS = 12
TIMEOUT = 25
RETRIES = 3

# ==================================================

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def http_get(url: str, retries: int = RETRIES) -> bytes:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, context=CTX, timeout=TIMEOUT) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(0.8 + i * 0.6)
    raise last


def http_json(url: str):
    return json.loads(http_get(url).decode("utf-8", "ignore"))


def clean(s: str) -> str:
    return " ".join((s or "").replace(",", " ").split())


def load_manifest():
    print(f"Carregando manifest: {MANIFEST_URL}")
    return http_json(MANIFEST_URL)


def catalog_url(ctype: str, cid: str, extra: dict | None = None) -> str:
    path = f"{BASE_URL}/catalog/{ctype}/{cid}"
    if extra:
        # Stremio: /catalog/type/id/key=value.json  ou  /catalog/type/id.json
        parts = [f"{k}={urllib.parse.quote(str(v))}" for k, v in extra.items() if v is not None]
        if parts:
            return f"{path}/{'&'.join(parts)}.json"
    return f"{path}.json"


def stream_url(stype: str, sid: str) -> str:
    return f"{BASE_URL}/stream/{stype}/{sid}.json"


def collect_tv_catalog(manifest: dict):
    """Coleta metas de todos os gêneros do catálogo TV (cinemaxtv)."""
    tv_cats = [c for c in manifest.get("catalogs", []) if c.get("type") == "tv"]
    if not tv_cats:
        print("  ! nenhum catálogo TV no manifest", file=sys.stderr)
        return []

    cat = tv_cats[0]
    cid = cat["id"]
    genres = []
    for extra in cat.get("extra", []):
        if extra.get("name") == "genre" and extra.get("options"):
            genres = list(extra["options"])
            break

    # Sempre tenta também a listagem sem filtro
    queries = [None] + genres
    by_id = {}

    for g in queries:
        extra = {"genre": g} if g else None
        url = catalog_url("tv", cid, extra)
        label = g or "(todos)"
        try:
            data = http_json(url)
            metas = data.get("metas") or []
            print(f"  TV [{label}]: {len(metas)} itens")
            for m in metas:
                mid = m.get("id")
                if mid and mid not in by_id:
                    by_id[mid] = m
        except Exception as e:
            print(f"  ! TV [{label}]: {e}", file=sys.stderr)
        time.sleep(0.15)

    print(f"  total únicos TV: {len(by_id)}")
    return list(by_id.values())


def collect_movie_catalogs(manifest: dict):
    """Coleta metas dos catálogos de filme que não exigem search."""
    movie_cats = [
        c
        for c in manifest.get("catalogs", [])
        if c.get("type") == "movie"
        and not any(e.get("name") == "search" and e.get("isRequired") for e in c.get("extra", []))
    ]
    by_id = {}
    for cat in movie_cats:
        cid = cat["id"]
        name = cat.get("name", cid)
        # paginar com skip se disponível
        skip = 0
        page_size_hint = 100
        while True:
            extra = {"skip": skip} if skip else None
            url = catalog_url("movie", cid, extra)
            try:
                data = http_json(url)
            except Exception as e:
                print(f"  ! Filmes [{name}] skip={skip}: {e}", file=sys.stderr)
                break
            metas = data.get("metas") or []
            if not metas:
                break
            print(f"  Filmes [{name}] skip={skip}: {len(metas)}")
            for m in metas:
                mid = m.get("id")
                if mid and mid not in by_id:
                    by_id[mid] = m
            if len(metas) < 20:
                break
            skip += len(metas)
            if skip > 500:
                break
            time.sleep(0.15)
    print(f"  total únicos filmes: {len(by_id)}")
    return list(by_id.values())


def pick_stream(streams: list) -> dict | None:
    """Escolhe o melhor stream com URL HTTP(S)/HLS (ignora torrents/magnet)."""
    http_streams = []
    for s in streams or []:
        url = s.get("url") or ""
        if not url:
            continue
        if url.startswith("magnet:") or s.get("infoHash"):
            continue
        if url.startswith("http://") or url.startswith("https://"):
            http_streams.append(s)
    if not http_streams:
        return None
    # Preferir o primeiro (geralmente o oficial do addon)
    return http_streams[0]


def fetch_stream_entry(meta: dict):
    """Busca stream para uma meta e devolve dict pronto para M3U ou None."""
    mid = meta.get("id")
    mtype = meta.get("type") or "tv"
    name = clean(meta.get("name") or mid)
    logo = meta.get("poster") or meta.get("logo") or ""
    genres = meta.get("genres") or []
    if isinstance(genres, str):
        genres = [genres]
    genre = clean(genres[0]) if genres else ("Ao vivo" if mtype == "tv" else "Outros")

    try:
        data = http_json(stream_url(mtype, mid))
    except Exception:
        return None

    best = pick_stream(data.get("streams") or [])
    if not best:
        return None

    return {
        "title": name,
        "logo": logo,
        "genre": genre,
        "url": best["url"],
        "type": mtype,
        "id": mid,
    }


def write_m3u(entries: list, path: str):
    # Agrupa: TV • <Gênero>  /  Filmes • <Gênero>
    groups = defaultdict(list)
    for e in entries:
        prefix = "TV" if e["type"] == "tv" else "Filmes"
        group = f"{prefix} • {e['genre']}"
        groups[group].append(e)

    lines = ["#EXTM3U"]
    for group in sorted(groups.keys()):
        items = sorted(groups[group], key=lambda x: x["title"].lower())
        for e in items:
            logo = e.get("logo") or ""
            title = e["title"]
            # EXTINF com atributos comuns em players IPTV
            attr = f'tvg-name="{title}"'
            if logo:
                attr += f' tvg-logo="{logo}"'
            attr += f' group-title="{group}"'
            lines.append(f"#EXTINF:-1 {attr},{title}")
            lines.append(e["url"])

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nLista salva: {path}  ({len(entries)} entradas)")


def main():
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playlists")
    outfile = os.path.join(outdir, "cinemax.m3u")

    try:
        manifest = load_manifest()
    except Exception as e:
        print(f"[ERRO] Não foi possível carregar o manifest: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Addon: {manifest.get('name')} v{manifest.get('version')}")

    metas = []
    print("\nColetando catálogos de TV...")
    metas.extend(collect_tv_catalog(manifest))

    if INCLUDE_MOVIES:
        print("\nColetando catálogos de filmes...")
        metas.extend(collect_movie_catalogs(manifest))

    print(f"\nBuscando streams de {len(metas)} itens...")
    entries = []
    done = 0

    def work(m):
        return fetch_stream_entry(m)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = {ex.submit(work, m): m for m in metas}
        for fut in as_completed(futs):
            done += 1
            try:
                e = fut.result()
            except Exception:
                e = None
            if e:
                entries.append(e)
            if done % 20 == 0 or done == len(metas):
                print(f"  progresso: {done}/{len(metas)}  ok={len(entries)}")

    if not entries:
        print("[ERRO] Nenhum stream HTTP encontrado.", file=sys.stderr)
        sys.exit(1)

    write_m3u(entries, outfile)


if __name__ == "__main__":
    main()
