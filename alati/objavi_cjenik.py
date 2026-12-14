#!/usr/bin/env python3
"""Objavljuje zakonski cjenik (NN 132/2026) iz podaci/usluge.csv i podaci/roba.csv.

Pokretanje (iz korijena web stranice):  python3 alati/objavi_cjenik.py

Što radi:
- Ako se cjenik promijenio od zadnje objave, napravi novi CSV s propisanim imenom
  (OIB_vrsta_adresa_oznaka_USLUGE|ROBA_broj_GGGGMMDD_HHMM.csv), UTF-8, separator ';'.
- Prethodni fajl premjesti u cjenik/arhiva/ (čuva se, zakonski minimum je 15 dana).
- Aktualni fajl je uvijek dostupan i na stalnoj adresi cjenik/usluge.csv i cjenik/roba.csv.
- Osvježi cjenik/index.html i cjenik/arhiva/index.html.
Ako se ništa nije promijenilo, ne radi ništa (nova objava nije potrebna).

Ponovna objava istih cijena (npr. novi datum objave), s napomenom uz stari fajl u arhivi:
  python3 alati/objavi_cjenik.py --ponovno --napomena "Tekst napomene"
"""
import csv, hashlib, html, json, os, re, shutil, sys, unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

ZAGLAVLJA = {
    "USLUGE": ["Naziv usluge", "Maloprodajna cijena (EUR)", "Oblik posebne prodaje", "Bazna cijena (EUR)"],
    "ROBA": ["Naziv proizvoda", "Šifra proizvoda", "Marka proizvoda", "Neto količina", "Jedinica mjere",
             "Maloprodajna cijena (EUR)", "Oblik posebne prodaje", "Cijena za jedinicu mjere (EUR)",
             "Barkod", "EAN", "Bazna cijena (EUR)"],
}
IZVOR = {"USLUGE": "usluge.csv", "ROBA": "roba.csv"}
STALNO = {"USLUGE": "usluge.csv", "ROBA": "roba.csv"}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_")


def broj(t):
    return float(t.replace(".", "").replace(",", ".")) if re.search(r",\d+$", t) else float(t.replace(",", "."))


def eur(v):
    return f"{v:.2f}".replace(".", ",")


def pakiranje(pak, cijena):
    """'200 ml' -> ('200 ml', 'l', cijena po litri). Vraća neto količinu, jedinicu mjere i cijenu za jedinicu."""
    t = pak.lower().replace("pcs", "kom").replace("pair", "par")
    m = re.fullmatch(r"(?:(\d+)\s*x\s*)?([\d.,]+)\s*(ml|g|l|kg|kom|par)", t.strip())
    if m:
        n = int(m.group(1) or 1); q = broj(m.group(2)) * n; u = m.group(3)
        if u in ("ml", "g"):
            return pak, {"ml": "l", "g": "kg"}[u], eur(cijena / q * 1000)
        if u in ("l", "kg"):
            return pak, u, eur(cijena / q)
        return pak, u, eur(cijena / q)
    return pak, "kom", eur(cijena)  # set, kutija, pakiranje: cijena po komadu


def citaj(vrsta):
    """Čita podaci/*.csv (s kategorijom) i vraća (redovi za zakonski cjenik, redovi za web)."""
    with open(P("podaci", IZVOR[vrsta]), encoding="utf-8-sig", newline="") as f:
        dr = csv.DictReader(f, delimiter=";")
        redovi = [{k: (v or "").strip() for k, v in r.items() if k} for r in dr if any((v or "").strip() for v in r.values() if isinstance(v, str))]
    zak, web = [], []
    for i, r in enumerate(redovi, start=2):
        try:
            c = broj(r["cijena"]); b = broj(r["bazna_cijena"] or r["cijena"])
        except (KeyError, ValueError):
            sys.exit(f"podaci/{IZVOR[vrsta]} red {i}: neispravna cijena")
        if vrsta == "USLUGE":
            zak.append([r["naziv"], eur(c), r.get("posebna_prodaja", "") or "NE", eur(b)])
            web.append({"k": r.get("kategorija", ""), "n": r["naziv"], "c": eur(c), "b": eur(b), "p": r.get("posebna_prodaja", "")})
        else:
            neto, jm, jc = pakiranje(r.get("pakiranje", ""), c)
            ean = r.get("ean", "")
            zak.append([r["naziv"], r.get("sifra", ""), r.get("marka", ""), neto, jm, eur(c), r.get("posebna_prodaja", "") or "NE", jc, ean, ean, eur(b)])
            web.append({"k": r.get("kategorija", ""), "n": r["naziv"], "m": r.get("marka", ""), "q": neto, "c": eur(c), "b": eur(b),
                        "j": f"{jc} €/{jm}", "p": r.get("posebna_prodaja", "")})
    return zak, web


def u_csv(vrsta, tijelo):
    lines = [ZAGLAVLJA[vrsta]] + tijelo
    out = []
    for r in lines:
        out.append(";".join('"' + c.replace('"', '""') + '"' if (";" in c or '"' in c) else c for c in r))
    return "\r\n".join(out) + "\r\n"


def main(ponovno=False, napomena=""):
    post = json.load(open(P("podaci", "postavke.json"), encoding="utf-8"))
    stanje_put = P("cjenik", "stanje.json")
    stanje = json.load(open(stanje_put, encoding="utf-8")) if os.path.exists(stanje_put) else {}
    sad = datetime.now(ZoneInfo("Europe/Zagreb"))
    promjena = False
    webdata = {}
    for vrsta in ("USLUGE", "ROBA"):
        tijelo, web = citaj(vrsta)
        webdata[vrsta] = web
        sadrzaj = u_csv(vrsta, tijelo)
        h = hashlib.sha256(sadrzaj.encode()).hexdigest()
        st = stanje.get(vrsta)
        if st and st["hash"] == h and not ponovno:
            print(f"{vrsta}: bez promjene, objava nije potrebna")
            continue
        ime = "_".join([slug(post["oznaka_trgovca"]), slug(post["vrsta_prodajnog_mjesta"]), slug(post["adresa"]),
                        slug(post["oznaka_prodajnog_mjesta"]), vrsta, post["broj_pohrane"],
                        sad.strftime("%Y%m%d_%H%M")]) + ".csv"
        if st and os.path.exists(P("cjenik", st["datoteka"])):
            shutil.move(P("cjenik", st["datoteka"]), P("cjenik", "arhiva", st["datoteka"]))
            stanje.setdefault("arhiva", []).insert(0, {"vrsta": vrsta, "datoteka": st["datoteka"],
                                                       "objavljeno": st["objavljeno"],
                                                       "zamijenjeno": sad.isoformat(timespec="minutes"),
                                                       **({"napomena": napomena} if napomena else {})})
        with open(P("cjenik", ime), "w", encoding="utf-8", newline="") as f:
            f.write(sadrzaj)
        shutil.copyfile(P("cjenik", ime), P("cjenik", STALNO[vrsta]))
        stanje[vrsta] = {"hash": h, "datoteka": ime, "objavljeno": sad.isoformat(timespec="minutes")}
        promjena = True
        print(f"{vrsta}: objavljen novi cjenik {ime}")
    json.dump({"usluge": webdata["USLUGE"], "roba": webdata["ROBA"]}, open(P("cjenik", "web.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(stanje, open(stanje_put, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    stranice(stanje)
    return promjena


def dt(iso):
    return datetime.fromisoformat(iso).strftime("%d.%m.%Y. u %H:%M")


OKVIR = """<!DOCTYPE html><html lang="hr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{t} – Studio ljepote OLA</title>
<meta name="description" content="Prethodni cjenici usluga i proizvoda Studija ljepote OLA, Zagreb.">
<link rel="canonical" href="https://ola-skin.com/cjenik/arhiva/">
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:860px;margin:0 auto;padding:24px 16px;color:#2a1418}}
a{{color:#8a2340}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #eadcd8;padding:8px;text-align:left}}
code{{overflow-wrap:anywhere}}</style></head><body><p><a href="/">← Studio ljepote OLA</a> · <a href="/cjenik/">Cjenik</a></p>{b}</body></html>"""


def stranice(stanje):
    a = ["<h1>Arhiva cjenika</h1><p>Prethodni cjenici, najnoviji prvi.</p>"]
    arh = stanje.get("arhiva", [])
    if not arh:
        a.append("<p>Arhiva je zasad prazna jer se cijene nisu mijenjale.</p>")
    else:
        a.append("<table><tr><th>Vrsta</th><th>Datoteka</th><th>Vrijedio od</th><th>Zamijenjen</th><th>Napomena</th></tr>")
        for e in arh:
            d = html.escape(e["datoteka"])
            a.append(f'<tr><td>{e["vrsta"].capitalize()}</td><td><a href="{d}"><code>{d}</code></a></td>'
                     f'<td>{dt(e["objavljeno"])}</td><td>{dt(e["zamijenjeno"])}</td>'
                     f'<td>{html.escape(e.get("napomena", ""))}</td></tr>')
        a.append("</table>")
    a.append('<p><a href="../">← Aktualni cjenik</a></p>')
    open(P("cjenik", "arhiva", "index.html"), "w", encoding="utf-8").write(OKVIR.format(t="Arhiva cjenika", b="".join(a)))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ponovno", action="store_true", help="objavi novi fajl i kad se cijene nisu promijenile")
    ap.add_argument("--napomena", default="", help="napomena uz prethodni fajl u arhivi")
    arg = ap.parse_args()
    main(arg.ponovno, arg.napomena)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import izgradi
    izgradi.main()
