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
let bank, store, courseId, list, positionKey;
const all = "整科练习", review = "错题重练";
let planDay, countdown;
const phaseName = step => step.day + " · " + step.phase;
const activeStep = () => bank.studyPlan?.find(step => phaseName(step) === store.scope);
const activeTest = () => activeStep()?.phase === "限时自测" ? store.tests?.[store.scope] : null;

function knowledgeDetails(note, prefix = "") {
  const details = element("details");
  const page = note.pdfPage ? " · 讲义第 " + note.pdfPage + " 页" : "";
  details.append(element("summary", prefix + note.title + page));
  details.ontoggle = () => {
    if (details.open && details.childElementCount === 1) details.append(formatted(note.text));
  };
  return details;
}

function startTest(step) {
  const started = Date.now(), key = phaseName(step);
  store.tests ??= {};
  store.tests[key] = {started, end:started + step.minutes * 60000, results:{}};
  delete store.cursor[key];
  selectScope(key);
}

// 分值来自题册自测标题。只有整套题全部标分且合计为 100 时才启用。
function testScale(step) {
  if (step?.phase !== "限时自测" || !step.ids.length) return null;
  const points = new Map();
  let total = 0;
  for (const id of step.ids) {
    const match = /^自测·.+（([1-9]\d*(?:\.5)?)\s*分）$/.exec(bank.byId.get(id)?.title || "");
    if (!match) return null;
    const value = Number(match[1]);
    total += value;
    points.set(id, value);
  }
  return total === 100 ? points : null;
}

function pointsFor(test, id, limit) {
  const saved = test.scores?.[id];
  if (Number.isInteger(saved * 2) && typeof saved === "number" && saved >= 0 && saved <= limit) return saved;
  return test.results[id] === "known" ? limit : 0;
}

function testStatus(status, step, test) {
  const ids = step.ids;
  const marked = ids.filter(id => test.results[id]);
  const correct = marked.filter(id => test.results[id] === "known").length;
  const clock = element("time");
  const finish = marked.length === ids.length;
  if (finish && !test.finished) test.finished = Date.now();
  function tick() {
    const remaining = Math.ceil((test.end - (test.finished || Date.now())) / 1000);
    const time = Math.abs(remaining);
    clock.classList.toggle("over", remaining <= 0);
    clock.textContent = (remaining <= 0 ? "已超时 " : "剩余 ") + Math.floor(time/60) + " 分 " +
      String(time%60).padStart(2, "0") + " 秒";
  }
  tick();
  if (!test.finished) countdown = setInterval(tick, 1000);
  status.append(clock);
  const scale = testScale(step);
  if (scale) {
    const earned = marked.reduce((n, id) => n + pointsFor(test, id, scale.get(id)), 0);
    const progress = finish ? "本次得分 " : "已判 " + marked.length + " / " + ids.length + " 题，累计 ";
    const sections = bank.passages ? [
      ["阅读", ids.filter(id => bank.byId.get(id).passage)],
      ["小作文", ids.filter(id => !bank.byId.get(id).passage && scale.get(id) === 15)],
      ["大作文", ids.filter(id => !bank.byId.get(id).passage && scale.get(id) === 25)]
    ] : [];
    if (sections.length && sections.every(([, group]) => group.length)) {
      const detail = sections.map(([name, group]) => {
        const got = group.reduce((n,id) => n + pointsFor(test, id, scale.get(id)), 0);
        const max = group.reduce((n,id) => n + scale.get(id), 0);
        return name + " " + got + "/" + max;
      });
      status.append(element("span", detail.join(" · ")));
    }
    const hint = finish ? (earned >= 85 ? "已达标。" : "可到错题重练回看失分题。")
      : bank.passages ? "阅读每题 1.5 分，选项与原词自动判分。写作按题后细则自评。"
      : "单选自动判分，主观题按解析自评。";
    status.append(element("span", progress + earned + " / 100 分，目标 85 分。" + hint));
    if (finish) status.append(button("再测一次", () => startTest(step)));
    return;
  }
  const message = finish
    ? "本次答对 " + correct + " / " + ids.length + " 题，按题数计 " + Math.round(correct / ids.length * 100) + "%。"
    : "已判 " + marked.length + " / " + ids.length + " 题。自评题提交后请标记掌握情况。";
  status.append(element("span", message + "目标 85%。"));
  if (finish) status.append(button("再测一次", () => startTest(step)));
}

function renderPlan(step) {
  clearInterval(countdown);
  if (!bank.studyPlan?.length) return;
  $("study").hidden = false;
  const days = [...new Set(bank.studyPlan.map(s => s.day))];
  planDay ??= step?.day || days[0];
  const daily = bank.studyPlan.filter(s => s.day === planDay);
  $("plan-intro").textContent = planDay === days[0] ? "8 小时 · 从基础学起，独立做完核心题" : "8 小时 · 补变式，限时做题并订正";
  $("days").replaceChildren();
  for (const day of days) {
    const pick = button(day, () => {
      if (planDay === day && activeStep()?.phase === "基础") return;
      planDay = day;
      const foundation = bank.studyPlan.find(s => s.day === day && s.phase === "基础");
      selectScope(phaseName(foundation));
    });
    pick.setAttribute("aria-pressed", String(planDay === day));
    $("days").append(pick);
  }
  $("phases").replaceChildren();
  for (const part of daily) {
    const key = phaseName(part);
    const action = button(part.phase, () => {
      if (part.phase === "错题复盘") selectScope(review);
      else if (part.phase === "限时自测" && !store.tests?.[key]) startTest(part);
      else selectScope(key);
    });
    const count = testScale(part) ? part.ids.length + " 题 · 100 分"
      : part.phase === "基础" ? part.ids.length + " 个考点"
      : part.phase === "错题复盘" ? "重做错题" : part.ids.length + " 题";
    action.append(element("small", part.minutes + " 分钟 · " + count));
    if (part === step || (part.phase === "错题复盘" && store.scope === review))
      action.setAttribute("aria-current", "step");
    $("phases").append(action);
  }
  const status = $("study-status");
  status.replaceChildren();
  $("lesson").replaceChildren();
  if (step?.phase === "基础") {
    status.append(element("strong", store.scope + " · 按顺序展开查看"), button("回到整科练习", () => selectScope(all)));
    for (const key of step.ids) $("lesson").append(knowledgeDetails(bank.notes[key]));
    const next = bank.studyPlan.find(s => s.day === step.day && s.phase === "带做与练习");
    $("lesson").append(button("开始带做与练习", () => { planDay = step.day; selectScope(phaseName(next)); }, true));
  } else if (activeTest()) testStatus(status, step, activeTest());
  else if (step) {
    const done = step.ids.filter(id => store.records[id]?.status).length;
    status.append(element("span", store.scope + " · 已判 " + done + " / " + step.ids.length + " 题。先尝试，再提交看解答。"));
  } else if (store.scope === review) status.append(element("span", "先回看对应知识点，合上讲义再做一次。"));
}
function save() {
  const q=list?.find(q=>q.id===store.cursor[store.scope]);
  if(q && store.records[q.id])learning.set(courseId,"answer",q.id,store.records[q.id]);
  const {scope,cursor,queue,pendingReview,tests}=store;
  // 单个考点和整门课各自记住位置，答案仍按题号共用。
  learning.set(courseId,"position",positionKey,{scope,cursor,queue,pendingReview,tests});
}
function selectScope(scope) {
  store.scope = scope;
  $("knowledge").value = "";
  $("method").value = "";
  if (activeStep() || scope === review) $("origin").value = "";
  if (scope === review) {
    store.queue = bank.questions.filter(q => store.records[q.id]?.status === "wrong").map(q => q.id);
    store.pendingReview = [...store.queue];
    delete store.cursor[review];
  }
  render();
}
// Keep a method together in printed order. Secondary topics remain available
// through the map and the links below each exercise.
function filterMethods(qs, useGroups) {
  $("method-filters").hidden = !useGroups;
  if (!useGroups) return qs;
  function update(id, items, field, allLabel, label) {
    const control = $(id), previous = control.value, counts = new Map();
    for (const q of items) counts.set(q[field], (counts.get(q[field]) || 0) + 1);
    const options = [new Option(allLabel + " · " + items.length + " 题", "")];
    for (const [value, count] of counts)
      options.push(new Option(label(value) + " · " + count + " 题", value));
    control.replaceChildren(...options);
    if (counts.has(previous)) control.value = previous;
    control.disabled = !items.length;
    return control.value ? items.filter(q => q[field] === control.value) : items;
  }
  qs = update("knowledge", qs, "knowledge", "全部知识点", key => bank.notes[key].title);
  return update("method", qs, "method", "全部考法", name => name);
}
function render() {
  const step = activeStep();
  if (step) $("origin").value = "";
  $("origin").disabled = !!step;
  renderPlan(step);
  $("workspace").hidden = step?.phase === "基础";
  if ($("workspace").hidden) { list = []; save(); return; }
  const filtered=bank.questions.filter(q=>!$("origin").value || q.origin===$("origin").value);
  const chapters = [...new Set(bank.questions.map(q => q.chapter))];
  if (!step && ![all, review, ...chapters].includes(store.scope)) store.scope = all;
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
  list = step ? step.ids.map(id => bank.byId.get(id))
    : store.scope === review ? filtered.filter(q => store.queue?.includes(q.id)) : scopeQs(store.scope);
  list = filterMethods(list, !step && store.scope !== review && bank.questions.some(q => q.method));
  const index = Math.max(0, list.findIndex(q => q.id === store.cursor[store.scope]));
  $("jump").replaceChildren(...list.map((q, i) => new Option(String(i + 1), q.id)));
  $("prev").disabled = index === 0;
  $("next").disabled = index >= list.length - 1;
  $("position").textContent = list.length ? `${store.scope} · ${index + 1} / ${list.length}` : store.scope;
  const card = $("card");
  const oldPassage = card.querySelector(".reading-panel");
  if (oldPassage) {
    const scroll = oldPassage.querySelector(".reading-text");
    passageView.set(oldPassage.dataset.passage, {top: scroll.scrollTop, open: oldPassage.open});
  }
  card.classList.remove("reading-layout");
  card.replaceChildren();
  if (list.length) {
    const q = list[index];
    if (store.scope === review && store.pendingReview?.includes(q.id) && store.records[q.id]) {
      store.records[q.id] = {status:"wrong", submitted:false, draft:""};
      store.pendingReview = store.pendingReview.filter(id => id !== q.id);
    }
    store.cursor[store.scope] = q.id;
    $("jump").value = q.id;
    drawQuestion(card, q);
  } else card.append(element("p", store.scope === review && !$("origin").value ? "本课暂无错题。" : "当前范围和来源下暂无题目。"));
  save();
}
function listeningPractice(q) {
  const group = element("div");
  group.className = "listening";
  const label = element("label", "语速 ");
  const speed = element("select");
  for (const rate of [0.8, 1, 1.2]) speed.append(new Option(rate + "×", String(rate)));
  speed.value = "1";
  speed.setAttribute("aria-label", "听力语速");
  label.append(speed);
  const audio = element("audio");
  audio.controls = true;
  audio.preload = "metadata";
  audio.setAttribute("aria-label", q.id + " 英语听力");
  const note = element("small", "自编模拟听力 · 合成语音。提交后可查看原文和解析。");
  audio.addEventListener("error", () => {
    note.textContent = "音频载入失败。请刷新重试，或提交后查看听力原文。";
  });
  audio.src = "audio/english-iv/" + q.id + ".wav";
  speed.onchange = () => { audio.playbackRate = Number(speed.value); };
  audio.onratechange = () => {
    const rate = String(audio.playbackRate);
    if (![...speed.options].some(o => o.value === rate)) speed.append(new Option(rate + "×", rate));
    speed.value = rate;
  };
  group.append(audio, label, note);
  return group;
}

// 同篇换题和提交后保持阅读位置。原文只保存在本课题库中一次。
const passageView = new Map();
function readingQuestion(card, id, passage) {
  const panel = element("details");
  panel.className = "reading-panel";
  const cacheKey = courseId + "/" + id;
  panel.dataset.passage = cacheKey;
  const cached = passageView.get(cacheKey);
  panel.open = cached?.open ?? true;
  const name = passage.title.split(" · ").at(-1);
  const heading = element("summary", "原文 " + id + " · " + name);
  const nav = element("div");
  nav.className = "reading-nav";
  nav.setAttribute("role", "group");
  nav.setAttribute("aria-label", "跳至原文段落");
  const text = formatted(passage.text);
  text.classList.add("reading-text");
  text.tabIndex = 0;
  text.setAttribute("aria-label", "阅读原文 " + id);
  for (const paragraph of text.querySelectorAll("p")) {
    const letter = paragraph.querySelector("strong")?.textContent.trim();
    if (!/^[A-Z]$/.test(letter || "")) continue;
    const jump = button(letter, () => {
      text.scrollTop += paragraph.getBoundingClientRect().top - text.getBoundingClientRect().top - 8;
      for (const entry of nav.querySelectorAll("button")) entry.removeAttribute("aria-current");
      jump.setAttribute("aria-current", "location");
    });
    jump.setAttribute("aria-label", "第 " + letter + " 段");
    nav.append(jump);
  }
  panel.append(heading, nav, text);
  const task = element("div");
  task.className = "reading-task";
  card.classList.add("reading-layout");
  card.append(panel, task);
  if (cached?.top) text.scrollTop = cached.top;
  return task;
}

function compareWords(value) {
  return value.trim().toLowerCase().replace(/\s+/g, " ");
}

function drawQuestion(card, q) {
  if (q.passage && bank.passages?.[q.passage]) {
    card = readingQuestion(card, q.passage, bank.passages[q.passage]);
  }
  const test = activeTest();
  // 自测保留交卷时的作答。错题重练和普通练习只改最近一次练习。
  const recorded = test?.answers?.[q.id];
  const fresh = test && !recorded;
  if (fresh) test.drafts ??= {};
  const r = recorded ?? (fresh ? (test.drafts[q.id] ??= {draft:"", submitted:false, attempt:test.started})
    : (store.records[q.id] ??= {draft:"", submitted:false}));
  function grade(status) {
    r.status = status;
    if (!test) return;
    test.results[q.id] = status;
    // 自评改分不应覆盖后来单独订正的答案。
    if (store.records[q.id]?.attempt === test.started) store.records[q.id].status = status;
  }
  const page=q.pdfPage ? " · 题册第 "+q.pdfPage+" 页" + (q.method ? "" : "（题组起页）") : "";
  const blind = test && !r.submitted;
  const limit = test && testScale(activeStep())?.get(q.id);
  const source = element("p", [q.id, q.kind, !blind && q.role, !blind && q.source].filter(Boolean).join(" · ") + page);
  source.className = "source";
  card.append(element("h2", blind && !limit ? "限时自测" : q.title), source, formatted(q.stem));
  if (courseId === "english-iv" && /^P-\d+$/.test(q.id) && q.analysis.startsWith("听力原文")) {
    card.append(listeningPractice(q));
  }
  const diagrams = courseId === "course-k-45000" && {
    "P-45259-1": ["rectangle-convolution.html", "习题 2-11(a) 矩形卷积交互图", 440],
    "P-45270-1": ["exponential-convolution.html", "指数与阶跃卷积：积分面积与输出", 565],
    "P-45275-1": ["fourier-explorer.html?mode=carrier", "载波调制与频谱搬移", 575],
    "P-45276-1": ["fourier-explorer.html?mode=pulses", "双矩形频谱与复平面相量相加", 1280],
    "P-45277-1": ["convolution-operator.html", "矩形卷积、两次求导与系统输出", 620]
  };
  const distribution = courseId === "probability" && /^P-440(?:8[4-9]|9[0-8])-1$/.test(q.id);
  const diagram = distribution ? ["distributions.html?question=" + q.id, "概率分布交互图", 565] : diagrams && [q.id, ...(q.aliases || [])].map(id => diagrams[id]).find(Boolean);
  if (diagram && !blind) {
    const graph = element("iframe");
    const [src, title, height] = diagram;
    graph.src = src;
    graph.title = title;
    graph.style.cssText = "display:block;width:100%;border:0;height:" + height + "px";
    card.append(graph);
  }
  const choice = q.type === "single_choice" || q.type === "multi_choice";
  const submit = button("提交答案", () => {
    r.submitted = true;
    if (fresh) {
      test.answers ??= {};
      test.answers[q.id] = r;
      store.records[q.id] = {...r};
      delete test.drafts[q.id];
    }
    if (choice) grade(normalizeChoice(r.draft) === normalizeChoice(q.answer) ? "known" : "wrong");
    else if (q.exactAnswer) grade(compareWords(r.draft) === compareWords(q.exactAnswer) ? "known" : "wrong");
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
    const target = /Write at least (150|250) words\./i.exec(q.stem);
    const count = element("small");
    if (q.exactAnswer) {
      input.placeholder = "填英文原词，保留单复数";
      input.className = "word-answer";
      input.spellcheck = false;
      input.autocomplete = "off";
    } else if (target) {
      input.className = "essay-answer";
      input.lang = "en";
      input.placeholder = "在这里写英文作文，草稿保存在当前设备";
      count.className = "word-count";
      count.setAttribute("aria-live", "polite");
    }
    const track = () => {
      if (q.exactAnswer) submit.disabled = !input.value.trim();
      if (target) {
        const words = input.value.match(/[A-Za-z]+(?:['’\-][A-Za-z]+)*|\d+(?:[,.]\d+)*%?/g) || [];
        count.textContent = "约 " + words.length + " 词 · 至少 " + target[1] + " 词";
        count.classList.toggle("enough", words.length >= Number(target[1]));
      }
    };
    input.oninput = () => { r.draft = input.value; track(); save(); };
    track();
    card.append(input);
    if (target) card.append(count);
  }
  const actions = element("div");
  actions.className = "actions";
  card.append(actions);
  if (!r.submitted) actions.append(submit);
  else {
    const box = element("section");
    box.className = "feedback";
    const heading = choice || q.exactAnswer ? (r.status === "known" ? "回答正确" : "需重练") + " · 答案 " + (q.exactAnswer || q.answer) : "参考解答";
    box.append(element("h3", heading), formatted(q.analysis));
    if (limit && (choice || q.exactAnswer)) {
      box.append(element("p", "本题得分 " + pointsFor(test, q.id, limit) + " / " + limit + " 分"));
    } else if (limit) {
      const field = element("label", "本题得分 ");
      const select = element("select");
      select.setAttribute("aria-label", "本题得分");
      const initial = new Option("请选择", "");
      initial.disabled = true;
      select.append(initial);
      for (let n = 0; n <= limit; n += Number.isInteger(limit) ? 1 : .5) select.append(new Option(n + " 分", String(n)));
      select.value = test.results[q.id] ? String(pointsFor(test, q.id, limit)) : "";
      select.onchange = () => {
        if (!select.value) return;
        const points = Number(select.value);
        test.scores ??= {};
        test.scores[q.id] = points;
        grade(points === limit ? "known" : "wrong");
        save();
        render();
        $("card").querySelector('[aria-label="本题得分"]')?.focus({preventScroll: true});
      };
      field.append(select, " / " + limit + " 分");
      box.append(field, element("p", "按上方得分点自评，未得满分的题会加入错题重练。"));
    } else if (!choice && !q.exactAnswer) {
      const marks = element("div");
      marks.className = "actions";
      for (const [status, label] of [["known","已掌握"],["wrong","需重练"]]) {
        const mark = button(label, () => {
          grade(status);
          render();
        }, r.status === status);
        mark.setAttribute("aria-pressed", String(r.status === status));
        marks.append(mark);
      }
      box.append(marks);
    }
    if (!test) box.append(button("重新作答", () => {
      store.records[q.id] = {status:r.status, draft:"", submitted:false};
      render();
    }));
    card.append(box);
    card.append(aiPanel(q, courseId, bank.title, r.draft));
  }
  if (blind) return;
  for(const key of q.keys ?? [q.knowledge]){
    const note = bank.notes[key];
    if (note) card.append(knowledgeDetails(note, "查看对应知识点 · "));
  }
}
function go(id) { store.cursor[store.scope] = id; render(); }
$("jump").onchange = e => go(e.target.value);
$("origin").onchange = render;
$("knowledge").onchange = () => { $("method").value = ""; render(); };
$("method").onchange = render;
for (const [id, step] of [["prev",-1],["next",1]]) {
  $(id).onclick = () => go(list[$("jump").selectedIndex + step].id);
}
async function json(path) {
  // 只重试静态资料的临时故障。不存在或无权访问的文件直接报错。
  for (let attempt = 0; ; attempt++) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const res = await fetch(path, {cache:attempt ? "reload" : "no-cache", signal:controller.signal});
      if (!res.ok) throw Object.assign(new Error(path), {status:res.status});
      return await res.json();
    } catch (err) {
      const transient = err.status === 408 || err.status >= 500 ||
        ["AbortError", "TypeError", "SyntaxError"].includes(err.name);
      if (!transient || attempt >= 2) throw err;
    } finally {
      clearTimeout(timeout);
    }
    await new Promise(resolve => setTimeout(resolve, attempt ? 900 : 300));
  }
}
async function start() {
  const catalog = await json("data/catalog.json");
  const params = new URLSearchParams(location.search);
  const requested = params.get("course");
  if (params.has("compare")) {
    showComparison(catalog, params);
    return;
  }
  if (params.has("heatmap")) {
    await showHeatmap(catalog, params);
    return;
  }
  addFinalsLinks(catalog, requested);
  if(!requested){await showMap(catalog);return;}
  const course = catalog.find(c => c.id === requested || c.previousIds?.includes(requested));
  if (!course) {
    $("summary").textContent = "这个课程链接已失效，请从导图重新选择。";
    await showMap(catalog);
    return;
  }
  courseId = course.id;
  $("reading-collection").hidden = courseId !== "ielts-integrated-1";
  const [questions, notes] = await Promise.all([json("data/" + course.file), lecture(course)]);
  bank = questions;
  bank.notes = notes;
  const aliasIds = new Map(bank.questions.flatMap(q => (q.aliases || []).map(id => [id, q.id])));
  const noteIds = new Map(Object.entries(bank.notes).flatMap(([key, note]) => (note.aliases || []).map(id => [id, key])));
  const originalRef = params.get("ref");
  const related = Object.hasOwn(bank.historicalRefs || {}, originalRef) ? bank.historicalRefs[originalRef] : null;
  let ref = related || originalRef;
  if (related) {
    const notice = element("p", "旧题 " + originalRef + " 已归入" +
      (bank.notes[related] ? "知识点 " : "代表题 ") + related + "。练习成绩仍按原题号保留。");
    notice.className = "history-link";
    $("workspace").before(notice);
  }
  ref = aliasIds.get(ref) || noteIds.get(ref) || ref;
  if(ref && !bank.notes[ref] && !bank.questions.some(q=>q.id===ref)){
    if(bank.notes["reading-"+ref])ref="reading-"+ref;
    else ref=bank.questions.find(q=>[q.id, ...(q.aliases || [])].some(id=>id.startsWith(ref+"-")))?.id ?? ref;
  }
  const requestedTopic = related ? null : params.get("topic");
  const topic=noteIds.get(requestedTopic) ?? requestedTopic ?? (bank.notes[ref]?ref:null);
  if(topic){
    const rows=await outline(course);
    const wanted=new Set([topic]);
    for(const row of rows)if(wanted.has(row.parent))wanted.add(row.id);
    bank.questions=bank.questions.filter(q=>(q.keys??[q.knowledge]).some(k=>wanted.has(k)));
    if (bank.studyPlan) {
      const back = element("a", "返回这门课的两天学习路线");
      back.href = "?course=" + encodeURIComponent(courseId);
      $("workspace").before(back);
      delete bank.studyPlan;
    }
  }
  bank.byId = new Map(bank.questions.map(q => [q.id, q]));
  store = {scope:all, records:{}, cursor:{}, queue:[]};
  const courseIds = [courseId, ...(course.previousIds || [])];
  const saved = (kind, id) => courseIds.map(key => learning.read(key,kind,id)).find(Boolean);
  positionKey = topic ? "topic:" + topic : "resume";
  Object.assign(store,structuredClone(saved("position",positionKey)||{}));
  for(const q of bank.questions){
    const record=[q.id, ...(q.aliases || [])].map(id=>saved("answer",id) || store.records?.[id]).find(Boolean);
    if(record)store.records[q.id]=structuredClone(record);
  }
  // 兼容旧进度。仅用同一次自测中仍保留的原答建立副本。
  for (const test of Object.values(store.tests || {})) {
    if (!test?.started) continue;
    test.answers ??= {};
    for (const [id, record] of Object.entries(store.records)) {
      if (record?.submitted && record.attempt === test.started) test.answers[id] ??= {...record};
    }
  }
  store.cursor=structuredClone(store.cursor||{});
  for (const scope of Object.keys(store.cursor)) store.cursor[scope] = aliasIds.get(store.cursor[scope]) || store.cursor[scope];
  store.queue=[...new Set((store.queue || []).map(id => aliasIds.get(id) || id))];
  if (store.pendingReview) store.pendingReview=[...new Set(store.pendingReview.map(id => aliasIds.get(id) || id))];
  if(ref)store.scope=all;
  if (course.finalTitle) {
    const back = element("a", "查看本课" + finalLabel(course));
    back.className = "return-heat";
    back.href = heatLink(course, topic || bank.byId.get(ref)?.knowledge);
    $("summary").after(back);
    const fromTable = params.get("from") === "compare";
    const returnId = fromTable && !params.has("single") ? "" : courseId;
    $("compare-link").href = comparisonLink(returnId, fromTable ? params.get("term") : course.finalTerm);
    if (fromTable) {
      const returnLink = element("a", "← 返回考点与分值对照表");
      returnLink.href = $("compare-link").href;
      returnLink.className = "return-heat";
      document.querySelector("#workspace .paper").prepend(returnLink);
    }
  }
  if(ref && bank.questions.some(q=>q.id===ref))store.cursor[all]=ref;
  $("title").textContent = course.finalTitle || course.title;
  document.title = $("title").textContent + " · 课程练习";
  $("summary").textContent = `${new Set(bank.questions.map(q => q.chapter)).size} 章 · ${bank.questions.length} 道题 · 进度保存在此浏览器`;
  $("course").replaceChildren(...catalog.map(c => new Option(c.finalTitle || c.title, c.id)));
  $("course").value = courseId;
  $("course").hidden = catalog.length < 2;
  $("course").onchange = e => { location.search = "?course=" + encodeURIComponent(e.target.value); };
  $("workspace").hidden = false;
  if(topic && bank.questions.length && bank.notes[topic]?.text){
    const detail=element("details");detail.open=!!params.get("ref") && location.hash !== "#workspace";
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
  if (location.hash === "#workspace") $("workspace").scrollIntoView({block:"start"});
}
start().catch(err => {
  $("summary").replaceChildren("课程加载失败，请检查网络。", button("重新加载", () => location.reload()));
  console.error(err);
});
