"use strict";

// One key per answer, so a tab cannot overwrite another tab's whole course.
const learning = (() => {
  const cache = new Map();
  const prefix = "nuaa.practice.v2:";
  const keyOf = (course, kind, id) => prefix + JSON.stringify([course, kind, id]);

  function warn() {
    document.getElementById("storage-note").textContent =
      "浏览器存储已满或被禁用。新进度只能保留到本页关闭，请先复制需要的内容。";
  }
  function read(course, kind, id) {
    const key = keyOf(course, kind, id);
    if (!cache.has(key)) {
      let raw;
      try { raw = localStorage.getItem(key); }
      catch { warn(); }
      cache.set(key, raw || "");
    }
    try {
      const value = cache.get(key) && JSON.parse(cache.get(key));
      if (value && typeof value === "object" && !Array.isArray(value)) return value;
    } catch { /* Ignore just the broken record. */ }
  }
  function set(course, kind, id, data) {
    const key = keyOf(course, kind, id), raw = JSON.stringify(data);
    if (cache.get(key) === raw) return;
    cache.set(key, raw);
    try { localStorage.setItem(key, raw); }
    catch { warn(); }
  }
  window.addEventListener("storage", e => {
    if (e.key === null) cache.clear();
    else if (e.key.startsWith(prefix)) cache.delete(e.key);
  });
  return {read, set};
})();
