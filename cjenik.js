{
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let data = null, tab = 'usluge';
  const lista = document.getElementById('lista'), q = document.getElementById('q');
  const sale = s => s ? ` · ${esc(s)}` : '';
  const row = {
    usluge: x => `<tr><td>${esc(x.n)}<small>Bazna cijena ${esc(x.b)} €${sale(x.p)}</small></td><td>${esc(x.c)} €</td></tr>`,
    roba: x => `<tr><td>${esc(x.m)} ${esc(x.n)}, ${esc(x.q)}<small>${esc(x.j)} · bazna ${esc(x.b)} €${sale(x.p)}</small></td><td>${esc(x.c)} €</td></tr>`
  };
  const draw = () => {
    if (!data) return;
    const t = q.value.trim().toLowerCase();
    const items = data[tab].filter(x => !t || (x.n + ' ' + x.k).toLowerCase().includes(t));
    const groups = [];
    for (const x of items) { let g = groups.find(g => g.k === x.k); if (!g) groups.push(g = {k: x.k, a: []}); g.a.push(x); }
    lista.innerHTML = groups.length ? groups.map((g, i) =>
      `${tab==='usluge' && !t && i===0 ? '<h3 class="gh">Tretmani lica</h3>' : ''}${tab==='usluge' && !t && g.k==='Tijelo – čišćenje i piling' ? '<h3 class="gh">Tijelo, depilacija, ruke i stopala</h3>' : ''}<details${t ? ' open' : ''}><summary>${esc(g.k || 'Ostalo')}<span>${g.a.length}</span></summary><table class="price">${g.a.map(row[tab]).join('')}</table></details>`).join('')
      : '<p>Nema rezultata za tu pretragu.</p>';
  };
  document.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => {
    tab = b.dataset.t;
    document.querySelectorAll('.tabs button').forEach(x => x.setAttribute('aria-selected', x === b));
    draw();
  }));
  q.addEventListener('input', draw);
  fetch('/cjenik/web.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw 0; return r.json(); })
    .then(d => { data = d; draw(); })
    .catch(() => { lista.innerHTML = '<p>Cjenik trenutno nije dostupan. <a href="#datoteke">Otvori strojno čitljivi cjenik</a></p>'; });
}
