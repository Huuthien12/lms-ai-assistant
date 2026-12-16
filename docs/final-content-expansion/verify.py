"""Offline acceptance. Run from repo root after inventory.py after. No execution of JSON strings."""
from inventory import *
import math, random, time, inspect
from copy import deepcopy

def examples():
    # Chapter 1
    def phi(gia,them=5):return gia+them
    assert [phi(0),phi(5,0),phi(5)]==[5,5,10]
    try: phi()
    except TypeError: pass
    else: raise AssertionError
    assert math.log(math.e)==1 and math.log10(1000)==3 and math.sqrt(3*3+4*4)==5
    assert math.radians(90)==math.pi/2 and math.degrees(math.pi/2)==90
    assert 'seconds' in time.sleep.__doc__ and round(12.368,1)==12.4
    assert all(1<=random.randrange(1,7)<=6 for _ in range(100))
    history=[]
    def C(): history.append('C')
    def B(): C();history.append('B')
    def A(): B();history.append('A')
    A()
    assert history==['C','B','A']
    global g
    g=4
    def tang():
        global g
        g=g+2
    tang(); tang()
    assert g==8
    def tinh(a,b,k):return a+b if k=='+' else 0  # two exercised branches only
    assert tinh(9,3,'?')+tinh(1,1,'+')==2
    def lap(f,x):return f(f(x))
    assert [all(lap(f,x)==4*x+3 for x in range(-5,6)) for f in
        [lambda t:2*t+1,lambda t:4*t+3,lambda t:2*t+3,lambda t:t*2]]==[True,False,False,False]
    def cong(x,y=1):return x+y
    assert (cong(2,9),cong(2))==(11,3)
    # Chapter 2
    s='SV.pdf'
    assert s.startswith('SV') and s.endswith('.pdf') and not s.startswith('.pdf')
    assert [8,6,4,2][2]==4 and {'An':8,'Bình':9}['Bình']==9
    a=[3,1,2];a.reverse()
    assert a==[2,1,3]
    a.reverse()
    assert a==[3,1,2] and 'ABCDE'[0:5:2]=='ACE' and list(range(7))[1:7:3]==[1,4]
    d={'x':2};d['x']=5;d['y']=2
    assert d=={'x':5,'y':2} and list(d.values())==[5,2]
    assert {2,4}.difference({1,2,3})=={4} and (1,2)+(2,3)==(1,2,2,3)
    cars=[dict(year=i) for i in [2022,2018,2020]]
    assert sorted(cars,key=lambda c:c['year']%10,reverse=True)[0]['year']==2018
    assert cars[::-1][0]['year']==2020 and sorted(cars,key=lambda c:c['year'])[0]['year']==2018
    cars.sort(key=lambda c:c['year'],reverse=True)
    assert [c['year'] for c in cars]==[2022,2020,2018]
    a=[]
    for _ in range(3):a.append([0,0])
    a[1][0]=7
    assert [r[0] for r in a]==[0,7,0]
    # Chapter 3
    x=1
    if x>0:pass
    else:x=5
    x+=2
    assert x==3
    pairs=[(a,b) for a in range(-2,3) for b in range(-2,3) if a!=b]
    assert [all(f(a,b)==min(a,b) for a,b in pairs) for f in
       [lambda a,b:b if a<b else a,lambda a,b:b if a<0 else a,lambda a,b:a if a<b else b,lambda a,b:a if a>0 else b]]==[False,False,True,False]
    assert next(n for n in [101,0,100,8] if not (n<1 or n>100))==100
    assert list(range(2,8,-1))==[] and list(range(5,-1,-1))==[5,4,3,2,1,0]
    x=12
    if x>0:y=1
    elif x>10:y=2
    else:y=3
    assert y==1
    count=0
    for x in []:
        if x<0:break
    else:count+=1
    assert count==1 and sum(1 for i in range(4) for j in range(i))==6
    s=0
    for x in [3,5,2,4]:
        if x%2==0:break
        s+=x
    assert s==8

def verify():
    examples()
    before=read(out/'hashes-before.json')
    after=read(out/'hashes-after.json')
    changes=[p for p,h in after.items() if h!=before[p]]
    assert len(changes)==8 and all(sha(Path(p))==h for p,h in after.items())
    assert read(out/'sql-start.json')['summary']==read(out/'sql-end.json')['summary']
    assert len(REVIEWED_ITEMS)==17 and len(bank['entries'])==136
    new=set(r['id'] for r in read(out/'api.json'))
    assert len(new)==118
    for i,p in enumerate(paths):
        prior=t/str(i)
        assert sha(prior)==before[p.as_posix()]
        data=read(p)
        if i==4:
            for x in data['entries']:
                for kind in ('quiz','flashcard'):
                    field='related_'+kind+'_ids'
                    x[field]=[v for v in x[field] if v not in new]
                    field=kind+'_topics'
                    if field in x:
                        x[field]={k:v for k,v in x[field].items() if k not in new}
                        if not x[field]:del x[field]
        else:
            field=['questions','flashcards'][i%2]
            data[field]=[x for x in data[field] if x['id'] not in new]
            if i==3:
                assert data['input_sha256']==sha(paths[1])
                data['input_sha256']=read(prior)['input_sha256']
        assert data==read(prior),p
    expected=['ABACDBBBDC','ACCBACDDC','DCDDCADABCB','ACDDCADCDD','ACDBACDCDD','BCBAADDBAA']
    samples=[]
    for i,row in enumerate(read(out/'inventory-after.json'),1):
        doc=row['document_id']; c=row['course']
        qs=select_curated_questions(qb,c,active,None,'mixed',1000,doc)
        fs=eligible_curated_flashcards(fb,c,active,None,'mixed',doc)
        assert (len(qs),len(fs))==(25,30)
        src=next(x for x in active if x['document_id']==doc)
        for patch in [dict(status='RETIRED'),dict(document_version_id='old'),dict(source_sha256='0'*64)]:
            docs=[dict(src,**patch)]
            assert not select_curated_questions(qb,c,docs,None,'mixed',1000,doc)
            assert not eligible_curated_flashcards(fb,c,docs,None,'mixed',doc)
        other='INT1339' if c=='INT2001' else 'INT2001'
        assert not select_curated_questions(qb,other,active,None,'mixed',1000,doc)
        assert not eligible_curated_flashcards(fb,other,active,None,'mixed',doc)
        added=sorted([x for x in qs+fs if x['id'] in new],key=lambda x:x['id'])
        assert ''.join(x.get('correct_option_id','') for x in added)==expected[i-1]
        for x in added:
            field='related_'+('quiz' if 'question' in x else 'flashcard')+'_ids'
            links=[e for e in bank['entries'] if x['id'] in e[field]]
            assert len(links)==1 and x['source']['pdf_page'] in links[0]['source']['pdf_pages']
            samples.append(dict(id=x['id'],topic=x['topic'],page=x['source']['pdf_page'],knowledge=links[0]['id'],level=x['difficulty']))
    assert {s['id'] for s in samples}==new
    assert len(read(out/'journey.json'))==5 and len(read(out/'new-journey.json'))==6
    assert sum(1 for x in read(out/'browser.json') if 'opened' in x)==12
    write(out/'verified.json',dict(changed=changes,unchanged=len(after)-len(changes),added=samples))
    print('OK',len(samples),'added, old data preserved')
if __name__=='__main__':verify()
