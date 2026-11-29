#!/usr/bin/env python3
"""Offline, page-grounded Chinese book retrieval. Python standard library only."""
import argparse, collections, hashlib, json, math, pathlib, re, sys, unicodedata
ROOT=pathlib.Path(__file__).resolve().parents[1]

def norm(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower()

def tokens(s):
    result=[]
    for word in re.findall(r'[\u3400-\u9fff]+|[a-z0-9]+',norm(s)):
        if re.fullmatch(r'[\u3400-\u9fff]+',word):
            result.extend(word[i:i+2] for i in range(len(word)-1))
            if len(word)==1:result.append(word)
        else:result.append(word)
    return result

def pages():
    return [json.loads(x) for x in (ROOT/'assets/pages.jsonl').read_text(encoding='utf8').splitlines() if x.strip()]

def citation(p):
    if p['printed_page'] is None:
        return f'《李大霄投资战略》第三版，{p["section"]}（该页未印页码；PDF第{p["pdf_page"]}页）'
    group=p['pagination_group']
    prefix='' if group=='正文' else group+'，'
    return f'《李大霄投资战略》第三版，{prefix}第{p["printed_page"]}页'

def resolve_page(page, page_system='printed', group='正文'):
    if page_system=='pdf':
        if not 1<=page<=len(pages()):raise ValueError('PDF page out of range')
        return page
    hits=[p for p in pages() if p['printed_page'] is not None and int(p['printed_page'])==page and p['pagination_group']==group]
    if len(hits)!=1:
        raise ValueError(f'{group}未找到印刷第{page:03d}页；无页码的扉页/空白页不可补号。请核对分组，或使用 --page-system pdf 按PDF页序定位。')
    return hits[0]['pdf_page']

def topic_terms(query):
    topics=json.loads((ROOT/'references/topics.json').read_text(encoding='utf8'))
    q=norm(query);out=[]
    for v in topics:
        if any(norm(t) in q for t in v['triggers']):out.extend(v['search_terms'])
    return list(dict.fromkeys(norm(t) for t in out))

def search(query,top=6,start=1,end=9999,expand=True,page_system='pdf',group=None):
    q=norm(query)
    if not q:return {'status':'empty_query','results':[]}
    terms=topic_terms(query) if expand else []
    query_tokens=set(tokens(query));expanded=set(t for s in terms for t in tokens(s))-query_tokens
    weights={t:1.0 for t in query_tokens};weights.update({t:0.35 for t in expanded})
    chunks=[]
    for p in pages():
        if group and p['pagination_group']!=group:continue
        value=p['pdf_page'] if page_system=='pdf' else (int(p['printed_page']) if p['printed_page'] else None)
        if value is None:
            if not (start==1 and end==9999):continue
        elif not start<=value<=end:continue
        clean=norm(p['text'])
        for pos in range(0,len(clean),450):
            text=clean[pos:pos+650]
            if not text:continue
            chunks.append((p,text,collections.Counter(tokens(text))))
    if not chunks:return {'status':'no_results','results':[]}
    df=collections.Counter(t for _,_,cnt in chunks for t in cnt)
    av=sum(sum(c.values()) for _,_,c in chunks)/len(chunks) or 1
    scores=[]
    for p,txt,c in chunks:
        if not expand and q not in txt:continue
        dl=sum(c.values());score=0
        matched=[t for t in weights if t in c]
        # Require a phrase, an expanded topic, or >=2 original bigrams on long natural-language queries.
        direct=len(query_tokens&c.keys());phrases=[t for t in terms if t in txt]
        if q not in txt and not phrases and direct<min(2,len(query_tokens)):continue
        for t in matched:
            idf=math.log(1+(len(chunks)-df[t]+.5)/(df[t]+.5))
            score+=weights[t]*idf*c[t]*2.2/(c[t]+1.2*(.25+.75*dl/av))
        score+=8*(q in txt)+sum(2 for t in phrases)
        title=norm(p['section']);score+=sum(.8 for t in query_tokens if t in title)
        if 18<=p['pdf_page']<=24:score*=0.25  # Contents pages are navigation, not substantive evidence.
        if score<=0:continue
        scores.append((score,p,txt,matched,phrases))
    scores.sort(key=lambda x:(-x[0],x[1]['pdf_page']));seen=set();results=[]
    for score,p,txt,matched,phrases in scores:
        if p['pdf_page'] in seen:continue
        seen.add(p['pdf_page'])
        candidates=[txt.find(t) for t in [q]+phrases+sorted(matched,key=lambda x:-len(x)) if t in txt]
        at=min(candidates) if candidates else 0;lo=max(0,at-100)
        results.append({'pdf_page':p['pdf_page'],'printed_page':p['printed_page'],'printed_page_status':p['printed_page_status'],'section':p['section'],'score':round(score,3),'matched_terms':sorted(matched),'expanded_phrase_matches':phrases,'excerpt_normalized_ocr':txt[lo:lo+430],'ocr_mean_confidence':p['ocr_mean_confidence'],'pagination_group':p['pagination_group'],'printed_page_location':p['printed_page_location'],'citation':citation(p),'warning':'排名分数不是证据置信度；本段已去空白，逐字引用须读取原页并看图。'})
        if len(results)>=top:break
    return {'status':'found' if results else 'no_results','query':query,'expanded_terms':terms,'scope':{'page_system':page_system,'range':[start,end],'group':group},'results':results}

def read_page(page,context=0,page_system='printed',group='正文'):
    page=resolve_page(page,page_system,group)
    allp=pages()
    if not 1<=page<=len(allp):raise ValueError(f'page must be 1..{len(allp)}')
    if not 0<=context<=3:raise ValueError('context must be 0..3')
    return [{**p,'citation':citation(p)} for p in allp[max(0,page-context-1):min(len(allp),page+context)]]

def verify():
    m=json.loads((ROOT/'references/source-manifest.json').read_text())
    ps=pages();issues=[]
    if [p['pdf_page'] for p in ps]!=list(range(1,m['pages']+1)):issues.append('page_sequence_mismatch')
    keys=[(p['pagination_group'],p['printed_page']) for p in ps if p['printed_page'] is not None]
    if len(keys)!=len(set(keys)):issues.append('duplicate_printed_page_in_group')
    if any(p['printed_page_status'] not in ('footer_visual_verified','no_printed_number_visual_verified') for p in ps):issues.append('unverified_pagination')
    for key,file in [('visual_pdf_sha256','assets/source.pdf'),('corpus_sha256','assets/pages.jsonl')]:
        if hashlib.sha256((ROOT/file).read_bytes()).hexdigest()!=m[key]:issues.append(f'hash_mismatch:{file}')
    return {'ok':not issues,'issues':issues,'pages':len(ps),'empty_text_pages':[p['pdf_page'] for p in ps if not p['text'].strip()],'low_confidence_pages':[p['pdf_page'] for p in ps if p['ocr_mean_confidence']<65],'note':'完整性校验不等于OCR准确率校验。'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    s=sp.add_parser('search');s.add_argument('query');s.add_argument('--top',type=int,default=6);s.add_argument('--start',type=int,default=1);s.add_argument('--end',type=int,default=9999);s.add_argument('--literal',action='store_true')
    r=sp.add_parser('read');r.add_argument('page',type=int);r.add_argument('--context',type=int,default=0)
    t=sp.add_parser('toc');t.add_argument('--query',default='')
    sp.add_parser('verify')
    r=sp.add_parser('render');r.add_argument('page',type=int);r.add_argument('--out',required=True)
    for name in ('search','read','render'):
        parser=sp.choices[name]
        parser.add_argument('--page-system',choices=['printed','pdf'],default='printed')
        parser.add_argument('--group',default=None if name=='search' else '正文')
    args=p.parse_args()
    try:
        if args.cmd=='search':
            if not 1<=args.top<=20 or args.start<1 or args.end<args.start:raise ValueError('invalid top/page bounds')
            result=search(args.query,args.top,args.start,args.end,not args.literal,args.page_system,args.group)
        elif args.cmd=='read':result=read_page(args.page,args.context,args.page_system,args.group)
        elif args.cmd=='toc':
            ps=pages()
            result=[{'level':x[0],'title':x[1],'pdf_page':x[2],'citation':citation(ps[x[2]-1])} for x in json.loads((ROOT/'references/toc.json').read_text()) if norm(args.query) in norm(x[1])]
        elif args.cmd=='verify':result=verify()
        else:
            import fitz
            args.page=resolve_page(args.page,args.page_system,args.group)
            d=fitz.open(ROOT/'assets/source.pdf')
            if not 1<=args.page<=len(d):raise ValueError('page out of range')
            dest=pathlib.Path(args.out);dest.parent.mkdir(parents=True,exist_ok=True)
            d[args.page-1].get_pixmap(matrix=fitz.Matrix(2,2)).save(dest)
            result={'image_path':str(dest.resolve()),'pdf_page':args.page,'citation':citation(pages()[args.page-1])}
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if args.cmd=='verify' and not result['ok']:sys.exit(2)
    except (ValueError,FileNotFoundError,ImportError) as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
