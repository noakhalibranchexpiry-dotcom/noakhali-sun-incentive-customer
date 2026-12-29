import csv,json,os,sys,collections,datetime
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dl=sys.argv[1] if len(sys.argv)>1 else os.path.join(root,'downloads')
outdir=sys.argv[2] if len(sys.argv)>2 else root
now=datetime.datetime.now()
YM=now.strftime('%Y-%m')
months=[]
for i in range(3,-1,-1):
    mm=now.month-i; yy=now.year
    while mm<1: mm+=12; yy-=1
    months.append('%04d-%02d'%(yy,mm))
prev3=set(months[:3]); window=set(months)
print('window',months)
def dstr(s):
    try: return datetime.datetime.strptime(s[:10],'%Y-%m-%d').strftime('%d-%b')
    except: return s[:10]
def num(v):
    try: return float(str(v).replace(',','') or 0)
    except: return 0.0
inv=collections.defaultdict(lambda:collections.defaultdict(float))
offer=collections.defaultdict(float)
sale4=set(); prevsale=collections.defaultdict(float); prevret=collections.defaultdict(float)
with open(os.path.join(dl,'7634.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        ym=(r['Invoice_Date'] or '')[:7]
        if ym not in window: continue
        oid=r['Outlet_ID'].strip(); sale4.add(oid)
        if ym in prev3: prevsale[oid]+=num(r['Gross_Sales_Value'])
        if ym!=YM: continue
        inv[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']))]+=num(r['Gross_Sales_Value'])
        offer[oid]+=num(r['Net_Discount_Value'])+num(r['Net_Promotion_Value'])+num(r['Net_Free_Item_Value'])
ret=collections.defaultdict(lambda:collections.defaultdict(float))
with open(os.path.join(dl,'7712.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        ym=(r['Invoice_Date'] or '')[:7]
        if ym not in window: continue
        oid=r['Outlet_ID'].strip()
        if ym in prev3: prevret[oid]+=num(r['Gross_Sales_Value'])
        if ym!=YM: continue
        ret[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']),(r['Reason'] or '-').replace('Saleable - ',''))]+=num(r['Gross_Sales_Value'])
exp=collections.defaultdict(lambda:collections.defaultdict(float))
with open(os.path.join(dl,'7862.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        if not (r['Return_Date'] or '').startswith(YM): continue
        exp[r['Outlet_ID'].strip()][(r['Document_ID'].strip(),dstr(r['Return_Date']))]+=num(r['Return_Value'])
master={}
with open(os.path.join(dl,'6421.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        oid=(r.get('Outlet_ID') or '').strip()
        if not oid or oid in master: continue
        master[oid]={'outlet':oid,'name':(r.get('Outlet_Name') or '').strip(),'sun':(r.get('Outlet_Erp_ID') or '').strip(),'addr':(r.get('Address') or '').strip(),'owner':(r.get('Owner_Name') or '').strip(),'phone':(lambda p:'0'+p[-10:] if len(p)>=10 and p[-10]=='1' else p)(''.join(ch for ch in (r.get('Phone_No') or '') if ch.isdigit())),'type':(r.get('Type') or '').strip(),'beat':(r.get('Beat') or '').strip(),'csr':(r.get('Login_ID') or '').strip()}
print('master',len(master),'sale4',len(sale4),'in master with sale',len(sale4 & set(master)))
def lists(oid):
    i=[{'no':k[0],'date':k[1],'amt':round(v)} for k,v in sorted(inv[oid].items(),key=lambda x:x[0][1])]
    t=[{'no':k[0],'date':k[1],'reason':k[2],'amt':round(v)} for k,v in sorted(ret[oid].items(),key=lambda x:x[0][1])]
    e=[{'no':k[0],'date':k[1],'amt':round(v)} for k,v in sorted(exp[oid].items(),key=lambda x:x[0][1])]
    return i,t,e
def figures(oid):
    i,t,e=lists(oid)
    gross=round(sum(x['amt'] for x in i)-sum(x['amt'] for x in t))
    expiry=round(sum(x['amt'] for x in e))
    return i,t,e,gross,expiry,round(prevsale[oid]-prevret[oid])
ref=json.load(open(os.path.join(root,'reference.json'),encoding='utf-8'))
cust=[]
for c in ref['inc']:
    oid=c['outlet']; i,t,e,gross,expiry,prev=figures(oid)
    base=dict(c); base.update(master.get(oid,{}))
    cust.append({**base,'two':'No','gross':gross,'offer':round(offer[oid]),'expiry':expiry,'net':gross-expiry-c['lastinc'],'prev3':prev,'inv':i,'ret':t,'exp':e,'inc':'Yes'})
incmap={c['outlet']:c for c in cust}
allcust=[]
for oid in sale4|set(incmap):
    i,t,e,gross,expiry,prev=figures(oid)
    fallback={k:incmap[oid].get(k,'') for k in ('outlet','name','sun','addr','owner','phone','type','beat','csr')} if oid in incmap else None
    if oid not in master and not fallback: continue
    base={**master.get(oid,fallback),'gross':gross,'offer':round(offer[oid]),'expiry':expiry,'lastinc':0,'net':gross-expiry,'prev3':prev,'inv':i,'ret':t,'exp':e,'inc':'No'}
    if oid in incmap:
        ic=incmap[oid]
        base.update({'sun':ic['sun'],'addr':ic['addr'],'gross':ic['gross'],'offer':ic['offer'],'expiry':ic['expiry'],'lastinc':ic['lastinc'],'net':ic['net'],'prev3':ic['prev3'],'inc':'Yes'})
    allcust.append(base)
allcust.sort(key=lambda x:x['name'])
json.dump({'cust':allcust},open(os.path.join(outdir,'all.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump({'updated':now.strftime('%d %b %Y, %I:%M %p'),'cust':cust},open(os.path.join(outdir,'data.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('built',len(cust),'inc,',len(allcust),'all, gross total',sum(c['gross'] for c in cust))