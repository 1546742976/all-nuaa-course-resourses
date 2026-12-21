"use strict";

const aiSessions = new Map();
let aiCredential = {endpoint:"", key:""};
const aiRequests = new Set();
window.addEventListener("pagehide", () => {
  for (const request of aiRequests) request.abort();
  aiCredential = {endpoint:"", key:""};
  for (const input of document.querySelectorAll('.ai-panel input[type="password"]')) input.value = "";
});

function aiMarkdown(text) {
  // Leave literal code alone. Convert only explicitly marked math.
  const pattern = /(^ {0,3})(`{3,}|~{3,})([^\n]*)\n([\s\S]*?)^ {0,3}\2[ \t]*(?=\n|$)|(`+)[^\n]*?\5|\\\(([\s\S]*?)\\\)|\\\[([\s\S]*?)\\\]/gm;
  return text.replace(pattern, (original, indent, fence, language, body, code, inline, display) => {
    if (fence) return /^(latex|tex|math|katex)$/i.test(language.trim()) ? "\n$$\n"+body.trim()+"\n$$\n" : original;
    if (inline !== undefined) return "$"+inline+"$";
    if (display !== undefined) return "\n$$\n"+display.trim()+"\n$$\n";
    return original;
  });
}

function aiSettings() {
  return learning.read("","settings","ai") || {};
}

function aiEndpoint(value) {
  const url = new URL(value.trim());
  if (!(url.protocol === "https:" || (url.protocol === "http:" && ["localhost","127.0.0.1","[::1]"].includes(url.hostname))) ||
      url.username || url.password || url.search || url.hash) throw Error("请填写 HTTPS 接口地址，本机服务也可使用 HTTP。密钥请填在单独的密钥框中。");
  url.pathname = url.pathname.replace(/\/+$/, "");
  if (!url.pathname.endsWith("/chat/completions")) url.pathname = url.pathname.replace(/\/$/,"")+"/chat/completions";
  return url.href;
}

function aiSettingsBox() {
  const details = element("details"), form = element("form");
  details.append(element("summary","AI 设置"),form);
  const saved = aiSettings();
  function field(label, type, value, placeholder) {
    const wrap = element("label",label), input = element("input");
    input.type=type; input.value=value; input.placeholder=placeholder; input.required=true;
    input.autocomplete="off"; wrap.append(input); form.append(wrap); return input;
  }
  const endpoint=field("接口地址","url",saved.endpoint || "https://api.openai.com/v1","https://服务地址/v1");
  const model=field("模型名","text",saved.model || "","服务商提供的模型名");
  const secret=field("API 密钥","password",aiCredential.endpoint===saved.endpoint ? aiCredential.key : "","仅本次打开网页有效");
  const submit=element("button","保存设置"), status=element("p");
  status.setAttribute("role","status"); form.append(submit,status);
  form.onsubmit=e=>{
    e.preventDefault();
    try {
      const address=aiEndpoint(endpoint.value);
      if(!model.value.trim() || !secret.value.trim()) throw Error("请填写模型名和密钥。");
      learning.set("","settings","ai",{endpoint:address,model:model.value.trim()});
      aiCredential={endpoint:address,key:secret.value.trim()}; status.textContent="已保存。点击 AI 讲解或发送追问即可使用。";
    } catch(err) { status.textContent=err.message; }
  };
  return details;
}

function aiPanel(q, course, title, draft) {
  const id="nuaa.ai.question."+course+"."+q.id;
  if(!aiSessions.has(id)){
    const saved=learning.read(course,"ai",q.id);
    aiSessions.set(id,{explanation:saved?.explanation || "",turns:Array.isArray(saved?.turns)?saved.turns:[],busy:false,message:"",draft:"",asking:false});
  }
  const state=aiSessions.get(id), panel=element("section");
  panel.className="ai-panel";
  const prompt=[q.title,q.stem,...q.options.map((s,i)=>String.fromCharCode(65+i)+". "+s)].join("\n\n");
  const reference=[q.answer,q.analysis].filter(Boolean).join("\n\n");
  function markdown(){
    return ["# "+title+" · "+q.id,"## 题目",prompt,"## 参考解答",reference,"## AI 讲解",state.explanation,
      ...state.turns.flatMap(t=>["### 追问",t.question,"### 回答",t.answer])].join("\n\n")+"\n";
  }
  async function request(followup){
    if(state.busy)return;
    const config=aiSettings();
    if(!config.endpoint || !config.model || !aiCredential.key || aiCredential.endpoint!==config.endpoint){
      state.message="请先填写 AI 设置。";draw();panel.querySelector("details").open=true;return;
    }
    const key=aiCredential.key;
    followup=followup.replaceAll(key,"[已隐藏]");
    const messages=[{role:"system",content:"你是课程助教，用中文讲解。以 Markdown 排版，行内数学使用 $...$，独立推导使用 $$...$$。代码使用注明语言的围栏。区分原答和整理更正。"},
      {role:"user",content:"请逐步讲解本题。\n\n"+prompt+"\n\n参考解答：\n"+reference+(draft?"\n\n我的作答：\n"+draft:"")}];
    if(followup){
      messages.push({role:"assistant",content:state.explanation});
      for(const t of state.turns)messages.push({role:"user",content:t.question},{role:"assistant",content:t.answer});
      messages.push({role:"user",content:followup});
    }
    state.busy=true;state.message="正在生成…";draw();
    const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),120000);
    aiRequests.add(controller);
    try {
      const res=await fetch(aiEndpoint(config.endpoint),{method:"POST",credentials:"omit",redirect:"error",referrerPolicy:"no-referrer",signal:controller.signal,
        headers:{"Content-Type":"application/json",Authorization:"Bearer "+key},
        body:JSON.stringify({model:config.model,messages,stream:false})});
      if(!res.ok)throw Error(res.status===401 || res.status===403?"服务拒绝访问，请检查密钥和模型权限。":"接口返回 HTTP "+res.status+"，请检查地址、模型或额度后重试。");
      const value=(await res.json()).choices?.[0]?.message?.content;
      if(typeof value!=="string" || !value.trim())throw Error("接口未返回文字讲解。");
      const answer=aiMarkdown(value.replaceAll(key,"[已隐藏]").trim());
      if(followup){state.turns.push({question:followup,answer});state.draft="";}
      else state.explanation=answer;
      state.message="";
      learning.set(course,"ai",q.id,{explanation:state.explanation,turns:state.turns});
    }catch(err){
      state.message=err.name==="AbortError"?"请求超时，请重试。":err instanceof TypeError?"连接失败，请检查网络、接口地址及服务商的跨域设置。":err.message;
    }finally{aiRequests.delete(controller);clearTimeout(timer);state.busy=false;state.repaint();}
  }
  function draw(){
    panel.replaceChildren(element("h3","AI 讲解"),aiSettingsBox());
    const actions=element("div");actions.className="actions";panel.append(actions);
    function action(label,fn){const b=button(label,fn);b.disabled=state.busy;actions.append(b);}
    action(state.explanation?"重新生成":"AI 讲解",()=>request(""));
    if(state.explanation){
      panel.append(formatted(state.explanation));
      action("向 AI 提问",()=>{state.asking=true;draw();panel.querySelector("textarea").focus()});
      action("复制 Markdown",async()=>{try{await navigator.clipboard.writeText(markdown());state.message="已复制 Markdown。";}catch{state.message="浏览器未允许复制，可下载 Markdown。";}draw()});
      action("下载 .md",()=>{
        const url=URL.createObjectURL(new Blob([markdown()],{type:"text/markdown;charset=utf-8"}));
        const a=element("a");a.href=url;a.download=(title+"-"+q.id).replace(/[<>:"/\\|?*]/g,"_")+".md";
        a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
      });
      for(const t of state.turns)panel.append(element("h4","追问"),element("p",t.question),formatted(t.answer));
      if(state.asking){
        const input=element("textarea");input.placeholder="对当前题继续提问";input.setAttribute("aria-label","追问内容");input.value=state.draft;input.disabled=state.busy;
        const send=button("发送追问",()=>request(state.draft.trim()));
        send.disabled=state.busy||!state.draft.trim();input.oninput=()=>{state.draft=input.value;send.disabled=!input.value.trim()};
        panel.append(input,send);
      }
    }
    const status=element("p",state.message);status.setAttribute("role","status");panel.append(status);
  }
  state.repaint=draw;draw();return panel;
}
