export type KGObject = { id:string; type:string; name?:string; description:string; review_status:string; origin:string; evidence_ids:string[]; properties?:Record<string,any>; [key:string]:any };
export type Graph = {schema_version:string; dataset_status:string; nodes:KGObject[]; edges:KGObject[]; sources:any[]; evidence:any[]};
export type Workspace = {graph:Graph; schema:any; rules:any; history:any[];seed_version?:string;legacy_archive?:any;standard_revision?:string;prerequisite_revision?:string};
export type Issue = {level:'error'|'warning'; message:string; id?:string};
// The data contract only uses this bounded subset of JSON Schema 2020-12.
// Unsupported keywords are rejected rather than silently ignored.
const supported = new Set(['$schema','$id','$defs','$ref','title','description','type','const','enum','properties','required','additionalProperties','items','oneOf','minLength','minimum','maximum','uniqueItems','format']);
export function schemaIssues(schema:any):string[] {
 const errors:string[]=[];
 function walk(s:any,path:string,depth=0){
  if(depth>25){errors.push('Schema 嵌套层数过多');return;}
  if(!s||typeof s!=='object'||Array.isArray(s)){errors.push(path+' 必须为 Schema 对象');return;}
  for(const k of Object.keys(s))if(!supported.has(k))errors.push(path+' 暂不支持关键字 '+k);
  if(s.$ref && (!s.$ref.startsWith('#/$defs/') || !schema.$defs?.[s.$ref.slice(8)]))errors.push(path+' 引用不存在或不是本地定义');
  for(const [k,v] of Object.entries(s.properties||{}))walk(v,path+'/'+k,depth+1);
  for(const [k,v] of Object.entries(s.$defs||{}))walk(v,'#/$defs/'+k,depth+1);
  if(s.items)walk(s.items,path+'/items',depth+1);
  if(s.oneOf)for(const v of s.oneOf)walk(v,path+'/oneOf',depth+1);
 }
 walk(schema,'#');
 if(schema?.type!=='object'||!schema?.$defs||!schema?.properties?.nodes||!schema?.properties?.edges)errors.push('必须保留图谱根结构与实体关系定义');
 return [...new Set(errors)].slice(0,20);
}
export function validateValue(value:any,s:any,root:any,path='',depth=0):string[] {
 if(depth>35)return [path+' 结构或引用嵌套过深'];
 if(s.$ref)return validateValue(value,root.$defs[s.$ref.slice(8)],root,path,depth+1);
 if(s.oneOf){
  const typed=value?.type&&s.oneOf.filter((v:any)=>{const d=v.$ref?root.$defs[v.$ref.slice(8)]:v;return d.properties?.type?.const===value.type;});
  if(typed?.length===1)return validateValue(value,typed[0],root,path,depth+1);
  const matches=s.oneOf.filter((v:any)=>validateValue(value,v,root,path,depth+1).length===0);return matches.length===1?[]:[path+' 不符合任何唯一实体或关系定义'];
 }
 const e:string[]=[];const add=(m:string)=>e.push((path||'根对象')+' '+m);
 if('const'in s&&value!==s.const)add('必须为 '+s.const);
 if(s.enum&&!s.enum.includes(value))add('不在允许值内');
 if(s.type){const types=Array.isArray(s.type)?s.type:[s.type];const valid=types.some((t:string)=>t==='null'?value===null:t==='array'?Array.isArray(value):t==='integer'?Number.isInteger(value):t==='object'?value!==null&&typeof value==='object'&&!Array.isArray(value):typeof value===t);if(!valid){add('字段类型错误');return e;}}
 if(typeof value==='string'){if(s.minLength&&value.length<s.minLength)add('不能为空');if(s.format==='date-time'&&(!/^\d{4}-\d\d-\d\dT.*(?:Z|[+-]\d\d:\d\d)$/.test(value)||Number.isNaN(Date.parse(value))))add('需要含时区的 ISO 时间');}
 if(typeof value==='number'){if(s.minimum!==undefined&&value<s.minimum)add('低于最小值');if(s.maximum!==undefined&&value>s.maximum)add('超过最大值');}
 if(Array.isArray(value)){if(s.uniqueItems&&new Set(value.map(x=>JSON.stringify(x))).size!==value.length)add('含重复值');value.forEach((x,i)=>{if(s.items)e.push(...validateValue(x,s.items,root,path+'/'+i,depth+1));});}
 if(value&&typeof value==='object'&&!Array.isArray(value)){
  for(const k of s.required||[])if(!(k in value))add('缺少 '+k);
  for(const [k,v]of Object.entries(value)){if(s.properties?.[k])e.push(...validateValue(v,s.properties[k],root,path+'/'+k,depth+1));else if(s.additionalProperties===false)add('不允许属性 '+k);}
 }
 return e.slice(0,30);
}
export function validateWorkspace(state:Workspace,publish=false):Issue[]{
 const out:Issue[]=[];const hard=(message:string,id?:string)=>out.push({level:'error',message,id});const warn=(message:string,id?:string)=>out.push({level:publish?'error':'warning',message,id});
 const se=schemaIssues(state.schema);if(se.length)return se.map(message=>({level:'error',message}));
 const g=state.graph;const structural=validateValue(g,state.schema,state.schema);if(structural.length)return structural.map(message=>({level:'error',message}));
 const ns=new Map(g.nodes.map(n=>[n.id,n]));const es=new Map(g.edges.map(n=>[n.id,n]));
 const incoming=new Map<string,Map<string,KGObject[]>>(),outgoing=new Map<string,Map<string,KGObject[]>>();
 for(const e of g.edges){for(const [map,key]of [[incoming,e.target],[outgoing,e.source]] as const){if(!map.has(key))map.set(key,new Map());const types=map.get(key)!;if(!types.has(e.type))types.set(e.type,[]);types.get(e.type)!.push(e);}}
 const ins=(id:string,type:string)=>incoming.get(id)?.get(type)||[];const outs=(id:string,type:string)=>outgoing.get(id)?.get(type)||[];
 for(const [label,items] of [['节点',g.nodes],['关系',g.edges],['来源',g.sources],['证据',g.evidence]] as const)if(new Set(items.map(x=>x.id)).size!==items.length)hard(label+' ID 重复');
 for(const id of es.keys())if(ns.has(id))hard('节点与关系 ID 冲突',id);
 const sources=new Map(g.sources.map(n=>[n.id,n]));const evs=new Map(g.evidence.map(n=>[n.id,n]));
 const prerequisitePairs=new Set<string>();
 for(const e of g.edges){if(e.type==='PREREQUISITE_OF'){const pair=e.source+'|'+e.target;if(prerequisitePairs.has(pair))hard('先修关系的同向端点重复',e.id);prerequisitePairs.add(pair);}
  const a=ns.get(e.source),b=ns.get(e.target),r=state.rules.relations.find((r:any)=>r.type===e.type);if(!a||!b)hard('关系端点不存在',e.id);else if(!r||!r.source_types.includes(a.type)||!r.target_types.includes(b.type))hard('关系端点类型不合法',e.id);
  if(e.source===e.target)hard('不允许自环',e.id);
  if(e.type==='PREREQUISITE_OF'?!e.strength:e.strength!==null)hard('前置关系强度字段不合法',e.id);
  if(e.type==='HAS_POINT'&&b?.properties?.level!==1)hard('章节只能直接连接一级知识点',e.id);
  if(e.type==='HAS_SUBPOINT'&&(a?.properties?.level!==1||b?.properties?.level!==2))hard('知识点细分必须从一级指向二级',e.id);
 }
 const parentTypes:Record<string,string>={Volume:'HAS_VOLUME',Textbook:'HAS_TEXTBOOK',Unit:'HAS_UNIT',Section:'HAS_SECTION'};
 for(const n of g.nodes){
  const p=n.properties||{};const pt=parentTypes[n.type]||(n.type==='KnowledgePoint'?(p.level===1?'HAS_POINT':'HAS_SUBPOINT'):null);
  if(pt){const parents=n.type==='Section'?[...ins(n.id,pt),...ins(n.id,'HAS_SUBSECTION')]:ins(n.id,pt);if(parents.length>1)hard('教材对象存在多个父节点',n.id);else if(!parents.length)warn('尚未指定教材父节点',n.id);}
  if(n.type==='Textbook'&&outs(n.id,'USES_EDITION').length!==1)warn('教材册需要一个教材版本',n.id);
  if(n.type==='Grade'&&p.stage!==(p.grade_no<=2?'1-2':p.grade_no<=4?'3-4':'5-6'))hard('年级与学段不匹配',n.id);
  if(p.page_start!=null&&p.page_end!=null&&p.page_start>p.page_end)hard('起始页不能大于结束页',n.id);
  if(n.type==='KnowledgePoint'&&!outs(n.id,'MAPS_TO').length)warn('知识点尚未映射规范概念',n.id);
  if(n.type==='TeachingObjective'&&!ins(n.id,'HAS_OBJECTIVE').length)warn('教学目标缺少教材语境',n.id);
  if(n.type==='CoreCompetency'&&!state.rules.competency_vocabulary.includes(n.name))hard('素养名称不在小学词表内',n.id);
  if(n.type==='Edition'&&p.edition_status!=='verified')warn('教材版本尚未核验',n.id);
  if(n.type==='Textbook'&&p.catalog_status!=='verified')warn('教材目录尚未核验',n.id);
 }
 const sibling=new Set();for(const e of g.edges){const n=ns.get(e.target);if(['HAS_VOLUME','HAS_UNIT','HAS_SECTION','HAS_SUBSECTION'].includes(e.type)){const v=e.type==='HAS_VOLUME'?n?.properties?.term:n?.properties?.sequence;const key=e.type+e.source+v;if(sibling.has(key))hard('同一父对象下册次或顺序重复',e.target);sibling.add(key);}}
 for(const type of ['HAS_SUBCONCEPT','PREREQUISITE_OF','HAS_SUBPOINT','HAS_SUBSECTION']){
  const adj=new Map<string,string[]>();for(const e of g.edges.filter(e=>e.type===type))adj.set(e.source,[...(adj.get(e.source)||[]),e.target]);
  const done=new Set<string>(),active=new Set<string>();const visit=(id:string):boolean=>{if(active.has(id))return true;if(done.has(id))return false;active.add(id);for(const b of adj.get(id)||[])if(visit(b))return true;active.delete(id);done.add(id);return false;};if([...adj.keys()].some(visit))hard(type+' 存在有向环');
 }
 for(const ev of g.evidence){const o=(ev.target_kind==='node'?ns:es).get(ev.target_id);if(!sources.has(ev.source_id)||!o)hard('证据指向不存在的来源或对象',ev.id);else if(!o.evidence_ids.includes(ev.id))hard('证据双向引用不一致',ev.id);else if(ev.field_path&&ev.field_path.split('/').slice(1).reduce((o:any,k:string)=>o?.[k],o)===undefined)hard('证据字段定位不存在',ev.id);}
 for(const o of [...g.nodes,...g.edges]){
  for(const id of o.evidence_ids)if(!evs.has(id)||evs.get(id).target_id!==o.id)hard('对象证据引用不一致',o.id);
  if(o.review_status!=='approved')warn('尚未审核通过',o.id);
  if(o.review_status==='approved'&&!o.reviewer)hard('通过审核必须记录审核人',o.id);
  const semantic=['KnowledgePoint','Concept','TeachingObjective','CoreCompetency','StandardClause','TeachingFocus','Skill','DEVELOPS_COMPETENCY','HAS_FOCUS','REQUIRES_SKILL','FOCUS_DEVELOPS','PREREQUISITE_OF','ALIGNS_STANDARD','RELATES_COMPETENCY'].includes(o.type);
  if(semantic&&!o.evidence_ids.length)warn('缺少内容证据',o.id);
  if(o.origin==='model_inferred'&&es.has(o.id)&&!o.rationale)warn('推断关系缺少关联理由',o.id);
  if(['CoreCompetency','StandardClause'].includes(o.type)&&!o.evidence_ids.some(id=>{const ev=evs.get(id);const s=sources.get(ev?.source_id);return s?.document_type==='curriculum_standard'&&s.authority_status==='verified';}))warn('缺少已核验课标依据',o.id);
  if(['Unit','Section'].includes(o.type)&&!o.evidence_ids.some(id=>{const ev=evs.get(id);const s=sources.get(ev?.source_id);return ['textbook','platform_directory'].includes(s?.document_type)&&s.version_verified;}))warn('目录信息待教材原书核验',o.id);
 }
 return out;
}
