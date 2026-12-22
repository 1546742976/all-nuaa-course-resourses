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
  root.innerHTML = '<div class="hm-title"><div><small>期末复习</small><h1>考点概率分布热点图</h1></div>' +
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
  const grouped = data.topics && params.get("view") !== "keys";
  if (data.topics) {
    const modes = element("div");
    modes.className = "hm-modes";
    modes.setAttribute("role", "group");
    modes.setAttribute("aria-label", "统计口径");
    for (const [title, keys] of [["按题型看",false],["逐知识点看",true]]) {
      const mode = button(title, () => {
        if (keys === !grouped) return;
        location.search = heatLink(course) + (keys ? "&view=keys" : "");
      });
      mode.setAttribute("aria-pressed", String(keys === !grouped));
      modes.append(mode);
    }
    const hint = grouped
      ? "同一种考法只计一次。例如 555 三种接法算一类。"
      : "每个知识点单独计算。请在当前视图内比较。";
    modes.append(element("span", hint));
    $("hm-status").after(modes);
  }
  const {points, total} = grouped ? data.topics : data;
  const ranked = points.filter(p => p.share !== null).sort((a,b) => b.share - a.share);
  const pct = n => (n / 10).toFixed(1) + "%";
  const max = ranked[0]?.share || 1;
  const chapters = new Map();
  for (const p of points) {
    if (!chapters.has(p.chapter)) chapters.set(p.chapter, []);
    chapters.get(p.chapter).push(p);
  }
  const status = $("hm-status");
  const isTask = points.some(p => p.state === "任务");
  const quiz = course.finalMode?.includes("测评");
  if (quiz) root.querySelector("h1").textContent = "绪论测评考点分布";
  if (course.finalMode?.includes("回顾") && !quiz && ranked.length) {
    root.querySelector("h1").textContent = "期末考点分布回顾";
  }
  document.title = course.finalTitle + " · " + root.querySelector("h1").textContent;
  root.querySelector(".hm-title small").textContent = [course.finalTerm, course.finalMode].filter(Boolean).join(" · ");
  if (!ranked.length) {
    root.querySelector("h1").textContent = isTask ? "结课任务与练习" : "期末复习范围";
    document.title = course.finalTitle + " · " + root.querySelector("h1").textContent;
    status.textContent = data.date + " 更新 · " + points.length + " 项。" +
      (isTask ? "按任务要求核对，未对每项分配考试概率。" : "现有课堂证据不足，暂不估计占比。");
  } else {
    status.textContent = data.date + " 更新 · 课堂证据估计 " + ranked.length + " / " +
      points.length + " 项。在已估范围随机取一问，百分比表示各主考点的相对占比，不能当作整卷命中率或分值。";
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
    status.after(guide);
  }
  const jumpBar = element("div");
  jumpBar.className = "hm-chapters";
  jumpBar.setAttribute("aria-label", "按章节定位");
  jumpBar.setAttribute("role", "group");
  const targets = new Map();
  const totals = [...chapters].map(([title, rows]) => ({
    title, share: rows.reduce((n,p) => n + (p.share ?? 0), 0),
    label: rows.some(p => p.state === "任务") ? "任务" : new Set(rows.map(p => p.state)).size === 1 ? rows[0].state : "未估"
  }));
  const peak = Math.max(...totals.map(t => t.share), 1);
  for (const {title,share,label} of totals) {
    const [num, name] = title.split(" · ");
    const chip = button("", () => {
      if (sortRank) draw(false);
      const target = targets.get(title);
      target.scrollIntoView({block:"start"});
      target.querySelector(".hm-cell")?.focus({preventScroll:true});
    });
    const value = share ? pct(share) : label;
    chip.append(element("span",num), element("b",value));
    chip.dataset.level = share ? Math.max(1, Math.round(share / peak * 5)) : "none";
    chip.title = name || title;
    chip.setAttribute("aria-label", "定位到" + title + "，" + value);
    jumpBar.append(chip);
  }
  if (totals.length) root.append(jumpBar);
  const shell = element("div");
  shell.className = "hm-layout";
  shell.innerHTML = '<section class="hm-matrix" aria-label="章节与知识点">' +
    '<div class="hm-toolbar"><div role="group" aria-label="排列方式"><button id="hm-by-chapter">按章节</button>' +
    '<button id="hm-by-rank">按占比</button></div><div class="hm-scale" aria-label="颜色越深，占比越高">' +
    '低<i></i><i></i><i></i><i></i><i></i>高<span>虚线为未计入项</span></div></div>' +
    '<div id="hm-rows"></div></section>';
  const side = element("section");
  side.className = "hm-detail";
  side.setAttribute("aria-label","所选考点");
  side.setAttribute("aria-live","polite");
  shell.append(side);
  root.append(shell);
  const byChapter = $("hm-by-chapter"), byRank = $("hm-by-rank");
  const narrow = window.matchMedia("(max-width: 810px)");
  if (!ranked.length) shell.querySelector(".hm-toolbar").hidden = true;
  let selection = points.find(p => p.key === params.get("point")) || ranked[0] ||
    points.find(p => p.key === data.priority?.[0]) || points.find(p => p.state === "任务") || points[0];
  let sortRank = Boolean(ranked.length && params.get("sort") === "share");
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
    const value = element("strong", p.share === null ? p.state : pct(p.share));
    value.className = "hm-value";
    side.append(value, element("p", p.detail));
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
    if (p.score) {
      const scores = element("dl");
      const labels = ["讲授","例题","复现","强调"];
      p.score.forEach((score, i) => {
        const group = element("div");
        group.append(element("dt", labels[i]), element("dd", String(score)));
        scores.append(group);
      });
      side.append(scores, element("small","本项权重 " + p.score.reduce((s,v)=>s+v,0) + " ÷ 已估总权重 " + total + "。取整会使同权项相差 0.1 个百分点。"));
    } else {
      side.append(element("small", "未计入总权重，未给百分比。"));
    }
    const more = element("details");
    more.append(element("summary", ranked.length ? "占比怎么算" : "范围与来源"), element("p",
      !ranked.length ? "点击下方整理记录，可查看核对的课次、任务文件和练习范围。" :
      "讲清方法、完整演例、不同日期再次使用各计 1。强调重点计 1，明确联系本次考试计 2，强调项最多计 2。每问只算一个主考点，已估项合计 100%。章节占比只含当前已估项。"));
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
    const next = heatLink(course) + "&point=" + encodeURIComponent(p.key) + (data.topics && !grouped ? "&view=keys" : "") + (sortRank ? "&sort=share" : "");
    history.replaceState(null, "", next);
  }
  function section(name, items) {
    const row = element("section");
    targets.set(name, row);
    const head = element("h2", name);
    const known = items.filter(p => p.share !== null);
    if (known.length) {
      const share = known.reduce((n,p)=>n+p.share,0);
      const bar = element("span");
      bar.className = "hm-bar";
      bar.style.setProperty("--share", pct(share));
      head.append(bar, element("strong", pct(share)));
    }
    const grid = element("div");
    grid.className = "hm-grid";
    for (const p of items) {
      const cell = button("", () => choose(p, true));
      cell.className = "hm-cell";
      cell.dataset.key = p.key;
      if (p.state === "任务") cell.classList.add("hm-task");
      cell.dataset.level = p.share === null ? "none" : String(Math.max(1, Math.round(p.share * 5 / max)));
      cell.append(element("span",p.name), element("b",p.share === null ? p.state : pct(p.share)));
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
    if (!rank) {
      for (const [name, items] of chapters) section(name, items);
    } else {
      if (ranked.length) section("由高到低", ranked);
      if (points.length !== ranked.length) section("未计入分布", points.filter(p => p.share === null));
    }
    choose(selection);
  }
  byChapter.onclick = () => draw(false);
  byRank.onclick = () => draw(true);
  narrow.addEventListener("change", () => draw(sortRank));
  draw(sortRank);
  if (params.has("point")) cells.get(selection?.key)?.scrollIntoView({block:"center"});
}
