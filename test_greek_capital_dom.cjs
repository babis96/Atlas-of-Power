// Exercise the dashboard logic with a small DOM substitute. Browser layout is tested separately.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, 'docs/greek-capital');

class Element {
  constructor(tag = 'div') { this.tag = tag; this.children = []; this.handlers = {}; this.style = {}; this.attrs = {}; this._text = ''; this._value = ''; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return this._text + this.children.map(x => typeof x === 'string' ? x : x.textContent).join(''); }
  set value(value) { this._value = String(value); }
  get value() { return this._value; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = []; this._text = ''; if (this.tag === 'select') this._value = ''; this.append(...items); }
  add(option) { this.children.push(option); if (!this._value && !this.hasEmptyOption) this._value = option.value; }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, fn) { (this.handlers[type] ||= []).push(fn); }
  trigger(type) { for (const fn of this.handlers[type] || []) fn({target:this}); if (this['on'+type]) this['on'+type]({target:this}); }
  click() { this.trigger('click'); }
  remove() {}
}
class Option { constructor(label, value) { this.textContent = label; this.value = value; } }
function setup() {
  const html = fs.readFileSync(path.join(root,'index.html'),'utf8');
  const elements = {};
  for (const match of html.matchAll(/<([a-z][a-z0-9]*)\b[^>]*\bid="([^"]+)"[^>]*>/gi))
    elements[match[2]] = new Element(match[1]);
  for (const match of html.matchAll(/<select\b[^>]*\bid="([^"]+)"[^>]*>\s*<option value=""/gi))
    elements[match[1]].hasEmptyOption = true;
  const document = {getElementById(id) { if (!elements[id]) throw Error('Missing element '+id); return elements[id]; },
    createElement:tag=>new Element(tag), createElementNS:(_,tag)=>new Element(tag), body:new Element('body')};
  const context = {document, Option, Intl, Blob, setTimeout:()=>0, location:{hash:''},
    URL:{createObjectURL:()=> 'blob:test',revokeObjectURL:()=>{}},
    fetch: async name => ({ok:true,json:async()=>JSON.parse(fs.readFileSync(path.join(root,name),'utf8'))})};
  context.window = context;
  context.CapitalUtils = require('./docs/greek-capital/capital-utils.js');
  vm.runInNewContext(fs.readFileSync(path.join(root,'capital.js'),'utf8'),context,{filename:'capital.js'});
  return {elements,context};
}
test('dashboard renders and responds to filters, roles, holdings and indicators', async () => {
  const {elements:e,context} = setup();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(e['load-status'].textContent,'Τα δεδομένα φορτώθηκαν.');
  assert.equal(e.stats.children.length,4);
  assert.equal(e['case-list'].children.length,10);
  assert.ok(e['event-list'].children.length > 0);
  e.next.click(); assert.match(e['event-count'].textContent,/Σελίδα 2/);
  e.query.value='εθνικη'; e.query.trigger('input'); assert.match(e['event-count'].textContent,/Σελίδα 1/);
  assert.ok(e['event-list'].textContent.includes('Εθνική'));
  e.reset.click(); e.topic.value='shipping'; e.topic.trigger('input'); assert.ok(e['event-list'].children.length > 0);
  e['holding-group'].value='nbg'; e['holding-group'].trigger('change');
  assert.equal(e['holding-rows'].children.length,10);
  assert.match(e['holding-rows'].children[0].textContent,/18,39/);
  e.focus.value='person:ugs-00'; e.focus.trigger('input'); assert.match(e['network-list'].textContent,/Εμπειρίκος/);
  e['metric-group'].value='banking'; e['metric-group'].trigger('change');
  e.metric.value='FB.AST.NPER.ZS'; e.metric.trigger('change'); assert.ok(e['metric-rows'].children.length > 0);
  e.metric.value='FR.INR.LEND'; e.metric.trigger('change'); assert.match(e['metric-chart'].textContent,/Δεν υπάρχουν/);
  assert.equal(context.location.hash,'');
});
