import { env } from 'cloudflare:workers';
import { getChatGPTUser } from '../../chatgpt-auth';
import seed from '../../../data/seed.json';
import { validateWorkspace } from '../../../lib/validate';
import {mergeSeed,chunkPayload} from '../../../lib/upgrade';
import type {Workspace} from '../../../lib/validate';
export const dynamic='force-dynamic';
const json=(v:any,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store'}});
export async function GET(){
 const user=await getChatGPTUser();if(!user)return json({error:'请使用 ChatGPT 登录后保存工作区'},401);
 if(!env.DB)return json({error:'存储服务暂不可用'},503);
 const row=await env.DB.prepare('SELECT payload,revision FROM workspaces WHERE user_id=?').bind(user.userId).first<{payload:string;revision:number}>();
 let saved:Workspace|undefined;
 if(row){
  const manifest=JSON.parse(row.payload);
  if(manifest.storage_kind==='chunks-v1'){
   const chunks=await env.DB.prepare('SELECT payload FROM workspace_chunks WHERE user_id=? AND snapshot_key=? ORDER BY chunk_index').bind(user.userId,manifest.snapshot_key).all<{payload:string}>();
   if(chunks.results.length!==manifest.count)return json({error:'工作区数据不完整，请稍后重试；已有数据未被覆盖。'},503);
   saved=JSON.parse(chunks.results.map(c=>c.payload).join(''));
  }else saved=manifest;
 }
 const upgraded=mergeSeed(saved,seed as Workspace);
 return json({state:upgraded.state,notice:upgraded.notice,revision:row?.revision||0,user:user.displayName});
}
export async function PUT(request:Request){
 const user=await getChatGPTUser();if(!user)return json({error:'请先登录，修改尚未保存'},401);
 if(!env.DB)return json({error:'存储服务暂不可用，修改尚未保存'},503);
 const raw=await request.text();if(raw.length>20000000)return json({error:'数据超过工作区大小限制'},413);
 try{
  const body=JSON.parse(raw);if(!Number.isInteger(body.baseRevision)||body.baseRevision<0)return json({error:'修订号无效'},400);
  let state=body.state;if(!state?.graph||!state.schema||!Array.isArray(state.rules?.relations)||!Array.isArray(state.rules?.competency_vocabulary))return json({error:'工作区结构不完整'},400);
  if(state.graph.nodes.length>20000||state.graph.edges.length>60000)return json({error:'超出图谱规模限制'},400);
  state=mergeSeed(state,seed as Workspace).state;
  const now=new Date().toISOString();
  for(const o of [...state.graph.nodes,...state.graph.edges])if(o.review_status==='approved'&&!o.reviewer)o.reviewer=user.displayName;
  const errors=validateWorkspace(state,state.graph.dataset_status==='published').filter(e=>e.level==='error');if(errors.length)return json({error:errors[0].message,issues:errors.slice(0,30)},422);
  state.history=[{at:now,actor:user.displayName,action:String(body.action||'更新工作区').slice(0,120),revision:body.baseRevision+1},...(Array.isArray(state.history)?state.history:[])].slice(0,100);
  const payload=JSON.stringify(state),chunks=chunkPayload(payload),key=crypto.randomUUID();
  const manifest=JSON.stringify({storage_kind:'chunks-v1',snapshot_key:key,count:chunks.length});
  const first=body.baseRevision===0
   ?env.DB.prepare('INSERT INTO workspaces (user_id,payload,revision,updated_at) VALUES (?,?,1,?) ON CONFLICT(user_id) DO NOTHING').bind(user.userId,manifest,now)
   :env.DB.prepare('UPDATE workspaces SET payload=?,revision=revision+1,updated_at=? WHERE user_id=? AND revision=?').bind(manifest,now,user.userId,body.baseRevision);
  // D1 batch is transactional. All chunk writes are conditional on the successful
  // revision swap, so a stale writer cannot insert or remove another snapshot.
  const statements=[first,...chunks.map((chunk,i)=>env.DB!.prepare('INSERT INTO workspace_chunks (user_id,snapshot_key,chunk_index,payload) SELECT ?,?,?,? WHERE EXISTS (SELECT 1 FROM workspaces WHERE user_id=? AND payload=?)').bind(user.userId,key,i,chunk,user.userId,manifest)),env.DB.prepare('DELETE FROM workspace_chunks WHERE user_id=? AND snapshot_key<>? AND EXISTS (SELECT 1 FROM workspaces WHERE user_id=? AND payload=?)').bind(user.userId,key,user.userId,manifest)];
  const result=await env.DB.batch(statements);
  if(!result[0].meta.changes)return json({error:'工作区已在其他页面更新，请刷新后重试；当前修改可先导出备份。'},409);
  return json({state,revision:body.baseRevision+1,user:user.displayName});
 }catch{return json({error:'数据格式无效，未写入工作区'},400);}
}
