"""Generate original lesson drafts. No publishing permission, no paid fallback."""
import os,json,urllib.request,urllib.parse,datetime,re,sys
from zoneinfo import ZoneInfo
LEVELS=['0','A1','A2','B1','B2']
def req(url,body=None,method=None,headers=None):
    r=urllib.request.Request(url,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json',**(headers or {})},method=method)
    with urllib.request.urlopen(r,timeout=150) as f:return json.load(f)
def words(s):return len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*",s))
def validate(d,level):
    def text(v):return isinstance(v,str) and bool(v.strip())
    def questions(q,n):return isinstance(q,list) and len(q)>=n and all(isinstance(x,list) and len(x)==4 and text(x[0]) and isinstance(x[1],list) and len(x[1])==4 and all(map(text,x[1])) and len(set(x[1]))==4 and type(x[2]) is int and 0<=x[2]<4 and text(x[3]) for x in q)
    assert d['level']==level and text(d['title'])
    assert all(text(d[k]) for k in ['grammar','prompt','model','listen','listenVi','speaking'])
    assert isinstance(d['paragraphs'],list) and 3<=len(d['paragraphs'])<=12
    for p in d['paragraphs']:
        assert isinstance(p,list) and len(p)>=2 and all(isinstance(x,list) and len(x)==2 and all(map(text,x)) for x in p)
    assert 300<=words(' '.join(s[0] for p in d['paragraphs'] for s in p))<=500
    assert len(d['vocab'])>=4 and all(isinstance(v,list) and len(v)==3 and all(map(text,v)) for v in d['vocab'])
    assert questions(d['reading'],3) and questions(d['listening'],3) and questions(d['quiz'],6)
    for exam in d['exams']:
        assert exam['type'] in ['vstep','cambridge'] and questions(exam['questions'],4) and all(text(exam[k]) for k in ['title','writing','speaking'])
    if level=='B2': assert {e['type'] for e in d['exams']}=={'vstep','cambridge'}
    return d

TOPICS=['Văn hóa','Quê hương','Vùng miền','Du lịch','Danh lam thắng cảnh','Ẩm thực','Văn phòng','Nông thôn','Thành thị','Giáo dục','Công nghệ','Môi trường','Sức khỏe','Gia đình','Đời sống','Giao thông']
def generate(level,date,topics):
    topic=TOPICS[(datetime.date.fromisoformat(date).toordinal()*len(LEVELS)+LEVELS.index(level))%len(TOPICS)]
    prompt=f'''Create ONE original English lesson for Vietnamese learners, level {level} (0 = absolute beginner), dated {date}. Avoid topics already used: {topics}. Required main topic: {topic}. Return ONLY JSON with keys: level (exact {level}), title (English), paragraphs (array of 4-8 paragraphs; each paragraph is an array of [English phrase or sentence, accurate Vietnamese equivalent]; joining English segments gives a coherent ORIGINAL article of 340-420 English words; avoid labels), vocab (4 entries [English word, IPA, Vietnamese meaning]), grammar (Vietnamese explanation with examples), prompt (English writing task), model (English sample answer), listen (separate original English listening script 100-180 words, shorter and simple for level 0), listenVi (Vietnamese translation), speaking (English speaking task), reading (3 MCQ), listening (3 MCQ on listen script), quiz (6 grammar/vocabulary MCQ), exams (empty array except B2: two original SHORT mock sets, one type vstep and one cambridge, each object with type,title,questions (4 MCQ),writing,speaking; questions based on article, listening or standalone grammar, clear context). Each MCQ is [question, [four distinct options], zero-based correct answer index, Vietnamese explanation]. Use no copyrighted exam text, no claim of authentic exams. Keep difficulty appropriate; clear unambiguous answers; phrase-level translation. JSON only.'''
    model=os.environ['GEMINI_MODEL']; key=os.environ['GEMINI_API_KEY']
    url='https://generativelanguage.googleapis.com/v1beta/models/'+urllib.parse.quote(model,safe='')+':generateContent'
    for attempt in range(2):
        response=req(url,{'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json','maxOutputTokens':16000}},headers={'x-goog-api-key':key})
        try:
            raw=''.join(p.get('text','') for p in response['candidates'][0]['content']['parts'] if not p.get('thought'))
            d=validate(json.loads(raw),level);d['topics']=[topic];return d
        except (ValueError,KeyError,AssertionError,TypeError,IndexError):
            prompt+='\nPrevious response failed validation. Check every field and word count carefully.'
    raise ValueError('Invalid generated lesson for '+level)

def main():
    env=os.environ; base='https://rwdybynvkkhkvrzhwkib.supabase.co'; key='sb_publishable_l6EQgScgeocoL_RLjTso2w_P-WzicIQ'
    token=req(base+'/auth/v1/token?grant_type=password',{'email':env['SUPABASE_BOT_EMAIL'],'password':env['SUPABASE_BOT_PASSWORD']},headers={'apikey':key})['access_token']
    headers={'apikey':key,'Authorization':'Bearer '+token}
    def rest(path,body=None,method=None):return req(base+'/rest/v1/'+path,body,method,{**headers,'Prefer':'return=representation'})
    date=datetime.datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date().isoformat()
    settings=rest('eb_settings?id=eq.1&select=enabled')
    if not settings:raise ValueError('Bot role missing')
    if not settings[0]['enabled']:print('Automatic generation disabled');return
    rows=[]; offset=0
    while True:
        part=rest('eb_content?select=id,payload,status&order=id&limit=500&offset='+str(offset));rows.extend(part)
        if len(part)<500:break
        offset+=500
    seen={str(v['payload']['title']).strip().lower() for v in rows}; ids={v['id'] for v in rows}
    for level in LEVELS:
        id=date+'-'+level
        if id in ids:print(id,'already handled');continue
        d=generate(level,date,', '.join(sorted(seen)[-80:]));title=d['title'].strip().lower()
        if title in seen:raise ValueError('Duplicate title: '+level)
        d.update(id=id,created=date,origin='AI · chờ duyệt');rest('eb_content',{'id':id,'payload':d,'status':'draft'},'POST');seen.add(title);print(id,'draft saved')
if __name__=='__main__':
    try:main()
    except Exception as e:
        # Never print HTTP URLs containing credentials or response bodies.
        print('Generation failed:',type(e).__name__, getattr(e,'code',''),file=sys.stderr);sys.exit(1)
