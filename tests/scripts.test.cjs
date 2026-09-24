const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const asset = name => fs.readFileSync(path.join(__dirname, '../assets', name), 'utf8');

for (const lang of ['zh-Hant', 'en']) {
  test(`support draft stays literal and copy feedback works: ${lang}`, async () => {
    const handlers = {};
    const elements = Object.fromEntries(['area','severity','appVersion','osVersion','device','source','steps','expected','actual','diagnostics'].map(n => [n, {value: n === 'steps' ? '<b>reader failed</b>' : 'sample'}]));
    elements.diagnosticsAvailable = {type:'checkbox',checked:false};
    const form = {elements, addEventListener: (n, f) => handlers[n] = f};
    const preview = {textContent:''};
    Object.defineProperty(preview, 'innerHTML', {set: () => {throw Error('HTML injection');}});
    const label = {textContent:lang === 'en' ? 'Copy draft' : '複製草稿'};
    const button = {querySelector: selector => selector === `[data-t="${lang === 'en' ? 'en' : 'zh'}"]` ? label : null, addEventListener: (n,f) => handlers['copy'] = f};
    let copied, timer, prevented = false;
    const window = {location:{href:'http://localhost/support.html'},setTimeout: f => timer = f};
    const document = {querySelector: s => ({'[data-issue-form]':form,'[data-preview]':preview,'[data-copy-template]':button}[s])};
    vm.runInNewContext(asset('report.js'), {document,window,navigator:{clipboard:{writeText: async s => copied = s}}});
    assert.match(preview.textContent, /<b>reader failed<\/b>/);
    handlers.copy(); await new Promise(resolve => setImmediate(resolve));
    assert.equal(copied, preview.textContent);
    assert.equal(label.textContent,lang === 'en' ? 'Copied' : '已複製');
    timer(); assert.equal(label.textContent, lang === 'en' ? 'Copy draft' : '複製草稿');
    assert.equal(window.location.href,'http://localhost/support.html');
    handlers.submit({preventDefault: () => prevented = true});
    assert.equal(prevented,true);
    assert.equal(window.location.href,'https://github.com/MangaFuru/MangaFuru/issues');
  });
}

test('language script carries fragments without reading preferences or changing language', () => {
  const links = [{href:'https://mangafuru.github.io/zh-hant/getting-started.html'}, {href:'https://mangafuru.github.io/en/getting-started.html'}];
  const handlers = {};
  const document = {querySelectorAll: () => links};
  Object.defineProperty(document, 'title', {set: () => {throw Error('title mutation');}});
  const window = {location:{hash:'#komga'},addEventListener: (e,f) => handlers[e]=f};
  const blocked = new Proxy({}, {get: () => {throw Error('preference access');}});
  vm.runInNewContext(asset('lang.js'), {document,window,URL,navigator:blocked,localStorage:blocked});
  assert.equal(links[1].href,'https://mangafuru.github.io/en/getting-started.html#komga');
  window.location.hash='#local-files';handlers.hashchange();
  assert.equal(links[0].href,'https://mangafuru.github.io/zh-hant/getting-started.html#local-files');
});
