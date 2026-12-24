"use strict";

// 与热点图共用同一份逐课数据。数字以千分之一为单位，未估值保持为空。
function comparisonLink(id = "", term = "") {
  const query = new URLSearchParams();
  if (term) query.set("term", term);
  return "?compare" + (id ? "=" + encodeURIComponent(id) : "") + (term ? "&" + query : "");
}

function showComparison(catalog, params) {
  const root = $("comparison"), termSelect = $("compare-term"), courseSelect = $("compare-course");
  const status = $("compare-status"), list = $("compare-list"), cache = new Map();
  const terms = finalsByTerm(catalog.filter(c => c.finalTitle));
  const courses = Array.from(terms.values()).flat();

  document.querySelector(".intro").hidden = true;
  root.hidden = false;
  document.title = "各科考点与分值对照表 · NUAA 课程资料库";
  $("compare-link").setAttribute("aria-current", "page");
  const link = (text, href, css = "") => {
    const a = element("a", text);
    a.href = href;
    a.className = css;
    return a;
  };
  const pct = n => (n / 10).toFixed(1) + "%";
  const valid = p => Number.isInteger(p.probability) && Number.isInteger(p.scoreShare);
  const modes = [["probability","出现可能性","scoreShare"],["scoreShare","预计分值占比","probability"]];
  function renderCard(card, c, data, term, selected) {
    const points = data.points, values = points.filter(valid);
    const url = (p, metric) => heatLink(c, p.key) + (metric === "scoreShare" ? "&metric=score" : "");
    function practice(p) {
      const query = new URLSearchParams({course:c.id, topic:p.key, ref:p.ref, from:"compare"});
      if (term) query.set("term", term);
      if (selected) query.set("single","1");
      const a = link(p.name, "?" + query + "#workspace", "cmp-practice");
      a.title = "直接练习 " + p.ref;
      a.dataset.key = p.key;
      return a;
    }
    function metricLink(p, mode) {
      const [metric,label] = mode;
      const a = link(pct(p[metric]), url(p,metric), "cmp-value " + metric);
      a.setAttribute("aria-label", p.name + "，" + label + " " + a.textContent + "，查看依据");
      a.title = "查看课堂依据";
      return a;
    }
    const top = element("div"), title = element("div"), links = element("div");
    top.className = "cmp-head";
    title.append(element("small", termOf(c) + " · " + c.finalMode), element("h2", c.finalTitle));
    links.className = "cmp-links";
    const folder = [c.discipline,c.title].map(encodeURIComponent).join("/");
    for (const [label,name] of [["讲义","讲义"],["题册","题目与解答"]]) {
      links.append(link(label, "../资料/" + folder + "/" + name + ".pdf"));
    }
    links.append(link(values.length ? "查看热图" : "复习范围", heatLink(c)));
    top.append(title,links);
    card.replaceChildren(top,element("p",data.summary));
    if (values.length) {
      const layout = element("div");
      layout.className = "cmp-ranks";
      for (const mode of modes) {
        const [metric,label,second] = mode;
        const col = element("div"), rows = element("ol");
        col.className = "cmp-rank " + metric;
        const sorted = [...values].sort((a,b) => b[metric]-a[metric] || b[second]-a[second]);
        for (const p of sorted.slice(0,3)) {
          const item = element("li");
          item.style.setProperty("--amount",pct(p[metric]));
          item.append(practice(p),metricLink(p,mode));
          rows.append(item);
        }
        col.append(element("h3", label + "前三"),rows);
        layout.append(col);
      }
      card.append(layout);
    } else {
      if (data.rubric?.length) card.append(element("p",data.rubric.map(([k,n]) => k + " " + n + " 分").join(" · ")));
      const group = element("div");
      group.className = "cmp-starters";
      group.append(element("strong", data.rubric || c.finalMode.includes("任务") ? "任务自查" : "单元练习"));
      for (const id of (data.priority || []).slice(0,3)) {
        const point = points.find(p => p.key === id);
        if (point) group.append(practice(point));
      }
      card.append(group);
    }
    const detail = element("details"), foot = element("div");
    const summary = element("summary","全部 " + points.length + " 个知识点");
    foot.className = "cmp-foot";
    foot.append(element("span",c.count + " 道题"));
    if (values.length) foot.append(element("span",values.length + " 项可估 · 待分配 " + pct(data.unassigned)));
    else foot.append(element("span","未估卷面概率与分值"));
    detail.append(summary);
    // 只在展开后创建长表。
    detail.addEventListener("toggle", () => {
      if (!detail.open || detail.childElementCount > 1) return;
      const table = element("table");
      table.setAttribute("aria-label",c.finalTitle + "全部考点");
      const head = table.createTHead().insertRow();
      for (const label of values.length ? ["知识点","出现概率","分值占比"] : ["知识点","范围"]) {
        const th = element("th",label); th.scope = "col"; head.append(th);
      }
      const body = table.createTBody();
      for (const p of points) {
        const row = body.insertRow();
        row.insertCell().append(practice(p));
        if (valid(p)) {
          for (const m of modes) row.insertCell().append(metricLink(p,m));
        } else {
          const state = row.insertCell();
          state.colSpan = head.cells.length - 1;
          state.textContent = p.state || "待核";
        }
      }
      detail.append(table);
    });
    card.append(foot,detail);
  }
  function termOf(c) { return c.finalTerm || "学期待核"; }
  function updateChoices(keep) {
    const available = termSelect.value ? terms.get(termSelect.value) : courses;
    courseSelect.replaceChildren(new Option("全部课程",""));
    for (const c of available) courseSelect.append(new Option(c.finalTitle,c.id));
    if (available.some(c => c.id === keep)) courseSelect.value = keep;
  }
  function load(card, c, term, selected) {
    const retry = () => load(card, c, term, selected);
    card.replaceChildren(element("h2",c.finalTitle),element("p","正在读取考点…"));
    if (!cache.has(c.id)) {
      cache.set(c.id,json("data/" + c.id + "-final.json").then(data => {
        if (!data.points?.length || data.points.some(p => !p.key || !p.ref)) throw Error("资料不全");
        return data;
      }).catch(error => { cache.delete(c.id); throw error; }));
    }
    cache.get(c.id).then(data => {
      if (card.isConnected) renderCard(card,c,data,term,selected);
    }).catch(() => {
      card.replaceChildren(element("h2",c.finalTitle),element("p","本课考点未能加载。"),button("重新读取",retry));
    });
  }
  function refresh() {
    const term = termSelect.value, selected = courseSelect.value;
    const matches = (term ? terms.get(term) : courses).filter(c => !selected || c.id === selected);
    status.textContent = matches.length ? "共 " + matches.length + " 门课" : "暂无已整理的考点";
    const href = comparisonLink(selected,term);
    if (location.protocol !== "file:" && location.search !== href) history.replaceState(null,"",href);
    list.replaceChildren();
    for (const c of matches) {
      const card = element("article");
      card.dataset.course = c.id;
      list.append(card);
      load(card,c,term,selected);
    }
    $("heat-link").href = selected ? heatLink(matches[0]) : "?heatmap";
    $("map-link").href = term ? "?" + new URLSearchParams({term}) : "./";
    $("compare-reset").disabled = !(selected || term);
  }
  termSelect.replaceChildren(new Option("全部学期",""), ...Array.from(terms.keys(), t => new Option(t,t)));
  termSelect.value = terms.has(params.get("term")) ? params.get("term") : "";
  const id = params.get("compare") || params.get("course");
  updateChoices(courses.find(c => c.id === id || c.previousIds?.includes(id))?.id);
  termSelect.onchange = () => {updateChoices(courseSelect.value);refresh();};
  courseSelect.onchange = refresh;
  $("compare-reset").onclick = () => {termSelect.value = "";updateChoices();refresh();};
  refresh();
}
