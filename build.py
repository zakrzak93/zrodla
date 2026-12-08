#!/usr/bin/env python3
"""Statyczny generator serwisu zrodla.nos.com.pl w stylu archiwum dokumentalnego."""

from __future__ import annotations

import html
import json
import pathlib
import shutil
from typing import Any
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "episodes"
SITE_URL = "https://zrodla.nos.com.pl"

CHANNELS: dict[str, dict[str, str]] = {
    "kurtyna": {
        "code": "KUR",
        "name": "Kurtyna",
        "full_name": "Kurtyna - Historie zza sceny",
        "color": "#d9383a",
        "rgb": "217, 56, 58",
        "youtube": "https://www.youtube.com/@kurtynamuzyka",
        "desc": "Książki, archiwa, kroniki filmowe i źródła wykorzystane w odcinkach kanału Kurtyna - Historie zza sceny.",
    },
    "neo": {
        "code": "NEO",
        "name": "Neostradamus2000",
        "full_name": "Neostradamus2000",
        "color": "#1eb980",
        "rgb": "30, 185, 128",
        "youtube": "https://www.youtube.com/@neostradamus2000",
        "desc": "Dokumenty urzędowe, archiwalna prasa, raporty i źródła z odcinków Neostradamus2000.",
    },
    "katastrofa": {
        "code": "KAT",
        "name": "Przepis Na Katastrofę",
        "full_name": "Przepis Na Katastrofę",
        "color": "#e59a1a",
        "rgb": "229, 154, 26",
        "youtube": "https://www.youtube.com/@Przepis_Na_Katastrofe",
        "desc": "Raporty komisji śledczych, ekspertyzy inżynieryjne i dokumenty do odcinków Przepis Na Katastrofę.",
    },
}


def esc(value: str) -> str:
    return html.escape(value or "", quote=True)


def extract_domain(url: str) -> str:
    if not url:
        return ""
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def fmt_date(d: str) -> str:
    return (d or "").replace("-", ".")


def plural_sources(n: int) -> str:
    if n == 1:
        return "1 źródło"
    if 2 <= n % 10 <= 4 and not (12 <= n % 100 <= 14):
        return f"{n} źródła"
    return f"{n} źródeł"


def plural_episodes(n: int) -> str:
    if n == 1:
        return "1 odcinek"
    if 2 <= n % 10 <= 4 and not (12 <= n % 100 <= 14):
        return f"{n} odcinki"
    return f"{n} odcinków"


def is_published(ep: dict[str, Any]) -> bool:
    if ep.get("published") is False:
        return False
    return bool((ep.get("youtubeId") or "").strip())


def load_all_episodes() -> list[dict[str, Any]]:
    episodes: list[dict[str, Any]] = []
    if not DATA_DIR.exists():
        return episodes
    for path in sorted(DATA_DIR.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        episodes.append(data)
    episodes.sort(key=lambda e: (e.get("publishedAt", ""), e.get("slug", "")), reverse=True)
    return episodes


def render_nav(active_channel: str | None = None) -> str:
    pills = [
        f'<a class="nav-pill{" active" if active_channel is None else ""}" href="/">Wszystkie</a>'
    ]
    for code, ch in CHANNELS.items():
        cls = " active" if active_channel == code else ""
        pills.append(
            f'<a class="nav-pill{cls}" href="/{code}/">'
            f'<span class="nav-dot" style="--dot-color:{ch["color"]}"></span>'
            f'{esc(ch["name"])}</a>'
        )
    brand_icon = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>'
        "</svg>"
    )
    return (
        '<header class="topbar">'
        '<div class="topbar-inner">'
        f'<a class="brand" href="/"><span class="brand-mark">{brand_icon}</span>'
        '<span class="brand-text"><span class="brand-title">Źródła odcinków</span>'
        '<span class="brand-sub">zrodla.nos.com.pl</span></span></a>'
        f'<nav class="nav-links">{"".join(pills)}</nav>'
        "</div>"
        "</header>"
    )


def render_shell(
    *,
    title: str,
    description: str,
    body_html: str,
    accent: str = "#d9383a",
    accent_rgb: str = "217, 56, 58",
    active_channel: str | None = None,
    canonical_path: str = "/",
    container_class: str = "container",
    og_image: str = "",
) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    og_img_tag = f'\n  <meta property="og:image" content="{esc(og_image)}">' if og_image else ""
    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{esc(canonical)}">{og_img_tag}
  <link rel="stylesheet" href="/assets/style.css">
  <style>:root {{ --accent: {accent}; --accent-rgb: {accent_rgb}; }}</style>
</head>
<body>
  {render_nav(active_channel)}
  <main class="{container_class}">
    {body_html}
  </main>
  <footer class="footer">
    <span>Archiwum źródeł i bibliografii · zrodla.nos.com.pl</span>
    <span>Kurtyna - Historie zza sceny, Neostradamus2000 oraz Przepis Na Katastrofę</span>
  </footer>
</body>
</html>
"""


def render_episode_card(ep: dict[str, Any]) -> str:
    ch = CHANNELS[ep["channel"]]
    href = f'/{ep["channel"]}/{ep["slug"]}/'
    total_sources = sum(len(g.get("items", [])) for g in ep.get("sources", []))
    total_montage = sum(len(g.get("items", [])) for g in ep.get("montageCredits", []))
    excerpt = ep.get("summary", [""])[0]
    yt_id = ep.get("youtubeId", "").strip()
    search_blob = f'{ep["title"]} {ch["name"]} {ch["full_name"]} {ep["slug"]}'.lower()

    thumb_html = ""
    if yt_id:
        thumb_url = f"https://i.ytimg.com/vi/{esc(yt_id)}/maxresdefault.jpg"
        fallback_url = f"https://i.ytimg.com/vi/{esc(yt_id)}/hqdefault.jpg"
        thumb_html = f"""<div class="card-thumb">
  <img src="{thumb_url}" onerror="this.onerror=null;this.src='{fallback_url}';" alt="{esc(ep['title'])}" loading="lazy">
</div>"""

    return f"""<a class="episode-card" href="{esc(href)}" data-search="{esc(search_blob)}">
  {thumb_html}
  <div class="card-meta-bar">
    <span class="card-channel-tag" style="color:{ch['color']}">{esc(ch['name'])}</span>
    <span class="card-date">{esc(fmt_date(ep.get("publishedAt", "")))}</span>
  </div>
  <div class="card-body">
    <h2 class="card-title">{esc(ep["title"])}</h2>
    <p class="card-excerpt">{esc(excerpt)}</p>
    <div class="card-footer-counts">
      <span>Źródła: <strong>{total_sources}</strong></span>
      <span>Montaż: <strong>{total_montage}</strong></span>
    </div>
  </div>
</a>"""


def render_index(episodes: list[dict[str, Any]], channel_code: str | None = None) -> str:
    if channel_code:
        ch = CHANNELS[channel_code]
        filtered = [e for e in episodes if e["channel"] == channel_code]
        eyebrow = f'Archiwum kanału · {ch["code"]}'
        heading = ch["full_name"]
        subtitle = ch["desc"]
        accent = ch["color"]
        accent_rgb = ch["rgb"]
        canonical_path = f"/{channel_code}/"
        page_title = f'{ch["full_name"]}: źródła i bibliografia'
        showcase_html = ""
    else:
        filtered = episodes
        eyebrow = "Katalog bibliografii i materiałów"
        heading = "Źródła do odcinków"
        subtitle = "Książki, akta, kroniki filmowe, raporty techniczne oraz pełne zestawienia materiałów wykorzystanych w odcinkach kanałów Kurtyna - Historie zza sceny, Neostradamus2000 oraz Przepis Na Katastrofę."
        accent = "#d9383a"
        accent_rgb = "217, 56, 58"
        canonical_path = "/"
        page_title = "Źródła odcinków (zrodla.nos.com.pl)"
        tiles = []
        for code, ch in CHANNELS.items():
            cnt = sum(1 for e in episodes if e["channel"] == code)
            tiles.append(
                f'<a class="channel-tile" href="/{code}/" style="--tile-color:{ch["color"]}">'
                f'<div class="channel-tile-top">'
                f'<span class="channel-code">{esc(ch["code"])}</span>'
                f'<span class="channel-tile-count">{plural_episodes(cnt)}</span>'
                f"</div>"
                f'<div class="channel-tile-name">{esc(ch["full_name"])}</div>'
                f'<p class="channel-tile-desc">{esc(ch["desc"])}</p>'
                f"</a>"
            )
        showcase_html = f'<section class="channel-showcase">{"".join(tiles)}</section>'

    total_srcs = sum(sum(len(g.get("items", [])) for g in e.get("sources", [])) for e in filtered)
    total_mont = sum(sum(len(g.get("items", [])) for g in e.get("montageCredits", [])) for e in filtered)
    ledger_html = f"""<div class="hero-ledger" aria-label="Statystyki archiwum">
  <div class="ledger-stat">
    <span class="ledger-num">{len(filtered)}</span>
    <span class="ledger-label">Odcinków</span>
  </div>
  <div class="ledger-stat">
    <span class="ledger-num">{total_srcs}</span>
    <span class="ledger-label">Źródeł</span>
  </div>
  <div class="ledger-stat">
    <span class="ledger-num">{total_mont}</span>
    <span class="ledger-label">Materiałów</span>
  </div>
</div>"""

    if filtered:
        cards = "\n".join(render_episode_card(ep) for ep in filtered)
        list_html = f'<div class="episode-grid" id="episodeGrid">{cards}</div>'
    else:
        list_html = '<div class="empty-state">Brak jeszcze opublikowanych list źródeł dla tego kanału. Kolejne odcinki pojawią się tutaj automatycznie.</div>'

    search_icon = (
        '<svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>'
    )
    search_script = """<script>
const input = document.getElementById('searchInput');
const counter = document.getElementById('visibleCount');
if (input) {
  input.addEventListener('input', () => {
    const q = input.value.trim().toLowerCase();
    let vis = 0;
    document.querySelectorAll('.episode-card').forEach(card => {
      const hay = card.getAttribute('data-search') || '';
      const show = !q || hay.includes(q);
      card.style.display = show ? '' : 'none';
      if (show) vis++;
    });
    if (counter) counter.textContent = vis + ' poz.';
  });
}
</script>"""

    body = f"""<section class="hero">
  <div>
    <span class="hero-eyebrow">{esc(eyebrow)}</span>
    <h1>{esc(heading)}</h1>
    <p>{esc(subtitle)}</p>
  </div>
  {ledger_html}
</section>
{showcase_html}
<div class="catalog-toolbar">
  <div class="search-box">
    {search_icon}
    <input id="searchInput" class="search-input" type="search" placeholder="Szukaj odcinka po tytule lub temacie..." aria-label="Szukaj odcinka">
  </div>
  <span class="section-label" id="visibleCount">{len(filtered)} poz.</span>
</div>
{list_html}
{search_script}"""

    return render_shell(
        title=page_title,
        description=subtitle,
        body_html=body,
        accent=accent,
        accent_rgb=accent_rgb,
        active_channel=channel_code,
        canonical_path=canonical_path,
    )


def render_episode_page(ep: dict[str, Any]) -> str:
    ch = CHANNELS[ep["channel"]]
    yt_id = ep.get("youtubeId", "").strip()
    og_image = f"https://i.ytimg.com/vi/{yt_id}/maxresdefault.jpg" if yt_id else ""
    video_html = ""
    if yt_id:
        video_html = f"""<div class="video-stage">
  <div class="video-wrap">
    <iframe src="https://www.youtube-nocookie.com/embed/{esc(yt_id)}" title="{esc(ep['title'])}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen loading="lazy"></iframe>
  </div>
</div>"""

    summary_html = "".join(f"<p>{esc(p)}</p>" for p in ep.get("summary", []))

    corrections = ep.get("corrections") or []
    corrections_html = ""
    if corrections:
        items = []
        for c in corrections:
            ts = c.get("timestamp", "")
            label = f"Sprostowanie ({ts})" if ts else "Sprostowanie"
            items.append(
                f'<div class="correction-box">'
                f'<div class="correction-time">{esc(label)}</div>'
                f'<p class="correction-text">{esc(c.get("text", ""))}</p>'
                f"</div>"
            )
        corrections_html = f"""<section class="section-block">
  <h2 class="section-title">Sprostowania i doprecyzowania</h2>
  {"".join(items)}
</section>"""

    counter = 1
    groups_html = []
    for group in ep.get("sources", []):
        cat = group.get("category", "Źródła")
        rows = []
        for item in group.get("items", []):
            title = esc(item.get("title", ""))
            url = item.get("url", "").strip()
            note = item.get("note", "").strip()
            domain = extract_domain(url)
            if url:
                title_el = f'<a class="source-title" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{title}</a>'
                domain_el = f'<a class="source-domain" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(domain)} ↗</a>'
            else:
                title_el = f'<span class="source-title">{title}</span>'
                domain_el = ""
            note_el = f'<span class="source-note">{esc(note)}</span>' if note else ""
            rows.append(
                f'<li class="source-item">'
                f'<span class="source-num">{counter:02d}</span>'
                f'<div class="source-main">{title_el}{note_el}</div>'
                f"{domain_el}"
                f"</li>"
            )
            counter += 1
        groups_html.append(
            f'<div class="source-group">'
            f'<div class="source-group-header"><h3>{esc(cat)}</h3></div>'
            f'<ol class="source-list">{"".join(rows)}</ol>'
            f"</div>"
        )

    total_sources = counter - 1
    montage_credits = ep.get("montageCredits") or []
    total_credits = sum(len(g.get("items", [])) for g in montage_credits)
    credits_html = ""
    if montage_credits:
        c_groups = []
        for grp in montage_credits:
            g_title = esc(grp.get("category", "Materiały"))
            c_rows = []
            for it in grp.get("items", []):
                raw_label = it.get("title", "")
                label = esc(raw_label)
                url = (it.get("url") or "").strip()
                meta = esc(it.get("meta", ""))
                if url:
                    label_html = f'<a class="source-title" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{label}</a>'
                else:
                    label_html = f"<span>{label}</span>"
                meta_html = f'<span class="credits-meta">{meta}</span>' if meta else ""
                c_rows.append(
                    f'<li class="credits-item" data-credit="{esc(raw_label.lower())}">{label_html}{meta_html}</li>'
                )
            c_groups.append(
                f'<div class="credits-group">'
                f"<h4>{g_title}</h4>"
                f'<ul class="credits-list">{"".join(c_rows)}</ul>'
                f"</div>"
            )
        filter_box = (
            '<div class="credits-filter-wrap">'
            '<input id="creditsFilter" class="credits-filter" type="search" '
            'placeholder="Filtruj materiały montażowe (np. TVP, reklama, nazwa kanału)..." '
            'aria-label="Filtruj materiały montażowe">'
            "</div>"
            if total_credits > 12
            else ""
        )
        credits_html = f"""<section class="section-block" id="montaz">
  <h2 class="section-title">Materiały wykorzystane w montażu <span class="section-title-count">{total_credits} poz.</span></h2>
  <details class="credits-details" open>
    <summary class="credits-summary">
      <span>Archiwa wideo, fragmenty utworów, okładki i klipy</span>
      <span class="credits-chevron">▼</span>
    </summary>
    <div class="credits-body">
      {filter_box}
      {"".join(c_groups)}
    </div>
  </details>
</section>"""

    yt_watch_btn = (
        f'<a class="btn-ghost" href="https://youtu.be/{esc(yt_id)}" target="_blank" rel="noopener noreferrer">Obejrzyj na YouTube ↗</a>'
        if yt_id
        else ""
    )

    montage_jump = f'<a href="#montaz">Montaż ({total_credits})</a>' if total_credits else ""

    page_script = """<script>
const copyBtn = document.getElementById('copyLinkBtn');
if (copyBtn) {
  copyBtn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      copyBtn.textContent = 'Skopiowano link ✓';
      setTimeout(() => { copyBtn.textContent = 'Kopiuj link'; }, 2000);
    } catch {}
  });
}
const cFilter = document.getElementById('creditsFilter');
if (cFilter) {
  cFilter.addEventListener('input', () => {
    const q = cFilter.value.trim().toLowerCase();
    document.querySelectorAll('.credits-group').forEach(grp => {
      let anyVis = false;
      grp.querySelectorAll('.credits-item').forEach(item => {
        const hay = item.getAttribute('data-credit') || '';
        const show = !q || hay.includes(q);
        item.style.display = show ? '' : 'none';
        if (show) anyVis = true;
      });
      grp.style.display = anyVis ? '' : 'none';
    });
  });
}
</script>"""

    body = f"""<nav class="breadcrumb">
  <a href="/">Archiwum</a>
  <span>/</span>
  <a href="/{ep['channel']}/">{esc(ch['full_name'])}</a>
</nav>
<header class="episode-header">
  <div class="episode-meta-row">
    <span class="channel-badge" style="color:{ch['color']}">{esc(ch['full_name'])}</span>
    <div class="episode-actions">
      {yt_watch_btn}
      <button class="btn-ghost" id="copyLinkBtn" type="button">Kopiuj link</button>
    </div>
  </div>
  <h1>{esc(ep["title"])}</h1>
  <div class="dossier-strip">
    <div class="dossier-facts">
      <span>Publikacja: <strong>{esc(fmt_date(ep.get("publishedAt", "")))}</strong></span>
      <span>Źródła: <strong>{total_sources}</strong></span>
      <span>Montaż: <strong>{total_credits}</strong></span>
    </div>
    <div class="dossier-jumps">
      <a href="#zrodla">Źródła ({total_sources})</a>
      {montage_jump}
    </div>
  </div>
</header>
{video_html}
<div class="episode-summary">{summary_html}</div>
{corrections_html}
<section class="section-block" id="zrodla">
  <h2 class="section-title">Źródła i bibliografia <span class="section-title-count">{total_sources} poz.</span></h2>
  {"".join(groups_html)}
</section>
{credits_html}
{page_script}"""

    return render_shell(
        title=f'{ep["title"]} | {ch["full_name"]}',
        description=ep.get("summary", [""])[0],
        body_html=body,
        accent=ch["color"],
        accent_rgb=ch["rgb"],
        active_channel=ep["channel"],
        canonical_path=f'/{ep["channel"]}/{ep["slug"]}/',
        container_class="container episode-container",
        og_image=og_image,
    )


def build() -> None:
    all_episodes = load_all_episodes()
    episodes = [ep for ep in all_episodes if is_published(ep)]
    drafts = len(all_episodes) - len(episodes)

    (ROOT / "index.html").write_text(render_index(episodes, None), encoding="utf-8")

    published_by_channel: dict[str, set[str]] = {code: set() for code in CHANNELS}
    for ep in episodes:
        if ep["channel"] in published_by_channel:
            published_by_channel[ep["channel"]].add(ep["slug"])

    removed_dirs: list[str] = []
    for code in CHANNELS:
        ch_dir = ROOT / code
        ch_dir.mkdir(parents=True, exist_ok=True)
        for child in sorted(ch_dir.iterdir()):
            if child.is_dir() and child.name not in published_by_channel[code]:
                shutil.rmtree(child)
                removed_dirs.append(f"{code}/{child.name}")
        (ch_dir / "index.html").write_text(render_index(episodes, code), encoding="utf-8")

    for ep in episodes:
        ep_dir = ROOT / ep["channel"] / ep["slug"]
        ep_dir.mkdir(parents=True, exist_ok=True)
        (ep_dir / "index.html").write_text(render_episode_page(ep), encoding="utf-8")

    not_found = render_shell(
        title="Nie znaleziono strony (404)",
        description="Strona ze źródłami nie istnieje.",
        body_html='<div class="empty-state"><h1>404</h1><p>Nie znaleziono listy źródeł pod tym adresem.</p><p><a class="source-title" href="/">Wróć do spisu wszystkich odcinków</a></p></div>',
    )
    (ROOT / "404.html").write_text(not_found, encoding="utf-8")
    removed_info = f", removed {len(removed_dirs)} unpublished dir(s)" if removed_dirs else ""
    print(
        f"Built site successfully: {len(episodes)} published episode(s), "
        f"{drafts} draft(s) skipped{removed_info}."
    )


if __name__ == "__main__":
    build()
