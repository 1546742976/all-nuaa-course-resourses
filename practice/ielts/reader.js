(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const data = window.IELTS_PASSAGES;
  if (!Array.isArray(data) || data.length !== 24) {
    $("loading").firstChild.textContent = "题库未加载完整，请刷新重试。";
    return;
  }
  const book = window.IELTS_LOCAL_BOOK;
  const library = new Map(data.map(p => [p.id, p]));
  const course = "ielts-integrated-1";
  const read = key => learning.read(course, "reading-24-v1", key);
  const save = (key, value) => learning.set(course, "reading-24-v1", key, value);
  const node = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  function button(txt, action, cls) {
    const b = node("button", txt, cls);
    b.type = "button";
    b.addEventListener("click", action);
    return b;
  }
  function link(text, href, cls) {
    const a = node("a", text, cls);
    a.href = href;
    return a;
  }
  const label = p => (p.pick.tie ? "并列 " : "") + p.pick.rank;
  const waiting = q => q.flag === "示例冲突" || q.flag === "待核";
  const norm = t => String(t).normalize("NFKC").trim().toLowerCase()
    .replace(/[‘’]/g, "'").replace(/[‐‑‒–—]/g, "-").replace(/\s+/g, " ").replace(/[.。]$/, "");
  const flags = {good:"答对", bad:"答错", pending:"待核", empty:"未答"};
  const first = q => q.together?.[0] ?? q.no;
  const last = q => q.together?.[1] ?? q.no;
  const groupOf = (p, q) => p.groups.find(g => q.no >= g.s && q.no <= g.e);
  const setOf = (p, q) => p.questions.slice(first(q) - 1, last(q));
  const record = (p, q) => read(p.id + "-" + first(q));
  const total = p => p.questions.reduce((n,q) => n + (waiting(q) ? 1 : 0), 0);
  // A group accepts any ordering but an answer can earn credit only once.
  function status(p, q, rec = record(p, q)) {
    if (!rec?.done || !Array.isArray(rec.values)) return "empty";
    if (waiting(q)) return "pending";
    return rec.values.some(v => norm(v) === norm(q.key)) ? "good" : "bad";
  }
  function counts(p) {
    const stats = {good:0, bad:0, empty:0, pending:0};
    for (const q of p.questions) stats[status(p,q)]++;
    stats.done = p.n - stats.empty;
    return stats;
  }
  function startAt(p, mode = "") {
    if (mode === "miss") return p.questions.find(q => status(p, q) === "bad")?.no || 1;
    if (mode === "review") return p.questions.find(waiting)?.no || 1;
    const cursor = read("last-" + p.id)?.no;
    if (p.questions[cursor-1] && !record(p,p.questions[cursor-1])?.done) return cursor;
    return p.questions.find(q => status(p,q) === "empty")?.no || cursor || 1;
  }
  function href(p, no) { return "#" + p.id + "-" + no; }
  function go(p, no) {
    const hash = href(p, no);
    if (location.hash === hash) route();
    else location.hash = hash;
  }
  let article = null, current = null, group = null, items = [], filter = "all";
  let drafts = [], highlightIndex = 0;
  let writeOffset = 0;
  const tasks = p => p.questions.filter(q => first(q) === q.no);
  const byRank = p => "第 " + p.pick.rank + " 名";
  const optionKeys = q => q.options || group.options;

  function list() {
    const term = norm($("search").value);
    const stats = data.map(counts);
    const done = stats.reduce((n,s) => n+s.done, 0);
    const bad = stats.reduce((n,s) => n+s.bad, 0);
    $("all-progress").value = done;
    $("progress").replaceChildren(node("strong",done+" / 317 题"), node("span",stats.filter(s=>!s.empty).length+" 篇完成 · "+bad+" 道错题"));
    const recent = library.get(read("current")?.id);
    const p = recent && counts(recent).empty ? recent : data.find((_,i) => stats[i].empty) || recent || data[0];
    $("resume").href = href(p,startAt(p));
    $("resume").textContent = (done === 317 ? "回顾 " : !done && !recent ? "开始 " : "继续 ") + p.id + " · " + p.cn + "  →";
    $("articles").replaceChildren();
    for (const [i,p] of data.entries()) {
      const s = stats[i];
      if (filter === "todo" && !s.empty || filter === "miss" && !s.bad || filter === "review" && !total(p)) continue;
      const types = p.groups.map(g=>g.label).join(" · ");
      if (term && !norm([p.id,p.cn,p.en,p.unit,types].join(" ")).includes(term)) continue;
      const row = link(null, href(p,startAt(p,filter)), "article");
      row.dataset.article = p.id;
      const name = node("div",null,"namecol");
      const heading = node("h2");
      heading.append(node("b",p.id), document.createTextNode(p.cn));
      name.append(heading, node("span",types));
      const count = node("span",s.done + " / " + p.n + " 题","completion");
      const nb = [s.bad ? s.bad+" 错题" : "", total(p) ? total(p)+" 待核" : ""].filter(Boolean);
      if (nb.length) count.append(node("small",nb.join(" · ")));
      row.append(node("span",label(p),"place"), name, node("strong",p.pick.rate,"rate"),count,
        node("span",filter==="miss"?"订正":filter==="review"?"核对":!s.empty?"回顾":s.done?"继续":"开练","open"));
      $("articles").append(row);
    }
    $("empty").hidden = !!$("articles").children.length;
    $("empty").textContent = term ? "没有匹配的篇目，试试篇号或题型。" :
      filter === "miss" ? "目前没有错题。" : "全部篇目都已完成。";
  }

  function libraryPage() {
    document.title = "雅思阅读 24 篇 · NUAA 课程资料库";
    article = current = null;
    $("library").hidden = false;
    $("session").hidden = true;
    list();
    window.scrollTo(0, 0);
  }

  function changeView(view) {
    if (view === "read" && $("split").dataset.view === "write" && $("switch").offsetHeight) {
      writeOffset = Math.max(0, $("switch").offsetHeight - $("split").getBoundingClientRect().top);
    }
    $("split").dataset.view = view;
    $("read-tab").setAttribute("aria-pressed", String(view==="read"));
    $("write-tab").setAttribute("aria-pressed", String(view==="write"));
  }
  // 锚定面板而非吸顶的选项卡，切回题目时还原阅读解析的进度。
  function alignPanel(offset = 0) {
    if (!$("switch").offsetHeight) return;
    window.scrollBy(0, $("split").getBoundingClientRect().top - $("switch").offsetHeight + offset);
  }
  function drawReading() {
    $("book-page").textContent = "教材 " + article.article.join("–") + " 页 · 按原文顺序";
    const body = $("text-body");
    body.replaceChildren();
    const hint = node("div",book ? "这里按顺序列出相关原句。点「看教材原页」可读完整文章。" : "这里按顺序列出相关原句，完整上下文请对照纸书。","read-note");
    hint.lang = "zh-CN";
    body.append(hint);
    let previous = "";
    for (const [i, line] of article.lines.entries()) {
      const title = line.section ? line.section : "第 " + line.page + " 页";
      if (title !== previous) {
        body.append(node("h3",title));
        previous = title;
      }
      const sentence = node("p", line.en);
      sentence.id = "sentence-"+i;
      body.append(sentence);
    }
    body.scrollTop = 0;
  }
  function scrollLine(i) {
    const line = $("sentence-"+i);
    if (!line) return;
    changeView("read");
    const body = $("text-body");
    body.querySelectorAll(".focus-line").forEach(el=>el.classList.remove("focus-line"));
    line.classList.add("focus-line");
    body.scrollTop += line.getBoundingClientRect().top - body.getBoundingClientRect().top - 38;
    alignPanel();
  }
  function clearHighlights() {
    $("text-body").querySelectorAll(".hit").forEach(el => {
      el.classList.remove("hit","focus-line");
      el.textContent = article.lines[Number(el.id.split("-")[1])].en;
    });
    $("jump-hit").textContent="定位本题";
    $("jump-hit").onclick=null;
    $("jump-hit").disabled=true;
  }
  function emphasize(box, text, words) {
    const matches = words.filter(w=>w.length>1).sort((a,b)=>b.length-a.length);
    if (!matches.length) { box.textContent = text; return; }
    const rx = new RegExp(matches.map(w=>w.replace(/[.*+?^$()|[\]\\{}]/g,"\\$&")).join("|"),"gi");
    box.replaceChildren();
    let pos = 0;
    for (const m of text.matchAll(rx)) {
      box.append(text.slice(pos,m.index),node("mark",m[0]));
      pos = m.index + m[0].length;
    }
    box.append(text.slice(pos));
  }
  function blanks(box,text) {
    let off=0;
    for (const m of text.matchAll(/\[(\d+)\]|____/g)) {
      box.append(text.slice(off,m.index));
      const n = m[1] ? Number(m[1]) : current.no;
      const blank = node("span",(m[1] ? "("+n+") " : "")+"____","blank");
      if (items.some(q=>q.no===n)) blank.classList.add("target");
      box.append(blank);
      off=m.index+m[0].length;
    }
    box.append(text.slice(off));
  }

  function drawSteps() {
    const s = counts(article);
    $("counts").replaceChildren(node("strong","已完成 "+s.done+" / "+article.n),
      node("span","答对 "+s.good+" · 错题 "+s.bad+(s.pending ? " · 待核 "+s.pending : "")));
    $("steps").replaceChildren();
    for (const q of article.questions) {
      const state=status(article,q);
      const el=button(q.no,()=>go(article,q.no),state);
      el.dataset.no=q.no;
      el.setAttribute("aria-label","第 "+q.no+" 题，"+flags[state]);
      if (items.includes(q)) el.setAttribute("aria-current","step");
      $("steps").append(el);
    }
  }

  function storeDraft() {
    const prev=record(article,current);
    save(current.code,{values:drafts.slice(),done:false,attempts:prev?.attempts||0});
  }
  function checkInput() {
    const ready = drafts.length === items.length && drafts.every(v => norm(v));
    const duplicate = ready && new Set(drafts.map(norm)).size !== items.length;
    const long = group.maxWords && drafts.some(t=>norm(t).split(" ").length>group.maxWords);
    $("submit").disabled = !ready || duplicate || !!long;
    $("input-help").textContent = duplicate ? "每空需使用不同答案。" :
      long ? "每空最多 " + group.maxWords + " 个英文单词。" :
      items.length>1 && !group.maxWords ? "选出 "+items.length+" 项，已选 "+drafts.length+" 项。顺序不限。" : "";
  }
  function drawOptions(form,done) {
    const multi=items.length>1;
    if (group.maxWords) {
      const inputs=node("div",null,"word-inputs");
      items.forEach((q,idx)=>{
        const l = node("label","第 "+q.no+" 空 · 最多 "+group.maxWords+" 词");
        const input = node("input");
        Object.assign(input,{type:"text",value:drafts[idx]||"",required:true,autocomplete:"off",spellcheck:false,disabled:done,maxLength:100});
        input.setAttribute("autocapitalize","off");
        input.placeholder="填写英文原词";
        input.addEventListener("input",()=>{
          drafts[idx]=input.value;
          storeDraft();
          checkInput();
        });
        l.append(input); inputs.append(l);
      });
      form.append(inputs);
      return;
    }
    const opts=optionKeys(current);
    const choices=node("fieldset",null,"choices");
    choices.append(node("legend",multi?"选择 "+items.length+" 项":"选择一项","sr"));
    const small=Object.values(opts).every(pair=>pair[0].length<=11);
    choices.classList.toggle("compact",small);
    for (const [key,[en]] of Object.entries(opts)) {
      const opt=node("label",null,"choice");
      const input=node("input");
      Object.assign(input,{type:multi?"checkbox":"radio",value:key,name:"choice",checked:drafts.includes(key),disabled:done});
      input.addEventListener("change",()=>{
        drafts=Array.from(choices.querySelectorAll("input:checked"),x=>x.value);
        if (multi) for (const other of choices.querySelectorAll("input"))
          other.disabled=!other.checked && drafts.length>=items.length;
        storeDraft(); checkInput();
      });
      opt.append(input);
      if (!en || !group.label.endsWith("判断") || key===en) opt.append(node("b",key));
      if (en && key!==en) opt.append(node("span",en));
      if (done && items.some(q=>key===q.key)) opt.classList.add(items.some(waiting)?"toreview":"correct");
      else if (done && input.checked) opt.classList.add(items.some(waiting)?"toreview":"wrong");
      if (!done && multi && drafts.length>=items.length && !input.checked) input.disabled=true;
      choices.append(opt);
    }
    form.append(choices);
  }


  function drawExercise(done) {
    const form = $("exercise");
    form.replaceChildren();
    const start=first(current), end=last(current);
    const label = start===end ? start : start+"–"+end;
    const row=node("div",null,"exercise-head");
    row.append(node("strong",article.id+"-"+label+"　"+group.label),node("span","原题第 "+current.page+" 页"));
    form.append(row);
    const inst=node("p",group.en,"instruction");
    inst.lang="en";
    form.append(inst);
    const stem=node("h2",null,"stem");
    stem.lang="en";
    blanks(stem,current.en);
    form.append(stem);
    if (items.length>1) form.append(node("p","第 "+start+"–"+end+" 题一起提交，答案顺序不限。","joint"));
    drawOptions(form,done);
    if (!done) {
      const help=node("p",null,"hint");
      help.id="input-help"; help.setAttribute("aria-live","polite");
      const send=node("button","提交答案","primary");
      send.id="submit";send.type="submit";
      const group=node("div",null,"submitting");
      group.append(send,button("不会，查看答案",()=>submit(true),"skip"));
      form.append(help,group);
      checkInput();
    }
  }

  function showTranslation(root) {
    const box=node("section",null,"translation");
    box.append(node("h3","题目翻译"),node("p",group.instr,"direction-cn"));
    const seen=new Set();
    for (const q of items) {
      if(seen.has(q.zh))continue;
      const row=node("p",null,"translated");
      blanks(row,q.zh);
      box.append(row); seen.add(q.zh);
    }
    const options=optionKeys(current);
    if (Object.values(options).some(opt=>opt[1])) {
      const list=node("div",null,"option-cn");
      for (const [key,[en,zh]] of Object.entries(options)) {
        const pair=node("div");
        pair.append(node("b",group.label.endsWith("判断") ? en : key),node("span",zh));
        if (items.some(q=>q.key===key)) pair.className="answer-option";
        list.append(pair);
      }
      box.append(list);
    }
    root.append(box);
  }
  function showProof(root,q) {
    const note=node("section",null,"proof-set");
    const heading=q.key==="NG"?"相关原句 · 原文未给出完整条件":"原文定位";
    note.append(node("h3",(items.length>1?"第 "+q.no+" 题 · ":"")+heading));
    for (const pr of q.proof) {
      const loc=node("div",null,"source");
      const citation=pr.at.map(z=>"第 "+z.p+" 页 · "+z.part+" · "+z.zone).join(" / ");
      const jump=button(citation+" ↗",()=>scrollLine(pr.line),"jump-line");
      jump.title="在左侧或阅读栏查看这句";
      loc.append(jump);
      if (book) loc.append(button("查看原页",()=>openPage(pr.at[0].p, q.code),"show-page"));
      const english=node("p",null,"quote");english.lang="en";
      const text=article.lines[pr.line].en;
      emphasize(english,text,q.words);
      loc.append(english,node("p",pr.zh,"quote-cn"));
      const line=$("sentence-"+pr.line);
      line.classList.add("hit");
      emphasize(line,text,q.words);
      note.append(loc);
    }
    if (q.code==="8B-7") note.append(node("p","表 8.1 · 平均校对错误数　不可预测 38.4　可预测 29.6","table-note"));
    const explanation=node("p",null,"reason");
    explanation.append(node("b","判题依据　"),document.createTextNode(q.why));
    note.append(explanation);
    root.append(note);
  }

  function showFeedback(rec,focus=false) {
    const box = $("feedback");
    box.replaceChildren(); box.hidden=!rec?.done;
    if (box.hidden) return;
    const uncertain=items.some(waiting);
    const hits=items.filter(q=>status(article,q,rec)==="good").length;
    const mark=uncertain?"pending":hits===items.length?"good":"bad";
    const message=uncertain?"参考答案 · 不计正误":rec.skip?"已看答案 · 待重做":
      items.length>1?"本组答对 "+hits+" / "+items.length+" 题":hits?"回答正确":"回答有误";
    const result=node("div",null,"result "+mark);
    result.append(node("h2",message),node("p","你的答案　"+(rec.skip?"未作答":rec.values.join(" / ")),"provided"));
    for(const q of items) {
      const ans=node("p",null,"answer");
      const name=items.length>1?"第 "+q.no+" 题　":"参考答案　";
      ans.append(node("b",name),node("span",q.reply));
      result.append(ans);
      if(q.flag)result.append(node("span",q.flag,"flag"));
    }
    if(items.length>1)result.append(node("small","本组按答案集合判分，以上按教材题号列出。"));
    box.append(result);
    showTranslation(box);
    items.forEach(q=>showProof(box,q));
    const topic=link("复习对应考点 ↗","../?course="+course+"&topic="+current.topic);
    topic.target="_blank"; topic.rel="noopener";
    box.append(topic);
    $("jump-hit").disabled=false;
    const ids=items.flatMap(q=>q.proof.map(pr=>pr.line));
    highlightIndex=0;
    $("jump-hit").textContent=ids.length>1?"定位原句 · "+ids.length:"定位本题";
    $("jump-hit").onclick=()=>scrollLine(ids[highlightIndex++ % ids.length]);
    if (getComputedStyle($("switch")).display==="none") scrollLine(ids[0]);
    if (focus) {
      box.focus({preventScroll:true});
      if (getComputedStyle($("switch")).display!=="none") {
        box.scrollIntoView({block:"start"});
      } else {
        $("question-panel").scrollTop += result.getBoundingClientRect().top - $("question-panel").getBoundingClientRect().top - 18;
      }
    }
  }

  function submit(skip) {
    const prev=record(article,current);
    if (prev?.done || (!skip && $("submit").disabled)) return;
    const rec={values:skip?[]:drafts.map(s=>s.trim()),done:true,skip,attempts:(prev?.attempts||0)+1};
    save(current.code,rec);
    drafts=rec.values;
    drawSteps();
    drawExercise(true);
    drawActions();
    showFeedback(rec,true);
  }
  function retry() {
    const rec=record(article,current);
    save(current.code,{done:false,values:[],attempts:rec?.attempts||0});
    showQuestion(current);
    alignPanel();
  }
  function nextNeeded(which) {
    const pool=tasks(article);
    const i=pool.indexOf(current);
    return [...pool.slice(i+1),...pool.slice(0,i+1)].find(q=>
      setOf(article,q).some(x=>status(article,x)===which));
  }
  function drawActions() {
    const controls=$("actions"),end=$("finish");
    const done=record(article,current)?.done;
    const prev=button("上一题",()=>go(article,first(current)-1));
    prev.id="prev";prev.disabled=first(current)===1;
    controls.replaceChildren(prev);
    if (done)controls.append(button("重做本题",retry,"retry"));
    const no=last(current)+1;
    const another=nextNeeded("empty");
    if(no<=article.n) {
      const next=button("下一题 →",()=>go(article,no),"primary");
      next.id="next";controls.append(next);
    } else if(another && another!==current) {
      controls.append(button("继续未答 →",()=>go(article,another.no),"primary"));
    }
    end.replaceChildren();
    const s=counts(article);
    end.hidden=!!s.empty;
    if (!end.hidden) {
      end.append(node("h2","本篇已完成"),node("p","可判分 "+(article.n-s.pending)+" 题，答对 "+s.good+" 题，待订正 "+s.bad+" 题。"+(s.pending?"另有 "+s.pending+" 题待核。":"")));
      end.append(node("p","文章大意　"+article.gist));
      const wrong=nextNeeded("bad");
      if(wrong)end.append(button("重做错题",()=>{
        if (wrong !== current) showQuestion(wrong);
        retry();
        history.replaceState(null,"",href(article,current.no));
      }));
      end.append(button("重练本篇",()=>{
        if (!window.confirm("清除这篇的作答记录并从头开始？其他篇目不变。")) return;
        for(const q of tasks(article))save(q.code,{});
        go(article,1);
      }));
      const nextArticle = data[data.indexOf(article)+1];
      if(nextArticle)end.append(link("下一篇 · "+nextArticle.id+" →",href(nextArticle,startAt(nextArticle)),"primary"));
      else end.append(link("返回篇目列表","#list","primary"));
    }
  }
  function showQuestion(q) {
    current=article.questions[first(q)-1];
    items=setOf(article,current);
    group=groupOf(article,current);
    save("current",{id:article.id});save("last-"+article.id,{no:current.no});
    const rec=record(article,current);
    drafts=Array.isArray(rec?.values)?rec.values.slice():[];
    if (group.maxWords) while (drafts.length<items.length) drafts.push("");
    clearHighlights();
    writeOffset=0;
    changeView("write");
    drawSteps();drawExercise(rec?.done);drawActions();showFeedback(rec);
    $("question-panel").scrollTop=0;
  }

  function route() {
    const requested=location.hash.slice(1).toUpperCase().match(/^([1-8][ABC])(?:-(\d{1,2}))?$/);
    const p=requested && library.get(requested[1]);
    if(!p){libraryPage();return}
    const same=p===article;
    if (!same) {
      article=p;
      $("library").hidden=true;$("session").hidden=false;
      document.title=p.id+" "+p.cn+" · 雅思阅读专练";
      $("passage").value=p.id;
      $("article-title").textContent=p.id+"　"+p.cn;
      $("english-title").textContent=p.en;
      $("rank").textContent=(p.pick.tie?"并列":"")+byRank(p)+" · 单卷估计 "+p.pick.rate;
      $("reason").textContent=p.pick.note+" 原题 "+p.quiz.join("–")+" 页 · "+p.source+"。";
      document.querySelector(".grounds").open=false;
      drawReading();
    }
    const q=p.questions[Number(requested[2])-1] || p.questions[startAt(p)-1];
    if (requested[2]!==String(q.no)) history.replaceState(null,"",href(p,q.no));
    showQuestion(q);
    if (same && $("switch").offsetHeight) alignPanel();
    else window.scrollTo(0,0);
  }

  function openPage(page,code) {
    if(!book) return;
    const pages=$("book-select");
    const range=article.article;
    pages.replaceChildren();
    for(let n=range[0];n<=range[1];n++) pages.add(new Option("教材第 "+n+" 页",n));
    function paint(){
      const n=Number(pages.value);
      const holder=$("book-view");
      const image=node("img");
      image.alt="第 "+n+" 页";image.src="data:image/jpeg;base64,"+book.pages[n];
      image.width=1472; image.height=2280;
      const frame=node("div",null,"page-image");frame.append(image);
      let top=Infinity;
      for(const [p,lo,hi] of (book.spots[code]||[])) {
        if(n!==p)continue;
        const band=node("div",null,"band");
        band.style.top=(lo-8)/22.8+"%";band.style.height=(hi-lo+16)/22.8+"%";frame.append(band);
        top=Math.min(top,lo);
      }
      holder.replaceChildren(frame);
      holder.scrollTop=Number.isFinite(top)?frame.clientHeight*top/2280-60:0;
    }
    pages.value=page;pages.onchange=paint;
    $("book").showModal();paint();
  }

  if(book){
    $("source-page").hidden=false;
    $("source-page").onclick=()=>openPage(article.article[0],null);
    $("close-book").onclick=()=>$("book").close();
  }
  for (const p of data) $("passage").add(new Option(p.id+"　"+p.cn+"　"+p.pick.rate,p.id));
  $("passage").onchange=e=>{const p=library.get(e.target.value);go(p,startAt(p))};
  $("exercise").onsubmit=e=>{e.preventDefault();submit(false)};
  $("read-tab").onclick=()=>{changeView("read");alignPanel()};
  $("write-tab").onclick=()=>{if ($("split").dataset.view!=="write") { changeView("write"); alignPanel(writeOffset); }};
  $("search").oninput=list;
  $("filters").addEventListener("click",e=>{
    const b=e.target.closest("button");if (!b) return;
    filter=b.dataset.filter;
    for(const btn of $("filters").children)btn.setAttribute("aria-pressed",String(b===btn));
    list();
  });
  window.addEventListener("hashchange",route);
  window.addEventListener("storage",e=>{
    if (e.key && !e.key.includes("reading-24-v1")) return;
    if (!article)list();
    else if (document.activeElement.tagName!=="INPUT") showQuestion(current);
  });
  $("loading").hidden=true;
  route();
})();
