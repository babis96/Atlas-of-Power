const { test } = require('node:test');
const assert = require('node:assert/strict');
const U = require('./docs/greek-capital/capital-utils.js');

test('Greek searches ignore accents and final sigma', () => {
  assert.equal(U.fold('ΤΡΆΠΕΖΑΣ'), U.fold('τράπεζασ'));
  assert.equal(U.fold('ΕΘΝΙΚΉ'), U.fold('εθνικη'));
});
test('date filters preserve intervals and exclude undated records only when bounded', () => {
  assert.equal(U.overlaps({year: 1974, end: 1981}, 1976, 1976), true);
  assert.equal(U.overlaps({year: 1974, end: 1981}, 1982, ''), false);
  assert.equal(U.overlaps({year: null}, '', ''), true);
  assert.equal(U.overlaps({year: null}, 1900, ''), false);
  assert.equal(U.overlaps({year: 2000}, 2001, 1999), false);
});
test('filters and network use explicit endpoints and sort by year', () => {
  const view = {nodes:{a:'Εθνική', b:'ΤΧΣ', c:'Άλλος'}, sources:{s:{label:'Έκθεση'}},
    kinds:{shareholding:'Συμμετοχή'}, topics:{ownership:'Μετοχές'}};
  const rows = [
    {id:'a',year:2015,subject:'b',target:'a',kind:'shareholding',topic:'ownership',source:'s',origin:'holding'},
    {id:'b',year:2020,subject:'b',target:'c',kind:'shareholding',topic:'ownership',source:'s',origin:'holding'},
  ];
  assert.deepEqual(U.filterEvents(rows,view,{query:'εθνικη'}).map(e=>e.id),['a']);
  assert.deepEqual(U.networkEvents(rows,'b',2018,2021).map(e=>e.id),['b']);
  assert.equal(U.filterEvents(rows,view,{topic:'state'}).length,0);
});
test('series gaps are not interpolated', () => {
  assert.deepEqual(U.splitSeries([[2010,1],[2011,null],[2012,2],[2014,3],[2015,4]]),
    [[[2010,1]],[[2012,2]],[[2014,3],[2015,4]]]);
});
test('CSV escapes text and neutralizes spreadsheet formulas', () => {
  assert.equal(U.csvCell('=1+1'), '"\'=1+1"');
  assert.equal(U.csvCell(-12), '"-12"');
  assert.equal(U.csvCell('a"b'), '"a""b"');
  assert.equal(U.csvCell(null), '');
});
