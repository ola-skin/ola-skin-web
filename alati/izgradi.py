#!/usr/bin/env python3
"""Gradi stranice iz src/sablon.html + src/stranice/*.html.  Pokretanje: python3 alati/izgradi.py"""
import hashlib, html, json, os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

STRANICE = [  # (datoteka u src/stranice, put, naslov, opis)
    ("index", "/", "Studio ljepote OLA – njega lica, Zagreb",
     "Studio ljepote OLA (Studio OLA), kozmetički salon u Zagrebu, Cernička 19 – od 2005., REVIDERM specijalistički centar od 2021.: tretmani lica, analiza kože, čišćenje lica, anti-age, VEGA, egzosomi, mikrodermoabrazija. Tel. 01 3011 580."),
    ("njega-lica", "/njega-lica/", "Tretmani lica – Studio ljepote OLA, Zagreb",
     "REVIDERM tretmani lica u Zagrebu: analiza kože, čišćenje lica, posebni tretmani, VEGA anti-age, egzosomi, mikrodermoabrazija, microneedling, MD Prolift."),
    ("usluge", "/usluge/", "Ostale usluge – Studio ljepote OLA, Zagreb",
     "Njega tijela, Afrodita rituali, masaže, depilacija, manikura, pedikura, nokti, obrve i trepavice u Studiju ljepote OLA, Cernička 19, Zagreb."),
    ("o-nama", "/o-nama/", "O nama – Studio ljepote OLA, Zagreb",
     "Studio ljepote OLA u Zagrebu od 2005., službeni REVIDERM specijalistički centar od 2021. Upoznajte naš tim."),
    ("cjenik", "/cjenik/", "Cjenik – Studio ljepote OLA, Zagreb",
     "Cjenik usluga i REVIDERM proizvoda Studija ljepote OLA s baznim cijenama te strojno čitljivi cjenici i arhiva."),
    ("pravila-privatnosti", "/pravila-privatnosti/", "Pravila privatnosti – Studio ljepote OLA",
     "Kako Studio ljepote OLA (BEMAKO d.o.o.) postupa s osobnim podacima u skladu s GDPR-om."),
    ("politika-kolacica", "/politika-kolacica/", "Politika kolačića – Studio ljepote OLA",
     "Web stranica Studija ljepote OLA ne koristi kolačiće."),
    ("kontakt", "/kontakt/", "Kontakt – Studio ljepote OLA, Zagreb",
     "Studio ljepote OLA, Cernička 19, 10000 Zagreb. Narudžbe na 01 3011 580. Pon – pet 7 – 21 h, subota 9 – 14 h."),
]
PREUSMJERENJA = {"about": "/o-nama/", "contact": "/kontakt/", "njega-tijela": "/usluge/", "privacy": "/pravila-privatnosti/", "cookies": "/politika-kolacica/"}


def dt(iso):
    return datetime.fromisoformat(iso).strftime("%d.%m.%Y. u %H:%M")


def datoteke():
    put = P("cjenik", "stanje.json")
    st = json.load(open(put, encoding="utf-8")) if os.path.exists(put) else {}
    redovi = []
    for vrsta, stalno in (("USLUGE", "usluge.csv"), ("ROBA", "roba.csv")):
        e = st.get(vrsta)
        if e:
            d = html.escape(e["datoteka"])
            redovi.append(f'<tr><td>{vrsta.capitalize()}</td><td><a href="/cjenik/{d}"><code>{d}</code></a><br>'
                          f'<small>Stalna adresa: <a href="/cjenik/{stalno}">ola-skin.com/cjenik/{stalno}</a></small></td>'
                          f'<td>{dt(e["objavljeno"])}</td></tr>')
    return ('<div class="scroll"><table class="price"><tr><td><b>Vrsta</b></td><td><b>Aktualni cjenik</b></td><td><b>Objavljeno</b></td></tr>'
            + "".join(redovi) + "</table></div>")


def main():
    sablon = open(P("src", "sablon.html"), encoding="utf-8").read()
    nav = [l.split("|", 1) for l in open(P("src", "nav.txt"), encoding="utf-8").read().split("\n") if l.strip()]
    for ime, put, naslov, opis in STRANICE:
        sadrzaj = open(P("src", "stranice", ime + ".html"), encoding="utf-8").read()
        if "{{DATOTEKE}}" in sadrzaj:
            sadrzaj = sadrzaj.replace("{{DATOTEKE}}", datoteke())
        n = "".join(f'<li><a href="{h}"{" aria-current=page" if h == put else ""}>{t}</a></li>' for h, t in nav)
        skripta = '<script src="/cjenik.js?v=2"></script>' if ime == "cjenik" else ""
        v = hashlib.md5(open(P("stil.css"), "rb").read()).hexdigest()[:8]
        out = (sablon.replace('href="/stil.css"', f'href="/stil.css?v={v}"').replace("{{NASLOV}}", naslov).replace("{{OPIS}}", opis).replace("{{PUT}}", put)
               .replace("{{NAV}}", n).replace("{{SKRIPTA}}", skripta).replace("{{SADRZAJ}}", sadrzaj.strip()))
        cilj = P("index.html") if ime == "index" else P(ime, "index.html")
        os.makedirs(os.path.dirname(cilj), exist_ok=True)
        open(cilj, "w", encoding="utf-8").write(out)
    for s, cilj in PREUSMJERENJA.items():
        os.makedirs(P(s), exist_ok=True)
        open(P(s, "index.html"), "w", encoding="utf-8").write(
            f'<!DOCTYPE html><meta charset="utf-8"><title>Preusmjeravanje</title><link rel="canonical" href="https://ola-skin.com{cilj}">'
            f'<meta http-equiv="refresh" content="0; url={cilj}"><a href="{cilj}">ola-skin.com{cilj}</a>')
    # sitemap.xml za Google Search Console (samo javne stranice, bez preusmjerenja)
    putevi = [put for _, put, _, _ in STRANICE] + ["/cjenik/arhiva/"]
    open(P("sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>https://ola-skin.com{put}</loc></url>\n" for put in putevi) + "</urlset>\n")
    print("Stranice izgrađene")


if __name__ == "__main__":
    main()
