"""Страница веб-интерфейса (один HTML-файл без внешних зависимостей, работает офлайн)."""

PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>fdtool — решение по схеме и зависимостям</title>
<style>
:root{
  --paper:#EEF2F5; --card:#FBFCFD; --ink:#1B2A41; --muted:#5A6B80; --grid:#D3DCE4;
  --red:#B8322A; --green:#1E7B57; --mark:#F5E17A; --blue:#2D5FA6;
  --serif:Charter,"Iowan Old Style","Palatino Linotype",Georgia,"Times New Roman",serif;
  --sans:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
@media (prefers-color-scheme:dark){
  :root{--paper:#121B28; --card:#18263A; --ink:#E6ECF4; --muted:#93A4BA; --grid:#2A3B52;
        --red:#FF8A80; --green:#6FD6A8; --mark:#6B5E1C; --blue:#8DB6F0;}
}
*{box-sizing:border-box}
html{background:var(--paper)}
body{margin:0;color:var(--ink);font:16px/1.55 var(--sans);
  background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);
  background-size:28px 28px;background-position:-1px -1px}
body::before{content:"";position:fixed;inset:0;background:var(--paper);opacity:.72;z-index:-1}
header{padding:20px clamp(16px,4vw,48px) 4px}
header h1{margin:0;font:600 1.5rem var(--serif);letter-spacing:.2px}
header p{margin:2px 0 0;color:var(--muted);max-width:70ch}
.layout{display:grid;grid-template-columns:minmax(300px,380px) minmax(0,1fr);gap:24px;
  padding:16px clamp(16px,4vw,48px) 64px;align-items:start}
@media (max-width:900px){.layout{grid-template-columns:1fr}}
.panel{background:var(--card);border:1px solid var(--grid);border-radius:6px;padding:16px 18px}
.input{position:sticky;top:12px}
@media (max-width:900px){.input{position:static}}
h2{font:600 1.15rem var(--serif);margin:0 0 8px}
h3{font:600 1rem var(--sans);margin:18px 0 6px}
label{display:block;font-weight:600;font-size:.9rem;margin:12px 0 4px}
.hint{font-weight:400;color:var(--muted)}
input,textarea,select{width:100%;font:1rem var(--serif);color:var(--ink);background:var(--paper);
  border:1px solid var(--grid);border-radius:4px;padding:7px 9px}
textarea{min-height:96px;resize:vertical;font-family:var(--mono);font-size:.95rem}
:focus-visible{outline:3px solid var(--blue);outline-offset:1px}
button{font:600 .95rem var(--sans);color:var(--ink);background:var(--card);border:1px solid var(--ink);
  border-radius:4px;padding:7px 12px;cursor:pointer}
button:hover{background:var(--mark)}
button.primary{background:var(--ink);color:var(--card);margin-top:16px;width:100%}
button.primary:hover{background:var(--blue)}
button[disabled]{opacity:.4;cursor:default;background:var(--card)}
.examples{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}
.examples button{font-weight:500;padding:4px 9px;font-size:.85rem}
.err{margin-top:12px;border-left:4px solid var(--red);padding:8px 12px;background:var(--card);color:var(--red);font-weight:600}
.sol section{background:var(--card);border:1px solid var(--grid);border-radius:6px;padding:16px 20px;margin-bottom:16px}
.sol section>h2{display:flex;gap:10px;align-items:baseline}
.sol section>h2 .n{font:600 1.1rem var(--serif);color:var(--muted);min-width:1.4em}
.m{font-family:var(--serif);font-style:italic}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0}
.chip{font-family:var(--serif);font-size:1.02rem;border:1px solid var(--grid);background:var(--paper);
  border-radius:4px;padding:1px 9px}
.chip.key{border-color:var(--ink);font-weight:700}
ol.steps{margin:6px 0 6px;padding-left:1.4em}
ol.steps li{margin:3px 0}
ol.steps li.now{background:var(--mark);border-radius:3px;padding:0 4px}
.stepbar{display:flex;gap:8px;align-items:center;margin:4px 0 8px;font-size:.85rem;color:var(--muted)}
.stepbar button{padding:2px 9px;font-size:.82rem;font-weight:500}
.badge{display:inline-block;font:700 .9rem var(--sans);padding:2px 10px;border-radius:12px;border:1.5px solid}
.ok{color:var(--green);border-color:var(--green)} .bad{color:var(--red);border-color:var(--red)}
.nf{font:700 .85rem var(--sans);padding:1px 8px;border-radius:3px;background:var(--paper);border:1px solid var(--grid)}
table.sch{border-collapse:collapse;width:100%;margin:6px 0}
table.sch th,table.sch td{border-bottom:1px solid var(--grid);padding:5px 8px;text-align:left;vertical-align:top;font-size:.95rem}
table.sch th{font-weight:600;color:var(--muted);font-size:.85rem}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.tabs button{font-weight:500}
.tabs button[aria-selected=true]{background:var(--ink);color:var(--card)}
.verdict{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0}
.lost{color:var(--red);font-weight:600}
.tableau-wrap{overflow-x:auto;margin:6px 0}
table.tab{border-collapse:collapse;font-family:var(--mono);font-size:1.02rem}
table.tab th{padding:4px 14px;font-weight:600;color:var(--muted);text-align:center}
table.tab th.rn{text-align:right;color:var(--ink);font-family:var(--serif);font-style:italic}
table.tab td{border:1px solid var(--grid);min-width:3.2em;text-align:center;padding:6px 10px;background:var(--paper)}
table.tab td.a{font-weight:700;color:var(--green)}
table.tab td.ch{background:var(--mark);outline:2px solid var(--ink)}
table.tab tr.win td{border-color:var(--green);border-width:2px}
.cap{min-height:1.6em;color:var(--muted);font-size:.92rem;margin:4px 0}
.empty{color:var(--muted)}
.sr{position:absolute;left:-9999px}
@media (prefers-reduced-motion:no-preference){td.ch{transition:background .25s}}
</style>
</head>
<body>
<header>
  <h1>Декомпозиция без потерь и нормальные формы</h1>
  <p>Введите схему и функциональные зависимости — получите решение по шагам: минимальное покрытие, ключи,
  нормальные формы, три способа декомпозиции и проверку на потери (таблица chase).</p>
</header>
<div class="layout">
  <form class="panel input" id="form" autocomplete="off">
    <h2>Условие</h2>
    <label>Примеры</label>
    <div class="examples" id="examples" aria-label="Готовые примеры"></div>
    <label for="attrs">Атрибуты <span class="hint">буквы подряд или через запятую</span></label>
    <input id="attrs" placeholder="ABC или street, city, zip" spellcheck="false">
    <label for="fds">Зависимости <span class="hint">по одной в строке</span></label>
    <textarea id="fds" placeholder="AB -> C&#10;C -> B" spellcheck="false"></textarea>
    <label for="strategy">Выбор нарушающей зависимости при расщеплении</label>
    <select id="strategy">
      <option value="min_lhs">с наименьшей левой частью</option>
      <option value="max_gain">с наибольшей правой частью</option>
      <option value="random">случайная</option>
    </select>
    <label for="closure">Замыкание множества <span class="hint">необязательно</span></label>
    <input id="closure" placeholder="например, AB" spellcheck="false">
    <label for="custom">Своя декомпозиция <span class="hint">подсхемы через «;»</span></label>
    <input id="custom" placeholder="например, AC; BC" spellcheck="false">
    <button class="primary" type="submit">Решить</button>
    <div id="error" role="alert"></div>
  </form>
  <main class="sol" id="sol"><p class="empty">Выберите пример или введите свою схему.</p></main>
</div>
<script>
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const m = s => `<span class="m">${esc(s)}</span>`;
const fdm = s => `<span class="m">${esc(s)}</span>`;
const chips = (xs, cls='') => xs.length ? `<div class="chips">${xs.map(x => `<span class="chip ${cls}">${fdm(x)}</span>`).join('')}</div>` : '<span class="empty">нет</span>';

// ---- пошаговый показ списка шагов ----
let uid = 0;
function steps(items, render) {
  const id = 'st' + (++uid);
  const lis = items.map((x, i) => `<li data-i="${i}">${render(x, i)}</li>`).join('');
  if (items.length < 2) return `<ol class="steps">${lis}</ol>`;
  return `<div class="stepbox" id="${id}" data-n="${items.length}">
    <div class="stepbar"><button type="button" data-act="solo">Идти по шагам</button>
      <button type="button" data-act="next" hidden>Следующий шаг</button>
      <button type="button" data-act="all" hidden>Показать все</button><span class="cnt"></span></div>
    <ol class="steps">${lis}</ol></div>`;
}
document.addEventListener('click', e => {
  const b = e.target.closest('.stepbox button[data-act]'); if (!b) return;
  const box = b.closest('.stepbox'), lis = [...box.querySelectorAll('ol.steps>li')];
  const [solo, next, all] = ['solo','next','all'].map(a => box.querySelector(`[data-act=${a}]`));
  const cnt = box.querySelector('.cnt');
  let k = +(box.dataset.k || lis.length);
  const show = n => {
    k = n; box.dataset.k = n;
    lis.forEach((li, i) => { li.hidden = i >= n; li.classList.toggle('now', n < lis.length && i === n - 1); });
    next.disabled = n >= lis.length;
    cnt.textContent = n < lis.length ? `шаг ${n} из ${lis.length}` : '';
  };
  const act = b.dataset.act;
  if (act === 'solo') { solo.hidden = true; next.hidden = all.hidden = false; show(1); }
  if (act === 'next') show(Math.min(lis.length, k + 1));
  if (act === 'all') { solo.hidden = false; next.hidden = all.hidden = true; lis.forEach(li => {li.hidden = false; li.classList.remove('now')}); cnt.textContent=''; box.dataset.k = lis.length; }
});

// ---- таблица chase ----
const tabs = {};
function chase(ch, key) {
  tabs[key] = {ch, i: 0};
  return `<div id="${key}"><div class="stepbar">
    <button type="button" data-t="${key}" data-d="-1" aria-label="Предыдущий шаг">◀</button>
    <button type="button" data-t="${key}" data-d="1" aria-label="Следующий шаг">▶</button>
    <span class="cnt"></span></div>
    <div class="tableau-wrap"><table class="tab"></table></div><div class="cap"></div></div>`;
}
function drawTab(key) {
  const {ch, i} = tabs[key], root = $(key), snap = ch.snapshots[i], prev = i ? ch.snapshots[i-1] : null;
  const head = '<tr><th></th>' + ch.columns.map(c => `<th>${esc(c)}</th>`).join('') + '</tr>';
  const rows = snap.map((r, ri) => {
    const win = r.every(v => v === 'a');
    return `<tr class="${win ? 'win' : ''}"><th class="rn">${esc(ch.rows_names[ri])}</th>` +
      r.map((v, ci) => `<td class="${v === 'a' ? 'a' : ''} ${prev && prev[ri][ci] !== v ? 'ch' : ''}">${esc(v)}</td>`).join('') + '</tr>';
  }).join('');
  root.querySelector('table').innerHTML = head + rows;
  root.querySelector('.cnt').textContent = `${i} из ${ch.snapshots.length - 1}`;
  root.querySelector('.cap').textContent = i ? ch.trace[i-1] :
    'Начальная таблица: в строке i символ a стоит в столбцах подсхемы Rᵢ, остальные — разные b.';
  const [p, n] = root.querySelectorAll('.stepbar button');
  p.disabled = i === 0; n.disabled = i === ch.snapshots.length - 1;
}
document.addEventListener('click', e => {
  const b = e.target.closest('button[data-t]'); if (!b) return;
  const t = tabs[b.dataset.t]; t.i = Math.max(0, Math.min(t.ch.snapshots.length - 1, t.i + +b.dataset.d));
  drawTab(b.dataset.t);
});

// ---- блок декомпозиции ----
function decomp(d, key) {
  const mark = (v, yes, no) => `<span class="badge ${v ? 'ok' : 'bad'}">${v ? yes : no}</span>`;
  const sch = d.schemas.map((s, i) => `<tr><td>${m('R' + (i+1) + '(' + s.attrs + ')')}</td>
    <td><span class="nf">${esc(s.nf)}</span></td>
    <td>${s.fds === null ? '<span class="empty">проекция слишком велика</span>' : (s.fds.length ? s.fds.map(fdm).join('; ') : '<span class="empty">нет</span>')}</td></tr>`).join('');
  let h = `<h3>Шаги</h3>${steps(d.steps, x => esc(x))}
    <h3>Результат</h3>
    <table class="sch"><tr><th>Подсхема</th><th>Форма</th><th>Зависимости в подсхеме</th></tr>${sch}</table>
    <div class="verdict">${d.covers ? '' : '<span class="badge bad">подсхемы не покрывают все атрибуты</span>'}
      ${mark(d.lossless, 'без потерь: да', 'без потерь: нет')}
      ${mark(d.preserved, 'зависимости сохранены: да', 'зависимости сохранены: нет')}</div>`;
  if (d.lost.length) h += `<p class="lost">Потеряны: ${d.lost.map(fdm).join('; ')}. Их придётся проверять соединением или триггером.</p>`;
  if (d.chase) h += `<h3>Проверка на потери (таблица chase)</h3>${chase(d.chase, key)}`;
  return h;
}
function mountDecomp(root, d, key) { if (d.chase) drawTab(key); }

let current = null;
function render(r) {
  current = r;
  const nf = r.nf;
  let h = `<section><h2><span class="n">1</span>Минимальное покрытие</h2>
    ${r.cover.phases.map(p => `<h3>${esc(p.title)}</h3>${chips(p.fds)}`).join('')}
    <h3>Итог</h3>${chips(r.cover.final)}</section>`;
  h += `<section><h2><span class="n">2</span>Ключи-кандидаты</h2>${chips(r.keys, 'key')}
    <p>Только слева (входят в каждый ключ): ${m(r.classes.left_only)}. Только справа (ни в одном ключе): ${m(r.classes.right_only)}.
    В обеих частях: ${m(r.classes.both)}. Вне зависимостей: ${m(r.classes.none)}.</p></section>`;
  h += `<section><h2><span class="n">3</span>Нормальная форма</h2>
    <p>Наивысшая форма схемы: <span class="nf">${esc(nf.highest)}</span></p>
    ${nf.violations.length ? `<ul>${nf.violations.map(v => `<li><b>${esc(v.form)}</b>: ${esc(v.text)}</li>`).join('')}</ul>` : '<p class="empty">Нарушений нет.</p>'}</section>`;
  if (r.closure) {
    let cur = new Set([...r.closure.x.replace(/,/g,'')].filter(c=>c.trim()));
    h += `<section><h2><span class="n">·</span>Замыкание ${m(r.closure.x + '⁺')}</h2>
      ${steps(r.closure.steps, s => `применяем ${fdm(s.fd)} → добавили ${m(s.added)}`)}
      <p>${m(r.closure.x + '⁺ = ' + r.closure.result)}</p></section>`;
  }
  h += `<section><h2><span class="n">4</span>Декомпозиция</h2><div class="tabs" role="tablist">
    ${r.decompositions.map((d, i) => `<button type="button" role="tab" data-tab="${i}" aria-selected="${i===0}">${esc(d.name)}</button>`).join('')}</div>
    <div id="dec"></div></section>`;
  if (r.custom) h += `<section><h2><span class="n">5</span>${esc(r.custom.name)}</h2><div id="cus"></div></section>`;
  $('sol').innerHTML = h;
  const show = i => { $('dec').innerHTML = decomp(r.decompositions[i], 'tabD'); mountDecomp(null, r.decompositions[i], 'tabD'); };
  show(0);
  $('sol').querySelectorAll('[data-tab]').forEach(b => b.onclick = () => {
    $('sol').querySelectorAll('[data-tab]').forEach(x => x.setAttribute('aria-selected', x === b));
    show(+b.dataset.tab);
  });
  if (r.custom) { $('cus').innerHTML = decomp(r.custom, 'tabC'); mountDecomp(null, r.custom, 'tabC'); }
}

async function solve() {
  $('error').innerHTML = '';
  const body = {attributes: $('attrs').value, fds: $('fds').value, strategy: $('strategy').value,
                closure_of: $('closure').value, custom: $('custom').value};
  try {
    const res = await fetch('/api/solve', {method: 'POST', body: JSON.stringify(body)});
    const data = await res.json();
    if (!res.ok) { $('error').innerHTML = `<div class="err">${esc(data.error)}</div>`; return; }
    render(data);
  } catch (e) { $('error').innerHTML = `<div class="err">Нет связи с сервером: ${esc(e)}</div>`; }
}
$('form').addEventListener('submit', e => { e.preventDefault(); solve(); });

fetch('/api/examples').then(r => r.json()).then(list => {
  const box = $('examples');
  list.forEach(x => {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = x.name;
    b.onclick = () => { $('attrs').value = x.attributes; $('fds').value = x.fds; $('closure').value = ''; $('custom').value = ''; solve(); };
    box.appendChild(b);
  });
  if (list.length) box.firstChild.click();
});
</script>
</body>
</html>
"""
