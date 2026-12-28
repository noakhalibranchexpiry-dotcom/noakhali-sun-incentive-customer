import csv,json,os,sys,collections,datetime
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dl=sys.argv[1] if len(sys.argv)>1 else os.path.join(root,'downloads')
outdir=sys.argv[2] if len(sys.argv)>2 else root
now=datetime.datetime.now()
YM=now.strftime('%Y-%m')
def dstr(s):
    try: return datetime.datetime.strptime(s[:10],'%Y-%m-%d').strftime('%d-%b')
    except: return s[:10]
inv=collections.defaultdict(lambda:collections.defaultdict(float))
offer=collections.defaultdict(float)
with open(os.path.join(dl,'7634.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        if not r['Invoice_Date'].startswith(YM): continue
        oid=r['Outlet_ID'].strip()
        inv[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']))]+=float(r['Gross_Sales_Value'] or 0)
        offer[oid]+=float(r['Net_Discount_Value'] or 0)+float(r['Net_Promotion_Value'] or 0)+float(r['Net_Free_Item_Value'] or 0)
ret=collections.defaultdict(lambda:collections.defaultdict(float))
with open(os.path.join(dl,'7712.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        if not r['Invoice_Date'].startswith(YM): continue
        ret[r['Outlet_ID'].strip()][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']),(r['Reason'] or '-').replace('Saleable - ',''))]+=float(r['Gross_Sales_Value'] or 0)
exp=collections.defaultdict(lambda:collections.defaultdict(float))
with open(os.path.join(dl,'7862.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        if not r['Return_Date'].startswith(YM): continue
        exp[r['Outlet_ID'].strip()][(r['Document_ID'].strip(),dstr(r['Return_Date']))]+=float(r['Return_Value'] or 0)
def lists(oid):
    i=[{'no':k[0],'date':k[1],'amt':round(v)} for k,v in sorted(inv[oid].items(),key=lambda x:x[0][1])]
    t=[{'no':k[0],'date':k[1],'reason':k[2],'amt':round(v)} for k,v in sorted(ret[oid].items(),key=lambda x:x[0][1])]
    e=[{'no':k[0],'date':k[1],'amt':round(v)} for k,v in sorted(exp[oid].items(),key=lambda x:x[0][1])]
    return i,t,e
ref=json.load(open(os.path.join(root,'reference.json'),encoding='utf-8'))
cust=[]
for c in ref['inc']:
    oid=c['outlet']; i,t,e=lists(oid)
    gross=round(sum(x['amt'] for x in i)-sum(x['amt'] for x in t))
    expiry=round(sum(x['amt'] for x in e))
    cust.append({**c,'two':'No','gross':gross,'offer':round(offer[oid]),'expiry':expiry,'net':gross-expiry-c['lastinc'],'inv':i,'ret':t,'exp':e,'inc':'Yes'})
incmap={c['outlet']:c for c in cust}
allcust=[]
for c in ref['all']:
    oid=c['outlet']; i,t,e=lists(oid)
    gross=round(sum(x['amt'] for x in i)-sum(x['amt'] for x in t))
    expiry=round(sum(x['amt'] for x in e))
    base={**c,'gross':gross,'offer':0,'expiry':expiry,'lastinc':0,'net':gross-expiry,'inv':i,'ret':t,'exp':e,'inc':'No'}
    if oid in incmap:
        ic=incmap[oid]
        base.update({'sun':ic['sun'],'addr':ic['addr'],'gross':ic['gross'],'offer':ic['offer'],'expiry':ic['expiry'],'lastinc':ic['lastinc'],'net':ic['net'],'inc':'Yes'})
    allcust.append(base)
allcust.sort(key=lambda x:x['name'])
json.dump({'cust':allcust},open(os.path.join(outdir,'all.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump({'updated':now.strftime('%d %b %Y, %I:%M %p'),'cust':cust},open(os.path.join(outdir,'data.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('built',len(cust),'inc,',len(allcust),'all, gross total',sum(c['gross'] for c in cust))
