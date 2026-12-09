# Kako promijeniti cijene

Cijene se vode u dvije tablice:
- `podaci/usluge.csv`: kategorija; naziv; cijena; posebna_prodaja; bazna_cijena
- `podaci/roba.csv`: kategorija; naziv; sifra; marka; pakiranje; cijena; posebna_prodaja; bazna_cijena; ean

1. Na GitHubu otvori datoteku i klikni olovku (Edit).
2. Promijeni cijenu. Stupci su odvojeni znakom `;`, decimale zarezom (npr. `22,00`). Baznu cijenu ne mijenjaj.
   Za akciju upiši naziv akcije u stupac `posebna_prodaja` (npr. `Božićni popust`).
3. Klikni **Commit changes**.

Za minutu-dvije robot objavi novi zakonski cjenik (CSV, UTF-8, `;`) s propisanim imenom, stari premjesti u `/cjenik/arhiva/`,
a cijene na stranici se same osvježe. Cijena za jedinicu mjere (€/l, €/kg, €/kom) računa se automatski iz pakiranja.
Ako se cijene ne mijenjaju, ne treba raditi ništa. Promjenu objavi najkasnije do 11:00 na dan kad nova cijena počinje vrijediti.

# Kako promijeniti tekst stranica

Tekstovi su u `src/stranice/` (index = naslovna, njega-lica, usluge, o-nama, cjenik, kontakt).
Zajednički izbornik i podnožje su u `src/sablon.html` i `src/nav.txt`, a izgled u `stil.css`.
Nakon promjene robot sam ponovno izgradi stranice (`alati/izgradi.py`). Ne mijenjaj izravno `index.html` datoteke u mapama, jer ih robot prepisuje.
