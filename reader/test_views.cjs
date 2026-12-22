// Offline DOM regression test. jsdom has no layout engine, so positions below are
// deterministic fixtures. This tests anchoring logic, not browser typography.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {JSDOM, VirtualConsole} = require('jsdom');
const html = fs.readFileSync(process.argv[2] || path.join(__dirname, 'offline.html'), 'utf8');
const key = 'agent-learning.reading.v1';
const errors = [];
const consolePort = new VirtualConsole().on('jsdomError', e => errors.push(e));

function layout(w, width) {
  const bar = width < 800 ? 92 : 66;
  const line = width < 800 ? 110 : 68;
  w.innerWidth = width;
  w.scrollTo = (_, y) => { w.scrollY = Math.max(0, y); };
  const box = (y, height) => ({top:y - w.scrollY, bottom:y - w.scrollY + height, height});
  const index = el => Array.prototype.indexOf.call(el.parentNode.children, el);
  Object.defineProperty(w.HTMLElement.prototype, 'offsetHeight', {
    get() { return this.hidden ? 0 : 1000; }
  });
  w.HTMLElement.prototype.getBoundingClientRect = function() {
    if (this.tagName === 'HEADER') return box(w.scrollY, bar);
    const article = this.closest('article');
    if (!article) return box(0, 0);
    const start = bar + (article.id === 'study' ? 200 : 6000 * index(article));
    if (this === article) return box(start, 6000);
    let y = start + 50;
    for (const node of article.querySelectorAll('[data-pin],[data-extra]')) {
      const height = node.id === 'quiz' ? 480 : node.open ? 390 : line;
      if (this === node) return box(y, height);
      y += height + 10;
    }
    return box(0, 0);
  };
  w.HTMLDialogElement.prototype.showModal = function() { this.open = true; };
  w.HTMLDialogElement.prototype.close = function() { this.open = false; };
}

function open(saved, width=375, noStorage=false) {
  const w = new JSDOM(html, {url:noStorage?'file:///course.html':'https://example.invalid/course/',
    runScripts:'dangerously', pretendToBeVisual:true, virtualConsole:consolePort,
    beforeParse(win) {
      layout(win, width);
      if (saved) win.localStorage.setItem(key, saved);
    }
  }).window;
  const $ = selector => {
    const node = w.document.querySelector(selector);
    assert.ok(node, selector);
    return node;
  };
  const click = selector => $(selector).click();
  const view = value => {
    click('[data-view="'+value+'"]');
    assert.equal(w.document.body.dataset.reader, value);
    assert.equal($('#reading').hidden, value !== 'read');
    assert.equal($('#study').hidden, value === 'read');
  };
  const select = id => {
    click('[data-open=index]');
    click('#results [data-go="'+id+'"]');
  };
  const place = (node, portion=.25) => {
    const rect = node.getBoundingClientRect();
    w.scrollTo(0, w.scrollY + rect.top + rect.height * portion - $('header').getBoundingClientRect().bottom - 16);
    w.dispatchEvent(new w.Event('scroll'));
  };
  const state = () => {
    w.dispatchEvent(new w.Event('pagehide'));
    return JSON.parse(w.localStorage.getItem(key));
  };
  return {w, $, click, view, select, place, state, saved:()=>JSON.stringify(state())};
}

const article = id => '#reading [data-id="'+id+'"]';
const pin = (root, name) => root+' [data-pin="'+name+'"]';
const a = open();
assert.equal(a.state().view,'study');
if (a.w.document.querySelector('.records')) {
  // The inline panel and the lab dialog each have an independent selector.
  const panel = a.$('.records');
  panel.open = true;
  panel.dispatchEvent(new a.w.Event('toggle'));
  const pickRun = (root, suffix) => {
    const select = a.$(root+' .run-select');
    select.selectedIndex = Array.from(select.options).findIndex(o=>o.textContent.endsWith(suffix));
    assert.ok(select.selectedIndex >= 0);
    select.dispatchEvent(new a.w.Event('change'));
    return a.$(root+' .run-out').textContent;
  };
  assert.match(a.$('.records .run-note').textContent,/②和⑤/);
  assert.doesNotMatch(a.$('.records .terminal pre').textContent,/[③④⑤]/);
  assert.match(pickRun('.records','把上海天气翻译成英文'),/⑤ 【教学观察】工具调用尝试数 1/);
  a.click('#context-action');
  assert.match(pickRun('#material','compare.py 31'),/预先写好/);
  assert.doesNotMatch(a.$('#material .run-note').textContent,/②和⑤/);
  assert.match(a.$('.records .run-note').textContent,/②和⑤/);
  a.click('#close');
  panel.open = false;
}
a.click('[data-pick="0"]');
a.click('[data-task="1-1"]');
a.click('#finish');
a.select('1.2');
const quiz = a.$('#quiz');
a.place(quiz);
const quizY = a.w.scrollY;
a.view('read');
assert.equal(a.w.document.querySelectorAll('.reading-unit').length,94);
assert.equal(a.w.document.querySelector('#reading :is(details,.quiz,[data-task],[data-pick])'),null);
assert.ok(!a.$('#reading').textContent.includes('核对练习'));
assert.ok(a.$(article('1.1')).textContent.includes('MockLLM'));
assert.match(a.$(article('1.1')).textContent,/教学观察/);
assert.ok(a.$(article('1.2')).textContent.includes('工具回执'));
a.view('study');
assert.equal(a.w.scrollY,quizY);
const fold = a.$('#pre details');
fold.open = true;
a.place(fold, .5);
const foldY = a.w.scrollY;
a.view('read');
a.view('study');
assert.ok(fold.open);
assert.equal(a.w.scrollY,foldY);
const restored = open(a.saved());
assert.ok(restored.$('#pre details').open);
assert.equal(restored.w.scrollY,foldY);
restored.w.close();
const after = a.$('#post .prose > p');
a.place(after);
a.view('read');
let pos = a.state().position;
assert.equal(pos.pin,after.dataset.pin);
assert.equal(pos.fraction,.25);
assert.deepEqual(a.state().done, {'1.1':true});
a.place(a.$(pin(article('6.6'),'p2')), .5);
assert.equal(a.state().resume,'6.6');
assert.equal(a.state().position.fraction,.5);
assert.deepEqual(a.state().tasks, {'1-1':true});
assert.equal(a.state().answers['1.1'].pick,0);
const b = open(a.saved(),1152);
a.w.close();
assert.equal(b.state().view,'read');
assert.equal(b.state().position.pin,'p2');
assert.equal(b.state().position.fraction,.5);
b.view('study');
assert.equal(b.$('#choose').value,'6.6');
assert.equal(b.state().position.pin,'p2');
assert.equal(b.state().position.fraction,.5);
b.view('read');
b.click('[data-finish="6.6"]');
b.view('study');
assert.equal(b.$('#finish').getAttribute('aria-pressed'),'true');
b.view('read');
b.click('#context-action');
b.click('[data-mode=book]');
b.click('#close');
assert.equal(b.w.document.querySelectorAll('.reading-unit').length,102);
assert.equal(b.state().position.id,'6.6');
const units=JSON.parse(b.$('#book').textContent).chapters.flatMap(ch=>ch.units);
for (const u of units) {
  const root=b.$(article(u.id));
  assert.equal(root.querySelector('h2').textContent,u.title);
  assert.ok(root.querySelector('.prose > *'), u.id);
  assert.equal(root.querySelector('.stop p').innerHTML,u.close);
  assert.equal(root.querySelector('details, .quiz, [data-task], [data-pick], a[data-link*="solution.md"]'), null);
  assert.doesNotMatch(root.textContent,/随手试一下|看答案和推导|核对练习/);
  for (const heading of root.querySelectorAll('h3')) assert.doesNotMatch(heading.textContent,/^练习 \d+-\d+ /);
}
b.select('21.1');
b.click('#context-action');
b.click('[data-mode=path]');
b.click('#close');
assert.equal(b.w.document.querySelectorAll('.reading-unit').length,93);
assert.equal(b.state().project,21);
assert.equal(b.$(article('21.3')).nextElementSibling.dataset.id, '23.1');
b.select('22.2');
b.click('#context-action');
b.click('[data-mode=path]');
b.click('#close');
assert.equal(b.w.document.querySelectorAll('.reading-unit').length,95);
assert.equal(b.state().project,22);
b.click('[data-study="22.2"]');
assert.equal(b.state().position.pin,'quiz');
b.view('read');
b.select('1.1');
b.view('study');
assert.ok(b.$('.correct'));
assert.equal(b.$('[data-task]').getAttribute('aria-pressed'),'true');
b.view('read');
b.click('[data-open=progress]');
b.click('#reset');
b.click('#yes');
assert.deepEqual(b.state().done,{});
assert.equal(b.state().view,'study');
assert.equal(b.$('.reply').hidden,true);
b.w.close();
const c = open(null,320,true);
c.view('read');
c.select('9.3');
c.view('study');
assert.equal(c.$('#choose').value,'9.3');
c.w.close();
// A trial can be opened without advancing the course or changing quiz answers.
const t = open(JSON.stringify({resume:'1.3',done:{'1.1':true},tasks:{'1-1':true}}),375);
const flag='[data-trial-finish]';
t.click('#study [data-trial="tickets"]');
assert.match(t.$('#material h2').textContent,/演出/);
assert.equal(t.w.document.querySelectorAll('#material details[open]').length,0);
t.click('#material details summary');
assert.ok(t.$('#material details').open);
t.click(flag);
t.click('#close');
t.view('read');
assert.match(t.$(article('1.3')+' .trial-status').textContent,/已完成/);
assert.equal(t.w.document.querySelectorAll('#reading [data-trial]').length,2);
t.select('2.2');
const entry=t.$(article('2.2')+' [data-pin=trial]');
t.place(entry);
const before=t.state();
assert.equal(before.position.pin,'trial');
t.click(article('2.2')+' [data-trial="messages"]');
assert.match(t.$('#material pre').textContent,/def lookup/);
t.click('.ticket-demo summary');
for (const line of [1,2,0]) {
  t.click('[data-line-choice="'+line+'"]');
  for (const n of [6,3]) {
    t.click('[data-tickets="'+n+'"]');
    const output = '余票 '+n+' 张';
    assert.equal(t.$('.ticket-output b').textContent,output);
    assert.equal(t.$('.ticket-output b:last-of-type').textContent,
      ['还没收到结果','查到了，查询余票','查到了，'+output][line]);
    assert.equal(t.w.document.querySelectorAll('.ticket-output li').length,line===0?2:3);
  }
}
t.click(flag);
t.click('#close');
assert.deepEqual(t.state().position,before.position);
t.view('study');
assert.match(t.$('#study [data-trial="messages"] .trial-status').textContent,/已完成/);
assert.equal(t.$('#progress-link').classList.contains('review-due'),false);
const savedTrial=t.state();
assert.deepEqual(savedTrial.done,{'1.1':true});
assert.deepEqual(savedTrial.tasks,{'1-1':true});
assert.deepEqual(savedTrial.answers,{});
assert.deepEqual(Object.keys(savedTrial.trials),['tickets','messages']);
t.w.close();

const yesterday=new Date();
yesterday.setDate(yesterday.getDate()-1);
savedTrial.trials.messages=yesterday.getTime();
const later=open(JSON.stringify(savedTrial),320);
assert.ok(later.$('#progress-link').classList.contains('review-due'));
later.click('#progress-link');
assert.equal(later.w.document.querySelectorAll('#material [data-trial]').length,3);
assert.match(later.$('#material [data-trial="parcel"]').textContent,/可以复习/);
later.click('#material [data-trial="parcel"]');
assert.match(later.$('#material').textContent,/P7/);
later.click(flag);
assert.equal(later.$('#progress-link').classList.contains('review-due'),false);
later.click(flag);
assert.ok(later.$('#progress-link').classList.contains('review-due'));
later.click('#back');
later.click('#reset');
later.click('#yes');
assert.deepEqual(later.state().trials,{});
assert.equal(later.$('#progress-link').classList.contains('review-due'),false);
later.w.close();

const offline=open(null,320,true);
offline.click('[data-open=library]');
offline.click('#material [data-link="docs/p1/trial.md"]');
offline.click('#material [data-link$="#messages"]');
offline.click(flag);
assert.match(offline.$('.trial-note').textContent,/仅在本次/);
offline.click('#material [data-link*="check_loop.py#"]');
assert.ok(offline.$('pre.excerpt'));
offline.click('#back');
assert.equal(offline.$(flag).getAttribute('aria-pressed'),'true');
offline.w.close();
assert.deepEqual(errors,[]);
console.log('Reading mode: contiguous chapters, anchors, round trip, reload, route, project, progress, reset and no storage OK.');
