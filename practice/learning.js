"use strict";
const learning = (() => {
  const known=new Map(), pending=new Map();
  let running=false,timer;
  function signature(course,kind,id){return JSON.stringify([course,kind,id])}
  function read(course,kind,id){return known.get(signature(course,kind,id))}
  async function load(course){
    for(const row of await account.rows(course))known.set(signature(course,row.kind,row.item_id),row.value);
  }
  function set(course,kind,id,data){
    if(!account.active())return;
    const k=signature(course,kind,id), value=structuredClone(data);
    if(JSON.stringify(known.get(k))===JSON.stringify(value))return;
    known.set(k,value);pending.set(k,value);
    document.getElementById("sync").textContent="正在保存…";
    clearTimeout(timer);timer=setTimeout(flush,250);
  }
  async function flush(){
    if(running||!account.active())return;
    running=true;
    try{
      while(pending.size){
        const [k,value]=pending.entries().next().value;
        await account.write(...JSON.parse(k),value);
        if(pending.get(k)===value)pending.delete(k);
      }
      document.getElementById("sync").textContent="已同步";
    }catch{
      document.getElementById("sync").textContent="尚未同步，请保持页面打开，联网后自动重试。";
      if(account.active())timer=setTimeout(flush,5000);
    }finally{running=false}
  }
  window.addEventListener("online",flush);
  window.addEventListener("beforeunload",e=>{if(pending.size && !account.signal.aborted){e.preventDefault();e.returnValue=""}});
  return {load,read,set};
})();
