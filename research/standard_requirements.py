"""Parse primary content requirements with continuous cross-page context.
Headers, footers and teaching tips are excluded. OCR remains explicitly marked.
"""
import re

def requirements(pages):
 parts=[];offsets=[];total=0
 for p in pages[23:59]:
  lines=p['text'].splitlines()
  if lines and ('课程标准'in lines[0]or'课程内容'in lines[0]or'课程肉容'in lines[0]):lines=lines[1:]
  if lines and re.fullmatch(r'\s*\d+\s*',lines[-1]):lines=lines[:-1]
  text='\n'.join(lines)+'\n';offsets.append((total,p['number']));parts.append(text);total+=len(text)
 text=''.join(parts)
 pattern=re.compile(r'(?P<domain>[（(][一二三四][）)]\s*(?:数与代数|图形与几何|统计与概率|综合与实践))|(?P<stage>第[一二三]学段\s*[（(][1-6～~\s]+年级[）)])|(?P<mode>【(?:内容要求|学业要求|教学提示)】)|(?P<topic>^\s*[1-3][.．]\s*[\u4e00-\u9fff、与的]{2,16}\s*$)|(?P<activity>^(?:主题活动|项目学习)\s*\d+\s*[：:][^\n]+)|(?P<number>[（(][1-9][）)])',re.M)
 events=list(pattern.finditer(text));domain='数与代数';stage=None;mode='';topic='';result=[]
 for i,event in enumerate(events):
  kind=event.lastgroup;v=re.sub(r'\s+','',event[0]);end=events[i+1].start()if i+1<len(events)else len(text)
  if kind=='domain':domain=re.sub('[（(][一二三四][）)]','',v);mode='';topic=''
  elif kind=='stage':stage={'一':'1-2','二':'3-4','三':'5-6'}[v[1]];mode='';topic=''
  elif kind=='mode':mode=v;topic=''
  elif kind=='topic':
   topic=re.sub(r'^[1-3][.．]','',v)
   quote=re.sub(r'\s+','',text[event.end():end]).strip()
   if mode=='【内容要求】'and stage and 12<len(quote)<500:
    p=next(p for offset,p in reversed(offsets)if offset<=event.start());result.append({'stage':stage,'domain':domain,'topic':topic,'label':topic,'text':quote,'page':p,'ordinal':len(result)+1})
  elif kind in ['number','activity']and stage and mode=='【内容要求】':
   quote=re.sub(r'\s+','',text[event.end():end]).strip()
   # Subheadings are separate events; only source requirements enter this pool.
   if not 12<len(quote)<1200:continue
   p=next(p for offset,p in reversed(offsets)if offset<=event.start())
   label=(topic or domain)+' · '+(v if kind=='number'else re.sub(r'^(主题活动|项目学习)\d+[：:]','',v))
   result.append({'stage':stage,'domain':domain,'topic':topic,'label':label,'text':quote,'page':p,'ordinal':len(result)+1})
 return result
