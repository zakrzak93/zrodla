#!/usr/bin/env python3
"""Statyczny generator serwisu zrodla.nos.com.pl w stylu dokumentalnym."""

from __future__ import annotations

import html
import json
import pathlib
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "episodes"
SITE_URL = "https://zrodla.nos.com.pl"

CHANNELS: dict[str, dict[str, str]] = {
    "kurtyna": {
        "name": "Kurtyna",
        "full_name": "Kurtyna: historie zza sceny",
        "color": "#ec4899",
        "youtube": "https://www.youtube.com/@kurtynamuzyka",
        "desc": "Bibliografia, książki, archiwa i źródła wykorzystane w odcinkach kanału Kurtyna.",
    },
    "neo": {
        "name": "Neostradamus 2000",
        "full_name": "Neostradamus 2000",
        "color": "#3b82f6",
        "youtube": "https://www.youtube.com/@neostradamus2000",
        "desc": "Dokumenty, raporty, archiwalna prasa i źródła wykorzystane w odcinkach Neostradamus 2000.",
    },
}


def esc(value: str) -> str:
    return html.escape(value or "", quote=True)


def load_episodes() -> list[dict[str, Any]]:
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
        pills.append(f'<a class="nav-pill{cls}" href="/{code}/">{esc(ch["name"])}</a>')
    return (
        '<header class="topbar">'
        '<div class="topbar-inner">'
        '<a class="brand" href="/"><span class="brand-dot"></span>Źródła odcinków</a>'
        f'<nav class="nav-links">{"".join(pills)}</nav>'
        "</div>"
        "</header>"
    )


def render_shell(
    *,
    title: str,
    description: str,
    body_html: str,
    accent: str = "#e11d48",
    active_channel: str | None = None,
    canonical_path: str = "/",
) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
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
  <meta property="og:url" content="{esc(canonical)}">
  <link rel="stylesheet" href="/assets/style.css">
  <style>:root {{ --accent: {accent}; }}</style>
</head>
<body>
  {render_nav(active_channel)}
  <main class="container">
    {body_html}
  </main>
  <footer class="footer">
    <span>Archiwum źródeł i bibliografii odcinków (zrodla.nos.com.pl)</span>
    <span>Każdy odcinek zawiera zweryfikowane książki, archiwa i materiały prasowe.</span>
  </footer>
</body>
</html>
"""


def render_episode_card(ep: dict[str, Any]) -> str:
    ch = CHANNELS[ep["channel"]]
    href = f'/{ep["channel"]}/{ep["slug"]}/'
    total_sources = sum(len(g.get("items", [])) for g in ep.get("sources", []))
    excerpt = ep.get("summary", [""])[0]
    search_blob = f'{ep["title"]} {ch["name"]} {ep["slug"]}'.lower()
    return f"""<a class="episode-card" href="{esc(href)}" data-search="{esc(search_blob)}">
  <div class="card-meta">
    <span class="channel-badge" style="color:{ch["color"]}">{esc(ch["name"])}</span>
    <span>{esc(ep.get("publishedAt", ""))}</span>
    <span>• {total_sources} źródeł</span>
  </div>
  <h2 class="card-title">{esc(ep["title"])}</h2>
  <p class="card-excerpt">{esc(excerpt)}</p>
</a>"""


def render_index(episodes: list[dict[str, Any]], channel_code: str | None = None) -> str:
    if channel_code:
        ch = CHANNELS[channel_code]
        filtered = [e for e in episodes if e["channel"] == channel_code]
        heading = ch["full_name"]
        subtitle = ch["desc"]
        accent = ch["color"]
        canonical_path = f"/{channel_code}/"
        page_title = f'{ch["name"]}: źródła i bibliografia'
    else:
        filtered = episodes
        heading = "Źródła i bibliografia odcinków"
        subtitle = "Pełne zestawienia książek, archiwów, dokumentów oraz materiałów wykorzystanych w odcinkach YouTube."
        accent = "#e11d48"
        canonical_path = "/"
        page_title = "Źródła odcinków (zrodla.nos.com.pl)"

    if filtered:
        cards = "\n".join(render_episode_card(ep) for ep in filtered)
        list_html = f'<div class="episode-grid" id="episodeGrid">{cards}</div>'
    else:
        list_html = '<div class="empty-state">Brak jeszcze opublikowanych list źródeł dla tego kanału. Kolejne odcinki pojawią się tutaj automatycznie.</div>'

    search_script = """<script>
const input = document.getElementById('searchInput');
if (input) {
  input.addEventListener('input', () => {
    const q = input.value.trim().toLowerCase();
    document.querySelectorAll('.episode-card').forEach(card => {
      const hay = card.getAttribute('data-search') || '';
      card.style.display = !q || hay.includes(q) ? '' : 'none';
    });
  });
}
</script>"""

    body = f"""<section class="hero">
  <h1>{esc(heading)}</h1>
  <p>{esc(subtitle)}</p>
</section>
<div class="search-box">
  <input id="searchInput" class="search-input" type="search" placeholder="Szukaj odcinka po tytule lub temacie..." aria-label="Szukaj odcinka">
</div>
{list_html}
{search_script}"""

    return render_shell(
        title=page_title,
        description=subtitle,
        body_html=body,
        accent=accent,
        active_channel=channel_code,
        canonical_path=canonical_path,
    )


def render_episode_page(ep: dict[str, Any]) -> str:
    ch = CHANNELS[ep["channel"]]
    yt_id = ep.get("youtubeId", "").strip()
    video_html = ""
    if yt_id:
        video_html = f"""<div class="video-wrap">
  <iframe src="https://www.youtube-nocookie.com/embed/{esc(yt_id)}" title="{esc(ep["title"])}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen loading="lazy"></iframe>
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
            if url:
                content = f'<a class="source-link" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{title}</a>'
            else:
                content = f"<span>{title}</span>"
            if note:
                content += f'<span class="source-note">{esc(note)}</span>'
            rows.append(
                f'<li class="source-item">'
                f'<span class="source-num">[{counter:02d}]</span>'
                f"<div>{content}</div>"
                f"</li>"
            )
            counter += 1
        groups_html.append(
            f'<div class="source-group">'
            f"<h3>{esc(cat)}</h3>"
            f'<ol class="source-list">{"".join(rows)}</ol>'
            f"</div>"
        )

    body = f"""<nav class="breadcrumb">
  <a href="/">Źródła</a>
  <span>/</span>
  <a href="/{ep["channel"]}/">{esc(ch["name"])}</a>
</nav>
{video_html}
<header class="episode-header">
  <span class="channel-badge" style="color:{ch["color"]}">{esc(ch["name"])}</span>
  <h1>{esc(ep["title"])}</h1>
  <div class="episode-date">Data publikacji: {esc(ep.get("publishedAt", ""))}</div>
  <div class="episode-summary">{summary_html}</div>
</header>
{corrections_html}
<section class="section-block">
  <h2 class="section-title">Źródła i bibliografia ({counter - 1})</h2>
  {"".join(groups_html)}
</section>"""

    return render_shell(
        title=f'{ep["title"]} | {ch["name"]}',
        description=ep.get("summary", [""])[0],
        body_html=body,
        accent=ch["color"],
        active_channel=ep["channel"],
        canonical_path=f'/{ep["channel"]}/{ep["slug"]}/',
    )


def build() -> None:
    episodes = load_episodes()

    (ROOT / "index.html").write_text(render_index(episodes, None), encoding="utf-8")

    for code in CHANNELS:
        ch_dir = ROOT / code
        ch_dir.mkdir(parents=True, exist_ok=True)
        (ch_dir / "index.html").write_text(render_index(episodes, code), encoding="utf-8")

    for ep in episodes:
        ep_dir = ROOT / ep["channel"] / ep["slug"]
        ep_dir.mkdir(parents=True, exist_ok=True)
        (ep_dir / "index.html").write_text(render_episode_page(ep), encoding="utf-8")

    not_found = render_shell(
        title="Nie znaleziono strony (404)",
        description="Strona ze źródłami nie istnieje.",
        body_html='<div class="empty-state"><h1>404</h1><p>Nie znaleziono listy źródeł pod tym adresem.</p><p><a class="source-link" href="/">Wróć do spisu wszystkich odcinków</a></p></div>',
    )
    (ROOT / "404.html").write_text(not_found, encoding="utf-8")
    print(f"Built site successfully: {len(episodes)} episode(s).")


if __name__ == "__main__":
    build()
