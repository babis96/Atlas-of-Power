(function () {
  'use strict';
  const U = window.CapitalUtils;
  const $ = id => document.getElementById(id);
  const nf = new Intl.NumberFormat('el-GR', { maximumFractionDigits: 3 });
  const fmt = value => value == null ? '—' : nf.format(value);
  const NS = 'http://www.w3.org/2000/svg';
  const groupLabels = {
    banking: 'Τραπεζική πίστη και σταθερότητα', markets: 'Κεφαλαιαγορά',
    investment: 'Επενδύσεις και αποταμίευση', external: 'Διεθνείς ροές',
    state: 'Δημόσια οικονομικά', sectors: 'Παραγωγικοί κλάδοι',
    financial_structure: 'Δομή χρηματοπιστωτικού συστήματος'
  };
  let view, indicators, page = 0, filtered = [], metricRows = [];
  const pageSize = 18;
  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function svg(tag, attrs, text) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, String(v));
    if (text != null) node.textContent = text;
    return node;
  }
  function link(label, href, external = true) {
    const a = el('a', label);
    a.href = href;
    if (external) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
    return a;
  }
  function option(select, value, label) { select.add(new Option(label, value)); }
  function sourceLink(id) {
    const source = view.sources[id];
    return source ? link(source.label, source.url) : el('span', 'Πηγή μη διαθέσιμη');
  }
  function download(name, rows) {
    const url = URL.createObjectURL(new Blob(['\ufeff', U.csv(rows)], { type: 'text/csv;charset=utf-8' }));
    const a = el('a'); a.href = url; a.download = name;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function dateLabel(e) {
    if (e.year == null) return e.not_before ? 'Μετά το ' + e.not_before : 'Αχρονολόγητο';
    if (e.end_unknown) return 'Από ' + e.year + ' · άγνωστη λήξη';
    return e.end && e.end !== e.year ? e.year + '–' + e.end : String(e.year);
  }
  function eventCard(e, network = false) {
    const card = el('article', null, 'card');
    const title = view.nodes[e.subject] + (e.target ? ' → ' + view.nodes[e.target] : '');
    card.append(el('h3', title));
    card.append(el('span', dateLabel(e), 'tag'), el('span', view.kinds[e.kind] || e.kind, 'tag'),
      el('span', view.topics[e.topic] || '', 'tag'));
    card.append(el('p', e.detail));
    const refs = el('p', null, 'muted');
    refs.append(sourceLink(e.source));
    for (const id of e.additional_sources || []) refs.append(' · ', sourceLink(id));
    card.append(refs);
    if (e.origin === 'inherited') {
      const file = e.locator.split('#')[0];
      card.append(link('Ευρετήριο · ' + e.locator, '../' + file, false));
    } else {
      card.append(el('p', e.locator, 'muted'));
    }
    if (!network && e.target) {
      const button = el('button', 'Συνδέσεις φορέα');
      button.type = 'button';
      button.addEventListener('click', () => {
        $('focus').value = e.subject; $('net-from').value = ''; $('net-to').value = '';
        renderNetwork(); location.hash = 'network';
      });
      card.append(button);
    }
    return card;
  }
  function filters() {
    return { query: $('query').value, topic: $('topic').value, kind: $('kind').value,
      from: $('from').value, to: $('to').value, origin: $('origin').value };
  }
  function renderTimeline(reset = false) {
    if (reset) page = 0;
    filtered = U.filterEvents(view.events, view, filters());
    const pages = Math.ceil(filtered.length / pageSize);
    page = Math.max(0, Math.min(page, Math.max(0, pages - 1)));
    $('event-count').textContent = filtered.length + ' εγγραφές' +
      (pages ? ' · Σελίδα ' + (page + 1) + ' από ' + pages : '');
    $('event-list').replaceChildren(...filtered.slice(page * pageSize, (page + 1) * pageSize).map(e => eventCard(e)));
    $('prev').disabled = page === 0;
    $('next').disabled = page + 1 >= pages;
  }
  function renderCases() {
    const events = new Map(view.events.map(e => [e.id, e]));
    for (const study of view.cases) {
      const card = el('article', null, 'card');
      card.append(el('span', study.period, 'tag'), el('h3', study.title),
        el('p', study.question), el('p', study.interpretation, 'muted'));
      const details = el('details');
      details.append(el('summary', 'Τεκμήρια (' + study.evidence.length + ')'));
      for (const id of study.evidence) details.append(eventCard(events.get(id), true));
      card.append(details);
      $('case-list').append(card);
    }
  }
  function drawChart(container, rows, percent = false) {
    container.replaceChildren();
    const valid = rows.filter(r => r[1] != null && Number.isFinite(r[1]));
    if (!valid.length) { container.append(el('p', 'Δεν υπάρχουν διαθέσιμες παρατηρήσεις.', 'muted')); return; }
    const w = 720, h = 252, left = 66, right = 700, top = 16, bottom = 216;
    const x0 = Math.min(...rows.map(r => r[0])), x1 = Math.max(...rows.map(r => r[0]));
    let lo = percent ? 0 : Math.min(...valid.map(r => r[1]));
    let hi = percent ? 100 : Math.max(...valid.map(r => r[1]));
    if (lo === hi) { const d = Math.max(1, Math.abs(lo) * .05); lo -= d; hi += d; }
    const x = yr => x0 === x1 ? (left + right) / 2 : left + (yr - x0) * (right - left) / (x1 - x0);
    const y = v => bottom - (v - lo) * (bottom - top) / (hi - lo);
    const root = svg('svg', { viewBox: '0 0 ' + w + ' ' + h, role: 'img', 'aria-label': 'Χρονοσειρά με διαθέσιμες παρατηρήσεις' });
    for (let i = 0; i <= 4; i++) {
      const v = lo + (hi - lo) * i / 4, py = y(v);
      root.append(svg('line', { x1: left, y1: py, x2: right, y2: py, class: 'gridline' }));
      root.append(svg('text', { x: left - 7, y: py + 4, 'text-anchor': 'end' }, fmt(v)));
    }
    const ticks = [...new Set(Array.from({ length: 5 }, (_, i) => Math.round(x0 + (x1 - x0) * i / 4)))];
    for (const yr of ticks) root.append(svg('text', { x: x(yr), y: bottom + 21, 'text-anchor': 'middle' }, yr));
    for (const part of U.splitSeries(rows)) {
      if (part.length > 1) root.append(svg('polyline', { class: 'series',
        points: part.map(r => x(r[0]) + ',' + y(r[1])).join(' ') }));
      for (const [yr, value] of part) {
        const dot = svg('circle', { cx: x(yr), cy: y(value), r: 3.2, class: 'dot' });
        dot.append(svg('title', {}, yr + ': ' + fmt(value) + (percent ? '%' : '')));
        root.append(dot);
      }
    }
    container.append(root);
  }
  function renderHoldings() {
    const group = $('holding-group').value;
    const rows = view.holdings.filter(r => r.group === group).sort((a, b) => a.year - b.year);
    drawChart($('holding-chart'), rows.map(r => [r.year, r.percent]), true);
    $('holding-note').textContent = view.holdings_note;
    $('holding-rows').replaceChildren();
    for (const r of rows.slice().reverse()) {
      const tr = el('tr'); tr.append(el('td', r.year), el('td', r.label),
        el('td', r.percent == null ? '— στην έκθεση' : fmt(r.percent) + '%'));
      const td = el('td'); td.append(sourceLink(r.source)); tr.append(td); $('holding-rows').append(tr);
    }
  }
  function networkGraph(events, focus) {
    const container = $('network-graph'); container.replaceChildren();
    const neighbors = new Map();
    for (const e of events) {
      const other = e.subject === focus ? e.target : e.subject;
      if (!neighbors.has(other)) neighbors.set(other, { incoming: false, outgoing: false });
      neighbors.get(other)[e.subject === focus ? 'outgoing' : 'incoming'] = true;
    }
    const entries = [...neighbors.entries()].slice(0, 8);
    if (!entries.length) return;
    const root = svg('svg', { viewBox: '0 0 720 360', role: 'img', 'aria-label': 'Συνδέσεις του επιλεγμένου φορέα' });
    const defs = svg('defs'), marker = svg('marker', { id: 'arrow', viewBox: '0 0 10 10', refX: 9, refY: 5,
      markerWidth: 6, markerHeight: 6, orient: 'auto-start-reverse' });
    marker.append(svg('path', { d: 'M 0 0 L 10 5 L 0 10 z', fill: '#78d5ba' })); defs.append(marker); root.append(defs);
    const cx = 360, cy = 180, points = entries.map((entry, i) => {
      const a = -Math.PI / 2 + i * 2 * Math.PI / entries.length;
      return { id: entry[0], direction: entry[1], x: cx + 250 * Math.cos(a), y: cy + 135 * Math.sin(a) };
    });
    function margin(dx, dy, hw, hh) {
      const t = Math.min(dx ? hw / Math.abs(dx) : Infinity, dy ? hh / Math.abs(dy) : Infinity);
      return [dx * t, dy * t];
    }
    for (const p of points) {
      const dx = p.x - cx, dy = p.y - cy;
      const a = margin(dx, dy, 76, 25), b = margin(dx, dy, 72, 22);
      const attrs = { x1: cx + a[0], y1: cy + a[1], x2: p.x - b[0], y2: p.y - b[1], class: 'edge' };
      if (p.direction.outgoing) attrs['marker-end'] = 'url(#arrow)';
      if (p.direction.incoming) attrs['marker-start'] = 'url(#arrow)';
      root.append(svg('line', attrs));
    }
    function drawNode(x, y, id, center = false) {
      const name = view.nodes[id], width = center ? 152 : 144, height = center ? 50 : 44;
      const g = svg('g', center ? {} : { tabindex: 0, role: 'button', 'aria-label': 'Εστίαση σε ' + name });
      g.append(svg('title', {}, name), svg('rect', { x: x - width / 2, y: y - height / 2, width, height, rx: 8, class: 'node' }));
      const label = name.length > 22 ? name.slice(0, 20) + '…' : name;
      g.append(svg('text', { x, y: y + 4, 'text-anchor': 'middle', class: 'node-label' }, label));
      if (!center) {
        const activate = () => { $('focus').value = id; renderNetwork(); };
        g.addEventListener('click', activate);
        g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); activate(); } });
        g.style.cursor = 'pointer';
      }
      root.append(g);
    }
    points.forEach(p => drawNode(p.x, p.y, p.id)); drawNode(cx, cy, focus, true);
    container.append(root);
    if (neighbors.size > 8) container.append(el('p', 'Το διάγραμμα δείχνει 8 από ' + neighbors.size + ' γειτονικούς φορείς. Όλες οι εγγραφές ακολουθούν.', 'muted'));
  }
  function renderNetwork() {
    const focus = $('focus').value;
    const events = U.networkEvents(view.events, focus, $('net-from').value, $('net-to').value);
    networkGraph(events, focus);
    $('network-count').textContent = events.length + ' χρονολογημένες ή αχρονολόγητες δηλώσεις σχέσεων';
    $('network-list').replaceChildren(...events.map(e => eventCard(e, true)));
  }
  function populateMetrics() {
    const group = $('metric-group').value;
    $('metric').replaceChildren();
    for (const s of indicators.series.filter(s => s.group === group)) {
      const empty = !s.observations.some(r => r[1] != null);
      option($('metric'), s.code, s.label_el + (empty ? ' · χωρίς τιμές' : ''));
    }
    renderMetric();
  }
  function renderMetric() {
    const s = indicators.series.find(x => x.code === $('metric').value);
    if (!s) return;
    const from = +$('metric-from').value || -Infinity, to = +$('metric-to').value || Infinity;
    metricRows = s.observations.filter(r => r[0] >= from && r[0] <= to);
    const meta = $('metric-meta'); meta.replaceChildren(el('span', s.name_en + ' · ' + s.code + ' · ' + s.database + ' · '));
    meta.append(link('Ορισμός', s.metadata_url), ' · ', link('Δεδομένα API', s.api_url));
    if (s.provider) meta.append(' · ' + s.provider);
    if (s.upstream_updated) meta.append(' · Ενημέρωση πηγής ' + s.upstream_updated);
    drawChart($('metric-chart'), metricRows);
    $('metric-rows').replaceChildren();
    for (const [year, value] of metricRows.slice().reverse()) {
      const tr = el('tr'); tr.append(el('td', year), el('td', fmt(value))); $('metric-rows').append(tr);
    }
    $('export-metric').disabled = !metricRows.length;
  }
  async function start() {
    try {
      const responses = await Promise.all(['view.json', 'indicators.json'].map(p => fetch(p)));
      if (responses.some(r => !r.ok)) throw new Error('HTTP ' + responses.map(r => r.status).join('/'));
      [view, indicators] = await Promise.all(responses.map(r => r.json()));
      if (view.schema !== 1 || indicators.schema !== 1) throw new Error('Άγνωστη έκδοση δεδομένων');
      $('load-status').textContent = 'Τα δεδομένα φορτώθηκαν.';
      const actual = indicators.series.reduce((n, s) => n + s.observations.filter(r => r[1] != null).length, 0);
      const stats = [[view.events.length, 'Εγγραφές τεκμηρίων'], [view.holdings.length, 'Παρατηρήσεις ΤΧΣ'],
        [indicators.series.length, 'Οικονομικές σειρές'], [actual, 'Διαθέσιμες τιμές']];
      for (const [n, label] of stats) {
        const box = el('div', null, 'stat'); box.append(el('strong', fmt(n)), el('span', label)); $('stats').append(box);
      }
      for (const [k, label] of Object.entries(view.topics)) option($('topic'), k, label);
      for (const [k, label] of Object.entries(view.kinds)) option($('kind'), k, label);
      for (const id of ['query', 'topic', 'kind', 'from', 'to', 'origin'])
        $(id).addEventListener('input', () => renderTimeline(true));
      $('reset').addEventListener('click', () => {
        for (const id of ['query', 'topic', 'kind', 'from', 'to', 'origin']) $(id).value = '';
        renderTimeline(true);
      });
      $('prev').onclick = () => { page--; renderTimeline(); };
      $('next').onclick = () => { page++; renderTimeline(); };
      $('export-events').onclick = () => download('atlas-greek-capital-events.csv', [
        ['year', 'end', 'subject', 'relation', 'target', 'detail', 'source', 'locator'],
        ...filtered.map(e => [e.year, e.end, view.nodes[e.subject], e.kind, view.nodes[e.target] || '',
          e.detail, view.sources[e.source].url, e.locator])]);
      for (const [k, label] of Object.entries(view.holding_groups)) option($('holding-group'), k, label);
      $('holding-group').onchange = renderHoldings;
      const ids = [...new Set(view.events.filter(e => e.target && e.target !== e.subject).flatMap(e => [e.subject, e.target]))];
      ids.sort((a, b) => view.nodes[a].localeCompare(view.nodes[b], 'el') || a.localeCompare(b));
      for (const id of ids) {
        const scope = id.startsWith('legacy:') ? ' · ' + id.split(':')[1] : '';
        option($('focus'), id, view.nodes[id] + scope);
      }
      $('focus').value = 'seed:hfsf';
      for (const id of ['focus', 'net-from', 'net-to']) $(id).addEventListener('input', renderNetwork);
      for (const [k, label] of Object.entries(groupLabels)) option($('metric-group'), k, label);
      $('metric-group').onchange = populateMetrics;
      $('metric').onchange = renderMetric;
      for (const id of ['metric-from', 'metric-to']) $(id).addEventListener('input', renderMetric);
      $('export-metric').onclick = () => download('atlas-greek-capital-indicator.csv', [
        ['indicator', 'year', 'value'], ...metricRows.map(r => [$('metric').value, r[0], r[1]])]);
      for (const [id, source] of Object.entries(view.sources)) {
        const card = el('article', null, 'card'); card.append(sourceLink(id), el('p', source.type, 'muted'));
        $('source-list').append(card);
      }
      renderCases(); renderTimeline(); renderHoldings(); renderNetwork(); populateMetrics();
    } catch (error) {
      $('load-status').textContent = 'Αποτυχία φόρτωσης. Άνοιξε τη σελίδα μέσω HTTP. ' + error.message;
    }
  }
  start();
})();
