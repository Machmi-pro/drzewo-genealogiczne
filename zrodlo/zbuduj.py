#!/usr/bin/env python3
"""Buduje strony „Historii rodziny” z pliku rodzina.json.

Użycie:  python3 zbuduj.py   (dane: zrodlo/dane/rodzina.json, zasoby: zrodlo/zasoby/)
Wynik:   katalog główny repozytorium (index.html, podstrony, styl.css, strona.js)

Nowa para = nowy wpis w rodzina.json (z polem "rodzice" u dziecka wskazującym jej "id").
Teksty opowieści na razie są polami zastępczymi w szablonie poniżej.
"""
import json, shutil, sys
from html import escape as e
from pathlib import Path

SRC = Path(__file__).resolve().parent
OUT = SRC.parent  # katalog główny repozytorium: tu powstaje gotowa strona
data = json.loads((SRC / "dane" / "rodzina.json").read_text(encoding="utf-8"))
PARY = {p["id"]: p for p in data["pary"]}
HOME = "zofia-i-bronislaw"
GEN = data["pokolenia"]
SITE = data["rodzina"]
SUB = data.get("podtytul", "Historia rodziny")

import hashlib as _h
VCSS = _h.md5(open(SRC / "zasoby" / "styl.css", "rb").read()).hexdigest()[:8]
VJS = _h.md5(open(SRC / "zasoby" / "strona.js", "rb").read()).hexdigest()[:8]
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,700;1,400'
         '&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&family=IBM+Plex+Mono:wght@400;500&display=swap">')
PERSON_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3">'
              '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg>')

# --- linia (Babci / Dziadka) i kolejność w drzewie ---------------------------
side, order = {}, []
def walk(pid, s):
    p = PARY.get(pid)
    if not p: return
    side[pid] = s
    order.append(pid)
for p in data["pary"]:
    if p["pokolenie"] == 1:
        side[p["id"]] = None
        order.append(p["id"])
for p in data["pary"]:
    if p.get("linia") and p["id"] not in side:
        side[p["id"]] = p["linia"]
        order.append(p["id"])
def expand(level):
    for pid in [i for i in order if PARY[i]["pokolenie"] == level]:
        p = PARY[pid]
        for who, s in (("ona", "her"), ("on", "his")):
            parent = p[who].get("rodzice")
            if parent in PARY and parent not in side:
                walk(parent, s if level == 1 else side[pid])
for lvl in range(1, 10): expand(lvl)
# rodzeństwo spoza drzewa (klucz „po”: wstaw kafel zaraz po wskazanej parze)
for p in data["pary"]:
    if p.get("po") and p["id"] not in side:
        side[p["id"]] = side.get(p["po"])
        order.insert(order.index(p["po"]) + 1, p["id"])

def full(o): return f'{o["imie"]} {o["nazwisko"]}'
def couple_name(p):
    a, b = p["ona"]["imie"], p["on"]["imie"]
    if not a: return full(p["on"]).strip()  # strona jednej osoby
    if not b: return full(p["ona"]).strip()
    return f"{a} i {b}"
def years(o):
    if not o.get("ur") and not o.get("zm"): return ""
    return f'{o.get("ur") or "?"}–{o.get("zm") or "?"}'

# --- znaczniki na kaflach menu: ostatnia zmiana treści strony i zdjęcia ---------
# Data zmiany = data ostatniego commitu w historii gita, w którym zmienił się wpis
# tej pary w rodzina.json (inne zmiany, np. w wyglądzie czy w innych stronach, się
# nie liczą). Wpis zmieniony, ale jeszcze niezatwierdzony, dostaje bieżącą chwilę.
# Gdy gita brak albo historia jest płytka, zostają daty z poprzednio zbudowanego menu.
# Kropkę (zmiana w ostatnich 48 godzinach) pokazuje strona.js w przeglądarce.
import subprocess, datetime as _dt
def _entry(p): return json.dumps(p, sort_keys=True, ensure_ascii=False)
def _git(*a):
    return subprocess.run(["git", "-C", str(OUT), *a], capture_output=True, check=True).stdout
def _change_dates():
    now = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()
    cur = {p["id"]: _entry(p) for p in data["pary"]}
    out = {}
    try:
        rel = (SRC / "dane" / "rodzina.json").relative_to(OUT).as_posix()
        log = _git("log", "--follow", "--name-only", "--format=@%H %cI", "--", rel).decode()
        commits, c = [], None
        for line in log.splitlines():
            if line.startswith("@"): c = line[1:].split(" "); commits.append(c)
            elif line.strip() and c and len(c) == 2: c.append(line.strip())
        newer, newer_date = cur, now  # wersja „nowsza” od bieżącego commitu: najpierw pliki robocze
        for h, d, path in [c for c in commits if len(c) == 3]:
            try: old = {q["id"]: _entry(q) for q in json.loads(_git("show", f"{h}:{path}"))["pary"]}
            except Exception: break
            for pid, v in newer.items():
                if pid not in out and old.get(pid) != v: out[pid] = newer_date
            newer, newer_date = old, d
            if len(out) == len(cur): break
    except Exception:
        pass
    # wpisy niezmienione w dostępnej historii: daty z poprzedniego menu (jeśli są)
    try:
        prev = dict(_re.findall(r'href="([^"]+?)\.html" data-zm="([^"]+)"', (OUT / "drzewo.html").read_text(encoding="utf-8")))
        if "index" in prev: prev[HOME] = prev.pop("index")
    except Exception: prev = {}
    for pid in cur:
        dates = [x for x in (out.get(pid), prev.get(pid)) if x]
        if dates: out[pid] = max(dates, key=lambda x: _dt.datetime.fromisoformat(x))
    return out
import re as _re
ZMIANY = _change_dates()
def _has_photo(x):
    """Czy strona ma zdjęcie (plik z folderu zdjecia/; skany dokumentów się nie liczą)."""
    if isinstance(x, dict):
        if x.get("ukryte"): return False
        return any(_has_photo(v) for v in x.values())
    if isinstance(x, list): return any(_has_photo(v) for v in x)
    return isinstance(x, str) and x.startswith("zdjecia/")
CAMERA_SVG = ('<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" '
              'stroke-linejoin="round" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.5"/></svg>')
def tile_icons(pid):
    zm, foto = ZMIANY.get(pid), _has_photo(PARY[pid])
    if not zm and not foto: return "", ""
    dot = '<span class="upd" role="img" aria-label="Aktualizacja w ostatnich 48 godzinach" title="Aktualizacja w ostatnich 48 godzinach" hidden></span>' if zm else ""
    cam = f'<span class="cam" role="img" aria-label="Są zdjęcia" title="Są zdjęcia">{CAMERA_SVG}</span>' if foto else ""
    return (f' data-zm="{zm}"' if zm else ""), f'<span class="ico">{dot}{cam}</span>'

# --- menu (hamburger + wysuwana szuflada z kaflami, od najmłodszego pokolenia) ---
def home(): return "index.html"
def url(pid): return home() if pid == HOME else f"{pid}.html"
def tile_name(p):
    names = [e(full(p[w]).strip()) for w in ("ona", "on") if p[w].get("imie")]
    return "<br>i ".join(names)
def nav(current):
    tiers = []
    for g in sorted(GEN, key=float):
        items = [pid for pid in order if PARY[pid]["pokolenie"] == float(g)]
        if not items: continue
        tiles = []
        for pid in items:
            p = PARY[pid]
            s = {"her": "linia Zofii", "his": "linia Bronisława"}.get(side.get(pid), "")
            cls = "tile " + (side.get(pid) or "main") + (" cur" if pid == current else "")
            ac = ' aria-current="page"' if pid == current else ""
            href = home() if pid == HOME else f"{pid}.html"
            zm, ico = tile_icons(pid)
            if ico: cls += " ic"
            tiles.append(f'<a class="{cls}" href="{href}"{zm}{ac}><span class="nm">{tile_name(p)}</span>'
                         f'<span class="yr">{" · ".join(y for y in (years(p["ona"]), years(p["on"])) if y)}</span>'
                         f'{f"<span class=side>{s}</span>" if s else ""}{ico}</a>')
        tiers.append(f'<section><h2 class="gen">{e(GEN[str(g)])}</h2><div class="tiles">{"".join(tiles)}</div></section>')
    tc = current == "drzewo"
    tree_tile = (f'<section><div class="tiles">'
                 f'<a class="tile main{" cur" if tc else ""}" href="drzewo.html"{' aria-current="page"' if tc else ""}>'
                 f'<span class="nm">Podsumowanie – całe drzewo</span></a>'
                 f'<a class="tile main{" cur" if current == "mapa" else ""}" href="mapa.html"{' aria-current="page"' if current == "mapa" else ""}>'
                 f'<span class="nm">Mapa miejsc</span></a></div></section>')
    bc = current == "blog"
    blog_tile = (f'<section><div class="tiles">'
                 f'<a class="tile main{" cur" if bc else ""}" href="blog.html"{' aria-current="page"' if bc else ""}>'
                 f'<span class="nm">Blog – historie</span></a></div></section>')
    return (f'<div class="site"><div class="wrap"><button class="burger" type="button" id="burger" aria-expanded="false" aria-controls="drawer" aria-label="Menu">'
            f'<span class="bars" aria-hidden="true"></span></button>'
            f'<a class="brand" href="{home()}"><span class="bt">{e(SITE)}</span><small>{e(SUB)}</small></a></div></div>'
            f'<div class="scrim" id="scrim" hidden></div>'
            f'<aside class="drawer" id="drawer" aria-label="Wszystkie strony" hidden>'
            f'<div class="dhead"><strong>Rodzina</strong><button class="dclose" type="button" id="dclose">Zamknij ✕</button></div>'
            f'<p class="dnote">Od najmłodszego pokolenia do najstarszego</p>{blog_tile}{tree_tile}{"".join(tiers)}</aside>')

# --- strona pary --------------------------------------------------------------
def facts(o, fem):
    def row(label, sym, y, key):
        if not (o.get(key + "_data") or y): return ""
        d = o.get(key + "_data") or (y if y else '[data]')
        m = o.get(key + "_miejsce")
        if m is None: m = ""
        return f'<dt>{label}</dt><dd><span class="sym">{sym}</span>{e(d)}{", " + e(m) if m else ""}</dd>'
    def parent(label, name, pid):
        if not name: return ""
        if pid in PARY:
            return f'<dt>{label}</dt><dd><a href="{pid}.html">{e(name)}</a></dd>'
        return f'<dt>{label}</dt><dd>{e(name)}</dd>'
    r_ur = row("Urodzona" if fem else "Urodzony", "*", o.get("ur"), "ur")
    r_zm = row("Zmarła" if fem else "Zmarł", "†", o.get("zm"), "zm")
    dup = ({"urodzona", "urodzony"} if r_ur else set()) | ({"zmarła", "zmarł"} if r_zm else set())
    rows = [(x, y) for x, y in o.get("fakty", []) if x.strip().lower() not in dup]
    def pick(pred):
        out = [r for r in rows if pred(r[0].strip())]
        for r in out: rows.remove(r)
        return "".join(f'<dt>{e(x)}</dt><dd>{e(y)}</dd>' for x, y in out)
    r_przyc = pick(lambda k: k == "Przyczyna śmierci")
    r_wiek = pick(lambda k: k == "Wiek")
    r_zaw = pick(lambda k: k == "Zawód")
    r_slub = pick(lambda k: k.startswith("Ślub"))
    rest = "".join(f'<dt>{e(x)}</dt><dd>{e(y)}</dd>' for x, y in rows)
    return ('<dl class="facts">'
            + r_ur + r_zm + r_przyc + r_wiek + r_zaw + r_slub
            + parent("Ojciec", o.get("ojciec"), o.get("rodzice"))
            + parent("Matka", o.get("matka"), o.get("rodzice"))
            + rest
            + '</dl>'
            + (f'<p class="factnote">{e(o["uwaga"])}</p>' if o.get("uwaga") else ''))

def person(o, fem):
    if not o.get("imie"): return ""
    nm = full(o).strip()
    pt = o.get("portret")
    if pt:
        cap = pt.get("podpis", nm)
        inner = (f'<div class="portrait"><img src="{e(pt["plik"])}" alt="{e(cap)}"></div>')
        data = f'data-cap="{e(cap)}" data-src="{e(pt.get("zrodlo", ""))}"'
    else:
        # strony bez portretu: bez ramki na zdjęcie profilowe
        return (f'<article class="person"><figure class="noportrait">'
                f'<figcaption><strong>{e(nm)}</strong><span>{years(o)}</span></figcaption></figure>'
                f'{facts(o, fem)}</article>')
    return (f'<article class="person"><figure>'
            f'<button class="zoom" type="button" {data} aria-label="Powiększ zdjęcie: {e(nm)}">{inner}</button>'
            f'<figcaption><strong>{e(nm)}</strong><span>{years(o)}</span></figcaption></figure>'
            f'{facts(o, fem)}</article>')

def zoom(cap, src, label, cls="", img=None):
    inner = (f'<img src="{e(img)}" alt="{e(cap)}" loading="lazy" class="{cls}">' if img
             else f'<div class="ph{(" " + cls) if cls else ""}">{label}</div>')
    return (f'<button class="zoom" type="button" data-cap="{e(cap)}" data-src="{e(src)}" aria-label="Powiększ: {e(cap)}">{inner}</button>')

def srcline(text, url=None):
    t = e(text)
    return f'<a href="{e(url)}" target="_blank" rel="noopener">{t}</a>' if url else t

def gallery(items, label="Dokumenty i zdjęcia"):
    out = []
    for it in items:
        if isinstance(it, dict):
            c, s_, l, k, f, u = it.get("podpis", ""), it.get("zrodlo", ""), it.get("etykieta", "Zdjęcie"), it.get("ksztalt", ""), it.get("plik"), it.get("url")
        else:
            (c, s_, l, k), f, u = it, None, None
        out.append(f'<figure>{zoom(c, s_, l, k, f)}<figcaption class="cap">{c}<span class="src">{srcline(s_, u)}</span></figcaption></figure>')
    return f'<div class="label">{label}</div><div class="gallery">' + "".join(out) + '</div>'

def element(el):
    if "etykieta_tekst" in el: return f'<div class="label">{e(el["etykieta_tekst"])}</div>'
    if "kolumny" in el: return '<div class="twocol">' + "".join(element(x) for x in el["kolumny"]) + '</div>'
    if "transkrypcja" in el:
        t = el["transkrypcja"]
        return (f'<blockquote class="trans"><div class="label">{e(t.get("naglowek", "Transkrypcja"))}</div>'
                + "".join(f'<div class="tl">{e(l)}</div>' for l in t["linie"])
                + (f'<p class="tnote">{e(t["uwaga"])}</p>' if t.get("uwaga") else "") + '</blockquote>')
    if "przypis" in el:
        z = el["przypis"]
        return f'<p class="srcnote">{e(z["etykieta"])} {srcline(z["tekst"], z.get("url"))}</p>'
    if "akapit" in el: return f'<p>{e(el["akapit"])}</p>'
    if "punkty" in el: return '<ul class="punkty">' + "".join(f'<li>{e(x)}</li>' for x in el["punkty"]) + '</ul>'
    if "tekst_zastepczy" in el: return f'<p class="placeholder-text">{e(el["tekst_zastepczy"])}</p>'
    if "zdjecie" in el:
        z = el["zdjecie"]
        cls = "inline" + (" wide" if z.get("szeroko") else "") + (" right" if z.get("prawo") else "")
        return (f'<figure class="{cls}">{zoom(z["podpis"], z.get("zrodlo", ""), z.get("etykieta", "Miejsce na zdjęcie"), "", z.get("plik"))}'
                f'<figcaption class="cap">{e(z["podpis"])}<span class="src">{srcline(z.get("zrodlo", ""), z.get("url"))}</span></figcaption></figure>')
    if "galeria" in el: return gallery(el["galeria"], el.get("etykieta", "Dokumenty i zdjęcia"))
    return ""

def custom_story(h):
    return f'<article class="story"><h3>{e(h["tytul"])}</h3>' + "".join(element(x) for x in h["elementy"]) + '</article>'

def story(o, right):
    nm = full(o)
    return (f'<article class="story"><h3>{e(nm)}</h3>'
            f'<p class="placeholder-text">[Dzieciństwo i młodość: dom rodzinny, rodzeństwo, szkoła, praca. Tekst zastępczy, do podmiany.]</p>'
            f'<figure class="inline{" right" if right else ""}">{zoom("[Podpis: kto, gdzie, kiedy]", "[Źródło zdjęcia]", "Miejsce na zdjęcie")}'
            f'<figcaption class="cap">[Podpis zdjęcia: kto, gdzie, kiedy]<span class="src">Źródło: [album / archiwum]</span></figcaption></figure>'
            f'<p class="placeholder-text">[Kolejny akapit. Zdjęcia można wstawiać między akapitami.]</p>'
            + gallery([(f"Akt urodzenia: {e(nm)}", "Sygn. [___], nr [___/rrrr]", "Skan aktu<br>urodzenia", "doc"),
                       ("[Podpis zdjęcia]", "[rok]", "Zdjęcie", "")])
            + '</article>')

def couple_page(p):
    pid, gen = p["id"], p["pokolenie"]
    ch1, ch2 = p.get("rozdzialy", ["Zanim się poznali", "Wspólne życie"])
    title = couple_name(p)
    kids = ""
    nxt = []
    for who in ("ona", "on"):
        o = p[who]; rp = o.get("rodzice")
        if rp in PARY:
            nxt.append(f'<a href="{rp}.html"><span class="label">Rodzice: {e(full(o))}</span><strong>{e(couple_name(PARY[rp]))}</strong></a>')
        elif o.get("ojciec") and o.get("matka"):
            nxt.append(f'<span class="none"><span class="label">Rodzice: {e(full(o))}</span>{e(o["ojciec"])} i {e(o["matka"])}</span>')
    for k in [k for k in p.get("dzieci", []) if k.get("strona")]:
        nxt.append(f'<a class="down" href="{url(k["strona"])}"><span class="label">{"Ich dziecko" if p["ona"]["imie"] and p["on"]["imie"] else "Dziecko"}: {e(k["imie"])}</span>'
                   f'<strong>{e(couple_name(PARY[k["strona"]]))}</strong></a>')
    kids_html = ""
    if p.get("lista_dzieci"):
        parts = []
        for k in p["lista_dzieci"]:
            if k.get("grupa"):
                parts.append(f'<li class="grp">{e(k["grupa"])}</li>')
            else:
                nm = e(k["imie"])
                if k.get("strona"): nm = f'<a href="{url(k["strona"])}">{nm}</a>'
                parts.append(f'<li><strong>{nm}</strong>' + (f' <span>{e(k["opis"])}</span>' if k.get("opis") else '')
                             + (f'<div class="kidmore">{"".join(element(x) for x in k["elementy"])}</div>' if k.get("elementy") else '') + '</li>')
        kids_html = f'<section class="chapter" id="dzieci"><h2>Dzieci</h2><ul class="kidlist">{"".join(parts)}</ul></section>'
    elif p.get("dzieci_lista"):
        items = "".join(f'<li><strong>{e(k["imie"])}</strong> <span>{e(k["opis"])}</span></li>' for k in p["dzieci"])
        kids_html = f'<section class="chapter" id="dzieci"><h2>Dzieci</h2><ul class="kidlist">{items}</ul></section>'
    elif p.get("dzieci"):
        items = "".join('<li><strong>' + (f'<a href="{url(k["strona"])}">{e(k["imie"])}</a>' if k.get("strona") else e(k["imie"])) + '</strong></li>' for k in p["dzieci"])
        kids_html = f'<section class="chapter" id="dzieci"><h2>Dzieci</h2><ul class="kidlist">{items}</ul></section>'
    def shared_default():
        return f'''<article class="story"><h3>Wspólna historia</h3>
      <p class="placeholder-text">[Jak i gdzie się poznali. Tekst zastępczy, do podmiany.]</p>
      <div class="twocol">
        <figure class="inline">{zoom("[Zdjęcie ślubne, miejsce, data]", "[Źródło]", "Miejsce na zdjęcie<br>ślubne")}<figcaption class="cap">[Zdjęcie ślubne, miejsce, data]<span class="src">Źródło: [album]</span></figcaption></figure>
        <figure class="inline">{zoom("Akt małżeństwa", "Sygn. [___], nr [___/rrrr]", "Skan aktu<br>małżeństwa")}<figcaption class="cap">Akt małżeństwa<span class="src">Sygn. [___], nr [___/rrrr]</span></figcaption></figure>
      </div>
      <p class="placeholder-text">[Dalsze lata: gdzie zamieszkali, praca, dzieci, ważne wydarzenia.]</p>
      {gallery([("[Podpis zdjęcia]", "[rok]", "Zdjęcie", ""), ("[Podpis zdjęcia]", "[rok]", "Zdjęcie", ""), ("Akt zgonu", "Sygn. [___]", "Skan aktu<br>zgonu", "doc")])}
    </article>'''
    tresc = p.get("tresc") or []
    chap = []
    chap_after = []
    chap_end = []
    for c in tresc:
        if c.get("ukryte"): continue  # rozdział ukryty: dane zostają w źródle, ale nie trafiają na stronę
        parts = []
        for h in c["historie"]:
            sz = h.get("szablon")
            if sz == "ona": parts.append(story(p["ona"], True))
            elif sz == "on": parts.append(story(p["on"], False))
            elif sz == "wspolna": parts.append(shared_default())
            else: parts.append(custom_story(h))
        (chap_end if c.get("na_koncu") else chap_after if c.get("po_dzieciach") else chap).append(f'<section class="chapter"><h2>{e(c["tytul"])}</h2>{f'<div class="years">{e(c["lata"])}</div>' if c.get("lata") else ""}{"".join(parts)}</section>')
    chapters_html = "".join(chap)
    after_html = "".join(chap_after)
    end_html = "".join(chap_end)
    body = f'''
<div class="wrap page">
  {"" if pid == HOME else f'<div class="crumbs"><a href="{home()}">Strona główna</a> › {e(GEN[str(gen)])} › {e(title)}</div>'}
  <header class="title">
    <div class="series">Historia rodziny · {e(GEN[str(gen)])}</div>
    <h1>{e(title)}</h1>
    {f'<p class="sub">{e(p["podtytul"])}</p>' if p.get("podtytul") else ""}
  </header>
  <section class="pair" aria-label="{e(title)}">{person(p["ona"], True)}{person(p["on"], False)}</section>
  {chapters_html}
  {kids_html}
  {after_html}
  <section class="chapter"><h2>Dalej w drzewie</h2><div class="next">{"".join(nxt)}</div></section>
  {end_html}
  <footer><span>{e(SITE)}</span><a href="{home()}">Strona główna</a></footer>
</div>
<dialog id="lightbox" aria-label="Powiększenie"><div class="ph" id="lb-img"></div>
  <div class="bar"><figcaption class="cap"><span id="lb-cap"></span><span class="src" id="lb-src"></span></figcaption>
  <button class="close" type="button" id="lb-close">Zamknij</button></div></dialog>'''
    return f'{title} · {SITE}', nav(pid) + body

import re as _re
def _ver_img(html):
    def rep(m):
        f = OUT / m.group(2)
        v = _h.md5(f.read_bytes()).hexdigest()[:8] if f.exists() else ""
        return f'{m.group(1)}="{m.group(2)}?v={v}"' if v else m.group(0)
    return _re.sub(r'(src)="((?:skany|zdjecia)/[^"?]+)"', rep, html)

# --- zapis -------------------------------------------------------------------
def doc(title, body):
    return (f'<!doctype html>\n<html lang="pl"><head><meta charset="utf-8">'
            f'<meta name="format-detection" content="telephone=no"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            f'<title>{e(title)}</title>{FONTS}<link rel="stylesheet" href="styl.css?v={VCSS}"></head>'
            f'<body>{body}<script src="strona.js?v={VJS}"></script></body></html>\n')

def fragment(title, body):  # wersja do podglądu w Claude (bez własnego <html>)
    return (f'<title>{e(title)}</title><meta name="claude:viewport-fit-sides" content="cover">'
            f'{FONTS}<link rel="stylesheet" href="styl.css?v={VCSS}">{body}<script src="strona.js?v={VJS}"></script>\n')

OUT.mkdir(exist_ok=True)
(OUT / ".nojekyll").write_text("", encoding="utf-8")
for f in ("styl.css", "strona.js", "drzewo.css", "drzewo.js", "mapa.css", "mapa.js"): shutil.copy(SRC / "zasoby" / f, OUT / f)
for f in OUT.glob("*.html"): f.unlink()
for p in data["pary"]:
    t, b = couple_page(p)
    name = "index.html" if p["id"] == HOME else f'{p["id"]}.html'
    (OUT / name).write_text(_ver_img(doc(t, b)), encoding="utf-8")
    if p["id"] == HOME and len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(fragment(SITE, b), encoding="utf-8")
# --- drzewo całej rodziny (osobna podstrona drzewo.html, na razie poza menu) ---
# Układ pionowy: najstarsze pokolenie u góry, Pokolenie 1 na dole. Pod każdą parą
# wszystkie jej dzieci; rodzeństwo z własną stroną ma pod sobą swoje dzieci (dzieci dzieci).
# Pozycje w poziomie liczy Python (kolumny), w pionie i linie łączące rysuje drzewo.js.
def _kids_src(p): return p.get("lista_dzieci") or p.get("dzieci") or []
def _main(pid): return pid in PARY and PARY[pid]["pokolenie"] == int(PARY[pid]["pokolenie"])
def t_kids(p, depth=0):
    """Wszystkie dzieci pary (z listy dzieci na jej stronie), domyślnie zwinięte.
    Rodzeństwo z własną stroną można rozwinąć do jego dzieci (mini drzewo)."""
    items, n = [], 0
    for k in _kids_src(p):
        if k.get("grupa"):
            items.append(f'<li class="kg">{e(k["grupa"])}</li>'); continue
        n += 1
        st = k.get("strona")
        nm, cls = e(k["imie"]), ""
        if st in PARY and st != p["id"]:
            nm = f'<a href="{url(st)}">{nm}</a>'
            if _main(st):
                cls = ' class="kl"'
            elif depth < 3:
                sub = t_kids(PARY[st], depth + 1)
                if sub[0]:
                    items.append(f'<li><details class="kd"><summary>{nm} <span class="kc">dzieci ({sub[0]})</span></summary>{sub[1]}</details></li>')
                    continue
        items.append(f'<li{cls}>{nm}</li>')
    if not n: return (0, "") if depth else ""
    if depth: return (n, f'<ul class="kn">{"".join(items)}</ul>')
    return f'<details class="tkids"><summary>Dzieci ({n})</summary><ul>{"".join(items)}</ul></details>'
def _q(p):
    names = [full(p[w]) for w in ("ona", "on")]
    def walk_k(q, d=0):
        for k in _kids_src(q):
            if k.get("grupa"): continue
            names.append(k["imie"])
            st = k.get("strona")
            if st in PARY and not _main(st) and d < 3: walk_k(PARY[st], d + 1)
    walk_k(p)
    return e(" ".join(names))
def t_person(p, o):
    if not o.get("imie"): return ""
    y = years(o)
    yy = f'<span class="ty">{y}</span>' if y else ""
    return f'<a class="tp" href="{url(p["id"])}"><span class="tn">{e(full(o).strip())}</span>{yy}</a>'
# kolumny: przodkowie Zofii po lewej, Bronisława po prawej; para pod środkiem swoich rodziców
_col, _next = {}, [0]
def _place(pid):
    p = PARY[pid]
    ups = [p[w].get("rodzice") for w in ("ona", "on") if p[w].get("rodzice") in PARY]
    for u in ups: _place(u)
    _col[pid] = sum(_col[u] for u in ups) / len(ups) if ups else _next[0]
    if not ups: _next[0] += 1
_place(HOME)
def v_block(pid):
    p = PARY[pid]
    ups = " ".join(p[w]["rodzice"] for w in ("ona", "on") if p[w].get("rodzice") in PARY)
    return (f'<div class="vblock {side.get(pid) or "main"}" id="v-{pid}" data-gen="{int(p["pokolenie"])}" data-col="{_col[pid]}" '
            f'data-up="{ups}" data-q="{_q(p)}" data-c="{e(" ".join(full(p[w]) for w in ("ona", "on")))}"><div class="tnode">{t_person(p, p["ona"])}{t_person(p, p["on"])}</div>{t_kids(p)}</div>')
def l_node(pid, label="", depth=0):
    p = PARY[pid]
    cls = side.get(pid) or "main"
    ups = [(w, p[w].get("rodzice")) for w in ("ona", "on") if p[w].get("rodzice") in PARY]
    ppl = ""
    for w in ("ona", "on"):
        if p[w].get("imie"):
            y = years(p[w])
            ppl += f'<span class="ln">{e(full(p[w]).strip())}{f" <small>{y}</small>" if y else ""}</span>'
    lab = f" · {label}" if label else ""
    head = f'<span class="lg">{e(GEN[str(p["pokolenie"])])}{lab}</span>{ppl}'
    body = (f'<a class="lgo" href="{url(pid)}">Strona: {e(couple_name(p))} →</a>{t_kids(p)}'
            + "".join(l_node(u, "rodzice: " + e(full(p[w]).strip()), depth + 1) for w, u in ups))
    if ups:
        return f'<details class="litem {cls}" data-q="{_q(p)}"{" open" if depth == 0 else ""}><summary>{head}</summary><div class="lkids">{body}</div></details>'
    return f'<div class="litem leaf {cls}" data-q="{_q(p)}"><div class="lsum">{head}</div><div class="lkids">{body}</div></div>'
def tree_page():
    gens = sorted({int(g) for g in (PARY[i]["pokolenie"] for i in _col)})
    bands = "".join(f'<div class="vband" data-gen="{g}"><span>{e(GEN[str(g)])}</span></div>' for g in reversed(gens))
    blocks = "".join(v_block(pid) for pid in _col)
    n_pary = sum(1 for q in data["pary"] for w in ("ona", "on") if q[w].get("imie"))
    n_dz = sum(1 for q in data["pary"] for k in _kids_src(q) if not k.get("grupa") and k.get("strona") not in PARY)
    n_all = n_pary + n_dz
    body = f'''
<div class="wrap page treepage">
  <header class="title">
    <h1>Drzewo rodziny</h1>
    <p class="tsum" title="{n_pary} osób ma swoje strony, {n_dz} to dzieci z list na stronach">{n_all} osób · {len(gens)} pokoleń</p>
  </header>
  <div class="tbar">
    <div class="tabs" role="tablist" aria-label="Widok drzewa">
      <button type="button" role="tab" id="tab-w" aria-selected="true" aria-controls="widok-w">Drzewo</button>
      <button type="button" role="tab" id="tab-l" aria-selected="false" aria-controls="widok-l">Lista</button>
    </div>
    <button type="button" class="kidtog" id="kidtog" aria-pressed="false">Rozwiń dzieci</button>
    <input type="search" id="tfind" placeholder="Znajdź osobę" aria-label="Znajdź osobę" autocomplete="off">
    <span class="tcount" id="tcount" aria-live="polite"></span>
  </div>
  <div class="tinfo">
    <span class="legend"><span class="lg-her">linia Zofii</span><span class="lg-his">linia Bronisława</span></span>
    <details class="thelp" id="thint"><summary>Jak czytać?</summary>
      <p>Najstarsze pokolenie jest u góry, linie prowadzą w dół do dzieci. „Dzieci (liczba)” rozwija dzieci pary, strzałka przy imieniu pokazuje ich dzieci. Imię ze strzałką ↓ to dziecko, od którego linia biegnie dalej. Kafle i podkreślone imiona prowadzą do stron.</p></details>
  </div>
</div>
<div class="treebox" id="widok-w" role="tabpanel" aria-labelledby="tab-w">
  <div class="vzoom"><button type="button" id="zout" aria-label="Pomniejsz">−</button><span id="zval">100%</span><button type="button" id="zin" aria-label="Powiększ">+</button></div>
  <div class="tscroll" id="tscroll"><div class="vsizer" id="vsizer"><div class="vcanvas" id="vcanvas">
    {bands}<svg class="vlines" id="vlines" aria-hidden="true"></svg>{blocks}
  </div></div></div>
</div>
<div class="wrap" id="widok-l" role="tabpanel" aria-labelledby="tab-l" hidden>
  <div class="tlist">{l_node(HOME)}</div>
</div>
<div class="wrap tfoot"><footer><span>{e(SITE)}</span><a href="{home()}">Strona główna</a></footer></div>'''
    vc = _h.md5((SRC / "zasoby" / "drzewo.css").read_bytes()).hexdigest()[:8]
    vj = _h.md5((SRC / "zasoby" / "drzewo.js").read_bytes()).hexdigest()[:8]
    return (f'Drzewo rodziny · {SITE}',
            f'<link rel="stylesheet" href="drzewo.css?v={vc}">' + nav("drzewo") + body + f'<script src="drzewo.js?v={vj}" defer></script>')
t, b = tree_page()
(OUT / "drzewo.html").write_text(doc(t, b), encoding="utf-8")
if len(sys.argv) > 2:  # podgląd drzewa (fragment bez własnego <html>)
    Path(sys.argv[2]).write_text(fragment(t.split(" · ")[0], b), encoding="utf-8")
# --- mapa miejsc (podstrona mapa.html, w menu pod „Podsumowanie – całe drzewo”) ---
MAPA_BODY = r'''<main class="wrap page mappage">
  <header class="title">
    <h1>Mapa miejsc</h1>
    <p class="sub">Miejsca urodzeń, ślubów, zamieszkania i zgonów zapisane na stronach rodziny. Kliknij pinezkę, aby zobaczyć osoby z tego miejsca.</p>
  </header>

  <div class="filters" role="group" aria-label="Filtry">
    <div class="fgroup" id="f-linia"><span class="label">Linia</span>
      <button class="chip" data-v="all" aria-pressed="true">obie</button>
      <button class="chip" data-v="her" aria-pressed="false"><span class="dot d-her"></span>linia Zofii</button>
      <button class="chip" data-v="his" aria-pressed="false"><span class="dot d-his"></span>linia Bronisława</button>
    </div>
    <div class="fgroup" id="f-gen"><span class="label">Pokolenie</span>
      <button class="chip" data-v="all" aria-pressed="true">wszystkie</button>
      <button class="chip" data-v="1" aria-pressed="false">1</button><button class="chip" data-v="2" aria-pressed="false">2</button><button class="chip" data-v="3" aria-pressed="false">3</button><button class="chip" data-v="4" aria-pressed="false">4</button><button class="chip" data-v="5" aria-pressed="false">5</button><button class="chip" data-v="6" aria-pressed="false">6</button><button class="chip" data-v="7" aria-pressed="false">7</button>
      <button class="chip" data-v="r" aria-pressed="false">rodzeństwo</button>
    </div>
  </div>

  <div class="stage">
    <div class="mapcard">
      <div class="zooms" id="zooms"></div>
      <div class="mapbox"><svg class="map" id="map" role="img" aria-label="Mapa miejsc związanych z rodziną"></svg><div class="zbtns"><button type="button" id="zin" aria-label="Przybliż">+</button><button type="button" id="zout" aria-label="Oddal">−</button><button type="button" id="zreset" aria-label="Cała mapa" title="Cała mapa">⤢</button></div></div>
      <div class="mlegend">
        <span>kółko z liczbą to skupisko miejsc. Powiększ mapę (kółko myszy, dwa palce albo przyciski +/−) i przeciągaj ją, aby zobaczyć miejsca osobno. Przyciski nad mapą przełączają między mapą Polski i okolic (z Mińskiem i Smoleńskiem), Francją i Brazylią.</span>
      </div>
    </div>
    <aside class="panel" id="panel" aria-live="polite"></aside>
  </div>

  <div class="lists">
    <section>
      <h2>Do zlokalizowania</h2>
      <p class="note">Miejscowości, których nie da się dziś pewnie wskazać na mapie. Nie mają pinezki, dopóki nie ustalimy, o którą wieś chodzi.</p>
      <ul class="todo" id="todo"></ul>
    </section>
    <section>
      <h2>Poza mapą</h2>
      <ul class="todo" id="poza"></ul>
    </section>
  </div>

  <p class="mfoot">Granice na mapie są współczesne. <a href="index.html">Strona główna</a></p>
</main>
'''
def map_page():
    vc = _h.md5((SRC / "zasoby" / "mapa.css").read_bytes()).hexdigest()[:8]
    vj = _h.md5((SRC / "zasoby" / "mapa.js").read_bytes()).hexdigest()[:8]
    return (f'Mapa miejsc · {SITE}',
            f'<link rel="stylesheet" href="mapa.css?v={vc}">' + nav("mapa") + MAPA_BODY + f'<script src="mapa.js?v={vj}" defer></script>')
t, b = map_page()
(OUT / "mapa.html").write_text(doc(t, b), encoding="utf-8")
# --- blog: historie (lista blog.html + osobna strona każdego wpisu) ----------------
# Dane: zrodlo/dane/blog.json. Odnośniki [1], [2] w akapitach prowadzą do przypisów;
# adresy w przypisach stają się linkami.
BLOG = json.loads((SRC / "dane" / "blog.json").read_text(encoding="utf-8"))["wpisy"]
MIES = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
        "września", "października", "listopada", "grudnia"]
def _pl_date(d):
    y, m, dd = d.split("-"); return f"{int(dd)} {MIES[int(m) - 1]} {y}"
def _fn_marks(t):
    return _re.sub(r'\[(\d+)\]', r'<sup class="fnref"><a href="#przypis-\1" id="odnosnik-\1" aria-label="Przypis \1">\1</a></sup>', e(t))
def _links(t):
    return _re.sub(r'(https?://[^\s<]+?)(?=[\s<]|$)', r'<a href="\1" target="_blank" rel="noopener">\1</a>', e(t))
LIGHTBOX = ('<dialog id="lightbox" aria-label="Powiększenie"><div class="ph" id="lb-img"></div>'
            '<div class="bar"><figcaption class="cap"><span id="lb-cap"></span><span class="src" id="lb-src"></span></figcaption>'
            '<button class="close" type="button" id="lb-close">Zamknij</button></div></dialog>')
def _ramka(r):
    return (f'<aside class="infobox"><h4>{e(r["tytul"])}</h4>'
            + "".join(f'<p>{_fn_marks(a)}</p>' for a in r["akapity"]) + '</aside>')
def blog_post(w):
    parts = [f'<p>{_fn_marks(x["akapit"])}</p>' if "akapit" in x else f'<h3>{e(x["naglowek"])}</h3>' if "naglowek" in x else _ramka(x["ramka"]) if "ramka" in x else element(x) for x in w["elementy"]]
    fns = "".join(f'<li id="przypis-{i}"><span class="fnn">[{i}]</span> {_links(t)} <a class="fnback" href="#odnosnik-{i}" aria-label="Wróć do tekstu">↩</a></li>'
                  for i, t in enumerate(w.get("przypisy", []), 1))
    body = f"""
<div class="wrap page blogpost">
  <div class="crumbs"><a href="{home()}">Strona główna</a> › <a href="blog.html">Blog – historie</a></div>
  <header class="title">
    <div class="series">Blog – historie · {_pl_date(w["data"])}</div>
    <h1>{e(w["tytul"])}</h1>
  </header>
  <article class="story blogtext">
    <p class="lid">{_fn_marks(w["lid"])}</p>
    {"".join(parts)}
  </article>
  {f'<section class="chapter"><h2>Przypisy i źródła</h2><ol class="fnlist">{fns}</ol>{f'<p class="fnuwaga">{e(w["uwaga"])}</p>' if w.get("uwaga") else ""}</section>' if fns else ""}
  <footer><a href="blog.html">Wszystkie historie</a><a href="{home()}">Strona główna</a></footer>
</div>
{LIGHTBOX}"""
    return f'{w["tytul"]} · {SITE}', nav("blog") + body
def blog_index():
    cards = []
    for w in sorted(BLOG, key=lambda w: w["data"], reverse=True):
        img = f'<img src="{e(w["okladka"])}" alt="" loading="lazy">' if w.get("okladka") else ""
        cards.append(f'<a class="blogcard" href="{e(w["id"])}.html">{f"<div class=bcimg>{img}</div>" if img else ""}'
                     f'<div class="bctext"><span class="series">{_pl_date(w["data"])}</span><strong>{e(w["tytul"])}</strong>'
                     f'<p>{e(_re.sub(r"\[\d+\]", "", w["lid"]))}</p><span class="more">Czytaj dalej →</span></div></a>')
    body = f"""
<div class="wrap page">
  <div class="crumbs"><a href="{home()}">Strona główna</a> › Blog – historie</div>
  <header class="title">
    <div class="series">Historia rodziny</div>
    <h1>Blog – historie</h1>
  </header>
  <div class="bloglist">{"".join(cards)}</div>
  <footer><span>{e(SITE)}</span><a href="{home()}">Strona główna</a></footer>
</div>"""
    return f'Blog – historie · {SITE}', nav("blog") + body
for w in BLOG:
    t, b = blog_post(w)
    (OUT / f'{w["id"]}.html').write_text(_ver_img(doc(t, b)), encoding="utf-8")
t, b = blog_index()
(OUT / "blog.html").write_text(_ver_img(doc(t, b)), encoding="utf-8")
print("Zbudowano", len(data["pary"]), "stron w", OUT)
