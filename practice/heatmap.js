"use strict";

function finalLabel(course) {
  const mode = course.finalMode || "";
  if (mode.includes("任务")) return "结课任务与练习";
  if (mode.includes("测评")) return "绪论测评热点图";
  if (mode.includes("待核")) return "期末复习范围";
  return "期末考点热点图";
}

function heatLink(course, key) {
  const params = new URLSearchParams({heatmap: course.id});
  if (key) params.set("point", key);
  if (key) params.set("view","keys");
  return "?" + params;
}

function finalsByTerm(courses) {
  const terms = new Map();
  const order = c => Number((c.finalTerm || "").slice(0,4)) * 2 + Number(c.finalTerm?.includes("秋"));
  for (const c of [...courses].sort((a,b) => order(b) - order(a) || a.finalTitle.localeCompare(b.finalTitle, "zh-CN"))) {
    const term = c.finalTerm || "学期待核";
    if (!terms.has(term)) terms.set(term, []);
    terms.get(term).push(c);
  }
  return terms;
}

function addFinalsLinks(catalog, requested) {
  const courses = catalog.filter(c => c.finalTitle);
  const current = courses.find(c => c.id === requested || c.previousIds?.includes(requested));
  if (current) {
    $("heat-link").href = heatLink(current);
    $("heat-link").textContent = finalLabel(current);
  }
  if (requested) return;
  $("map-link").setAttribute("aria-current", "page");
  const bar = $("map-finals");
  if (!courses.length) return;
  bar.hidden = false;
  const terms = finalsByTerm(courses);
  const tabs = element("div"), links = element("div");
  tabs.className = "hm-terms";
  tabs.setAttribute("role", "group");
  tabs.setAttribute("aria-label", "按学期查考点");
  tabs.append(element("strong", "期末考点热点图"));
  links.className = "hm-links";
  bar.append(tabs, links);
  function selectTerm(term) {
    $("compare-link").href = comparisonLink("", term);
    for (const item of tabs.querySelectorAll("button")) {
      item.setAttribute("aria-pressed", String(item.dataset.term === term));
    }
    links.replaceChildren();
    for (const course of terms.get(term)) {
      const link = element("a", course.finalTitle);
      link.href = heatLink(course);
      const badge = course.finalMode?.includes("任务") ? "结课任务"
        : course.finalMode?.includes("测评") ? "绪论测评"
        : course.finalMode?.includes("待核") ? "范围待核" : "";
      if (badge) link.append(element("small", badge));
      links.append(link);
    }
  }
  for (const [term, group] of terms) {
    const tab = button(term + " · " + group.length, () => {
      selectTerm(term);
      const url = new URL(location.href);
      url.searchParams.set("term", term);
      history.replaceState(null, "", url);
    });
    tab.dataset.term = term;
    tabs.append(tab);
  }
  const chosen = new URLSearchParams(location.search).get("term");
  selectTerm(terms.has(chosen) ? chosen : terms.keys().next().value);
}

async function showHeatmap(catalog, params) {
  const terms = finalsByTerm(catalog.filter(c => c.finalTitle));
  const courses = [...terms.values()].flat();
  const requested = params.get("heatmap");
  const course = courses.find(c => c.id === requested || c.previousIds?.includes(requested)) || courses[0];
  const root = $("heatmap");
  $("heat-link").setAttribute("aria-current", "page");
  document.querySelector(".intro").hidden = true;
  root.hidden = false;
  root.innerHTML = '<div class="hm-title"><div><small>期末复习</small><h1>考点出现概率热点图</h1></div>' +
    '<select id="hm-course" aria-label="热点图课程"></select></div><p id="hm-status" role="status">正在读取课堂证据…</p>';
  if (!course) {
    $("hm-status").textContent = "还没有已核对的期末课堂记录。可从学科导图直接练习。";
    $("hm-course").hidden = true;
    return;
  }
  document.title = course.finalTitle + " · 期末考点热点图";
  for (const [term, group] of terms) {
    const section = element("optgroup");
    section.label = term;
    section.append(...group.map(c => new Option(c.finalTitle, c.id)));
    $("hm-course").append(section);
  }
  $("hm-course").value = course.id;
  $("hm-course").onchange = e => { location.search = heatLink({id:e.target.value}); };
  $("heat-link").href = heatLink(course);
  $("compare-link").href = comparisonLink(course.id, course.finalTerm);
  if (course.id === "ielts-integrated-1") {
    const reading = $("reading-collection");
    $("heatmap").before(reading);
    reading.hidden = false;
  }
  let data;
  try {
    data = await json("data/" + course.id + "-final.json");
  } catch (err) {
    $("hm-status").replaceChildren("未能读取本课热点图。", button("重新加载", () => location.reload()));
    return;
  }
  if (requested && requested !== course.id && !course.previousIds?.includes(requested)) {
    $("hm-status").before(element("p", "原课程暂无课堂估计，当前展示" + course.finalTitle + "。"));
  }
  // 旧版把每问的相对权重放在 share 中，不能拿来填任一指标。
  if (!data.points?.length || !data.chapters || data.points.some(p => !("probability" in p) || !("scoreShare" in p))) {
    $("hm-status").replaceChildren("课程数据仍是旧版。", button("重新加载", () => location.reload()));
    return;
  }
  const grouped = Boolean(data.topics && params.get("view") === "topics");
  const forecast = grouped ? data.topics : data;
  const available = Boolean(forecast.total && data.model);
  const metric = available && params.get("metric") === "score" ? "score" : "probability";
  const switching = element("div");
  switching.className = "hm-switching";
  if (data.topics) {
    const modes = element("div");
    modes.className = "hm-modes";
    modes.setAttribute("role", "group");
    modes.setAttribute("aria-label", "统计口径");
    for (const [title, keys] of [["逐知识点看",true],["按题型看",false]]) {
      const mode = button(title, () => {
        if (keys === !grouped) return;
        const next = new URLSearchParams(location.search);
        const current = selection?.key;
        if (field === "scoreShare") next.set("metric", "score");
        else next.delete("metric");
        if (sortRank) next.set("sort", "rank");
        else next.delete("sort");
        // 同一编号在两种视图可能代表不同内容，按实际归并关系切换。
        const topic = data.topics.points.find(p => keys ? p.key === current : p.members?.includes(current));
        // 回到逐点视图时优先恢复刚才查看的接法或步骤。
        const previous = params.get("member");
        const child = topic?.members?.includes(previous) ? previous :
          topic?.members?.find(k => k === current) || topic?.members?.[0];
        const target = keys ? child : topic?.key;
        if (!keys && topic) next.set("member", current);
        else next.delete("member");
        if (target) next.set("point", target);
        else next.delete("point");
        next.set("view", keys ? "keys" : "topics");
        location.search = next;
      });
      mode.setAttribute("aria-pressed", String(keys === !grouped));
      modes.append(mode);
    }
    switching.append(modes);
  }
  const {points, unassigned} = forecast;
  const rankable = points.filter(p => p.probability !== null);
  const pct = n => (n / 10).toFixed(1) + "%";
  const isTask = points.some(p => p.state === "任务");
  const quiz = course.finalMode?.includes("测评");
  const scope = quiz ? "绪论测评" : "期末";
  const review = course.finalMode?.includes("回顾");
  const status = $("hm-status");
  const selectedLabel = grouped ? "题型" : "知识点";
  root.querySelector(".hm-title small").textContent = [course.finalTerm, course.finalMode].filter(Boolean).join(" · ");
  if (available) {
    const tabs = element("div");
    tabs.className = "hm-metrics";
    tabs.setAttribute("role", "group");
    tabs.setAttribute("aria-label", "显示指标");
    for (const [key, title] of [["probability", "考到的概率"], ["score", "预测分值占比"]]) {
      const item = button(title, () => setMetric(key));
      item.dataset.metric = key;
      tabs.append(item);
    }
    switching.prepend(tabs);
    status.before(switching);
  }
  const chapters = new Map();
  for (const p of points) {
    if (!chapters.has(p.chapter)) chapters.set(p.chapter, []);
    chapters.get(p.chapter).push(p);
  }
  if (!available) {
    root.querySelector("h1").textContent = isTask ? "结课任务与练习" : "期末复习范围";
    document.title = course.finalTitle + " · " + root.querySelector("h1").textContent;
    status.textContent = data.date + " 更新 · " + points.length + " 项。" +
      (isTask ? "按任务要求自查，不估算考试概率和卷面分值。" : "期末范围待核，暂不估算概率和分值。");
  }
  if (data.model) {
    const method = element("details");
    method.className = "hm-method";
    method.append(element("summary", "查看课堂依据、拟卷假设和分值明细"),
      element("strong", "课堂与材料依据"), element("p", data.model.evidence),
      element("strong", "整理时采用的假设"), element("p", data.model.assumptions));
    const groups = element("table");
    const row = groups.createTHead().insertRow();
    for (const title of ["板块", "考查内容", "次数", "合计占分"]) row.append(element("th", title));
    const body = groups.createTBody();
    for (const g of data.model.groups) {
      const tr = body.insertRow();
      for (const value of [g.section, g.name, g.count, pct(g.scoreShare)]) tr.insertCell().textContent = value;
    }
    method.append(groups, element("p", "次数是独立考查机会，可对应整题、小问或评分步骤。组合题的分数在所考各点之间平分。原始候选与计算示例见本课整理记录。"));
    if (data.model.rules?.length) {
      const list = element("ul");
      list.className = "hm-requirements";
      for (const rule of data.model.rules) {
        const item = element("li");
        item.append(element("b", rule.kind), document.createTextNode("　" + rule.note + "（" + rule.source + "）"));
        list.append(item);
      }
      method.append(element("strong", "逐条核对的课堂要求"), list);
    }
    if (data.model.years.length) {
      method.append(element("p", "已参考 " + data.model.years.join("、") + "，两份旧卷的合计权重为 " +
        pct(data.model.historyWeight) + "。样本已用于估算，没有独立试卷用于检验。"));
    } else {
      method.append(element("p", "没有同版完整实卷用于验证。出现率 100% 表示按本页假设一定出现。"));
    }
    status.after(method);
  }
  if (data.summary || data.rubric || data.outlineShares || data.examStructure || data.assessment || data.questionsText || data.priority) {
    const guide = element("div");
    guide.className = "hm-guide";
    if (data.summary) guide.append(element("p", data.summary));
    for (const [entries, title, unit] of [
      [data.examStructure, "卷面分值", " 分"],
      [data.rubric, "任务书评分", " 分"],
      [data.outlineShares, "卷面分值（约）", "%"],
      [data.assessment, "课程总评", "%"]
    ]) {
      if (!entries) continue;
      const line = element("div");
      line.append(element("strong", title));
      for (const [key, value] of entries) line.append(element("span", key + " " + value + unit));
      guide.append(line);
    }
    if (data.questionsText) {
      const form = element("div");
      form.className = "hm-form";
      form.append(element("strong", isTask ? "任务要求" : "考核形式"), element("p", data.questionsText));
      guide.append(form);
    }
    if (data.priority?.length && !grouped) {
      const starters = element("div");
      starters.className = "hm-starters";
      starters.append(element("strong", "先练这些"));
      for (const key of data.priority) {
        const p = points.find(point => point.key === key);
        if (!p) continue;
        const jump = element("a", p.name);
        jump.title = p.ref;
        jump.href = "?" + new URLSearchParams({course:course.id, topic:p.key, ref:p.ref}) + "#workspace";
        jump.setAttribute("aria-label", "练习 " + p.name + " " + p.ref);
        starters.append(jump);
      }
      guide.append(starters);
    }
    const extra = Array.from(guide.children).filter(child => child.tagName === "DIV");
    if (extra.length) {
      const compact = window.matchMedia("(max-width: 650px)");
      const fold = element("details");
      fold.className = "hm-extra";
      const parts = [];
      if (data.rubric || data.outlineShares || data.examStructure || data.assessment) parts.push("分值");
      if (data.questionsText) parts.push(isTask ? "任务要求" : "考核形式");
      if (data.priority?.length) parts.push("优先练习 " + data.priority.length + " 题");
      fold.append(element("summary", parts.join(" · ")), ...extra);
      fold.open = !compact.matches;
      compact.addEventListener("change", () => { fold.open = !compact.matches; });
      guide.append(fold);
    }
    (root.querySelector(".hm-method") || status).after(guide);
  }
  const jumpBar = element("div");
  jumpBar.className = "hm-chapters";
  jumpBar.setAttribute("aria-label", "按章节定位");
  jumpBar.setAttribute("role", "group");
  const targets = new Map();
  let showScores, field, ranked, sortRank;
  function drawChapters() {
    jumpBar.replaceChildren();
    for (const chapter of forecast.chapters) {
      const title = chapter.chapter;
      const rows = chapters.get(title);
      const [num, name] = title.split(" · ");
      const chip = button("", () => {
        if (sortRank) draw(false);
        const target = targets.get(title);
        target.scrollIntoView({block:"start"});
        target.querySelector(".hm-cell")?.focus({preventScroll:true});
      });
      const states = new Set(rows.map(p => p.state));
      const fallback = states.has("任务") ? "任务" : states.size === 1 ? rows[0].state : "未估";
      const amount = chapter[field];
      const value = amount === null ? fallback : pct(amount);
      chip.append(element("span",num), element("b",value));
      chip.dataset.level = amount === null ? "none" : String(Math.ceil(amount / 200));
      chip.title = name || title;
      chip.setAttribute("aria-label", "定位到" + title + "，" + value);
      jumpBar.append(chip);
    }
  }
  const chapterLabel = element("p");
  chapterLabel.className = "hm-jump-label";
  root.append(chapterLabel, jumpBar);
  const shell = element("div");
  shell.className = "hm-layout";
  shell.innerHTML = '<section class="hm-matrix" aria-label="章节与知识点">' +
    '<div class="hm-toolbar"><div role="group" aria-label="排列方式"><button id="hm-by-chapter">按章节</button>' +
    '<button id="hm-by-rank">按概率</button></div><div class="hm-scale" aria-label="颜色越深，考到的概率越高">' +
    '0%<i></i><i></i><i></i><i></i><i></i>100%<span>虚线为未估项</span></div></div>' +
    '<div id="hm-rows"></div></section>';
  const side = element("section");
  side.className = "hm-detail";
  side.setAttribute("aria-label","所选考点");
  side.setAttribute("aria-live","polite");
  shell.append(side);
  root.append(shell);
  const byChapter = $("hm-by-chapter"), byRank = $("hm-by-rank");
  const narrow = window.matchMedia("(max-width: 810px)");
  const peak = key => rankable.reduce((a,b) => !a || b[key] > a[key] ? b : a, null);
  let selection = points.find(p => p.key === params.get("point")) ||
    peak(metric === "score" ? "scoreShare" : "probability") || points.find(p => p.key === data.priority?.[0]) ||
    points.find(p => p.state === "任务") || points[0];
  sortRank = available && ["rank","share","probability","score"].includes(params.get("sort"));
  function setMetric(which) {
    showScores = which === "score";
    field = showScores ? "scoreShare" : "probability";
    root.dataset.metric = which;
    ranked = [...rankable].sort((a,b) => b[field] - a[field]);
    byRank.textContent = showScores ? "按分值" : "按概率";
    shell.querySelector(".hm-toolbar").hidden = !available;
    const scale = shell.querySelector(".hm-scale");
    scale.hidden = showScores;
    let help = shell.querySelector(".hm-score-legend");
    if (!help) {
      help = element("small", "条长按本课最高占比为满格");
      help.className = "hm-score-legend";
      scale.after(help);
    }
    help.hidden = !showScores;
    switching.querySelectorAll("[data-metric]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.metric === which)));
    if (available) {
      const title = scope + (showScores ? "分值占比预测" : selectedLabel + "出现概率热点图");
      root.querySelector("h1").textContent = title;
      document.title = course.finalTitle + " · " + title;
      const reserved = unassigned ? "其中 " + pct(unassigned) + " 尚未分到具体" + selectedLabel + "。" : "";
      status.textContent = (showScores
        ? "预计这个" + selectedLabel + "能占整卷多少分？按 100 分折算，含待分配部分共 100%。" + reserved
        : "一份卷子里，这个" + selectedLabel + "至少考一次的可能性。同卷能考多项，概率不相加。") +
        " 已估 " + ranked.length + " / " + points.length + " 项 · " + data.date +
        (review ? " 课堂回顾，按当时安排估算。" : " 课堂资料估算。");
    }
    chapterLabel.textContent = !available ? "按章定位" : showScores ? "各章预计分值占比 · 只合计已分配部分" : "每章至少考到一个已估" + selectedLabel + "的概率";
    drawChapters();
    draw(sortRank);
  }
  const cells = new Map();
  function choose(p, userAction = false) {
    if (!p) return;
    selection = p;
    for (const [key, cell] of cells) cell.setAttribute("aria-pressed", String(key === p.key));
    const cell = cells.get(p.key);
    side.replaceChildren();
    const caption = element("div");
    caption.className = "hm-caption";
    caption.append(element("small", p.key), element("span", p.chapter));
    side.append(caption, element("h2", p.name));
    side.scrollTop = 0;
    const members = p.members || [p.key];
    const rules = (data.model?.rules || []).filter(rule => rule.keys.some(key => members.includes(key)));
    if (p.probability === null) {
      side.append(element("strong", p.state));
    } else {
      const metrics = element("div");
      metrics.className = "hm-pair";
      for (const [label, key] of [["至少考一次", "probability"], ["预测分值占比", "scoreShare"]]) {
        const box = element("div");
        box.dataset.field = key;
        const number = element("strong", pct(p[key]));
        if (key === field) number.className = "hm-value";
        box.append(element("small", label), number);
        metrics.append(box);
      }
      side.append(metrics);
      if (p.probability === 1000) {
        const stated = rules.some(r => r.kind === "明确考查" ||
          (r.kind === "至少一项" && r.keys.every(k => members.includes(k))));
        side.append(element("small", stated ? "按课堂要求计入每份拟卷。100% 以该要求为前提。" :
          "100% 仅指按上述拟卷假设都会考到。"));
      }
      if (Number.isInteger(p.pastHits)) {
        side.append(element("small", "另查往年卷，" + p.pastHits + " / " + data.model.years.length + " 份考到过。"));
      }
    }
    side.append(element("p", p.detail));
    const actions = element("div");
    actions.className = "hm-actions";
    const practice = element("a", "练这道题 · " + p.ref + " →");
    const read = element("a", "看讲义与同类题");
    const q = new URLSearchParams({course:course.id, topic:p.key, ref:p.ref});
    practice.href = "?" + q + "#workspace";
    q.set("ref", p.key);
    read.href = "?" + q;
    actions.append(practice, read);
    side.append(actions, element("h3","依据与定位"), element("p",p.source));
    const folder = [course.discipline,course.title].map(encodeURIComponent).join("/");
    const github = "https://github.com/1546742976/all-nuaa-course-resourses/";
    const books = element("div");
    books.className = "hm-books";
    for (const [name, label, page] of [
      ["讲义", "讲义", p.lecturePage],
      ["题目与解答", "题册", p.exercisePage],
    ]) {
      const hasPage = Number.isInteger(page) && page > 0;
      const link = element("a", label + " PDF" + (hasPage ? " · 第 " + page + " 页" : "") + " ↗");
      link.href = "../资料/" + folder + "/" + name + ".pdf" + (hasPage ? "#page=" + page : "");
      link.target = "_blank";
      link.rel = "noopener";
      books.append(link);
    }
    side.append(books);
    for (const rule of rules) {
      const proof = element("div");
      proof.className = "hm-evidence";
      const heading = rule.kind === "至少一项" ? "组内至少考一项" : rule.kind;
      proof.append(element("b", heading), element("span", rule.note), element("small", rule.source));
      side.append(proof);
    }
    if (p.score) {
      const scores = element("dl");
      const labels = ["讲授","例题","复现","强调"];
      p.score.forEach((score, i) => {
        const group = element("div");
        group.append(element("dt", labels[i]), element("dd", String(score)));
        scores.append(group);
      });
      side.append(scores, element("small","以上是课堂证据分，只用于估计题组内的出题机会。"));
    } else if (!isTask) {
      side.append(element("small", "没有给这项填概率或分值，具体原因见上方说明。"));
    }
    const more = element("details");
    more.append(element("summary", p.score ? "这个考点怎么算" : "范围与来源"));
    if (p.score) {
      more.append(element("p","每次考查可选一个题目组合。把每次都没考到的概率相乘，再用 1 减去结果。一次考多点只分一次分数。"));
      for (const [name, count, chance] of p.exposure) {
        more.append(element("p", name + " · " + count + " 次，每次约 " + pct(chance) + "。"));
      }
      if (p.members) {
        more.append(element("p", "合并 " + p.members.join("、") + "，同卷出现只记一次。"));
      }
      if (data.model.historyWeight) {
        more.append(element("p","上述课堂估计占 " + pct(1000 - data.model.historyWeight) +
          "。其余按往年卷的出现次数和分值计算。"));
      }
      more.append(element("p","分值按各题的分数和抽取机会求平均，再除以整卷总分。按百分卷折合约 " +
        (p.scoreShare / 10).toFixed(1) + " 分，已经计入没考到时的零分。"));
    }
    const record = element("a","查看完整整理记录 ↗");
    record.href = github + "blob/main/资料/" + folder + "/整理记录.md#exam-distribution";
    more.append(record);
    side.append(more);
    const all = element("a", "进入整门课的练习");
    all.href = "?course=" + encodeURIComponent(course.id);
    side.append(all);
    // On a phone the explanation belongs just below the tapped row.
    if (narrow.matches) {
      shell.append(side);
      const sibling = cell.nextElementSibling;
      if (sibling && sibling !== side && sibling.offsetTop === cell.offsetTop) sibling.after(side);
      else cell.after(side);
      if (userAction) cell.scrollIntoView({block:"start"});
    } else if (side.parentElement !== shell) shell.append(side);
    side.scrollTop = 0;
    const next = new URLSearchParams({heatmap:course.id, point:p.key});
    if (data.topics) next.set("view", grouped ? "topics" : "keys");
    if (grouped && p.members?.includes(params.get("member"))) next.set("member", params.get("member"));
    if (showScores) next.set("metric","score");
    if (sortRank) next.set("sort","rank");
    if (location.protocol !== "file:") history.replaceState(null, "", "?" + next);
  }
  function section(name, items) {
    const row = element("section");
    targets.set(name, row);
    const head = element("h2", name);
    const chapter = forecast.chapters.find(c => c.chapter === name);
    if (chapter && chapter[field] !== null) {
      const bar = element("span");
      bar.className = "hm-bar";
      bar.style.setProperty("--share", pct(chapter[field]));
      head.append(bar, element("strong", pct(chapter[field])));
    }
    const grid = element("div");
    grid.className = "hm-grid";
    for (const p of items) {
      const cell = button("", () => choose(p, true));
      cell.className = "hm-cell";
      cell.dataset.key = p.key;
      if (p.state === "任务") cell.classList.add("hm-task");
      const amount = p[field];
      const value = amount === null ? p.state : pct(amount);
      cell.dataset.level = amount === null ? "none" : String(Math.ceil(amount / 200));
      cell.append(element("span",p.name), element("b", value));
      cell.setAttribute("aria-label", p.name + "，" + (amount === null ? "" : showScores ? "预测分值占比 " : "至少考一次 ") + value);
      if (showScores && amount !== null) {
        const band = element("i");
        band.className = "hm-line";
        band.setAttribute("aria-hidden","true");
        band.style.setProperty("--length", (100 * amount / ranked[0].scoreShare) + "%");
        cell.append(band);
      }
      cells.set(p.key, cell);
      grid.append(cell);
    }
    row.append(head, grid);
    $("hm-rows").append(row);
  }
  function draw(rank) {
    sortRank = rank;
    shell.append(side);
    byChapter.setAttribute("aria-pressed",String(!rank));
    byRank.setAttribute("aria-pressed",String(rank));
    $("hm-rows").replaceChildren();
    cells.clear();
    targets.clear();
    if (!rank) {
      for (const [name, items] of chapters) section(name, items);
    } else {
      if (ranked.length) section("由高到低", ranked);
      if (points.length !== ranked.length) section("未计入分布", points.filter(p => p.probability === null));
    }
    choose(selection);
  }
  byChapter.onclick = () => draw(false);
  byRank.onclick = () => draw(true);
  narrow.addEventListener("change", () => draw(sortRank));
  setMetric(metric);
  if (params.has("point")) cells.get(selection?.key)?.scrollIntoView({block:"center"});
}
