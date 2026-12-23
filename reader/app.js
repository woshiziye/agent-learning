(() => {
  'use strict';
  const $ = (s, parent = document) => parent.querySelector(s);
  const all = (s, parent = document) => Array.from(parent.querySelectorAll(s));
  const book = JSON.parse($('#book').textContent);
  const units = book.chapters.flatMap(c => c.units);
  const sections = new Map(units.map(u => [u.id, u]));
  const locationOf = new Map();
  for (const stage of book.stages) {
    stage.units = [];
    for (const group of stage.groups) {
      group.units = group.ids.map(id => sections.get(id));
      stage.units.push(...group.units);
      for (const id of group.ids) locationOf.set(id, {stage, group});
    }
  }
  // The guide offers three alternative projects before the shared final assessment.
  const projects = [20, 21, 22];
  const projectName = n => '项目 ' + 'ABC'[projects.indexOf(n)];
  const routes = new Map(units.map(u => [u.anchor, u.id]));
  for (const c of book.chapters) routes.set(c.path, c.units[0].id);
  const parts = ['起步', '原理', '能力组件', '工程化与可靠性', '安全', '实战'];
  const storeKey = 'agent-learning.reading.v1';
  const pad = n => String(n).padStart(2, '0');
  const panel = $('#panel'), material = $('#material');
  const esc = text => String(text).replace(/[&<>"']/g, ch =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[ch]);
  const empty = () => ({resume: units[0].id, done: {}, answers: {}, tasks: {}, mode:'path', project:20,
    view:'study', position:null, trials:{}});
  let state = empty(), persisted = false, current, chapter, stack = [];
  const study = $('#study'), reading = $('#reading'), header = $('header');
  const articles = new Map();
  let stream = [], streamKey, previousView, saveTimer, scrollFrame;
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  function save() {
    try {
      localStorage.setItem(storeKey, JSON.stringify(state));
      persisted = true;
    } catch { persisted = false; }
  }
  try {
    const old = JSON.parse(localStorage.getItem(storeKey));
    if (old) {
      if (sections.has(old.resume)) state.resume = old.resume;
      if (old.mode === 'book') state.mode = 'book';
      if (projects.includes(old.project)) state.project = old.project;
      if (old.view === 'read') state.view = 'read';
      const pos = old.position;
      if (pos?.id === state.resume && typeof pos.pin === 'string' &&
          Number.isFinite(pos.fraction) && pos.fraction >= 0 && pos.fraction <= 1 &&
          Number.isFinite(pos.gap) && pos.gap >= 0 && pos.gap <= 200) {
        state.position = pos;
      }
      for (const t of book.trials) {
        const time = old.trials?.[t.id];
        if (Number.isSafeInteger(time) && time > 0 && time <= 8640000000000000)
          state.trials[t.id] = time;
      }
      for (const u of units) {
        // Reading is marked explicitly by lesson. Only answers depend on the quiz text.
        const mark = old.done?.[u.id];
        if (mark === true || (typeof mark === 'string' && /^[a-f0-9]{16}$/.test(mark)))
          state.done[u.id] = true;
        const answer = old.answers?.[u.id];
        if (answer?.stamp === u.fingerprint && Number.isInteger(answer.pick)
            && answer.pick >= 0 && answer.pick < u.choices.length)
          state.answers[u.id] = answer;
        for (const [key] of u.tasks) if (old.tasks?.[key] === true) state.tasks[key] = true;
      }
    }
  } catch { /* Local files may have no persistent storage. */ }
  const done = u => state.done[u.id] === true;
  const percent = list => list.filter(done).length + ' / ' + list.length;
  const firstUnfinished = c => c.units.find(u => !done(u)) || c.units[0];
  const jump = (u, label) => '<button class="jump" data-go="' + u.id + '">' + esc(label) + '</button>';
  const link = (href, label) => '<button class="link" data-link="' + esc(href) + '">' + esc(label) + '</button>';
  function runText(run) {
    const note = book.runNotes[run.script];
    return '<div class="run-note" aria-live="polite" aria-atomic="true">' +
      '<p><strong>程序执行</strong>' + note.action + '</p>' +
      '<p><strong>教学观察</strong>' + note.observe + '</p></div>' +
      '<div class="terminal"><div class="tag">' + esc(run.command) +
      '</div><pre>' + esc(run.text) + '</pre></div>';
  }
  const docDir = () => 'exercises/' + pad(current.chapter) + '/';
  const inPath = u => !projects.includes(u.chapter) || u.chapter === state.project;
  const readingOrder = () => state.mode === 'book' ? units :
    book.stages.flatMap(s => s.units.filter(inPath));
  const routeName = () => state.mode === 'book' ? '按章号读' : '按阶段学';
  const partOfStage = stage => state.mode === 'book' ? stage.units : stage.units.filter(inPath);
  const onProjectPath = stage => state.mode === 'path' && stage.units.some(u=>projects.includes(u.chapter));
  const titleOf = u => u.id + '　' + u.topic;

  function updateResume() {
    const order = readingOrder();
    const pos = order.indexOf(current);
    const next = order.slice(pos+1).find(u=>!done(u)) || order.find(u=>!done(u));
    state.resume = done(current) && next ? next.id : current.id;
  }

  function navigation() {
    const {stage, group} = locationOf.get(current.id);
    const selected = partOfStage(stage);
    const project = onProjectPath(stage) ? projectName(state.project)+' · ' : '';
    $('#stage-name').textContent = '阶段 ' + stage.number + ' / ' + book.stages.length + '　' + stage.name;
    $('#stage-fill').style.width = (100 * selected.filter(done).length / selected.length) + '%';
    $('#stage-count').textContent = project + '已读 ' + percent(selected) + ' 节';
    $('#component').textContent = group.component + ' ›';
    $('#role').textContent = group.role;
    $('.component').setAttribute('aria-label','在 Agent 系统中查看' + group.component + '。' + group.role);
    $('#part').textContent = parts[chapter.part - 1] + '　/　' + chapter.tag;
    $('#book-title').textContent = chapter.title.slice(chapter.tag.length+1);
    $('#short').textContent = chapter.title + '　·　' + percent(chapter.units);
    $('.counter').textContent = '本章已读 ' + percent(chapter.units) + ' 节';
    $('.meter').innerHTML = chapter.units.map(u => '<b class="' + (done(u) ? 'on' : '') + '"></b>').join('');
    $('nav').innerHTML = chapter.units.map(u =>
      (u.group ? '<p class="group">' + esc(u.group) + '</p>' : '') +
      '<button data-go="' + u.id + '" aria-current="' + (current === u ? 'step' : 'false') +
      '"><small>' + (done(u) ? '✓' : pad(u.seq)) + '</small><span>' + esc(u.topic) +
      '</span><small>' + u.minutes + ' 分</small></button>').join('');
    $('#choose').innerHTML = chapter.units.map(u => '<option value="' + u.id + '"' +
      (u===current ? ' selected' : '') + '>' + (done(u) ? '✓ ' : '') +
      esc(titleOf(u)) + '　· ' + u.minutes + ' 分钟</option>').join('');
    $('#finish').setAttribute('aria-pressed', String(done(current)));
    $('#finish').textContent = done(current) ? '✓ 已学完' : '本节学完';
    const hint = done(current) && state.resume !== current.id ? '下次从 ' + state.resume + ' 继续。' : '';
    $('.save').textContent = hint + (persisted ? '学习记录保存在本机当前浏览器。' : '本次预览无法保存进度，请记下小节号。');
    const order = readingOrder(), pos = order.indexOf(current), next = order[pos+1];
    $('#previous').disabled = pos === 0;
    $('#next').textContent = !next ? '看学习记录' :
      next.chapter === current.chapter ? '下一节 →' : '去 ' + next.id + ' →';
    $('#route').innerHTML = link('map', routeName() + ' ▾') +
      '<span>' + (next ? '下一节　' + esc(titleOf(next)) : '已到最后一节') + '</span>';
    if (current.id === '19.3' && state.mode === 'path') {
      $('#route').innerHTML += link('projects','选择实战项目');
    }
  }

  function reveal(pick) {
    const attempted = Number.isInteger(pick);
    all('.choice').forEach((button, i) => {
      button.setAttribute('aria-pressed', String(i === pick));
      button.classList.toggle('correct', attempted && i === current.key);
      button.classList.toggle('miss', i === pick && i !== current.key);
    });
    $('.reply').hidden = !attempted;
    $('.comment').textContent = !attempted ? '' :
      (pick === current.key ? '答对了。' : '你选了 ' + 'ABCD'[pick] + '。再对照一下原因。');
  }
  function taskLabel(button) {
    const flag = !!state.tasks[button.dataset.task];
    button.setAttribute('aria-pressed',String(flag));
    button.textContent = (flag ? '✓ 已做练习 ' : '标记已做练习 ') + button.dataset.task;
  }
  // The third activity is available at all times. Only the review cue is delayed.
  function reviewDue() {
    const start = state.trials.messages;
    if (!start || state.trials.parcel) return false;
    const day = new Date(start);
    day.setDate(day.getDate()+1);
    return Date.now() >= day.setHours(0,0,0,0);
  }

  function refreshTrials() {
    const due = reviewDue();
    const progress = $('#progress-link');
    progress.classList.toggle('review-due',due);
    progress.setAttribute('aria-label',due ? '学习记录，有一次试学待复习' : '学习记录');
    for (const el of all('[data-trial]')) {
      const key = el.dataset.trial;
      $('.trial-status',el).textContent = state.trials[key] ? '✓ 已完成' :
        key==='parcel' && due ? '可以复习了' : '打开';
    }
    const flag = $('[data-trial-finish]', material);
    if (!flag) return;
    const key = flag.dataset.trialFinish;
    const marked = !!state.trials[key];
    flag.setAttribute('aria-pressed', String(marked));
    flag.textContent = marked ? '✓ 已完成 · 撤销标记' : '标记本次试学完成';
    $('.trial-note',material).textContent = !persisted ? '标记仅在本次页面有效。' :
      key==='messages' && marked && !state.trials.parcel ?
        (due ? '现在可以从“学习记录”打开第三次试学。' : '明天起打开课程，“学习记录”会提醒你做第三次试学。') :
        '只保存完成标记和时间，不计入课程进度。';
  }

  function trialLink(t, index) {
    return '<button class="trial-link" data-link="'+esc(t.path)+'" data-trial="'+t.id+'">'+
      '<span><small>选做 · 试学 '+(index+1)+' / 3　'+esc(t.when)+'</small>'+
      '<strong>'+esc(t.title)+'</strong></span><span class="trial-status"></span></button>';
  }
  function trialEntry(u) {
    const i = ['1.3','2.2'].indexOf(u.id);
    if (i<0) return '';
    return '<div data-pin="trial">'+trialLink(book.trials[i],i)+
      (i===1 ? link(book.trials[2].path,'隔一两天再做 · 试学 3　查包裹 ›') : '')+'</div>';
  }

  // A fixed local simulation of the ticket example. No user code is evaluated.
  function ticketDemo() {
    return '<details class="ticket-demo"><summary>手机上试一试 · 补一行代码</summary>'+
      '<div class="detailbody"><p>先想好要补哪一行，再点选，比较终端和第二轮回答。这里模拟上面的程序，不运行 Python。</p>'+
      '<div class="ticket-lines" role="group" aria-label="在注释处插入一行">'+
      ['保持原样','messages.append(request)','messages.append(result)'].map((line,i)=>
        '<button data-line-choice="'+i+'" aria-pressed="'+(i===0)+'">'+line+'</button>').join('')+'</div>'+
      '<div class="choices" role="group" aria-label="工具返回的余票数">工具返回'+
      '<button data-tickets="3" aria-pressed="true">3 张</button>'+
      '<button data-tickets="6" aria-pressed="false">6 张</button></div>'+
      '<div class="ticket-output" role="status" aria-live="polite" aria-atomic="true"></div></div></details>';
  }
  function updateTickets() {
    const line = $('[data-line-choice][aria-pressed=true]',material).dataset.lineChoice;
    const result = '余票 '+$('[data-tickets][aria-pressed=true]',material).dataset.tickets+' 张';
    const messages = ['今晚还有票吗？','查询余票'];
    if (line==='1') messages.push(messages[1]);
    if (line==='2') messages.push(result);
    const reply = messages.length===2 ? '还没收到结果' : '查到了，'+messages[2];
    const why = ['终端显示了余票，消息列表却只有两条。第二轮还读不到查询结果。',
      '加进去的是查询请求。虽然有了第三条消息，它的内容仍然是“查询余票”。',
      '第三条消息是工具结果。切换余票数，第二轮回答也会跟着变。'];
    $('.ticket-output',material).innerHTML =
      '<small>终端打印的查询结果</small><b>'+result+'</b>'+
      '<small>第二轮收到的消息</small><ol>'+messages.map(m=>'<li>'+m+'</li>').join('')+'</ol>'+
      '<small>第二轮回答</small><b>'+reply+'</b><p>'+why[line]+'</p>';
  }

  function renderStudy(u) {
    if (study.dataset.id === u.id) return;
    study.dataset.id = u.id;
    $('#kicker').textContent = titleOf(u) + '　·　约 ' + u.minutes + ' 分钟';
    $('h1').textContent = u.title;
    $('#lead').textContent = u.lead;
    $('#pre').innerHTML = u.pre;
    $('#question').innerHTML = u.question;
    $('.answers').innerHTML = u.choices.map((label,i) =>
      '<button class="choice" data-pick="' + i + '"><small>' + 'ABCD'[i] + '</small><span>' + label + '</span></button>').join('');
    $('#feedback').innerHTML = u.feedback;
    $('#post').innerHTML = u.post;
    $('#summary').innerHTML = u.close;
    $('#study-trial').innerHTML = trialEntry(u);
    $('#practice').innerHTML = u.tasks.map(([key]) =>
      '<button class="flag" data-task="' + key + '"></button>').join('');
    all('[data-task]').forEach(taskLabel);
    if (chapter.runs.length) {
      const box = document.createElement('details');
      box.className = 'records';
      box.innerHTML = '<summary>对照实验 · 切换本章的运行记录</summary><div class="detailbody"></div>';
      $('#post').append(box);
      box.addEventListener('toggle', () => {
        const body = $('.detailbody',box);
        if (box.open && !body.children.length) recorder(body);
      });
    }
    if (u.id === '1.3' && chapter.runs.length) {
      const temp = document.createElement('div');
      temp.className = 'temperatures';
      temp.innerHTML = '<div class="choices">' + [26,31,18].map(t=>
        '<button data-degree="' + t + '">' + t + '°C</button>').join('') + '</div><div class="result"></div>';
      $('#feedback').prepend(temp);
      temperature(31);
    }
    markParagraphs(study);
    // These anchors exist only in study mode and can be restored on reload.
    $('#quiz').dataset.extra='quiz';
    all('details',study).forEach((el,i)=>el.dataset.extra='fold'+i);
    reveal(state.answers[u.id]?.pick);
  }

  // Shared blocks have the same order in both views, even across a mid-lesson quiz.
  function markParagraphs(root) {
    all('.prose > *',root).forEach((el,i)=>el.dataset.pin='p'+i);
  }
  function readButton(root,u) {
    const button = $('[data-finish]',root);
    button.textContent = done(u) ? '✓ 已读' : '标为已读';
    button.setAttribute('aria-pressed',String(done(u)));
  }
  function readingArticle(u) {
    if (articles.has(u.id)) return articles.get(u.id);
    const el = document.createElement('article');
    el.className='reading-unit';
    el.dataset.id=u.id;
    const c=book.chapters[u.chapter-1];
    el.innerHTML='<div class="eyebrow">'+esc(c.tag+' · '+titleOf(u))+'</div>'+
      '<h2 tabindex="-1" data-pin="title">'+esc(u.title)+'</h2>'+
      '<p class="intro" data-pin="lead">'+esc(u.lead)+'</p>';
    const template=document.createElement('template');
    template.innerHTML=u.pre+u.post;
    el.append(...all('.prose',template.content));
    el.insertAdjacentHTML('beforeend','<div class="stop" data-pin="end"><strong>本节小结</strong>'+
      '<p>'+u.close+'</p></div>'+trialEntry(u)+'<div class="reading-foot"><button data-finish="'+u.id+'"></button>'+
      '<button data-study="'+u.id+'">做本节随堂题 →</button></div>');
    markParagraphs(el);
    readButton(el,u);
    articles.set(u.id,el);
    return el;
  }
  function buildStream() {
    const key=state.mode+':'+state.project;
    if (streamKey===key) return;
    streamKey=key;
    stream=readingOrder().map(readingArticle);
    reading.replaceChildren(...stream);
  }
  function selectLesson(u) {
    current=u;
    chapter=book.chapters[u.chapter-1];
    if (projects.includes(u.chapter)) state.project=u.chapter;
    document.title=titleOf(u)+' · Agent 工程与安全';
  }
  function showView() {
    const plain=state.view==='read';
    document.body.dataset.reader=state.view;
    for (const b of all('[data-view]')) b.setAttribute('aria-pressed',String(b.dataset.view===state.view));
    $('#context-action').dataset.open=plain?'map':'lab';
    $('#context-action').textContent=plain?'学习地图':'本章实验';
    study.hidden=plain;
    reading.hidden=!plain;
    if (plain) buildStream();
    else renderStudy(current);
  }
  function refreshNav() {
    navigation();
    const selected=$('nav [aria-current=step]'), side=$('aside');
    side.scrollTop=Math.max(0,selected.offsetTop-side.clientHeight/2);
  }
  function go(id,focus=true) {
    const u=sections.get(id);
    if (!u) return;
    if (panel.open) panel.close();
    previousView=null;
    selectLesson(u);
    state.resume=id;
    if (focus) state.position=null;
    showView();
    save();
    refreshTrials();
    refreshNav();
    if (state.view==='read' || focus || state.position) restorePosition(state.position);
    if (focus) $('[data-pin="title"]',activeArticle()).focus({preventScroll:true});
  }

  const activeArticle = () => state.view==='read' ? articles.get(current.id) : study;
  const readingLine = () => header.getBoundingClientRect().bottom + 16;
  function syncLesson() {
    if (state.view!=='read' || !reading.offsetHeight) return;
    // Locate the section just below the sticky controls, without scanning all paragraphs.
    const y=readingLine();
    let lo=0, hi=stream.length;
    while (lo+1<hi) {
      const mid=(lo+hi)>>1;
      if (stream[mid].getBoundingClientRect().top<=y) lo=mid;
      else hi=mid;
    }
    const id=stream[lo].dataset.id;
    if (current.id!==id) {
      selectLesson(sections.get(id));
      state.resume=id;
      refreshNav();
    }
  }
  function position(includeStudy=false) {
    const root=activeArticle(), y=readingLine();
    const pos={id:current.id,pin:'start',fraction:0,gap:0};
    if (!root.offsetHeight || root.getBoundingClientRect().top>=y-18) return pos;
    const blocks=all(includeStudy?'[data-pin],[data-extra]':'[data-pin]',root);
    const el=blocks.find(b=>b.getBoundingClientRect().bottom>y) || blocks[blocks.length-1];
    const box=el.getBoundingClientRect();
    pos.pin=el.dataset.pin || el.dataset.extra;
    if (includeStudy && el.open) pos.expanded=true;
    pos.fraction=Math.min(1,Math.max(0,(y-box.top)/Math.max(box.height,1)));
    pos.gap=Math.min(40,Math.max(0,box.top-y));
    return pos;
  }
  function restorePosition(pos) {
    const root=activeArticle();
    const el=pos && pos.id===current.id && all('[data-pin],[data-extra]',root)
      .find(b=>(b.dataset.pin || b.dataset.extra)===pos.pin);
    if (!el) {
      const top=state.view==='read' ? window.scrollY+root.getBoundingClientRect().top-header.getBoundingClientRect().bottom : 0;
      window.scrollTo(0,Math.max(0,top));
      return;
    }
    if (pos.expanded===true && el.tagName==='DETAILS') {
      el.open=true;
      if (el.classList.contains('records') && !$('.run-select',el)) recorder($('.detailbody',el));
    }
    const box=el.getBoundingClientRect();
    window.scrollTo(0,Math.max(0,window.scrollY+box.top+box.height*pos.fraction-readingLine()-pos.gap));
  }
  function remember() {
    clearTimeout(saveTimer);
    syncLesson();
    state.position=position(true);
    save();
  }
  function switchView(view) {
    if (view===state.view) return;
    syncLesson();
    const id=current.id, from=window.scrollY;
    const back=previousView && previousView.id===id && previousView.width===window.innerWidth &&
      Math.abs(previousView.at-from)<2;
    const pos=position();
    state.view=view;
    showView();
    refreshTrials();
    refreshNav();
    // A quiz or an open exercise has no counterpart in the prose. An immediate
    // round trip can restore even those positions because the study DOM is kept.
    if (back) window.scrollTo(0,previousView.from);
    else restorePosition(pos);
    previousView={id,from,at:window.scrollY,width:window.innerWidth};
    remember();
  }
  window.addEventListener('scroll',()=>{
    if (panel.open) return;
    if (state.view==='read' && !scrollFrame) {
      scrollFrame=window.requestAnimationFrame(()=>{scrollFrame=null;syncLesson();});
    }
    clearTimeout(saveTimer);
    saveTimer=setTimeout(remember,150);
  },{passive:true});
  window.addEventListener('pagehide',remember);
  document.addEventListener('visibilitychange',()=>{
    if (document.visibilityState==='hidden') remember();
    else refreshTrials();
  });

  function markDone(u) {
    if(done(u)) delete state.done[u.id];else state.done[u.id]=true;
    if (articles.has(u.id)) readButton(articles.get(u.id),u);
    if (u===current) updateResume();
    save();
    navigation();
  }

  function temperature(t) {
    const entry = chapter.runs.find(r => r.command.endsWith('compare.py ' + t));
    const first = entry?.text.match(/最终回答 上海 (\d+)°C/)?.[1];
    const second = entry?.text.match(/根据工具结果回答：.*?"temp"\s*:\s*(\d+)/)?.[1];
    if (!first || !second) {
      $('.temperatures .result').textContent = '请在“本章实验”中查看 compare.py 的完整记录。';
      return;
    }
    $('.temperatures .result').innerHTML = ['工具读数','甲的回答','乙的回答'].map((x,i) =>
      '<span>'+x+'<b>'+esc([t,first,second][i])+'°C</b></span>').join('');
    all('[data-degree]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.degree === t)));
  }
  function recorder(el) {
    const runs=chapter.runs;
    el.innerHTML = '<p class="muted">这里回放本地实验的输出。切换输入可对照记录，修改代码后请在终端重新运行。</p>' +
      '<label>选择输入<select class="run-select">' + runs.map((r,i) =>
        '<option value="'+i+'">'+esc(r.command.replace('python3 ',''))+'</option>').join('') +
      '</select></label><div class="run-out"></div>';
    const s=$('.run-select',el);
    const preferred = {'1.1':'01_messages.py 上海现在多少度？', '1.3':'compare.py 31',
      '6.7':'06_bridge.py A7', '22.2':'22_ticket.py --approve --at 10'};
    s.selectedIndex = Math.max(0,runs.findIndex(r=>r.command.endsWith(preferred[current.id])));
    const sync=()=>$('.run-out',el).innerHTML=runText(runs[+s.value]);
    s.addEventListener('change',sync);
    sync();
  }

  function pathView() {
    const {stage} = locationOf.get(current.id);
    return '<div class="switch" role="group" aria-label="上一节和下一节的顺序">' +
      ['path','book'].map((mode,i)=>'<button data-mode="'+mode+'" aria-pressed="'+
        (state.mode===mode)+'">'+['按阶段学','按章号读'][i]+'</button>').join('')+'</div>'+
      '<p class="muted">'+(state.mode==='path' ?
        '按学习目标前进。学完检索先评估，再回到第四章学规划。实战任选一个项目，接着做第 23 章。' :
        '按章号依次读完 23 章，包括所有实战项目。切换顺序会保留已读记录。')+'</p>'+
      '<p class="here">当前　'+esc(titleOf(current))+'　'+link('system','查看系统结构 ›')+'</p>'+
      book.stages.map(s=>{
        const active = s === stage;
        return '<details class="stage'+(active?' here-now':'')+'"'+(active?' open':'')+'>'+
          '<summary><span>'+s.number+'　'+esc(s.name)+(active?' · 当前':'')+'</span>'+
          '<small>'+percent(partOfStage(s))+' 节</small></summary><div class="detailbody">'+
          '<p>'+esc(s.goal)+'</p>'+s.groups.map(g=>{
            const ch=g.units[0].chapter, here=g.units.includes(current);
            const chosen=projects.includes(ch) ? projectName(ch)+(state.mode==='path' && state.project===ch?'（当前选择）':'')+' · ' : '';
            return '<button class="segment" data-go="'+(here?current.id:firstUnfinished(g).id)+'"'+
              (here?' aria-current="step"':'')+'><span>'+esc(g.label)+'　'+esc(chosen+g.component)+
              '</span><small>'+percent(g.units)+' 节</small><span>'+esc(g.role)+'</span></button>';
          }).join('')+'</div></details>';
      }).join('')+
      (state.mode==='path'?'<p class="muted">第 7 阶段只统计当前选择的项目与第 23 章。打开其他项目即可切换，所有项目的记录都保留。</p>':'')+
      link('progress','查看已读和动手进度 ›');
  }

  function systemView() {
    const {group} = locationOf.get(current.id);
    const blocks = [
      ['整理输入','把用户的新问题、上次查过的告警号和相关手册放进这次请求。',[5,6]],
      ['决定下一步','模型可以直接回答，也可以提出工具请求。程序控制循环何时继续或停止。',[1,2,9]],
      ['检查并执行','程序检查参数和权限，执行获准的操作，把结果写回消息列表，回到第一步。',[3,15]],
      ['组织复杂任务','需要多个步骤时，决定先后顺序、助手分工和外部工具的接入方式。',[4,7,8]],
      ['评估与运行保障','从整条调用记录判断效果、定位失败，决定是否重试、发布或回退。',[10,11,12,18]],
      ['贯穿各环节的安全措施','识别不可信资料，保护敏感字段，检查工具来源。执行前还要核对授权。',[13,14,16,17,19]],
      ['把组件组装成应用','用告警、代码审查或工单完成一项独立需求，检查真实的业务结果。',[20,21,22,23]]
    ];
    return '<p class="here">你在<b>'+esc(group.component)+'</b>学习「'+esc(current.topic)+'」。'+
      esc(group.role)+'</p><h3>一次请求如何运行</h3>'+
      blocks.map(([label,why,numbers],i)=>
        (i===3?'<h3>哪些能力支持整个循环</h3>':'')+
        '<section class="system-part'+(numbers.includes(current.chapter)?' here-now':'')+'">'+
        '<strong>'+(i<3?(i+1)+'　':'')+esc(label)+'</strong><p>'+esc(why)+'</p>'+
        numbers.map(n=>{
          const c=book.chapters[n-1], here=n===current.chapter;
          return '<button data-go="'+(here?current:firstUnfinished(c)).id+'"'+(here?' aria-current="step"':'')+'>'+
            n+' · '+esc(locationOf.get(c.units[0].id).group.component)+(here?'（当前）':'')+'</button>';
        }).join('')+'</section>').join('')+link('map','查看七个学习阶段 ›');
  }

  function contents(search='') {
    const query=search.trim().toLowerCase();
    let out='',last=0;
    for (const c of book.chapters) {
      const list=c.units.filter(u=>{
        const {stage, group}=locationOf.get(u.id);
        return [c.title,u.id,u.topic,u.title,u.lead,u.group,stage.name,group.component,...u.tasks.flat()]
          .join(' ').toLowerCase().includes(query);
      });
      if (!list.length) continue;
      if (last!==c.part) {
        last=c.part;
        out+='<h3 class="part">'+esc(parts[last-1])+'</h3>';
      }
      out+='<details'+(query||c===chapter?' open':'')+'><summary>'+esc(c.title)+
        '<small>'+percent(c.units)+'</small></summary><div class="detailbody index-list">'+list.map(u=>
          (u.group?'<div class="group">'+esc(u.group)+'</div>':'')+
          '<button class="jump topic" data-go="'+u.id+'"'+(u===current?' aria-current="step"':'')+'>'+
          (done(u)?'✓ ':'')+esc(titleOf(u))+'　· '+u.minutes+' 分钟<small>'+esc(u.title)+'</small></button>'
        ).join('')+'</div></details>';
    }
    $('#results').innerHTML=out || '<p>没有匹配的标题。试试“工单”、章节号或练习号。</p>';
  }
  function openPage(key, remember=true) {
    if (key==='目录.md'||key==='README.md') key='index';
    if (key==='学习地图.md') key='map';
    if (routes.has(key)) return go(routes.get(key));
    if (remember && panel.open) stack.push([panel.dataset.key,panel.scrollTop]);
    if (!panel.open) stack=[];
    panel.dataset.key=key;
    $('#back').hidden=!stack.length;
    let title='随课资料', content='';
    const trial = book.trials.find(t=>t.path===key);
    if (trial) {
      title='试学 '+(book.trials.indexOf(trial)+1)+' / 3 · 阶段 1';
      content='<section class="trial"><p class="eyebrow">'+esc(trial.when)+'</p>'+
        '<h2>'+esc(trial.title)+'</h2>'+book.pages[key]+
        '<button class="trial-finish" data-trial-finish="'+trial.id+'"></button>'+
        '<p class="trial-note muted" aria-live="polite"></p></section>';
    } else if (key==='projects') {
      title='选择实战项目';
      content='<p>任选一个项目，完成后进入第 23 章。切换项目会保留已读和动手记录。</p>'+
        '<div class="index-list">'+projects.map(n=>{
          const c=book.chapters[n-1];
          return jump(firstUnfinished(c), c.title+'　'+percent(c.units)+' 节');
        }).join('')+'</div>';
    } else if (key==='map') {
      title='学习地图';
      content=pathView();
    } else if (key==='system') {
      title='Agent 系统结构';
      content=systemView();
    } else if (key==='index') {
      title='全书目录';
      content=link('map','学习地图 ›')+'　'+link('system','系统结构 ›')+
        '<input id="find" type="search" aria-label="搜索章节" placeholder="搜知识点、问题、章节号或练习号"><div id="results"></div>';
    } else if (key==='library') {
      title='查资料';
      const files=['学习指南.md','docs/p1/trial.md','docs/p1/basics.md','labs/README.md','docs/appendix/A.md',
        'docs/appendix/B.md','docs/appendix/C.md','docs/appendix/D.md','security/threat-model.md','security/redteam/README.md'];
      const labels=['学习指南','阶段 1 · 三次试学','模型怎样生成回答','实验索引','术语表','延伸阅读','故障排查','框架与工具速查表','威胁模型模板','安全测试样本说明'];
      content='<div class="index-list">'+files.map((f,i)=>link(f,labels[i])).join('')+'</div>';
    } else if (key==='progress') {
      title='学习记录';
      const {stage} = locationOf.get(current.id);
      const todo=units.filter(u=>state.answers[u.id]&&state.answers[u.id].pick!==u.key);
      const count=units.flatMap(u=>u.tasks).length;
      const order=readingOrder();
      const complete=order.every(done);
      content='<h2>'+routeName()+' · 已读 '+percent(order)+' 节</h2>'+
        (complete?'<p class="here">这条路线已经读完。可以用各阶段的任务检验一下，哪些部分能独立完成。</p>':'')+
        '<p>全书已读 '+percent(units)+' 节，已动手 '+Object.values(state.tasks).filter(Boolean).length+
        ' / '+count+' 题。全书统计包含三个项目。</p>'+
        '<h3>当前阶段 '+stage.number+' · '+esc(stage.name)+'</h3><p>'+esc(stage.goal)+'</p>'+
        '<div class="index-list">'+(complete?'':jump(sections.get(state.resume),'接着读 '+titleOf(sections.get(state.resume))+' →'))+
        link('map','查看学习地图与阶段目标')+
        link('progress.md','如何记录一次实验')+'</div>'+
        '<h3>阶段 1 · 三次试学</h3><p class="muted">每次只做一件事。试学不计入已读和动手进度。</p>'+
        book.trials.map(trialLink).join('')+'<h3>可以再想想</h3><div class="index-list">'+
        (todo.map(u=>jump(u,titleOf(u)+' · '+u.title)).join('')||'暂时没有答错的随堂题。')+'</div>'+
        '<h3>阶段阅读进度</h3><div class="index-list">'+book.stages.map(s=>{
          const list=partOfStage(s);
          const scope=onProjectPath(s)?'（'+projectName(state.project)+' 和验收）':'';
          return jump(list.find(u=>!done(u))||list[0], s.number+'　'+s.name+scope+'　'+percent(list)+' 节');
        }).join('')+'</div>'+
        '<details><summary>各章进度（含全部项目）</summary><div class="detailbody index-list">'+book.chapters.map(c=>
          jump(firstUnfinished(c),c.title+'　'+percent(c.units))).join('')+'</div>'+
        '</details>'+
        '<p class="muted">'+(persisted?'记录只保存在本机当前浏览器。在其他设备、移动文件或清除存储后，进度可能无法恢复。':'当前环境禁用存储，关闭页面后记录会消失。')+'</p>'+
        '<button id="reset">清除全书的本地记录</button><div id="confirm" hidden>同时清除答题和学习记录？ <button id="yes">确认清除</button> <button id="no">取消</button></div>';
    } else if (key==='practice') {
      title='练习与参考解';
      content='<h2>'+esc(chapter.title)+'</h2><div class="index-list">'+chapter.units.flatMap(u=>u.tasks.map(([k,t])=>
        '<div class="row">'+jump(u,(state.tasks[k]?'✓ ':'')+k+'　'+t)+
        link(docDir()+'solution.md#ex-'+k,'参考解')+'</div>')).join('')+
        link(docDir()+'checklist.md','本章自检清单')+'</div>';
    } else if (key==='chapter-info') {
      title=chapter.title;
      content=chapter.overview+'<div class="index-list">'+
        chapter.units.map(u=>jump(u,titleOf(u)+'　· '+u.minutes+' 分钟')).join('')+
        link('学习指南.md','查看推荐的学习顺序')+link(docDir()+'checklist.md','查看本章自检清单')+'</div>';
    } else if (key==='lab') {
      title=chapter.tag+' · 本章实验';
      content='<p>在项目根目录用 Python 3.9+ 运行。Windows 可把 python3 换成 py -3。</p>'+
        '<pre><code>python3 '+esc(chapter.lab)+'</code></pre><div class="runs"></div>'+
        '<h3>配套源码</h3><div class="index-list">'+Object.keys(book.code).filter(f=>
          f===chapter.lab||f.startsWith('labs/'+pad(chapter.number)+'_')||!/^labs\/\d\d_/.test(f))
          .map(f=>link(f,f)).join('')+'</div>';
    } else if (Object.hasOwnProperty.call(book.excerpts,key)) {
      const {path,first,last} = book.excerpts[key];
      const lines = book.code[path].split('\n').slice(first-1,last);
      title='相关代码 · 第 '+first+'–'+last+' 行';
      content='<p class="excerpt-file"><code>'+esc(path)+'</code>'+link(path,'查看完整文件')+'</p>'+
        '<pre class="excerpt"><code>'+lines.map((text,i)=>
          '<span data-line="'+(first+i)+'">'+esc(text)+'</span>').join('\n')+'</code></pre>';
    } else if (Object.hasOwnProperty.call(book.pages,key)) {
      title=key.includes('/solution.md')?'练习参考解':'随课资料';
      content=book.pages[key];
    } else if (Object.hasOwnProperty.call(book.code,key)) {
      title=key;
      content='<pre><code>'+esc(book.code[key])+'</code></pre>';
    } else return;
    $('#panel-title').textContent=title;
    material.innerHTML=content;
    if (trial?.id==='messages') {
      $('details',material).insertAdjacentHTML('afterend',ticketDemo());
      updateTickets();
    }
    if (trial || key==='progress') refreshTrials();
    if (key==='index') {
      contents();
      $('#find').addEventListener('input',e=>contents(e.target.value));
    }
    if (key==='lab' && chapter.runs.length) recorder($('.runs',material));
    if (!panel.open) panel.showModal();
    panel.scrollTop=0;
    $('#close').focus({preventScroll:true});
  }
  document.addEventListener('click', e=>{
    const button=e.target.closest('button,a[data-link]');
    if(!button)return;
    const data=button.dataset;
    if (data.view) {switchView(data.view);return;}
    if (data.finish) {markDone(sections.get(data.finish));return;}
    if (data.study) {
      state.view='study';
      go(data.study);
      restorePosition({id:current.id, pin:'quiz', fraction:0, gap:0});
      $('.choice').focus({preventScroll:true});
      remember();
      return;
    }
    if(data.link||data.open){e.preventDefault();openPage(data.link||data.open);return;}
    if(data.go){go(data.go);return;}
    if(data.mode){
      const pos=position();
      state.mode=data.mode;
      if (state.view==='read') {
        previousView=null;
        buildStream();
        restorePosition(pos);
      }
      updateResume();remember();navigation();openPage('map',false);
      $('.switch [aria-pressed=true]').focus({preventScroll:true});
      return;
    }
    if (data.trialFinish) {
      const id=data.trialFinish;
      if (state.trials[id]) delete state.trials[id];
      else state.trials[id]=Date.now();
      save();
      refreshTrials();
      return;
    }
    if (data.lineChoice!==undefined || data.tickets) {
      for (const b of all('button',button.parentElement))
        b.setAttribute('aria-pressed',String(b===button));
      updateTickets();
      return;
    }
    if(data.degree){temperature(+data.degree);return;}
    if(data.task){state.tasks[data.task]=!state.tasks[data.task];save();taskLabel(button);return;}
    if(data.pick!==undefined){
      state.answers[current.id]={stamp:current.fingerprint,pick:+data.pick};
      save();reveal(+data.pick);return;
    }
    const order=readingOrder(), pos=order.indexOf(current);
    switch(button.id){
      case 'previous': if(pos>0)go(order[pos-1].id);break;
      case 'next': if(pos+1<order.length)go(order[pos+1].id);else openPage('progress');break;
      case 'finish':markDone(current);break;
      case 'retry':
        delete state.answers[current.id];save();reveal(null);
        $('.choice').focus();break;
      case 'close':panel.close();break;
      case 'back': {
        const [key,top]=stack.pop();
        openPage(key,false);panel.scrollTop=top;break;
      }
      case 'reset':$('#reset').hidden=true;$('#confirm').hidden=false;break;
      case 'no':$('#confirm').hidden=true;$('#reset').hidden=false;break;
      case 'yes':
        state=empty();
        articles.clear();reading.replaceChildren();stream=[];streamKey=null;
        delete study.dataset.id;
        go(units[0].id);break;
    }
  });
  $('#choose').addEventListener('change',e=>go(e.target.value));
  go(state.resume,false);
})();
