import {validateWorkspace,type Workspace} from './validate';
import legacy from '../data/legacy-manifest.json';
// Canonical signatures distinguish generated scaffolding from actual user edits.
function signature(value:any):string{
 const canonical=(x:any):any=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x;
 const text=JSON.stringify(canonical(value));let hash=2166136261;
 for(let i=0;i<text.length;i++)hash=Math.imul(hash^text.charCodeAt(i),16777619)>>>0;
 return hash.toString(16).padStart(8,'0');
}
function mergeBaseSeed(saved:Workspace|undefined,seed:Workspace):{state:Workspace;notice:string}{
 if(!saved)return {state:seed,notice:''};
 if(saved.seed_version===seed.seed_version){
  if(seed.standard_revision&&saved.standard_revision!==seed.standard_revision){
   const oldIds=new Set(saved.graph.nodes.filter(n=>n.type==='StandardClause').map(n=>n.id));
   const archivedNodes=saved.graph.nodes.filter(n=>oldIds.has(n.id));
   const archivedEdges=saved.graph.edges.filter(e=>e.type==='ALIGNS_STANDARD'||oldIds.has(e.source)||oldIds.has(e.target));
   const targetIds=new Set([...archivedNodes,...archivedEdges].map(x=>x.id));
   const newNodes=seed.graph.nodes.filter(n=>n.type==='StandardClause'),newEdges=seed.graph.edges.filter(e=>e.type==='ALIGNS_STANDARD');
   const newIds=new Set([...newNodes,...newEdges].map(x=>x.id));
   const next:Workspace={...saved,standard_revision:seed.standard_revision,legacy_archive:{...saved.legacy_archive,standard_patch:{nodes:archivedNodes,edges:archivedEdges,evidence:saved.graph.evidence.filter(e=>targetIds.has(e.target_id))}},graph:{...saved.graph,dataset_status:'draft',nodes:[...saved.graph.nodes.filter(n=>!oldIds.has(n.id)),...newNodes],edges:[...saved.graph.edges.filter(e=>!targetIds.has(e.id)),...newEdges],evidence:[...saved.graph.evidence.filter(e=>!targetIds.has(e.target_id)),...seed.graph.evidence.filter(e=>newIds.has(e.target_id))]}};
   const errors=validateWorkspace(next).filter(i=>i.level==='error');
   if(errors.length)return {state:saved,notice:'课标条目更新未通过校验，原工作区已保留：'+errors[0].message};
   return {state:next,notice:'课标条目已细分为内容要求并清理页眉；原条目与关联已保存在升级档案，其他编辑已保留。'};
  }
  return {state:saved,notice:''};
 }
 if(seed.seed_version==='complete-catalog-20261208-v3'){
  if(!legacy.schema_signatures.includes(signature(saved.schema))||!legacy.rules_signatures.includes(signature(saved.rules)))return {state:saved,notice:'当前有自定义 Schema 或关系规则，自动升级未覆盖它们。请导出备份后，在 Schema 管理中核对完整目录的新结构。'};
  const modified:Record<string,any[]>={},removed:Record<string,string[]>={};
  for(const key of ['nodes','edges','sources','evidence'] as const){
   const baseline=(legacy.records as any)[key],existing=new Set(saved.graph[key].map(x=>x.id));
   modified[key]=saved.graph[key].filter(x=>baseline[x.id]!==signature(x));
   // Old pilot workspaces never contained the expanded v2 graph.
   removed[key]=saved.seed_version===legacy.versions[0]?Object.keys(baseline).filter(id=>!existing.has(id)):[];
  }
  const archive={from_seed:saved.seed_version||'pilot-v1',modified,removed,schema:saved.schema,rules:saved.rules,baseline_url:'/data/archive-v2.json'};
  const next:Workspace={...seed,history:saved.history||[],legacy_archive:archive};
  const errors=validateWorkspace(next).filter(x=>x.level==='error');
  if(errors.length)return {state:saved,notice:'完整目录升级校验未通过，原工作区已保留：'+errors[0].message};
  const changes=Object.values(modified).reduce((n,a)=>n+a.length,0);
  return {state:next,notice:'已切换为十二册完整官方目录。旧版生成数据可下载回看；'+(changes?changes+' 项自定义修改已保存在升级档案，可从导出菜单下载。':'原工作区修订记录已保留。')};
 }
 return {state:saved,notice:'工作区版本未自动替换，请先导出备份并核对新版本。'};
}
export function chunkPayload(payload:string,size=100000):string[]{
 const out:string[]=[];let start=0;
 while(start<payload.length){let end=Math.min(start+size,payload.length);const code=payload.charCodeAt(end-1);if(end<payload.length&&code>=0xD800&&code<=0xDBFF)end--;out.push(payload.slice(start,end));start=end;}
 return out;
}

// Prerequisites are additive. A user's existing edge, review status or deletion after
// this revision has been applied is not overwritten on subsequent loads.
export function mergeSeed(saved:Workspace|undefined,seed:Workspace):{state:Workspace;notice:string}{
 const base=mergeBaseSeed(saved,seed),state=base.state;
 if(!seed.prerequisite_revision||state.prerequisite_revision===seed.prerequisite_revision)return base;
 if(state.seed_version!==seed.seed_version)return base;
 const nodeIds=new Set(state.graph.nodes.map(n=>n.id)),edgeIds=new Set(state.graph.edges.map(e=>e.id)),pairs=new Set(state.graph.edges.filter(e=>e.type==='PREREQUISITE_OF').map(e=>e.source+'|'+e.target));
 const candidates=seed.graph.edges.filter(e=>e.type==='PREREQUISITE_OF'),missing=candidates.filter(e=>!edgeIds.has(e.id));
 const duplicates=missing.filter(e=>pairs.has(e.source+'|'+e.target)),absent=missing.filter(e=>!nodeIds.has(e.source)||!nodeIds.has(e.target));
 const additions=missing.filter(e=>nodeIds.has(e.source)&&nodeIds.has(e.target)&&!pairs.has(e.source+'|'+e.target)),addedIds=new Set(additions.map(e=>e.id));
 const evidenceIds=new Set(state.graph.evidence.map(e=>e.id));
 const next:Workspace={...state,prerequisite_revision:seed.prerequisite_revision,graph:{...state.graph,dataset_status:additions.length?'draft':state.graph.dataset_status,edges:[...state.graph.edges,...additions],evidence:[...state.graph.evidence,...seed.graph.evidence.filter(e=>addedIds.has(e.target_id)&&!evidenceIds.has(e.id))]}};
 const errors=validateWorkspace(next).filter(x=>x.level==='error');
 if(errors.length)return {state,notice:[base.notice,'先修候选与当前图谱发生冲突，新增关系未写入，原修改已保留：'+errors[0].message].filter(Boolean).join(' ')};
 return {state:next,notice:[base.notice,`已补入 ${additions.length} 条先修候选，已有编辑与审核状态保留。`+(absent.length?` ${absent.length} 条因端点已删除而跳过。`:'')+(duplicates.length?` ${duplicates.length} 条同向关系已存在，保留原关系。`:'')].filter(Boolean).join(' ')};
}
