'use client';
import { useEffect, useRef, useState, useMemo } from 'react';
import { Maximize2, Minus, Plus, RotateCw, Pause, Play } from 'lucide-react';
import type { KGObject } from '../lib/validate';
export const colors:Record<string,string>={Grade:'#708397',Volume:'#708397',Edition:'#708397',Textbook:'#708397',Unit:'#5ce3c5',Section:'#66a6ff',KnowledgePoint:'#49dbdb',Concept:'#5ce3c5',TeachingObjective:'#b39bff',CoreCompetency:'#f0c47c',StandardClause:'#ed96a9',TeachingFocus:'#ff9f79',Skill:'#f4d37b'};
export const labels:Record<string,string>={Grade:'年级',Volume:'册次',Edition:'教材版本',Textbook:'教材册',Unit:'单元',Section:'章节课题',KnowledgePoint:'知识点',Concept:'规范概念',TeachingObjective:'教学目标',CoreCompetency:'核心素养',StandardClause:'课标条目',TeachingFocus:'学习重点',Skill:'技能'};
type Props={nodes:KGObject[];edges:KGObject[];layoutNodes?:KGObject[];layoutEdges?:KGObject[];selected:string|null;onSelect:(id:string)=>void;layout:string;showLabels:boolean;showInferred:boolean};
export default function GraphCanvas({nodes,edges,layoutNodes=nodes,layoutEdges=edges,selected,onSelect,layout,showLabels,showInferred}:Props){
 const canvas=useRef<HTMLCanvasElement>(null),hits=useRef<any[]>([]),camera=useRef({zoom:1,rx:-.12,ry:.14,x:0,y:0}),drag=useRef<any>(null);
 const [spinning,setSpinning]=useState(false),[zoom,setZoom]=useState(100);
 const prepared=useMemo(()=>{
  const sections=layoutNodes.filter(n=>n.type==='Section'),secMap=new Map(sections.map((s,i)=>[s.id,i]));
  const parents=new Map<string,string>();for(const e of layoutEdges)if(['HAS_SECTION','HAS_SUBSECTION','HAS_POINT','HAS_SUBPOINT','HAS_OBJECTIVE','HAS_FOCUS','REQUIRES_SKILL','MAPS_TO'].includes(e.type)&&!parents.has(e.target))parents.set(e.target,e.source);
  const sectionIndices=new Map<string,number>(),ordinals=new Map<string,number>(),totals:Record<string,number>={};
  for(const n of layoutNodes){let id=n.id,depth=0;while(!secMap.has(id)&&parents.has(id)&&depth++<8)id=parents.get(id)!;sectionIndices.set(n.id,secMap.get(id)||0);ordinals.set(n.id,totals[n.type]||0);totals[n.type]=(totals[n.type]||0)+1;}
  return {sections,sectionIndices,ordinals,totals};
 },[layoutNodes,layoutEdges]);
 const current=useRef({nodes,edges,selected,onSelect,layout,showLabels,showInferred,spinning,prepared});current.current={nodes,edges,selected,onSelect,layout,showLabels,showInferred,spinning,prepared};
 useEffect(()=>{
  const c=canvas.current!;let raf:number,w=1,h=1;const ctx=c.getContext('2d')!;
  const stopScroll=(e:WheelEvent)=>e.preventDefault();c.addEventListener('wheel',stopScroll,{passive:false});
  const resize=new ResizeObserver(()=>{w=c.clientWidth;h=c.clientHeight;const d=Math.min(devicePixelRatio,2);c.width=w*d;c.height=h*d;ctx.setTransform(d,0,0,d,0,0);});resize.observe(c);
  function frame(){
   const a=current.current,cam=camera.current;if(a.spinning&&!drag.current)cam.ry+=.0012;
   ctx.clearRect(0,0,w,h);const grid=38;ctx.strokeStyle='rgba(113,165,188,.055)';ctx.lineWidth=1;
   for(let x=w/2%grid;x<w;x+=grid){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();}for(let y=h/2%grid;y<h;y+=grid){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}
   const sections=a.prepared.sections;const all=a.nodes.filter(n=>!['Grade','Volume','Edition','Textbook'].includes(n.type));
   const parent=(id:string)=>a.prepared.sectionIndices.get(id)||0;
   const points=new Map<string,any>();
   const spread=Math.min(w/690,h/600,.95);const scale=spread*cam.zoom;
   for(const n of all){let x=0,y=0,z=0;const i=a.prepared.ordinals.get(n.id)||0,total=a.prepared.totals[n.type]||1;const si=parent(n.id),angle=si/Math.max(sections.length,1)*Math.PI*2-Math.PI/2;
    if(a.layout==='tree'){
     const lane:Record<string,number>={Unit:-235,Section:-145,KnowledgePoint:-20,Concept:120,TeachingObjective:155,CoreCompetency:280,StandardClause:285,TeachingFocus:200,Skill:260};x=lane[n.type]||0;
     if(n.type==='Unit')y=(i-(total-1)/2)*Math.min(95,440/Math.max(1,total-1));
     if(n.type==='Section')y=(i-(total-1)/2)*Math.min(62,440/Math.max(1,total-1));
     else if(n.type==='KnowledgePoint'||n.type==='Concept')y=(i-(total-1)/2)*Math.min(21,440/Math.max(1,total-1));
     else if(n.type==='TeachingObjective') {y=(i-(total-1)/2)*Math.min(22,440/Math.max(1,total-1));x=210;}
     else if(n.type==='CoreCompetency')y=(i-5)*42;else if(n.type==='TeachingFocus'||n.type==='Skill'||n.type==='StandardClause')y=(i-(total-1)/2)*Math.min(24,440/Math.max(1,total-1));
    }else{
     if(n.type==='Unit'){x=total>1?Math.cos(i/total*Math.PI*2)*70:0;y=total>1?Math.sin(i/total*Math.PI*2)*70:0;z=45;}
     if(n.type==='Section'){x=Math.cos(angle)*145;y=Math.sin(angle)*145;z=40;}
     if(n.type==='KnowledgePoint'){const sub=n.properties?.level===2;const offset=(i%3-1)*.16;x=Math.cos(angle+offset)*(sub?228:195);y=Math.sin(angle+offset)*(sub?228:195);z=sub?20:55;}
     if(n.type==='Concept'){x=Math.cos(angle+(i%3-1)*.15)*300;y=Math.sin(angle+(i%3-1)*.15)*300;z=-45;}
     if(n.type==='TeachingObjective'){const offset=(i%3-1)*.16;x=Math.cos(angle+offset)*250;y=Math.sin(angle+offset)*250;z=150;}
     if(['TeachingFocus','Skill','StandardClause'].includes(n.type)){const radius=n.type==='TeachingFocus'?280:n.type==='Skill'?320:365;x=Math.cos(angle+(i%3)*.12)*radius;y=Math.sin(angle+(i%3)*.12)*radius;z=n.type==='StandardClause'?-140:100;}
     if(n.type==='CoreCompetency'){x=Math.cos(i/11*Math.PI*2)*350;y=Math.sin(i/11*Math.PI*2)*350;z=-100;}
     const nx=x*Math.cos(cam.ry)+z*Math.sin(cam.ry),nz=-x*Math.sin(cam.ry)+z*Math.cos(cam.ry);const ny=y*Math.cos(cam.rx)-nz*Math.sin(cam.rx);x=nx;y=ny;z=y*Math.sin(cam.rx)+nz*Math.cos(cam.rx);
    }
    const perspective=a.layout==='tree'?1:850/(850+z);const px=w/2+(x*perspective)*scale+cam.x,py=h/2+20+(y*perspective)*scale+cam.y;
    points.set(n.id,{n,x:px,y:py,r:((n.type==='Unit'?12:n.type==='Section'?7:n.type==='CoreCompetency'?6:n.type==='KnowledgePoint'?4.5:4)*Math.max(.65,scale))});
   }
   const neighbors=new Set([a.selected]);for(const e of a.edges)if(e.source===a.selected||e.target===a.selected){neighbors.add(e.source);neighbors.add(e.target);}
   const visibleEdges=a.edges.filter(e=>a.showInferred||e.origin!=='model_inferred');
   for(const e of visibleEdges){const p=points.get(e.source),q=points.get(e.target);if(!p||!q)continue;const active=e.source===a.selected||e.target===a.selected;ctx.beginPath();ctx.setLineDash(e.origin==='model_inferred'?[3,4]:[]);ctx.lineWidth=active?1.6:.65;ctx.strokeStyle=active?(colors[q.n.type]+'bc'):(a.selected?'rgba(91,142,166,.14)':'rgba(92,186,195,.20)');ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.stroke();if(active){const dx=q.x-p.x,dy=q.y-p.y,ang=Math.atan2(dy,dx);const ex=q.x-Math.cos(ang)*(q.r+4),ey=q.y-Math.sin(ang)*(q.r+4);ctx.beginPath();ctx.moveTo(ex,ey);ctx.lineTo(ex-Math.cos(ang-.4)*7,ey-Math.sin(ang-.4)*7);ctx.lineTo(ex-Math.cos(ang+.4)*7,ey-Math.sin(ang+.4)*7);ctx.fillStyle=colors[q.n.type];ctx.fill();}}
   ctx.setLineDash([]);hits.current=[...points.values()];
   for(const p of points.values()){
    const color=colors[p.n.type]||'#5ce3c5',active=a.selected===p.n.id,near=neighbors.has(p.n.id);ctx.globalAlpha=(a.selected&&!near)?0.6:1;
    ctx.shadowBlur=active?25:p.n.type==='Unit'?25:8;ctx.shadowColor=color;ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();ctx.shadowBlur=0;
    if(active){ctx.beginPath();ctx.arc(p.x,p.y,p.r+6,0,Math.PI*2);ctx.strokeStyle=color;ctx.lineWidth=1;ctx.stroke();}
    if(showLabels||active||(p.n.type==='Section'&&(sections.length<=12||(near&&a.nodes.find(n=>n.id===a.selected)?.type!=='Unit')))||(p.n.type==='Unit'&&(a.prepared.totals.Unit<=3||active))||(p.n.type==='CoreCompetency'&&(!a.selected||near))){
     const name=p.n.name||p.n.id,txt=name.length>17&&!active?name.slice(0,17)+'…':name;ctx.font=`${active?600:400} ${active?14:12}px system-ui, sans-serif`;const tw=ctx.measureText(txt).width;ctx.fillStyle='rgba(10,24,33,.85)';ctx.fillRect(p.x-tw/2-4,p.y+p.r+5,tw+8,19);ctx.fillStyle=active?'#effff9':p.n.type==='CoreCompetency'?'#c9b38b':'#a4b8c5';ctx.textAlign='center';ctx.fillText(txt,p.x,p.y+p.r+19);
    }
   }
   ctx.globalAlpha=1;raf=requestAnimationFrame(frame);
  }frame();return()=>{cancelAnimationFrame(raf);resize.disconnect();c.removeEventListener('wheel',stopScroll);};
 },[showLabels]);
 const changeZoom=(factor:number)=>{camera.current.zoom=Math.max(.4,Math.min(2.5,camera.current.zoom*factor));setZoom(Math.round(camera.current.zoom*100));};
 return <div className="graph-stage"><canvas ref={canvas} aria-label="可拖动和缩放的数学知识图谱，节点也可通过左侧目录和搜索选择" onPointerDown={e=>{drag.current={x:e.clientX,y:e.clientY,moved:false};e.currentTarget.setPointerCapture(e.pointerId);}} onPointerMove={e=>{if(!drag.current)return;const d=drag.current,dx=e.clientX-d.x,dy=e.clientY-d.y;if(Math.abs(dx)+Math.abs(dy)>2)d.moved=true;if(layout==='tree'||e.shiftKey){camera.current.x+=dx;camera.current.y+=dy;}else{camera.current.ry+=dx*.005;camera.current.rx+=dy*.004;}d.x=e.clientX;d.y=e.clientY;}} onPointerUp={e=>{if(drag.current&&!drag.current.moved){const rect=e.currentTarget.getBoundingClientRect();const x=e.clientX-rect.left,y=e.clientY-rect.top;const hit=[...hits.current].reverse().find(p=>Math.hypot(x-p.x,y-p.y)<p.r+10);if(hit)onSelect(hit.n.id);}drag.current=null;}} onWheel={e=>changeZoom(e.deltaY>0?.94:1.06)}/>
  {!nodes.some(n=>n.type==='KnowledgePoint')&&<div className="empty-graph"><BookIcon/><h3>这册图谱还在等待构建</h3><p>教学资源已登记。核验目录后，可从这里开始添加单元与知识点。</p></div>}
  <div className="canvas-guide">{layout==='tree'?'拖动平移':'拖动旋转 · Shift 拖动平移'}<span>滚轮缩放 · 点击查看联系</span></div>
  <div className="canvas-controls"><button title="缩小" onClick={()=>changeZoom(.85)}><Minus size={16}/></button><span>{zoom}%</span><button title="放大" onClick={()=>changeZoom(1.15)}><Plus size={16}/></button><i/><button title="适应画布" onClick={()=>{camera.current={zoom:1,rx:-.12,ry:.14,x:0,y:0};setZoom(100);}}><Maximize2 size={16}/></button><button title={spinning?'暂停旋转':'自动旋转'} onClick={()=>setSpinning(!spinning)}>{spinning?<Pause size={16}/>:<Play size={16}/>}</button></div>
 </div>;
}
function BookIcon(){return <RotateCw size={32}/>;}
