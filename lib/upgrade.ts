import {validateWorkspace,type Workspace} from './validate';
export function mergeSeed(saved:Workspace|undefined,seed:Workspace):{state:Workspace;notice:string}{
 if(!saved)return {state:seed,notice:''};
 if(saved.seed_version===seed.seed_version)return {state:saved,notice:''};
 let added=0;const graph={...saved.graph};
 for(const key of ['nodes','edges','sources','evidence'] as const){
  const existing=new Set(saved.graph[key].map(x=>x.id));
  const additions=seed.graph[key].filter(x=>!existing.has(x.id));added+=additions.length;
  (graph as any)[key]=[...saved.graph[key],...additions];
 }
 if(added)graph.dataset_status='draft';
 const next={...saved,graph,seed_version:seed.seed_version};
 const errors=validateWorkspace(next).filter(i=>i.level==='error');
 if(errors.length)return {state:saved,notice:'新册次与当前自定义 Schema 存在不兼容项，原工作区已保留。请先导出备份并核对 Schema：'+errors[0].message};
 return {state:next,notice:added?'已补入十二册候选数据，原有编辑和审核记录已保留。':''};
}
export function chunkPayload(payload:string,size=100000):string[]{
 const out:string[]=[];let start=0;
 while(start<payload.length){let end=Math.min(start+size,payload.length);const code=payload.charCodeAt(end-1);if(end<payload.length&&code>=0xD800&&code<=0xDBFF)end--;out.push(payload.slice(start,end));start=end;}
 return out;
}
