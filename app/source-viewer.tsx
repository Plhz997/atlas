'use client';
import {useEffect,useState} from 'react';
import {BookOpen,FileText,ExternalLink} from 'lucide-react';
export default function SourceViewer({id}:{id:string}){
 const [doc,setDoc]=useState<any>(null),[page,setPage]=useState(1),[error,setError]=useState('');
 useEffect(()=>{if(!/^source-[a-f0-9]+$/.test(id)){setError('来源标识无效');return;}const n=Number(new URLSearchParams(location.hash.slice(1)).get('page'));if(n>0&&Number.isInteger(n))setPage(n);fetch('/data/source-text/'+id+'.json').then(async r=>{if(!r.ok)throw Error('来源文本暂不可用');setDoc(await r.json());}).catch(e=>setError(e.message));},[id]);
 const current=doc?.pages.find((p:any)=>p.number===page);
 return <div className="atlas source-page"><header><a href="/"><BookOpen size={22}/>数知 ATLAS</a><span>来源证据 · 逐页文本</span></header><main><div className="eyebrow">SOURCE DOCUMENT</div><h1>{doc?.title||'正在加载来源资料'}</h1><p className="source-meta">{doc?.folder} {doc&&'· 共 '+doc.pages.length+' 页'}</p><div className="notice"><FileText size={19}/>{doc?.notice||'这里显示来源 PDF 提取的逐页文字，公式、图形与排版需对照原文件核查。'}</div>{error?<p role="alert">{error}</p>:doc&&<><div className="source-page-controls"><label>PDF 物理页码<select value={page} onChange={e=>{setPage(Number(e.target.value));history.replaceState(null,'','#page='+e.target.value);}}>{doc.pages.map((p:any)=><option key={p.number} value={p.number}>第 {p.number} 页</option>)}</select></label><span>{current?'与证据记录的物理页码对应':'该页码超出来源范围，请选择有效页面。'}</span></div><pre className="source-page-text">{current?.text||'此页无可提取文字，需查看本地原始 PDF。'}</pre><footer><span>原文件：{doc.folder}/{doc.title}</span><code>SHA256 {doc.sha256}</code></footer></>}</main></div>;
}
