"use strict";
const mapView=document.querySelector("#map-view"), canvas=document.querySelector("#map-canvas");
const branches=document.querySelector("#branches"), info=document.querySelector("#map-info");
const colors=["#087e83","#c95a48","#5869ae","#97812e","#9e5181","#327bc0","#41845c"];
const outlines=new Map(), lectures=new Map(), expanded=new Set();
let courses=[], nodes=[], selected=null, zoom=1;
function cached(cache,key,url){
  if(!cache.has(key))cache.set(key,json(url).catch(e=>{cache.delete(key);throw e}));
  return cache.get(key);
}
function outline(c){return cached(outlines,c.id,"data/"+c.id+"-outline.json")}
function lecture(c){return cached(lectures,c.id,"data/"+c.id+"-notes.json")}
function courseNode(c,color){return {id:c.id,title:c.finalTitle || c.title,course:c,color,level:2,count:c.count}}
async function prepare(node){
  if(node.level!==2 || node.children)return;
  const items=await outline(node.course), lookup=new Map();
  for(const row of items)lookup.set(row.id,{...row,id:node.id+"/"+row.id,key:row.id,level:3,course:node.course,color:node.color,children:[]});
  node.children=[];
  for(const row of items){
    const child=lookup.get(row.id),parent=lookup.get(row.parent);
    (parent?.children??node.children).push(child);
    child.parent=parent??node;
    child.level=child.parent.level+1;
  }
}
function descendants(node){
  const keys=[node.key];
  for(const child of node.children??[])keys.push(...descendants(child));
  return keys;
}
let selectionVersion=0;
async function choose(node, toggle=true){
  const version=++selectionVersion;
  await prepare(node);
  if(version!==selectionVersion)return;
  selected=node;
  if(toggle && node.children?.length){
    if(expanded.has(node.id))expanded.delete(node.id);else expanded.add(node.id);
  }
  info.replaceChildren(element("h2",node.title));
  if(node.course){
    const c=node.course;
    const url=new URL("index.html",location.href);
    url.searchParams.set("course",c.id);
    if(node.key)url.searchParams.set("topic",node.key);
    if(node.count){
      const link=element("a","开始练习 · "+node.count+" 题");link.href=url;info.append(link);
    }
    if (c.finalTitle) {
      const link = element("a", finalLabel(c));
      link.href = heatLink(c, node.key);
      info.append(link);
    }
    if (c.id === "ielts-integrated-1") {
      const reading = element("a", "按篇刷阅读 · 24 篇 / 317 题");
      reading.href = "ielts/";
      reading.id = "map-ielts";
      info.append(reading);
    }
    if(c.partial)info.append(element("p","部分内容仍在整理，已核对的题目可练习。"));
    if(node.key){
      const notes=await lecture(c);
      if(version!==selectionVersion)return;
      if(notes[node.key]?.text)info.append(formatted(notes[node.key].text));
    }else info.append(element("p","展开章节可阅读讲义和选择知识点。"));
  }
  layout(node.id);
}
function layout(focus){
  canvas.querySelectorAll(".topic").forEach(el=>el.remove());
  branches.replaceChildren();
  const visible=node=>expanded.has(node.id)?node.children??[]:[];
  const height=node=>Math.max(58,visible(node).reduce((n,c)=>n+height(c),0));
  const sides=[nodes.filter((_,i)=>i%2===0),nodes.filter((_,i)=>i%2===1)];
  const placed=[{id:"root",title:"NUAA 课程资料库",level:0,x:0,y:0,color:"#184959"}], edges=[];
  function place(node,dir,y,parent){
    const point={...node,x:parent.x+dir*215,y};placed.push(point);edges.push([parent,point,dir]);
    const children=visible(node);let top=y-height(node)/2;
    for(const child of children){const h=height(child);place(child,dir,top+h/2,point);top+=h;}
  }
  sides.forEach((side,i)=>{let top=-side.reduce((n,c)=>n+height(c),0)/2;for(const node of side){const h=height(node);place(node,i===0?-1:1,top+h/2,placed[0]);top+=h;}});
  const minX=Math.min(...placed.map(p=>p.x))-115,minY=Math.min(...placed.map(p=>p.y))-40;
  const width=Math.max(...placed.map(p=>p.x))-minX+115,heightPx=Math.max(...placed.map(p=>p.y))-minY+40;
  canvas.style.width=width+"px";canvas.style.height=heightPx+"px";canvas.style.transform="scale("+zoom+")";
  canvas.parentElement.style.width=width*zoom+"px";canvas.parentElement.style.height=heightPx*zoom+"px";
  branches.setAttribute("viewBox","0 0 "+width+" "+heightPx);
  for(const [a,b,d] of edges){
    const x=a.x-minX+d*76,x2=b.x-minX-d*76,y=a.y-minY,y2=b.y-minY;
    const path=document.createElementNS("http://www.w3.org/2000/svg","path");
    path.setAttribute("d",`M${x} ${y} C${(x+x2)/2} ${y},${(x+x2)/2} ${y2},${x2} ${y2}`);
    path.setAttribute("stroke",b.color);path.setAttribute("stroke-width",Math.max(1,5-b.level));branches.append(path);
  }
  for(const p of placed){
    const el=element("button",p.title);el.type="button";el.title=p.title;el.className="topic level-"+Math.min(3,p.level);
    el.style.cssText=`left:${p.x-minX}px;top:${p.y-minY}px;--branch:${p.color}`;
    el.dataset.key=p.id;
    if(p.count!==undefined)el.append(element("small"," "+p.count+" 题"));
    if(p.level)el.onclick=()=>choose(p.level===2?nodes.flatMap(n=>n.children).find(n=>n.id===p.id):p);
    if(p.id===selected?.id)el.classList.add("active");
    canvas.append(el);
    if(p.id===focus)requestAnimationFrame(()=>{mapView.scrollTo({left:(p.x-minX)*zoom-mapView.clientWidth/2,top:(p.y-minY)*zoom-mapView.clientHeight/2})});
  }
}
async function searchMap(){
  const query=$("map-search").value.trim(),results=$("map-results");results.replaceChildren();
  if(!query)return;
  const normalize = name => name.normalize("NFKC").toLowerCase().replace(/\s+/g, "");
  const word = normalize(query);
  await Promise.all(courses.map(outline));
  if(query!==$("map-search").value.trim())return;
  for(const group of nodes)for(const node of group.children){
    const rows=await outline(node.course);
    const names = [node.title, node.course.title, ...(node.course.searchNames || [])];
    const hits = names.some(name => normalize(name).includes(word)) ? [{title:node.title}] : [];
    hits.push(...rows.filter(r => normalize(r.title).includes(word)));
    for(const hit of hits){
      results.append(button(hit.id ? node.title+" · "+hit.title : node.title,async()=>{
        expanded.add(group.id);await prepare(node);let target=node;
        if(hit.id){
          const find=n=>n.key===hit.id?n:(n.children??[]).map(find).find(Boolean);
          target=find(node);for(let p=target.parent;p;p=p.parent)expanded.add(p.id);
        }
        results.replaceChildren();await choose(target,false);
      }));
    }
  }
  if(!results.childElementCount)results.textContent="没有找到匹配的课程或知识点。";
}
async function showMap(catalog){
  courses=catalog;
  const groups=[...new Set(catalog.map(c=>c.discipline))];
  nodes=groups.map((name,i)=>({id:"group/"+name,title:name,level:1,color:colors[i%colors.length],children:catalog.filter(c=>c.discipline===name).map(c=>courseNode(c,colors[i%colors.length]))}));
  $("map").hidden=false;document.querySelector(".intro").hidden=true;
  if (mapView.clientWidth < 620) zoom = Math.max(.54, mapView.clientWidth / 624);
  $("map-summary").textContent=groups.length+" 个学科 · "+catalog.length+" 门课程 · 大纲来自仓库讲义";
  $("search-form").onsubmit=e=>{e.preventDefault();searchMap()};
  for(const [id,step] of [["zoom-in",0.15],["zoom-out",-0.15]])$(id).onclick=()=>{zoom=Math.max(.4,Math.min(1.9,zoom+step));layout(selected?.id??"root")};
  $("center").onclick=()=>layout("root");
  let initialDistance=0,initialZoom=1;
  mapView.addEventListener("touchstart",e=>{
    if(e.touches.length===2){
      const [a,b]=e.touches;initialDistance=Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);initialZoom=zoom;
    }
  },{passive:true});
  mapView.addEventListener("touchmove",e=>{
    if(e.touches.length===2 && initialDistance){
      e.preventDefault();const [a,b]=e.touches;
      zoom=Math.max(.4,Math.min(1.9,initialZoom*Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)/initialDistance));
      layout();
    }
  },{passive:false});
  let drag;
  mapView.onpointerdown=e=>{if(e.pointerType==="mouse"&&!e.target.closest("button")){drag=[e.clientX,e.clientY,mapView.scrollLeft,mapView.scrollTop];mapView.setPointerCapture(e.pointerId)}};
  mapView.onpointermove=e=>{if(drag)mapView.scrollTo(drag[2]+drag[0]-e.clientX,drag[3]+drag[1]-e.clientY)};
  mapView.onpointerup=mapView.onpointercancel=()=>{drag=null};
  layout("root");
}
