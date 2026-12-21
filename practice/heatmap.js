"use strict";

function heatLink(course, key) {
  const params = new URLSearchParams({heatmap: course.id});
  if (key) params.set("point", key);
  if (key) params.set("view","keys");
  return "?" + params;
}

function addFinalsLinks(catalog, requested) {
  const courses = catalog.filter(c => c.finalTitle);
  const current = courses.find(c => c.id === requested || c.previousIds?.includes(requested));
  if (current) $("heat-link").href = heatLink(current);
  if (requested) return;
  $("map-link").setAttribute("aria-current", "page");
  const bar = $("map-finals");
  if (!courses.length) return;
  bar.hidden = false;
  bar.append(element("strong", "期末考点热点图"));
  for (const course of courses) {
    const link = element("a", course.finalTitle + " ↗");
    link.href = heatLink(course);
    bar.append(link);
  }
}

async function showHeatmap(catalog, params) {
  const courses = catalog.filter(c => c.finalTitle).sort((a,b) => a.finalTitle.localeCompare(b.finalTitle, "zh-CN"));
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
  $("hm-course").replaceChildren(...courses.map(c => new Option(c.finalTitle, c.id)));
  $("hm-course").value = course.id;
  $("hm-course").onchange = e => { location.search = heatLink({id:e.target.value}); };
  $("heat-link").href = heatLink(course);
  let data;
  try {
    data = await json("data/" + course.id + "-final.json");
  } catch (err) {
    $("hm-status").textContent = "未能读取本课热点图，请刷新或切换课程。";
    return;
  }
  if (requested && requested !== course.id) {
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
  $("hm-status").textContent = "课堂证据估计 · " + data.date + " 更新 · 已估 " + ranked.length + " / " +
    points.length + " 项。百分比表示随机取一问时的主考点占比，不能当作整卷命中率或分值。";
  const jumpBar = element("div");
  jumpBar.className = "hm-chapters";
  jumpBar.setAttribute("aria-label", "按章节占比定位");
  jumpBar.setAttribute("role", "group");
  const targets = new Map();
  const totals = [...chapters].map(([title, rows]) => ({
    title, share: rows.reduce((n,p) => n + (p.share ?? 0), 0)
  })).filter(item => item.share > 0);
  const peak = Math.max(...totals.map(t => t.share), 1);
  for (const {title,share} of totals) {
    const [num, name] = title.split(" · ");
    const chip = button("", () => {
      if (sortRank) draw(false);
      const target = targets.get(title);
      target.scrollIntoView({block:"start"});
      target.querySelector(".hm-cell")?.focus({preventScroll:true});
    });
    chip.append(element("span",num), element("b",pct(share)));
    chip.dataset.level = Math.max(1, Math.round(share / peak * 5));
    chip.title = name || title;
    chip.setAttribute("aria-label", "定位到" + title + "，占比 " + pct(share));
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
  let selection = points.find(p => p.key === params.get("point")) || ranked[0] || points[0];
  let sortRank = params.get("sort") === "share";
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
    side.append(actions, element("h3","课堂定位"), element("p",p.source));
    if (p.score) {
      const scores = element("dl");
      const labels = ["讲授","例题","复现","强调"];
      p.score.forEach((score, i) => {
        const group = element("div");
        group.append(element("dt", labels[i]), element("dd", String(score)));
        scores.append(group);
      });
      side.append(scores, element("small","本项 " + p.score.reduce((s,v)=>s+v,0) + " 分 ÷ 全课 " + total + " 分。取整会使同分项相差 0.1 个百分点。"));
    } else {
      side.append(element("small", "未计入总权重，未给百分比。"));
    }
    const more = element("details");
    more.append(element("summary", "占比怎么算"), element("p",
      "讲清方法、完整演例、不同日期再次使用各计 1。强调重点计 1，明确联系本次考试计 2，强调项最多计 2。每问只算一个主考点，已估项合计 100%。章节占比只含当前已估项。"));
    const folder = [course.discipline,course.title].map(encodeURIComponent).join("/");
    const record = element("a","查看完整整理记录 ↗");
    record.href = "https://github.com/1546742976/all-nuaa-course-resourses/blob/main/资料/" + folder + "/整理记录.md#exam-distribution";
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
