(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.CapitalUtils = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const fold = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .toLowerCase().replace(/ς/g, 'σ').trim();
  function overlaps(event, from, to) {
    if (from && to && +from > +to) return false;
    if (!from && !to) return true;
    if (event.year == null) return false;
    return (!from || (event.end ?? event.year) >= +from) && (!to || event.year <= +to);
  }
  function filterEvents(events, view, filters = {}) {
    const query = fold(filters.query);
    return events.filter(e => {
      if (filters.topic && e.topic !== filters.topic) return false;
      if (filters.kind && e.kind !== filters.kind) return false;
      if (filters.origin && e.origin !== filters.origin) return false;
      if (!overlaps(e, filters.from, filters.to)) return false;
      const haystack = [view.nodes[e.subject], view.nodes[e.target], e.detail, e.raw_kind,
        view.sources[e.source]?.label, view.kinds[e.kind], view.topics[e.topic]].join(' ');
      return !query || fold(haystack).includes(query);
    }).sort((a, b) => (b.year ?? -1) - (a.year ?? -1) || a.id.localeCompare(b.id));
  }
  function splitSeries(rows) {
    const parts = [];
    let part = [], last = null;
    for (const [year, value] of rows) {
      if (value == null || !Number.isFinite(value)) {
        if (part.length) parts.push(part);
        part = []; last = null;
        continue;
      }
      if (last !== null && year !== last + 1) {
        if (part.length) parts.push(part);
        part = [];
      }
      part.push([year, value]); last = year;
    }
    if (part.length) parts.push(part);
    return parts;
  }
  function networkEvents(events, id, from, to) {
    return events.filter(e => e.target && e.subject !== e.target &&
      (e.subject === id || e.target === id) && overlaps(e, from, to))
      .sort((a, b) => (b.year ?? -1) - (a.year ?? -1) || a.id.localeCompare(b.id));
  }
  function csvCell(value) {
    if (value == null) return '';
    let s = String(value);
    if (typeof value === 'string' && /^[\s]*[=+@-]/.test(s)) s = "'" + s;
    return '"' + s.replace(/"/g, '""') + '"';
  }
  const csv = rows => rows.map(row => row.map(csvCell).join(',')).join('\r\n') + '\r\n';
  return { fold, overlaps, filterEvents, splitSeries, networkEvents, csvCell, csv };
});
