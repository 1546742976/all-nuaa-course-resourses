"use strict";
const $ = id => document.getElementById(id);
const md = window.markdownit({html: false});
// Protect TeX from Markdown escaping. Insert only KaTeX markup from local assets.
function rich(source, inline = false) {
  const formulas = [];
  const masked = source.replace(/^( {0,3})(`{3,}|~{3,})[^\n]*\n[\s\S]*?^ {0,3}\2[ \t]*(?=\n|$)|(`+)[^\n]*?\3|\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/gm, (match, indent, fence, code, block, line) => {
    if(block===undefined && line===undefined)return match;
    const i = formulas.push({tex: block ?? line, displayMode: block !== undefined}) - 1;
    return `NUAAMATHPLACEHOLDER${i}END`;
  });
  const html = inline ? md.renderInline(masked) : md.render(masked);
  const root=document.createElement("div");
  root.innerHTML=html;
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT), texts=[];
  while(walker.nextNode())texts.push(walker.currentNode);
  for(const text of texts){
    if(!text.data.includes("NUAAMATHPLACEHOLDER"))continue;
    const fragment=document.createDocumentFragment();let pos=0;
    for(const m of text.data.matchAll(/NUAAMATHPLACEHOLDER(\d+)END/g)){
      const math=formulas[m[1]];if(!math)continue;
      fragment.append(text.data.slice(pos,m.index));
      const span=element("span");
      katex.render(math.tex,span,{displayMode:math.displayMode,trust:false,throwOnError:false,strict:"ignore"});
      fragment.append(span);pos=m.index+m[0].length;
    }
    fragment.append(text.data.slice(pos));text.replaceWith(fragment);
  }
  return root.innerHTML;
}
// Adapted from Exameow practice.ts (Apache-2.0, see vendor/NOTICE.md).
function normalizeChoice(answer) {
  return answer.trim().toUpperCase().replace(/[^A-H]/g, "").split("").sort().join("");
}
function element(tag, text) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  return el;
}
function formatted(text) {
  const el = element("div");
  el.className = "rich";
  el.innerHTML = rich(text);
  return el;
}
function button(text, action, primary = false) {
  const el = element("button", text);
  el.onclick = action;
  if (primary) el.className = "primary";
  return el;
}
let bank, store, courseId, list;
const all = "整科练习", review = "错题重练";
function save() {
  const q=list?.find(q=>q.id===store.cursor[store.scope]);
  if(q && store.records[q.id])learning.set(courseId,"answer",q.id,store.records[q.id]);
  const {scope,cursor,queue,pendingReview}=store;
  learning.set(courseId,"position","resume",{scope,cursor,queue,pendingReview});
}
function selectScope(scope) {
  store.scope = scope;
  if (scope === review) {
    store.queue = bank.questions.filter(q => store.records[q.id]?.status === "wrong").map(q => q.id);
    store.pendingReview = [...store.queue];
    delete store.cursor[review];
  }
  render();
}
function render() {
  const filtered=bank.questions.filter(q=>!$("origin").value || q.origin===$("origin").value);
  const chapters = [...new Set(bank.questions.map(q => q.chapter))];
  if (![all, review, ...chapters].includes(store.scope)) store.scope = all;
  const scopeQs = scope => filtered.filter(q => scope === all || (scope === review ? store.records[q.id]?.status === "wrong" : q.chapter === scope));
  $("scopes").replaceChildren();
  for (const scope of [all, review, ...chapters]) {
    const qs = scopeQs(scope);
    const btn = button(scope, () => selectScope(scope));
    const count = qs.filter(q => store.records[q.id]?.status).length;
    btn.append(element("small", scope === review ? String(qs.length) : `${count}/${qs.length}`));
    btn.setAttribute("aria-current", String(scope === store.scope));
    $("scopes").append(btn);
  }
  list = store.scope === review ? filtered.filter(q => store.queue?.includes(q.id)) : scopeQs(store.scope);
  const index = Math.max(0, list.findIndex(q => q.id === store.cursor[store.scope]));
  $("jump").replaceChildren(...list.map((q, i) => new Option(String(i + 1), q.id)));
  $("prev").disabled = index === 0;
  $("next").disabled = index >= list.length - 1;
  $("position").textContent = list.length ? `${store.scope} · ${index + 1} / ${list.length}` : store.scope;
  const card = $("card");
  card.replaceChildren();
  if (list.length) {
    const q = list[index];
    if (store.scope === review && store.pendingReview?.includes(q.id)) {
      Object.assign(store.records[q.id], {submitted:false, draft:""});
      store.pendingReview = store.pendingReview.filter(id => id !== q.id);
    }
    store.cursor[store.scope] = q.id;
    $("jump").value = q.id;
    drawQuestion(card, q);
  } else card.append(element("p", "当前范围和来源下暂无题目。"));
  save();
}
function drawQuestion(card, q) {
  const r = store.records[q.id] ??= {draft:"", submitted:false};
  const page=q.pdfPage ? " · 题册 PDF 第 "+q.pdfPage+" 页（题组起页）" : "";
  const source = element("p", `${q.id} · ${q.kind} · ${q.source}${page}`);
  source.className = "source";
  card.append(element("h2", q.title), source, formatted(q.stem));
  const diagram = courseId === "course-k-45000" && {
    "P-45259-1": ["rectangle-convolution.html", "习题 2-11(a) 矩形卷积交互图", 440],
    "P-45270-1": ["exponential-convolution.html", "指数与阶跃卷积：积分面积与输出", 565],
    "P-45275-1": ["fourier-explorer.html?mode=carrier", "载波调制与频谱搬移", 575],
    "P-45276-1": ["fourier-explorer.html?mode=pulses", "双矩形频谱与复平面相量相加", 1280],
    "P-45277-1": ["convolution-operator.html", "矩形卷积、两次求导与系统输出", 620]
  }[q.id];
  const distribution = courseId === "probability" && /^P-440(?:8[4-9]|9[0-8])-1$/.test(q.id);
  if (diagram || distribution) {
    const graph = element("iframe");
    const [src, title, height] = distribution
      ? ["distributions.html?question=" + q.id, "Probability distribution explorer", 565]
      : diagram;
    graph.src = src;
    graph.title = title;
    graph.style.cssText = "display:block;width:100%;border:0;height:" + height + "px";
    card.append(graph);
  }
  const choice = q.type === "single_choice" || q.type === "multi_choice";
  const submit = button("提交答案", () => {
    r.submitted = true;
    if (choice) r.status = normalizeChoice(r.draft) === normalizeChoice(q.answer) ? "known" : "wrong";
    render();
  }, true);
  if (choice) {
    card.append(element("small", q.type === "single_choice" ? "单选" : "多选"));
    q.options.forEach((option, i) => {
      const letter = String.fromCharCode(65 + i);
      const label = element("label"), input = element("input"), text = element("span");
      label.className = "choice";
      input.type = q.type === "single_choice" ? "radio" : "checkbox";
      input.name = "option";
      input.value = letter;
      input.checked = r.draft.includes(letter);
      input.disabled = r.submitted;
      input.onchange = () => {
        r.draft = [...card.querySelectorAll("input:checked")].map(el => el.value).join("");
        submit.disabled = !r.draft;
        save();
      };
      text.innerHTML = rich(option, true);
      label.append(input, element("b", letter), text);
      card.append(label);
    });
    submit.disabled = !r.draft;
  } else {
    const input = element("textarea");
    input.placeholder = "写下答案，或在纸上作答后提交";
    input.setAttribute("aria-label", "我的答案");
    input.value = r.draft;
    input.readOnly = r.submitted;
    input.oninput = () => { r.draft = input.value; save(); };
    card.append(input);
  }
  const actions = element("div");
  actions.className = "actions";
  card.append(actions);
  if (!r.submitted) actions.append(submit);
  else {
    const box = element("section");
    box.className = "feedback";
    const heading = choice ? (r.status === "known" ? "回答正确" : "需重练") + " · 答案 " + q.answer : "参考解答";
    box.append(element("h3", heading), formatted(q.analysis));
    if (!choice) {
      const marks = element("div");
      marks.className = "actions";
      for (const [status, label] of [["known","已掌握"],["wrong","需重练"]]) {
        const mark = button(label, () => { r.status = status; render(); }, r.status === status);
        mark.setAttribute("aria-pressed", String(r.status === status));
        marks.append(mark);
      }
      box.append(marks);
    }
    box.append(button("重新作答", () => { r.draft = ""; r.submitted = false; render(); }));
    card.append(box);
    card.append(aiPanel(q, courseId, bank.title, r.draft));
  }
  for(const key of q.keys ?? [q.knowledge]){
  const note = bank.notes[key];
  if(!note)continue;
  const details = element("details");
  details.append(element("summary", "查看对应知识点 · " + note.title));
  details.ontoggle = () => { if (details.open && details.childElementCount === 1) details.append(formatted(note.text)); };
  card.append(details);
  }
}
function go(id) { store.cursor[store.scope] = id; render(); }
$("jump").onchange = e => go(e.target.value);
$("origin").onchange = render;
for (const [id, step] of [["prev",-1],["next",1]]) {
  $(id).onclick = () => go(list[$("jump").selectedIndex + step].id);
}
async function json(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(path);
  return res.json();
}
async function start() {
  const catalog = await json("data/catalog.json");
  const params = new URLSearchParams(location.search);
  const requested = params.get("course");
  const link=$("account-link");
  link.href=loginLink();
  await account.ready.catch(()=>{});
  if(account.active()){
    link.textContent=account.session.user.email;
    const profile=new URL(link.href);
    profile.searchParams.set("action","profile");
    link.href=profile.href;
  }
  if(!requested){await showMap(catalog);return;}
  const course = catalog.find(c => c.id === requested) ?? catalog[0];
  courseId = course.id;
  if(!account.active()){
    location.replace(loginLink());return;
  }
  bank = await json("data/" + course.file);
  bank.notes = await lecture(course);
  let ref=params.get("ref");
  if(ref && !bank.notes[ref] && !bank.questions.some(q=>q.id===ref)){
    if(bank.notes["reading-"+ref])ref="reading-"+ref;
    else ref=bank.questions.find(q=>q.id.startsWith(ref+"-"))?.id ?? ref;
  }
  const topic=params.get("topic") ?? (bank.notes[ref]?ref:null);
  if(topic){
    const rows=await outline(course);
    const wanted=new Set([topic]);
    for(const row of rows)if(wanted.has(row.parent))wanted.add(row.id);
    bank.questions=bank.questions.filter(q=>(q.keys??[q.knowledge]).some(k=>wanted.has(k)));
  }
  store = {scope:all, records:{}, cursor:{}, queue:[]};
  await Promise.all([learning.load(courseId),learning.load("")]);
  Object.assign(store,learning.read(courseId,"position","resume")||{});
  for(const q of bank.questions){
    const record=learning.read(courseId,"answer",q.id);
    if(record)store.records[q.id]=structuredClone(record);
  }
  store.cursor=structuredClone(store.cursor||{});
  store.queue=Array.from(store.queue||[]);
  if(topic || ref)store.scope=all;
  if(ref && bank.questions.some(q=>q.id===ref))store.cursor[all]=ref;
  $("title").textContent = course.title;
  $("summary").textContent = `${new Set(bank.questions.map(q => q.chapter)).size} 章 · ${bank.questions.length} 道题 · 进度与个人账号同步`;
  $("course").replaceChildren(...catalog.map(c => new Option(c.title, c.id)));
  $("course").value = courseId;
  $("course").hidden = catalog.length < 2;
  $("course").onchange = e => { location.search = "?course=" + encodeURIComponent(e.target.value); };
  $("workspace").hidden = false;
  if(topic && bank.questions.length && bank.notes[topic]?.text){
    const detail=element("details");detail.open=!!params.get("ref");
    detail.append(element("summary",bank.notes[topic].title),formatted(bank.notes[topic].text));
    $("workspace").before(detail);
  }
  if(!bank.questions.length){
    $("workspace").hidden=true;
    const content=element("section");
    for(const [k,n] of Object.entries(bank.notes))if(!topic || topic===k){
      const d=element("details");d.append(element("summary",n.title));d.ontoggle=()=>{if(d.open&&d.childElementCount===1)d.append(formatted(n.text))};content.append(d);
    }
    document.querySelector("main").append(content);return;
  }
  render();
}
start().catch(err => { $("summary").textContent = "课程或个人记录加载失败，请检查网络并刷新。"; console.error(err); });
