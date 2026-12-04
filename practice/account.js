"use strict";
const account = (() => {
  let client, session, expires, initialized = false;
  const lifetime = new AbortController();
  const ready = (async () => {
    const config = await (await fetch("auth-config.json", {cache:"no-store"})).json();
    if (!config.url || !config.key) return;
    client = supabase.createClient(config.url, config.key, {auth:{flowType:"pkce"}});
    client.auth.onAuthStateChange((event, next) => {
      if (initialized && (session?.user.id !== next?.user.id || event === "PASSWORD_RECOVERY")) {
        lifetime.abort();
        document.querySelector("main")?.replaceChildren();
        location.reload();
        return;
      }
      session = next;
      clearTimeout(expires);
      if (next) expires = setTimeout(() => {
        if (Date.now() >= session.expires_at * 1000) {
          lifetime.abort(); location.reload();
        }
      }, Math.max(1, next.expires_at * 1000 - Date.now() + 100));
    });
    const result = await client.auth.getSession();
    if (result.error) throw result.error;
    session = result.data.session;
    initialized = true;
  })();
  function active() {
    return session && !lifetime.signal.aborted && session.expires_at * 1000 > Date.now();
  }
  function user() {
    if (!active()) throw Error("请重新登录。");
    return session.user.id;
  }
  async function rows(course) {
    const owner=user(), all=[];
    for (let offset=0;;offset+=500) {
      const {data,error}=await client.from("learning_records").select("kind,item_id,value")
        .eq("user_id",owner).eq("course_id",course).order("kind").order("item_id")
        .range(offset,offset+499).abortSignal(lifetime.signal);
      if(error) throw error;
      if(user()!==owner) throw Error("账号已切换");
      all.push(...data);
      if(data.length<500)return all;
    }
  }
  async function write(course,kind,item,value,ignore=false) {
    const owner=user();
    const {error}=await client.from("learning_records").upsert({
      user_id:owner,course_id:course,kind,item_id:item,value
    },{onConflict:"user_id,course_id,kind,item_id",ignoreDuplicates:ignore}).abortSignal(lifetime.signal);
    if(error)throw error;
    if(user()!==owner)throw Error("账号已切换");
  }
  return {ready,active,rows,write,signal:lifetime.signal,get client(){return client},get session(){return session}};
})();
window.addEventListener("pageshow", e=>{if(e.persisted)location.reload()});
function loginLink() {
  const url=new URL("account.html",location.href);
  url.search=new URLSearchParams(location.search).toString();
  return url.href;
}
