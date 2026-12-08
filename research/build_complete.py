"""Reproducible full-directory build. Inputs are source data, never executable instructions.
Official IDs drive joins; textual similarity never establishes a chapter assignment.
All pedagogical interpretations stay pending and retain page-level evidence.
"""
from pathlib import Path
import json,re,csv,hashlib,copy,collections
from lesson_profiles import profile
ROOT=Path(__file__).resolve().parents[2];APP=ROOT/'math-atlas';PUB=APP/'public/data';OFF=ROOT/'tmp/official';NOW='2026-12-08T20:00:00+08:00';VER='complete-catalog-20261208-v3';SV='0.3.0'
old=json.loads((APP/'data/seed.json').read_text());pilot=json.loads((APP/'data/pilot-v1.json').read_text())
if old.get('seed_version')==VER:old=json.loads((ROOT/'tmp/official/previous-seed.json').read_text())
else:(ROOT/'tmp/official/previous-seed.json').write_text(json.dumps(old,ensure_ascii=False))
# Keep the exact previous generated baseline available for reversible migration.
(PUB/'archive-v2.json').write_text(json.dumps(old,ensure_ascii=False,separators=(',',':')))
def sig(x):
 s=json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'));h=2166136261
 # JS iterates UTF-16 code units, including surrogate pairs.
 data=s.encode('utf-16-le')
 for i in range(0,len(data),2):h=((h^(data[i]+256*data[i+1]))*16777619)&0xffffffff
 return format(h,'08x')
manifest={'versions':[old.get('seed_version'),'pilot-v1'],'records':{},'schema_signatures':[sig(old['schema']),sig(pilot['schema'])],'rules_signatures':[sig(old['rules']),sig(pilot['rules'])]}
for kind in ['nodes','edges','sources','evidence']:
 manifest['records'][kind]={x['id']:sig(x)for x in old['graph'][kind]}
 for x in pilot['graph'][kind]:manifest['records'][kind].setdefault(x['id'],sig(x))
(APP/'data/legacy-manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
S=copy.deepcopy(old['schema']);R=copy.deepcopy(old['rules']);S['$id']='https://math-atlas.local/schema/0.3.0';R['schema_version']=SV;R['status']='十二册完整目录与教学关联候选'
def strdef(desc=''):return {'type':'string','description':desc}
def extend(t,fields):
 p=S['$defs'][t]['properties']['properties'];p['properties'].update(fields);p['required']+=list(fields)
def entity(t,title,fields):
 d=copy.deepcopy(S['$defs']['TeachingObjective']);d['title']=title;d['properties']['type']['const']=t;d['properties']['properties']={'type':'object','properties':fields,'required':list(fields),'additionalProperties':False};S['$defs'][t]=d;S['properties']['nodes']['items']['oneOf'].append({'$ref':'#/$defs/'+t})
def relation(t,title,a,b):
 d=copy.deepcopy(S['$defs']['HAS_OBJECTIVE']);d['properties']['type']['const']=t;S['$defs'][t]=d;S['properties']['edges']['items']['oneOf'].append({'$ref':'#/$defs/'+t});R['relations'].append({'type':t,'name':title,'source_types':a,'target_types':b,'constraint':'保留教材语境、关联理由与字段级证据；解释性联系须人工审核。'})
entity('TeachingFocus','学习重点',{'statement':strdef('学习重点陈述'),'basis':strdef('教案重点或教材与课标推导'),'stage':{'type':'string','enum':['1-2','3-4','5-6']}})
entity('Skill','技能',{'statement':strdef('可观察的操作或表达技能'),'category':{'type':'string','enum':['representation','calculation','measurement','reasoning','data','problem_solving','communication']},'performance':strdef('完成任务时可观察的表现，不编造阈值')})
relation('HAS_FOCUS','对应学习重点',['TeachingObjective','Section','KnowledgePoint'],['TeachingFocus'])
relation('REQUIRES_SKILL','需要技能',['TeachingObjective','TeachingFocus'],['Skill'])
relation('FOCUS_DEVELOPS','重点联系素养',['TeachingFocus'],['CoreCompetency'])
relation('HAS_SUBSECTION','包含子章节',['Section'],['Section'])
for t in ['Unit','Section']:extend(t,{'official_id':strdef('平台目录原始 ID'),'official_path':{'type':'array','items':strdef()},'catalog_origin':{'type':'string','enum':['platform','textbook','platform_supplement']}})
extend('Section',{'content_basis':{'type':'string','enum':['teaching_design_and_textbook','textbook_and_standard','directory_group']},'teaching_design_count':{'type':'integer','minimum':0},'task_sheet_count':{'type':'integer','minimum':0}})
S['$defs']['SourceDocument']['properties']['document_type']['enum']+=['learning_task','platform_directory']
def replace_versions(x):
 if isinstance(x,dict):
  for k,v in x.items():
   if k=='const'and v=='0.1.0':x[k]=SV
   else:replace_versions(v)
 elif isinstance(x,list):
  for v in x:replace_versions(v)
replace_versions(S)
G={'schema_version':SV,'dataset_status':'draft','nodes':[],'edges':[],'sources':[],'evidence':[]};state={'graph':G,'schema':S,'rules':R,'history':[],'seed_version':VER};nodes={};sources={};pages={}
def clean(t):return re.sub(r'\s+','',t or'').replace('\x07','')
def norm(t):return re.sub(r'[\s、，,。·\-—：:()（）「」《》]','',t or'').replace('～','~').replace('和','与')
def hid(p,*x):return p+'-'+hashlib.sha1('|'.join(x).encode()).hexdigest()[:14]
def node(t,name,props,id=None,desc='',origin='model_inferred'):
 id=id or hid('v3-'+t,name);n={'id':id,'type':t,'name':name,'description':desc,'review_status':'pending','origin':origin,'evidence_ids':[],'schema_version':SV,'revision':1,'created_at':NOW,'updated_at':NOW,'reviewer':'','properties':props};nodes[id]=n;G['nodes'].append(n);return n
def edge(t,a,b,why='',origin='model_inferred',basis=None):
 a=a['id']if isinstance(a,dict)else a;b=b['id']if isinstance(b,dict)else b
 e={'id':hid('v3-edge',t,a,b),'type':t,'source':a,'target':b,'description':'','rationale':why or '依教材语境建立联系，待人工审核。','review_status':'pending','origin':origin,'evidence_ids':[],'schema_version':SV,'revision':1,'created_at':NOW,'updated_at':NOW,'reviewer':'','applicable_textbook_ids':[],'strength':None};G['edges'].append(e)
 if basis:ev(e,*basis,field='/rationale',mode='interpretive')
 return e
def source(id,title,pg,kind,local='',url='',sha='',version='',verified=False,authority=False):
 if id in sources:return id
 pg=[{**p,'text':p['text'].encode('utf-8','replace').decode('utf-8')}for p in pg]
 d={'id':id,'title':title,'local_path':local,'url':'/sources/'+id,'sha256':sha,'document_type':kind,'declared_version':version,'version_verified':verified,'authority_status':'verified'if authority else'unverified'};G['sources'].append(d);sources[id]=d;pages[id]=pg
 (PUB/'source-text'/(id+'.json')).write_text(json.dumps({'id':id,'title':title,'pages':pg,'sha256':sha,'document_type':kind,'original_url':url,'notice':'原文提取/OCR供定位；公式、图形与 OCR 字词请对照原资料。解释性图谱内容另行标注。'},ensure_ascii=False,separators=(',',':')));return id
def ev(obj,sid,p,quote,field='/name',mode='explicit',note=''):
 if not quote:return
 eid=hid('v3-ev',obj['id'],sid,str(p),field,str(len(obj['evidence_ids'])));obj['evidence_ids'].append(eid);G['evidence'].append({'id':eid,'source_id':sid,'target_kind':'edge'if'source'in obj else'node','target_id':obj['id'],'field_path':field,'pdf_page':p,'printed_page':'','locator':'第'+str(p)+'页'if p else'官方目录 ID','excerpt':quote[:550],'support_mode':mode,'note':note or('来源原文摘录；提取文本需结合原页核对。'if mode=='explicit'else'依据来源整理的候选关联，不是课标逐字规定或已验证结论。')})
def find_ev(sid,quote):
 q=clean(quote[:50]);p=next((p for p in pages[sid]if q and q in clean(p['text'])),None)
 if not p:q=clean(quote[:18]);p=next((p for p in pages[sid]if q and q in clean(p['text'])),None)
 return (sid,p['number']if p else 1,quote)
def block(t,start,end):
 m=re.search(start+r'\s*[:：]?\s*([\s\S]*?)(?:'+end+r')',t);return clean(m[1])if m else''
def goals(t):
 m=re.search(r'(?:学习目标|教学目标)\s*[:：]?\s*([\s\S]*?)(?:教学内容|教学重难点|教学重点|教学重、难点|教具|教学准备|教学过程)',t)
 if not m:return []
 x=re.split(r'(?:^|\n)\s*[1-9][.．、]\s*',m[1])
 return [clean(z).strip('。；')+'。'for z in x if 8<len(clean(z))<450][:3]
def focus(t):return block(t,r'教学重点',r'教学难点|教学重难点|难点|教具|教学准备|教学过程')[:400]
# Stable slots and versions; complete new generated graph does not reuse old pseudo-unit IDs.
for n in old['graph']['nodes']:
 if n['type']in['Grade','Volume','Edition','Textbook']:
  n=copy.deepcopy(n);n.update(schema_version=SV,evidence_ids=[]);G['nodes'].append(n);nodes[n['id']]=n
for e in old['graph']['edges']:
 if e['type']in['HAS_VOLUME','HAS_TEXTBOOK','USES_EDITION']:
  e=copy.deepcopy(e);e.update(schema_version=SV,evidence_ids=[]);G['edges'].append(e)
stdurl='https://www.moe.gov.cn/srcsite/A26/s8001/202204/W020220510531636118932.pdf';stdpages=json.loads((OFF/'数学课标2022_ocr.json').read_text());stdsid=source('source-'+hashlib.sha1(b'math-standard-2022').hexdigest()[:14],'义务教育数学课程标准（2022年版，2022年5月9日订正版）',stdpages,'curriculum_standard',url=stdurl,sha=hashlib.sha256((OFF/'数学课标2022.pdf').read_bytes()).hexdigest(),version='2022年版',verified=True,authority=True)
# Clause passages preserve page and stage. OCR is normalized only for line wraps.
clauses=[]
for page in range(25,60):
 text=stdpages[page-1]['text'];st='1-2'if page<=27 else'3-4'if page<=30 else'5-6'if page<=34 else'1-2'if page<=36 else'3-4'if page<=39 else'5-6'if page<=43 else'1-2'if page==44 else'3-4'if page<=46 else'5-6'if page<=48 else'1-2'if page<=53 else'3-4'if page<=56 else'5-6';domain='数与代数'if page<=34 else'图形与几何'if page<=43 else'统计与概率'if page<=48 else'综合与实践'
 # Split only marked numbered requirements; keep multi-line sentences contiguous.
 segments=re.split(r'(?=[（(][1-9][）)])',text)
 for k,z in enumerate(segments):
  z=clean(z);z=re.split(r'【学业要求】|【教学提示】|第二学段|第三学段',z)[0];z=re.sub(r'^[（(][1-9][）)]','',z)
  if not(15<=len(z)<=700):continue
  if not re.search('认识|理解|感受|能|探索|经历|会|知道|引导|形成',z):continue
  cn=node('StandardClause',z[:25]+'…',{'standard_title':'义务教育数学课程标准','standard_version':'2022年版','stage':st,'domain':domain,'section_path':f'四、课程内容/{domain}/{st}学段/PDF第{page}页/片段{k+1}','clause_text':z,'text_mode':'quote'},id=f'v3-standard-{page}-{k}',desc='课标 OCR 原文片段，行换已合并；须对照原页核对字符。',origin='source_extracted');ev(cn,stdsid,page,z,field='/properties/clause_text');clauses.append(cn)
# Core competency definitions, backed by the primary-school definition table.
cc={}
for i,name in enumerate(R['competency_vocabulary']):
 hits=[p for p in stdpages[13:18]if name+'主要是指'in clean(p['text'])];p=hits[0]if hits else next(p for p in stdpages[11:19]if name in p['text']);tx=clean(p['text']);start=tx.find(name+'主要是指');definition=re.split('。',tx[start:]if start>=0 else tx)[0]+'。'
 c=node('CoreCompetency',name,{'competency_code':f'P{i+1:02}','definition':definition,'standard_version':'2022年版'},id='cc'+str(i),desc='依据课标核心素养内涵表整理；小学名称保留“意识”，不与初中“观念/能力”混淆。',origin='source_extracted');ev(c,stdsid,p['number'],definition,field='/properties/definition');cc[name]=c
# All local teaching designs are joined by original download resource ID.
corpus=json.loads((ROOT/'tmp/research/corpus.json').read_text());local_by_key={(r['folder'],Path(r['file']).name):r for r in corpus};download=list(csv.DictReader(open('/Users/wangyiqing/Desktop/毕设/edu/_download_summary.csv',encoding='utf-8-sig')));doc_by_id={}
for row in download:
 folder=re.sub(r'^\d+_','',row['folder']).removesuffix('目录');name=row['path'].replace('\\','/').split('/')[-1];r=local_by_key.get((folder,name))
 if r:doc_by_id[row['id']]=r
local_source_ids={}
def ensure_design(row):
 key=row['file']
 if key in local_source_ids:return local_source_ids[key]
 sid='source-'+hashlib.sha1((row['folder']+'|'+row['sha256']).encode()).hexdigest()[:14]
 # Reuse previously extracted pages where available; otherwise page extraction is cached independently.
 prev=next((s for s in old['graph']['sources']if s['sha256']==row['sha256']),None);cache=PUB/'source-text'/((prev['id']if prev else'')+'.json')
 own=PUB/'source-text'/(sid+'.json')
 if own.exists()and own.stat().st_size:pg=json.loads(own.read_text())['pages']
 elif cache.exists():pg=json.loads(cache.read_text())['pages']
 else:
  from pypdf import PdfReader
  pg=[{'number':i+1,'text':p.extract_text()or''}for i,p in enumerate(PdfReader(row['file']).pages)]
 source(sid,Path(row['file']).name,pg,'teaching_design',local=row['folder']+'/'+Path(row['file']).name,sha=row['sha256'],version=row['folder']);local_source_ids[key]=sid;return sid
# Register all supplied sources, including teacher alternatives, before semantic extraction.
for i,r in enumerate(corpus):
 ensure_design(r)
 if i%200==0:print('sources',i,flush=True)
TASKS=json.loads((OFF/'tasks.json').read_text());TASKTEXT=json.loads((OFF/'task-text.json').read_text());task_by_ch=collections.defaultdict(list)
for t in TASKS:
 pg=TASKTEXT.get(t['id'],[])
 if not any(p['text']for p in pg):continue
 sid='source-'+hashlib.sha1(('task|'+t['id']).encode()).hexdigest()[:14];source(sid,t['title']+' · 学习任务单',pg,'learning_task',url=pg[0].get('url',''),version=t['book_id'],authority=True)
 for ch in t['chapter_ids']:task_by_ch[(t['book_id'],ch)].append((t,sid))
# Page starts are transcribed from the supplied complete textbook TOCs, not inferred from lesson sequence.
STARTS={'b1a':[1,12,34,67,73,88,103],'b1b':[1,8,23,43,56,69,77,83],'b2a':[1,10,30,49,55,68,73,91],'b2b':[1,10,24,40,63,83,87],'b3a':[1,6,20,31,39,57,61,73,92,None],'b3b':[1,10,39,52,65,77,86,95],'b4a':[1,24,28,39,58,70,88,102,108],'b5a':[1,7,24,39,55,72,95,98,107],'b6a':[1,16,32,44,48,74,79,101,106],'b4b':[2,13,17,32,57,69,79,87,97,99,103],'b5b':[2,5,18,44,45,83,89,102,104,112,115],'b6b':[2,8,15,16,38,65,67,71]}
# Light domain classifier only selects candidate standard passages, never confirms alignment.
def domain(title,unit):
 s=title+' '+unit
 if re.search('游戏|校园|购物|尺子|编码|称象|秘密|时间|年月日|宝藏|午餐|通知|生命|体育|密铺|连环画|百分数|负数|自行车',s):return '统计与概率'if'百分数'in s else'综合与实践'
 if re.search('统计|数据|平均数|可能性|分类',s):return'统计与概率'
 if re.search('图形|物体|组合体|圆|角|线|长方|正方|三角|梯形|面积|周长|体积|容积|位置|方向|厘米|分米|毫米|千米|测量|旋转|平移|对称',s):return'图形与几何'
 return'数与代数'
def pick_clause(title,unit,st,body):
 dom=domain(title,unit);cs=[c for c in clauses if c['properties']['stage']==st and c['properties']['domain']==dom]
 keys=set(re.findall(r'[\u4e00-\u9fff]{2,6}',title+' '+unit));grams={x[i:i+2]for x in keys for i in range(len(x)-1)}
 return max(cs or clauses,key=lambda c:sum(2 for w in grams if w in c['properties']['clause_text'])+sum(2 for w in ['小数','分数','乘法','除法','加法','减法','负数','百分数','面积','体积','数对','分类','数据']if w in title and w in c['properties']['clause_text']))
def noun_phrases(t):
 out=[]
 for m in re.finditer(r'(?:理解并掌握|理解|认识|掌握|知道|建立|学会|探索)([^，。；;：:]{3,26})',clean(t)):
  x=re.sub(r'^(并|和|了|初步|正确地?|进一步|基本)','',m[1]).strip('、和及');x=re.split('能够|能用|会用|通过|培养|发展',x)[0]
  if len(x)<3 or len(x)>23 or any(w in x for w in ['它们','这个','这些','既能','还能','能够','学会','问题情境','空间观念']) or re.search(r'学生|过程|兴趣|意识|能力|生活|经历|的作用|的重要|所学|知识之间|学习|教学|\d[.．]',x):continue
  if x not in out:out.append(x)
 return out
# Skills are operations; competencies remain separate curricular constructs.
SKILLS=[('calculation','计算与验算','计算|运算|口算|笔算|乘法|除法|加法|减法|算式','写出计算过程，并用估算、逆运算或情境解释检查结果。'),('measurement','测量与单位选择','测量|度量|厘米|分米|毫米|千米|量角|长度|面积|体积|容积','选择合适的工具和单位，记录测量过程并解释结果。'),('data','整理与表达数据','数据|统计|分类|平均数|可能性','依据任务收集、分类或表示数据，并说明从数据得到的发现。'),('representation','数与图形的表示','读写|认识|数位|分数|小数|表示|数对|位置|画|图形','用数字、符号、图形或操作表示所研究的对象，并解释表示的意义。'),('reasoning','比较与说理','比较|大小|规律|性质|特征|关系|推理|倍数|因数','通过举例、比较或操作说明判断的理由。'),('problem_solving','问题分析与解决','解决|问题|应用|购物|宝藏|游戏|实践|活动','从任务中提取信息，选择方法解决问题并检查结论是否合理。')]
reports=[];catalog=json.loads((PUB/'catalog.json').read_text());books_by={b['id']:b for b in catalog['books']};allcoverage=[];resource_registry=[]
for idx in json.loads((OFF/'index.json').read_text()):
 bid=idx['book_id'];b=books_by[bid];st='1-2'if b['grade']<=2 else'3-4'if b['grade']<=4 else'5-6';tree=json.loads((OFF/(bid+'-tree.json')).read_text());tb=json.loads((ROOT/'tmp/textbooks'/(bid+'.json')).read_text());pg=tb['pages'];tbfile=Path('/Users/wangyiqing/Desktop/人教版小学数学教材_一至六年级')/tb['local_filename'];meta=next(x for x in json.loads(Path('/Users/wangyiqing/Desktop/人教版小学数学教材_一至六年级/来源与版本清单.json').read_text())if x['local_filename']==tb['local_filename']);tsid=source('source-'+hashlib.sha1(bid.encode()).hexdigest()[:14],tb['local_filename'],pg,'textbook',local=tb['local_filename'],url=meta.get('platform_url',''),sha=meta['sha256'],version=meta['status'],verified=True)
 dp=[{'number':1,'text':'\n'.join(' > '.join(path)for path in [])}]
 def dir_lines(items,anc=[]):
  out=[]
  for x in items:out.append(' > '.join(anc+[x['title']])+' [ID '+x['id']+']');out+=dir_lines(x.get('child_nodes')or[],anc+[x['title']])
  return out
 dsid=source('source-'+hashlib.sha1(('directory|'+bid).encode()).hexdigest()[:14],b['name']+' · 平台完整目录',[{'number':1,'text':'\n'.join(dir_lines(tree))}],'platform_directory',url=idx['tree_url'],sha=hashlib.sha256((OFF/(bid+'-tree.json')).read_bytes()).hexdigest(),version=b['version'],verified=True,authority=True)
 tnode=nodes[bid];tnode['properties'].update(catalog_status='verified',page_count=len(pg),coverage_note='已纳入整册官方目录、活动与复习栏目；教学语义为待审候选。');copyright=clean(pg[2]['text']);m=re.search(r'ISBN[^\n]{8,30}',pg[2]['text']);tnode['properties'].update(isbn=m[0].strip()if m else'',edition_statement=meta['status']);ev(tnode,tsid,5,pg[4]['text'],field='/properties/catalog_status',mode='interpretive')
 enode=nodes['ed-'+bid];enode['name']='人教版 · '+meta['status'];enode['properties'].update(curriculum_standard='义务教育数学课程标准（2022年版）'if'新版'in tb['local_filename']and'旧版'not in tb['local_filename']else'旧版教材，另对照2022年版课标建立候选关联',edition_status='verified');ev(enode,tsid,3,pg[2]['text'][:500],field='/properties/edition_status',mode='interpretive')
 res=json.loads((OFF/(bid+'-resources.json')).read_text());bych=collections.defaultdict(list)
 for rr in res:
  for ch in rr.get('chapter_ids',[]):bych[ch].append(rr)
  for vals in rr.get('relations',{}).values():
   for x in vals:
    if x['resource_type_code']=='lesson_plandesign'and x['id']in doc_by_id:
     row=doc_by_id[x['id']];resource_registry.append({'book_id':bid,'resource_id':x['id'],'course_id':rr['id'],'chapter_ids':rr.get('chapter_ids',[]),'source_id':ensure_design(row),'file':Path(row['file']).name,'series':rr['resource_type_code']})
 section_count=leaf_count=goal_count=withdesign=withtask=0;starts=STARTS[bid];lastprinted=len(pg)-6
 for ui,u in enumerate(tree):
  start=starts[ui];end=(starts[ui+1]-1 if ui+1<len(starts)and starts[ui+1]else lastprinted)if start else None
  uid='v3-unit-'+u['id'];un=node('Unit',re.sub(r'\s+',' ',u['title']).strip(),{'sequence':ui+1,'original_title':u['title'],'page_start':start,'page_end':end,'official_id':u['id'],'official_path':[u['title']],'catalog_origin':'platform_supplement'if start is None else'platform'},id=uid,origin='source_extracted',desc='官方目录栏目；包括单元、数学游戏、综合实践和复习。'+('此栏目仅见平台，所给教材目录未列，作为补充保留。'if start is None else''));ev(un,dsid,1,u['title']);
  if start:ev(un,tsid,5 if ui<5 or len(pg)<120 else 6,pg[4]['text']if ui<5 or len(pg)<120 else pg[5]['text'],field='/properties/page_start',mode='interpretive')
  edge('HAS_UNIT',bid,un,origin='source_extracted')
  # Empty platform unit: still create a semantic lesson for this real textbook activity.
  children=u.get('child_nodes')or[{'id':u['id']+'-textbook','title':re.sub(r'^[一二三四五六七八九十\d]+[、.\s]*','',u['title']),'child_nodes':None}]
  def build_section(x,parent,seq,anc):
   nonlocal_dummy=None
   global section_count,leaf_count,goal_count,withdesign,withtask
   ch=x['id'];title=re.sub(r'\s+','',x['title']);children=x.get('child_nodes')or[];rrs=bych.get(ch,[]);designs=[]
   for rr in rrs:
    for vals in rr.get('relations',{}).values():
     for r in vals:
      if r['resource_type_code']=='lesson_plandesign'and r['id']in doc_by_id:
       row=doc_by_id[r['id']]
       if not any(z[0]['file']==row['file']for z in designs):designs.append((row,rr['resource_type_code']))
   designs.sort(key=lambda z:(z[1]!='national_lesson',int(Path(z[0]['file']).name.split('_')[0])))
   tasks=task_by_ch.get((bid,ch),[]);sid=ensure_design(designs[0][0])if designs else None;body=designs[0][0]['text']if designs else''
   skind='review'if re.search('复习|整理',title)else'activity'if not re.match(r'^[一二三四五六七八九十\d]+[、.\s]',u['title'])or re.search('游戏|故事|活动|分享|实践',title)else'lesson';found=None
   for pp in pg[(start or 1)+4:(end or 1)+5]:
    if norm(title)and norm(title)in norm(pp['text']):found=pp;break
   # Lesson page is only asserted if its literal heading appears in the unit's textbook span.
   printed=found['number']-5 if found and bid not in['b4b','b5b','b6b']else found['number']-5 if found else None
   sp={'sequence':seq,'original_title':x['title'],'section_kind':skind,'page_start':printed,'page_end':None,'suggested_periods':None,'official_id':ch,'official_path':anc+[x['title']],'catalog_origin':'platform'if not ch.endswith('-textbook')else'textbook','content_basis':'directory_group'if children else'teaching_design_and_textbook'if designs else'textbook_and_standard','teaching_design_count':len(designs),'task_sheet_count':len(tasks)}
   sn=node('Section',title,sp,id='v3-section-'+ch,desc='官方目录分组。'if children else'章节已纳入完整目录；'+('结合对应教案整理。'if designs else'依据教材和课标整理候选目标，平台尚缺匹配教案。'),origin='source_extracted');edge('HAS_SECTION'if parent['type']=='Unit'else'HAS_SUBSECTION',parent,sn,origin='source_extracted');ev(sn,dsid,1,' > '.join(anc+[x['title']]));section_count+=1
   if found:ev(sn,tsid,found['number'],found['text'][:450],field='/properties/page_start',mode='interpretive')
   if children:
    for k,z in enumerate(children):build_section(z,sn,k+1,anc+[x['title']])
    return
   leaf_count+=1;withdesign+=bool(designs);withtask+=bool(tasks)
   tbpg=found or(pg[min((start or 1)+4,len(pg)-1)]);basis=find_ev(sid,focus(body)or(goals(body)or[body[:300]])[0])if sid else(tsid,tbpg['number'],tbpg['text'][:500]);clause=pick_clause(title,u['title'],st,body);standard_basis=(stdsid,int(clause['id'].split('-')[-2]),clause['properties']['clause_text']);fp=focus(body);glist=goals(body);prof=profile(title,u['title'])
   # Knowledge labels are extracted from concrete teaching statements, separately from learning objectives.
   phrases=noun_phrases(fp+'。'+''.join(glist));main=phrases[0]if phrases else re.sub(r'[（(].*?[）)]','',title);sub=phrases[1]if len(phrases)>1 else(prof[2]if prof else None)
   if title=='1～5的认识'and bid=='b1a':main='读写1～5';sub='1～5的意义'
   definition=fp or (glist[0]if glist else prof[3]if prof else f'结合教材“{title}”的例题、操作与练习，整理本课涉及的数学对象、方法及其适用情境。')
   if main=='读写1～5':definition='用1、2、3、4、5表示相应数量，按顺序读出并规范书写。'
   kn=node('KnowledgePoint',main,{'level':1,'definition':definition,'is_key':True if fp else None,'is_difficult':None,'examples':[],'common_errors':[]},id=hid('v3-point',sn['id'],'1'),desc='知识点名称与粒度由来源内容整理，待审。');ev(kn,*basis,field='/properties/definition',mode='interpretive');edge('HAS_POINT',sn,kn,origin='human_authored')
   cp=node('Concept',main,{'canonical_name':main,'definition':definition,'aliases':[],'domain':domain(title,u['title']),'concept_kind':'method'if re.search('法|计算|测量|读写|换算',main)else'concept'},id=hid('v3-concept',sn['id'],main),desc='保留本课的数值范围和教材语境，不因同名直接跨册合并。');ev(cp,*basis,field='/properties/definition',mode='interpretive');edge('MAPS_TO',kn,cp,basis=basis)
   subs=list(dict.fromkeys(([sub]if sub else[])+[z for z in phrases[2:]if z!=main]))[:4]
   if title=='1～5的认识'and bid=='b1a':subs=['1～5的意义','1～5的读法','1～5的写法']
   subnodes=[]
   for si,subname in enumerate(subs):
    if subname==main:continue
    subdefinition=prof[3]if prof and subname==prof[2]else next((z for z in glist if subname in z),definition)
    if subname=='1～5的意义':subdefinition='1～5分别表示数量是1～5的物体的个数；数到几，表示这组物体有几个。'
    if subname=='1～5的读法':subdefinition='数字1、2、3、4、5分别读作一、二、三、四、五。'
    if subname=='1～5的写法':subdefinition='按照教材示范的笔顺和格式，规范书写数字1、2、3、4、5。'
    kp=node('KnowledgePoint',subname,{'level':2,'definition':subdefinition,'is_key':None,'is_difficult':None,'examples':[],'common_errors':[]},id=hid('v3-point',sn['id'],'2-'+str(si)),desc='一级知识点下的细化内容，需核对粒度与包含关系。');ev(kp,*basis,field='/properties/definition',mode='interpretive');edge('HAS_SUBPOINT',kn,kp,basis=basis)
    subnodes.append(kp)
    subc=node('Concept',subname,{'canonical_name':subname,'definition':subdefinition,'aliases':[],'domain':domain(title,u['title']),'concept_kind':'concept'},id=hid('v3-subconcept',sn['id'],subname),desc='本课语境下的细化概念，候选释义。');ev(subc,*basis,field='/properties/definition',mode='interpretive');edge('MAPS_TO',kp,subc,basis=basis)
   if not glist:glist=[prof[1]if prof else f'结合教材“{title}”的情境与活动，能说明所研究的数学对象或数量关系，并完成相应的表示、操作或解答。']
   focusstatement=fp or (prof[0]if prof else f'围绕“{title}”，在具体材料、图示或算式间建立联系，说明方法与结果的意义。')
   fn=node('TeachingFocus',focusstatement[:26]+('…'if len(focusstatement)>26 else''),{'statement':focusstatement,'basis':'对应教案明确列出的教学重点'if fp else'根据本课教材内容与所属学段课标整理，非课标对本课的逐字指定','stage':st},id=hid('v3-focus',sn['id']),origin='source_extracted'if fp else'model_inferred');ev(fn,*basis,field='/properties/statement',mode='explicit'if fp else'interpretive');ev(fn,*standard_basis,field='/properties/basis',mode='interpretive');edge('HAS_FOCUS',kn,fn,basis=basis)
   skill=next((z for z in SKILLS if re.search(z[2],title+' '+focusstatement)),('communication','数学表达与交流','','用自己的语言说明操作、发现或解题思路。'));cat,skillname,_,performance=skill
   taskbasis=None
   if tasks:
    task,task_sid=tasks[0];taskpages=pages[task_sid];taskpg=next((p for p in taskpages if re.search('任务|活动|学习',p['text'])),taskpages[0]);taskbasis=(task_sid,taskpg['number'],taskpg['text'][:500])
   skillnode=node('Skill',skillname,{'statement':f'在“{title}”任务中进行{skillname}。','category':cat,'performance':performance},id=hid('v3-skill',sn['id']),desc='操作技能候选；有学习任务单时据其任务情境建立联系。');ev(skillnode,*(taskbasis or basis),field='/properties/performance',mode='interpretive');edge('REQUIRES_SKILL',fn,skillnode,basis=taskbasis or basis)
   # Competency links prefer explicit local text; fall back to task category with a stated reason.
   mentioned=[name for name in cc if name in ''.join(glist)+focusstatement]
   if not mentioned:mentioned={'calculation':['运算能力'],'measurement':['量感'],'data':['数据意识'],'representation':['空间观念']if domain(title,u['title'])=='图形与几何'else['数感'],'reasoning':['推理意识'],'problem_solving':['应用意识'],'communication':['应用意识']}[cat]
   for name in mentioned[:3]:edge('FOCUS_DEVELOPS',fn,cc[name],f'依据本课活动与学习重点联系“{name}”；是候选教学关联，需人工核验。',basis=basis)
   for gi,statement in enumerate(glist):
    origin='source_extracted'if designs else'model_inferred';ob=node('TeachingObjective',statement[:27]+('…'if len(statement)>27 else''),{'statement':statement,'action_verb':next((v for v in['理解','认识','计算','比较','表示','解决','探索','说明','感受','经历','建立','辨认']if v in statement),'说明'),'target':title,'conditions':'结合本课教材情境、操作或图示','success_criteria':'','stage':st,'objective_kind':'lesson_objective'if designs else'standard_derived'},id=hid('v3-goal',sn['id'],str(gi)),desc='对应教案目标原文。'if designs else'教材与课标共同支持的候选目标；此表述为整理推导，需教师审核。',origin=origin);gb=find_ev(sid,statement.rstrip('。'))if sid else basis;ev(ob,*gb,field='/properties/statement',mode='explicit'if designs else'interpretive');edge('HAS_OBJECTIVE',kn,ob,basis=gb);edge('HAS_FOCUS',ob,fn,basis=basis);edge('REQUIRES_SKILL',ob,skillnode,basis=taskbasis or basis);edge('ALIGNS_STANDARD',ob,clause,'根据学段、内容领域和本课内容匹配课标片段，候选对齐不等于已人工确认。',basis=standard_basis)
    for name in mentioned[:2]:edge('DEVELOPS_COMPETENCY',ob,cc[name],f'本课目标与“{name}”的候选关联，保留目标原文和任务情境供审核。',basis=gb)
    if gi==0:
     for skp in subnodes:edge('HAS_OBJECTIVE',skp,ob,'二级知识点对应本课的首项学习目标；适用粒度为候选，待教师审核。',basis=gb)
    goal_count+=1
   allcoverage.append({'book_id':bid,'unit_id':un['id'],'section_id':sn['id'],'official_id':ch,'path':anc+[x['title']],'knowledge_point_ids':[kn['id']],'teaching_designs':len(designs),'task_sheets':len(tasks),'basis':sp['content_basis'],'standard_id':clause['id'],'textbook_pdf_page':tbpg['number']})
  for k,x in enumerate(children):build_section(x,un,k+1,[u['title']])
 b.update(constructed=True,trial=False,units=len(tree),sections=section_count,objectives=goal_count,coverage_note=f'整册 {len(tree)} 栏目 · {leaf_count} 个末级课题全部入图；{withdesign} 个有对应教案，{leaf_count-withdesign} 个依据教材与课标整理。语义均待审。')
 reports.append({'book_id':bid,'name':b['name'],'version':meta['status'],'resources':b['resources'],'units':len(tree),'sections':section_count,'leaf_sections':leaf_count,'constructed_leaf_sections':leaf_count,'objectives':goal_count,'with_design':withdesign,'with_task':withtask,'textbook_derived':leaf_count-withdesign,'primary_sources':withdesign,'supplementary_resources':max(0,b['resources']-withdesign),'scope':'平台全目录＋所给教材活动/复习','gap':b['coverage_note']});print('built',bid,section_count,leaf_count,goal_count,flush=True)
# Every relation may be inspected independently; structural relations inherit directory context through parents.
coverage={'seed_version':VER,'books':reports,'sections':allcoverage,'totals':{'nodes':len(G['nodes']),'edges':len(G['edges']),'sources':len(G['sources']),'evidence':len(G['evidence']),'units':sum(b['units']for b in reports),'sections':sum(b['sections']for b in reports),'leaf_sections':len(allcoverage),'tasks':len(TASKS),'extracted_tasks':sum(any(p['text']for p in TASKTEXT.get(t['id'],[]))for t in TASKS),'unavailable_tasks':sum(not any(p['text']for p in TASKTEXT.get(t['id'],[]))for t in TASKS),'with_design':sum(b['with_design']for b in reports),'with_task':sum(b['with_task']for b in reports)},'notes':['目录结构全部纳入；结构覆盖不代表知识点拆分或课标对齐已通过人工审核。','473份主课程配套任务单已登记，其中381份有可提取公开预览，92份当前未提供公开页预览；未把未读正文当作证据。学习任务单为平台公开预览 OCR；已保存原页 URL，公式与图形须对照原页。','不同版本分册建模，旧版下册与2022课标的联系标为候选。','仅凭目录顺序不生成先修关系。']}
(PUB/'coverage.json').write_text(json.dumps(coverage,ensure_ascii=False,separators=(',',':')));(PUB/'resource-alignment.json').write_text(json.dumps(resource_registry,ensure_ascii=False));catalog['summary'].update(graph_books=12,taskSheets=len(TASKS),completeLeafSections=len(allcoverage));
for r in catalog['resources']:
 match=next((x for x in resource_registry if x['book_id']==r['book_id']and x['file']==r['file']),None)
 if match:r.update(source_id=match['source_id'],official_chapter_ids=match['chapter_ids'])
(PUB/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')))
(APP/'data/seed.json').write_text(json.dumps(state,ensure_ascii=False,separators=(',',':')))
# Initial unauthenticated/loading display: whole first book, consistent with the full API state.
ids={n['id']for n in G['nodes']if n['id']in['g1','v1a','b1a','ed-b1a']};changed=True
while changed:
 before=len(ids)
 for e in G['edges']:
  if e['source']in ids and e['type']not in['HAS_VOLUME','HAS_TEXTBOOK']:ids.add(e['target'])
 changed=len(ids)>before
small=copy.deepcopy(state);small['graph']['nodes']=[n for n in G['nodes']if n['id']in ids];small['graph']['edges']=[e for e in G['edges']if e['source']in ids and e['target']in ids];objects={x['id']for x in small['graph']['nodes']+small['graph']['edges']};small['graph']['evidence']=[e for e in G['evidence']if e['target_id']in objects];sids={e['source_id']for e in small['graph']['evidence']};small['graph']['sources']=[s for s in G['sources']if s['id']in sids];(APP/'data/preview-v3.json').write_text(json.dumps(small,ensure_ascii=False,separators=(',',':')))
OUT=ROOT/'outputs';(OUT/'小学数学知识图谱_Schema_v0.3.json').write_text(json.dumps(S,ensure_ascii=False,indent=2));(OUT/'十二册完整目录与覆盖清单_v0.3.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2));(OUT/'小学数学十二册_完整候选图谱_v0.3.json').write_text(json.dumps(G,ensure_ascii=False,separators=(',',':')))
print(json.dumps(coverage['totals'],ensure_ascii=False),flush=True)
