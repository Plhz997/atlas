import type {Graph,KGObject} from './validate';
export type ConceptContext={bookId:string;bookName:string;sectionId:string;sectionName:string;pointId:string;pointName:string;pointLevel:number;edition:string};
// Resolve context through the structural graph, never through prerequisites: cross-book
// prerequisite links must not change which book owns a concept.
export function prerequisiteIndex(graph:Graph){
 const nodes=new Map(graph.nodes.map(n=>[n.id,n])),out=new Map<string,KGObject[]>(),incoming=new Map<string,KGObject[]>(),parent=new Map<string,string>();
 for(const e of graph.edges){if(!out.has(e.source))out.set(e.source,[]);out.get(e.source)!.push(e);if(!incoming.has(e.target))incoming.set(e.target,[]);incoming.get(e.target)!.push(e);if(['HAS_VOLUME','HAS_TEXTBOOK','HAS_UNIT','HAS_SECTION','HAS_SUBSECTION','HAS_POINT','HAS_SUBPOINT','MAPS_TO'].includes(e.type)&&!parent.has(e.target))parent.set(e.target,e.source);}
 const context=new Map<string,ConceptContext>();
 for(const n of graph.nodes.filter(n=>n.type==='Concept')){let cur=n.id;const seen=new Set<string>();let point:KGObject|undefined,section:KGObject|undefined,book:KGObject|undefined;
  while(!seen.has(cur)){seen.add(cur);const item=nodes.get(cur);if(item?.type==='KnowledgePoint'&&!point)point=item;if(item?.type==='Section'&&!section)section=item;if(item?.type==='Textbook'){book=item;break;}if(!parent.has(cur))break;cur=parent.get(cur)!;}
  if(book&&section&&point){const edition=nodes.get((out.get(book.id)||[]).find(e=>e.type==='USES_EDITION')?.target||'')?.properties?.edition_label||'';context.set(n.id,{bookId:book.id,bookName:book.name||'',sectionId:section.id,sectionName:section.name||'',pointId:point.id,pointName:point.name||'',pointLevel:point.properties?.level||1,edition});}
 }
 const edges=graph.edges.filter(e=>e.type==='PREREQUISITE_OF'&&e.review_status!=='rejected');
 const before=new Map<string,KGObject[]>(),after=new Map<string,KGObject[]>();
 for(const e of edges){if(!before.has(e.target))before.set(e.target,[]);before.get(e.target)!.push(e);if(!after.has(e.source))after.set(e.source,[]);after.get(e.source)!.push(e);}
 function concepts(id:string|null):string[]{
  if(!id)return[];const n=nodes.get(id);if(n?.type==='Concept')return[id];
  if(n?.type==='KnowledgePoint')return(out.get(id)||[]).filter(e=>e.type==='MAPS_TO').map(e=>e.target);
  if(n?.type==='Section'){const ids=new Set<string>(),queue=[id];while(queue.length){const cur=queue.shift()!;for(const e of out.get(cur)||[]){if(['HAS_SUBSECTION','HAS_POINT','HAS_SUBPOINT'].includes(e.type))queue.push(e.target);if(e.type==='MAPS_TO')ids.add(e.target);}}return[...ids];}
  return[];
 }
 function closure(ids:string[],direction:'before'|'after',requiredOnly=false){const seen=new Set(ids),queue=[...ids],map=direction==='before'?before:after;while(queue.length){const id=queue.shift()!;for(const e of map.get(id)||[]){if(requiredOnly&&e.strength!=='required')continue;const next=direction==='before'?e.source:e.target;if(!seen.has(next)){seen.add(next);queue.push(next);}}}return[...seen].filter(id=>!ids.includes(id));}
 return {nodes,out,incoming,parent,context,edges,before,after,concepts,closure};
}
export function prerequisiteNetwork(index:ReturnType<typeof prerequisiteIndex>,baseIds:Set<string>,selected:string|null,requiredOnly=false){
 const roots=index.concepts(selected);const edges=index.edges.filter(e=>!requiredOnly||e.strength==='required');let ids:Set<string>;
 if(roots.length){ids=new Set([...roots,...index.closure(roots,'before',requiredOnly),...index.closure(roots,'after',requiredOnly)]);}
 else {const seeds=new Set([...baseIds].filter(id=>index.nodes.get(id)?.type==='Concept'));ids=new Set<string>();for(const e of edges)if(seeds.has(e.source)||seeds.has(e.target)){ids.add(e.source);ids.add(e.target);}}
 const links=edges.filter(e=>ids.has(e.source)&&ids.has(e.target)),linked=new Set(links.flatMap(e=>[e.source,e.target]));for(const id of roots)linked.add(id);
 const nodes=[...linked].map(id=>{const n=index.nodes.get(id)!,c=index.context.get(id);return {...n,name:c?`${c.bookName} · ${c.sectionName}${c.pointName===c.sectionName?'':' · '+c.pointName}`:n.name};});
 return {nodes,edges:links};
}
