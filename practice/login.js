"use strict";
const el=id=>document.getElementById(id);
const args=new URLSearchParams(location.search);
const target=new URL("./",location.href);
for(const key of ["course","topic","ref"])if(args.has(key))target.searchParams.set(key,args.get(key));
let mode=args.get("action")||"login";
function form(next) {
  mode=next;
  const labels={login:"登录",signup:"注册",forgot:"发送重置邮件",reset:"设置新密码"};
  el("heading").textContent=el("submit").textContent=labels[mode];
  el("credentials").hidden=false;
  el("modes").hidden=mode==="reset";
  el("email-label").hidden=el("email").disabled=mode==="reset";
  el("pass-label").hidden=el("password").disabled=mode==="forgot";
  el("password").value="";
  el("password").autocomplete=mode==="login"?"current-password":"new-password";
  el("password").minLength=mode==="signup"||mode==="reset"?8:1;
}
function callback(action) {
  const url=new URL("account.html",location.href);
  url.search=target.search;
  url.searchParams.set("action",action);
  return url.href;
}
document.querySelectorAll("[data-mode]").forEach(b=>b.onclick=()=>{el("message").textContent="";form(b.dataset.mode)});
el("credentials").onsubmit=async e=>{
  e.preventDefault();el("submit").disabled=true;
  try {
    const auth=account.client.auth, email=el("email").value.trim(), password=el("password").value;
    let result;
    if(mode==="login")result=await auth.signInWithPassword({email,password});
    if(mode==="signup")result=await auth.signUp({email,password,options:{emailRedirectTo:callback("return")}});
    if(mode==="forgot")result=await auth.resetPasswordForEmail(email,{redirectTo:callback("reset")});
    if(mode==="reset")result=await auth.updateUser({password});
    if(result.error)throw result.error;
    if(mode==="login"||mode==="reset"||result.data?.session)location.replace(target.href);
    else el("message").textContent="请在当前浏览器打开邮件中的链接完成操作。";
  }catch(err){el("message").textContent=err.message}
  finally{el("submit").disabled=false}
};
async function profile(){
  el("profile").hidden=false;
  el("identity").textContent=account.session.user.email;
  el("back").href=target.href;
  el("logout").onclick=async()=>{
    const {error}=await account.client.auth.signOut({scope:"local"});
    if(error)el("message").textContent=error.message;
  };
  const courses=await (await fetch("data/catalog.json")).json(), sources=[];
  for(const key of Object.keys(localStorage)){
    const course=courses.find(c=>key==="nuaa.practice."+c.id || key.startsWith("nuaa.ai.question."+c.id+"."));
    if(!course && key!=="nuaa.ai.settings")continue;
    let data;
    try {data=JSON.parse(localStorage.getItem(key))}catch{continue}
    if(!data || typeof data!=="object")continue;
    const entries=[];
    if(key==="nuaa.ai.settings"){
      if(data.endpoint && data.model)entries.push(["","settings","ai",{endpoint:aiEndpointSafe(data.endpoint),model:data.model}]);
    }else if(key.startsWith("nuaa.practice.")){
      for(const [id,value] of Object.entries(data.records||{}))entries.push([course.id,"answer",id,value]);
      const {scope,cursor,queue,pendingReview}=data;
      entries.push([course.id,"position","resume",{scope,cursor,queue,pendingReview}]);
    }else entries.push([course.id,"ai",key.slice(("nuaa.ai.question."+course.id+".").length),data]);
    if(!entries.length)continue;
    sources.push({key,entries});
    const li=document.createElement("li");li.textContent=(course?.title||"AI 设置")+" · "+entries.length+" 条";el("preview").append(li);
  }
  el("import").disabled=!sources.length;
  el("import").onclick=async()=>{
    el("import").disabled=true;
    try{
      for(const {key,entries} of sources){
        for(const entry of entries)await account.write(...entry,true);
        localStorage.removeItem(key);
      }
      location.reload();
    }catch(err){el("message").textContent="导入未完成，可重试。"+err.message;el("import").disabled=false}
  };
}
function aiEndpointSafe(value){const u=new URL(value);if(u.username||u.password||u.search||u.hash)throw Error("旧接口地址含凭据，无法导入。");return u.href}
account.ready.then(async()=>{
  if(!account.client)throw Error("账号服务尚未配置，课程资料可继续浏览。");
  if(mode==="reset" && account.active())return form("reset");
  if(account.active() && (mode==="return" || (args.has("course") && mode!=="profile")))return location.replace(target.href);
  if(account.active())return profile();
  if(mode==="reset")el("message").textContent="链接已过期，请重新申请重置邮件。";
  form(mode==="signup"?"signup":"login");
}).catch(err=>el("message").textContent=err.message);
