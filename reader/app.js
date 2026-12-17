(() => {
  'use strict';
  const $ = (s, parent = document) => parent.querySelector(s);
  const all = (s, parent = document) => Array.from(parent.querySelectorAll(s));
  const book = JSON.parse($('#book').textContent);
  const units = book.chapters.flatMap(c => c.units);
  const sections = new Map(units.map(u => [u.id, u]));
  const routes = new Map(units.map(u => [u.anchor, u.id]));
  for (const c of book.chapters) routes.set(c.path, c.units[0].id);
  const parts = ['起步', '原理', '能力组件', '工程化与可靠性', '安全', '实战'];
  const storeKey = 'agent-learning.reading.v1';
  const pad = n => String(n).padStart(2, '0');
  const panel = $('#panel'), material = $('#material');
  const esc = text => String(text).replace(/[&<>"']/g, ch =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[ch]);
  const empty = () => ({resume: units[0].id, done: {}, answers: {}, tasks: {}});
  let state = empty(), persisted = false, current, chapter, stack = [];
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
      for (const u of units) {
        if (old.done?.[u.id] === u.fingerprint) state.done[u.id] = u.fingerprint;
        const answer = old.answers?.[u.id];
        if (answer?.stamp === u.fingerprint && Number.isInteger(answer.pick)
            && answer.pick >= 0 && answer.pick < u.choices.length)
          state.answers[u.id] = answer;
        for (const [key] of u.tasks) if (old.tasks?.[key] === true) state.tasks[key] = true;
      }
    }
  } catch { /* Local files may have no persistent storage. */ }
  const done = u => state.done[u.id] === u.fingerprint;
  const percent = list => list.filter(done).length + ' / ' + list.length;
  const firstUnfinished = c => c.units.find(u => !done(u)) || c.units[0];
  const jump = (u, label) => '<button class="jump" data-go="' + u.id + '">' + esc(label) + '</button>';
  const link = (href, label) => '<button class="link" data-link="' + esc(href) + '">' + esc(label) + '</button>';
  const runText = run => '<div class="terminal"><div class="tag">' + esc(run.command)
    + '</div><pre>' + esc(run.text) + '</pre></div>';
  const docDir = () => 'exercises/' + pad(current.chapter) + '/';

  function navigation() {
    $('#part').textContent = parts[chapter.part - 1] + '　/　' + chapter.tag;
    $('#book-title').textContent = chapter.title.slice(chapter.tag.length+1);
    $('#short').textContent = chapter.title + '　·　' + percent(chapter.units);
    $('.counter').textContent = '本章已读 ' + percent(chapter.units) + ' 节';
    $('.meter').innerHTML = chapter.units.map(u => '<b class="' + (done(u) ? 'on' : '') + '"></b>').join('');
    $('nav').innerHTML = chapter.units.map(u =>
      (u.group ? '<p class="group">' + esc(u.group) + '</p>' : '') +
      '<button data-go="' + u.id + '" aria-current="' + (current === u ? 'step' : 'false') +
      '"><small>' + (done(u) ? '✓' : pad(u.seq)) + '</small><span>' + esc(u.title) +
      '</span><small>' + u.minutes + ' 分</small></button>').join('');
    $('#choose').innerHTML = chapter.units.map(u => '<option value="' + u.id + '"' +
      (u===current ? ' selected' : '') + '>' + (done(u) ? '✓ ' : '') + u.seq + '. ' +
      esc(u.title) + '　' + u.minutes + ' 分钟</option>').join('');
    $('#finish').setAttribute('aria-pressed', String(done(current)));
    $('#finish').textContent = done(current) ? '✓ 已学完' : '本节学完';
    const hint = done(current) && state.resume !== current.id ? '下次从 ' + state.resume + ' 继续。' : '';
    $('.save').textContent = hint + (persisted ? '学习记录保存在本机当前浏览器。' : '本次预览无法保存进度，请记下小节号。');
    const pos = units.indexOf(current);
    $('#previous').disabled = pos === 0;
    $('#next').textContent = pos===units.length-1 ? '看学习记录' :
      current.seq===chapter.units.length ? '下一章 →' : '下一节 →';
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
  function go(id, focus = true) {
    const u = sections.get(id);
    if (!u) return;
    if (panel.open) panel.close();
    current = u;
    chapter = book.chapters[current.chapter-1];
    state.resume = id;
    save();
    document.title = current.id + ' ' + current.title + ' · Agent 工程与安全';
    const group = chapter.units.slice(0,current.seq).reverse().find(x=>x.group)?.group;
    $('#kicker').textContent = chapter.tag + ' / 第 ' + u.seq + ' 节　' + (group ? group+'　' : '') +
      '约 ' + u.minutes + ' 分钟';
    $('h1').textContent = u.title;
    $('#lead').textContent = u.lead;
    $('#pre').innerHTML = u.pre;
    $('#question').innerHTML = u.question;
    $('.answers').innerHTML = u.choices.map((label,i) =>
      '<button class="choice" data-pick="' + i + '"><small>' + 'ABCD'[i] + '</small><span>' + label + '</span></button>').join('');
    $('#feedback').innerHTML = u.feedback;
    $('#post').innerHTML = u.post;
    $('#summary').innerHTML = u.close;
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
    $('#route').innerHTML = '';
    if (u.seq===chapter.units.length) {
      const shortcuts = {6:10,10:7,9:11,19:20,20:23,21:23};
      const dest = shortcuts[u.chapter];
      if (dest) {
        const target = book.chapters[dest-1];
        $('#route').innerHTML = '<span>按学习指南跳读</span>' + jump(firstUnfinished(target),target.title + ' →');
      }
    }
    navigation();
    reveal(state.answers[id]?.pick);
    if (focus) {
      window.scrollTo(0,0);
      $('h1').focus({preventScroll:true});
      const selected = $('nav [aria-current=step]');
      const side = $('aside');
      side.scrollTop = Math.max(0,selected.offsetTop-side.clientHeight/2);
    }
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
    el.innerHTML = '<p class="muted">这里展示构建时运行本地脚本得到的输出。若要改代码，请在终端运行对应命令。</p>' +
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

  function contents(search='') {
    const query=search.trim().toLowerCase();
    let out='',last=0;
    for (const c of book.chapters) {
      const list=c.units.filter(u=>[c.title,u.id,u.title,u.lead,u.group,...u.tasks.flat()].join(' ').toLowerCase().includes(query));
      if (!list.length) continue;
      if (last!==c.part) {
        last=c.part;
        out+='<h3 class="part">'+esc(parts[last-1])+'</h3>';
      }
      out+='<details'+(query||c===chapter?' open':'')+'><summary>'+esc(c.title)+
        '<small>'+percent(c.units)+'</small></summary><div class="detailbody index-list">'+list.map(u=>
          (u.group?'<div class="group">'+esc(u.group)+'</div>':'')+
          jump(u,(done(u)?'✓ ':'')+u.id+'　'+u.title+'　· '+u.minutes+' 分钟')).join('')+'</div></details>';
    }
    $('#results').innerHTML=out || '<p>没有匹配的标题。试试“工单”、章节号或练习号。</p>';
  }
  function openPage(key, remember=true) {
    if (key==='目录.md'||key==='README.md') key='index';
    if (routes.has(key)) return go(routes.get(key));
    if (remember && panel.open) stack.push([panel.dataset.key,panel.scrollTop]);
    if (!panel.open) stack=[];
    panel.dataset.key=key;
    $('#back').hidden=!stack.length;
    let title='随课资料', content='';
    if (key==='index') {
      title='全书目录';
      content='<input id="find" type="search" aria-label="搜索章节" placeholder="按标题、章节号或练习号查找"><div id="results"></div>';
    } else if (key==='library') {
      title='查资料';
      const files=['学习指南.md','docs/p1/basics.md','labs/README.md','docs/appendix/A.md',
        'docs/appendix/B.md','docs/appendix/C.md','docs/appendix/D.md','security/threat-model.md','security/redteam/README.md'];
      const labels=['学习指南','模型怎样生成回答','实验索引','术语表','延伸阅读','故障排查','框架与工具速查表','威胁模型模板','安全测试样本说明'];
      content='<div class="index-list">'+files.map((f,i)=>link(f,labels[i])).join('')+'</div>';
    } else if (key==='progress') {
      title='学习记录';
      const todo=units.filter(u=>state.answers[u.id]&&state.answers[u.id].pick!==u.key);
      const count=units.flatMap(u=>u.tasks).length;
      content='<h2>已读 '+percent(units)+' 节</h2><p>已动手 '+Object.values(state.tasks).filter(Boolean).length+' / '+count+' 题。阅读和动手分开记录。</p>'+
        '<div class="index-list">'+jump(sections.get(state.resume),'接着读 '+state.resume+' →')+
        link('progress.md','如何记录一次实验')+'</div><h3>可以再想想</h3><div class="index-list">'+
        (todo.map(u=>jump(u,u.id+' '+u.title)).join('')||'暂时没有答错的随堂题。')+'</div>'+
        '<h3>各章进度</h3><div class="index-list">'+book.chapters.map(c=>
          jump(firstUnfinished(c),c.title+'　'+percent(c.units))).join('')+'</div>'+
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
        chapter.units.map(u=>jump(u,u.id+'　'+u.title+'　· '+u.minutes+' 分钟')).join('')+
        link('学习指南.md','查看推荐的学习顺序')+link(docDir()+'checklist.md','查看本章自检清单')+'</div>';
    } else if (key==='lab') {
      title=chapter.tag+' · 本章实验';
      content='<p>在项目根目录用 Python 3.9+ 运行。Windows 可把 python3 换成 py -3。</p>'+
        '<pre><code>python3 '+esc(chapter.lab)+'</code></pre><div class="runs"></div>'+
        '<h3>配套源码</h3><div class="index-list">'+Object.keys(book.code).filter(f=>
          f===chapter.lab||f.startsWith('labs/'+pad(chapter.number)+'_')||!/^labs\/\d\d_/.test(f))
          .map(f=>link(f,f)).join('')+'</div>';
    } else if (Object.hasOwnProperty.call(book.pages,key)) {
      title=key.includes('/solution.md')?'练习参考解':'随课资料';
      content=book.pages[key];
    } else if (Object.hasOwnProperty.call(book.code,key)) {
      title=key;
      content='<pre><code>'+esc(book.code[key])+'</code></pre>';
    } else return;
    $('#panel-title').textContent=title;
    material.innerHTML=content;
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
    if(data.link||data.open){e.preventDefault();openPage(data.link||data.open);return;}
    if(data.go){go(data.go);return;}
    if(data.degree){temperature(+data.degree);return;}
    if(data.task){state.tasks[data.task]=!state.tasks[data.task];save();taskLabel(button);return;}
    if(data.pick!==undefined){
      state.answers[current.id]={stamp:current.fingerprint,pick:+data.pick};
      save();reveal(+data.pick);return;
    }
    const pos=units.indexOf(current);
    switch(button.id){
      case 'previous': if(pos>0)go(units[pos-1].id);break;
      case 'next': if(pos+1<units.length)go(units[pos+1].id);else openPage('progress');break;
      case 'finish': {
        if(done(current)) delete state.done[current.id];else state.done[current.id]=current.fingerprint;
        const next=units.slice(pos+1).find(u=>!done(u))||units.find(u=>!done(u));
        state.resume=done(current)&&next?next.id:current.id;
        save();navigation();break;
      }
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
      case 'yes':state=empty();go(units[0].id);break;
    }
  });
  $('#choose').addEventListener('change',e=>go(e.target.value));
  go(state.resume,false);
})();
