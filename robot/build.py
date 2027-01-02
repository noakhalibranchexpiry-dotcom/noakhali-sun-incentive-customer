import re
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
price={};plist={}
prev3=set(months[:3]); window=set(months)
print('window',months)
def dstr(s):
    s=str(s or '').strip()
    for f in ('%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%Y/%m/%d','%m/%d/%Y'):
        try: return datetime.datetime.strptime(s[:10],f).strftime('%d-%b')
        except: pass
    return s[:10]
def num(v):
    try: return float(str(v).replace(',','') or 0)
    except: return 0.0
inv=collections.defaultdict(lambda:collections.defaultdict(float))
invn=collections.defaultdict(lambda:collections.defaultdict(float));inv3n=collections.defaultdict(lambda:collections.defaultdict(float));retn=collections.defaultdict(lambda:collections.defaultdict(float));ret3n=collections.defaultdict(lambda:collections.defaultdict(float))
inv3=collections.defaultdict(lambda:collections.defaultdict(float)); ret3=collections.defaultdict(lambda:collections.defaultdict(float)); detail={}
offer=collections.defaultdict(float)
sale4=set(); salebeat={}; salecsr={}; prevsale=collections.defaultdict(float); prevret=collections.defaultdict(float); activeprev=set()
mode=open(os.path.join(dl,'mode.txt')).read().strip() if os.path.exists(os.path.join(dl,'mode.txt')) else 'full'
print('mode',mode)
for fn in ('7634.csv','7712.csv','7719.csv'):
    hdr=next(csv.reader(open(os.path.join(dl,fn),encoding='utf-8-sig')))
    print(fn,hdr)
    if fn=='7719.csv':
        rd=csv.DictReader(open(os.path.join(dl,fn),encoding='utf-8-sig'))
        rows=list(rd); print('7719 rows',len(rows))
        [print('7719 sample',r) for r in rows[:2]]
if mode!='full':
    c=json.load(open(os.path.join(root,'prev3.json'),encoding='utf-8'))
    prevsale.update(c['sale']); prevret.update(c['ret']); sale4.update(c['active']); detail.update(c.get('detail',{}))
    salebeat.update({o:('',b) for o,b in c.get('beat',{}).items()}); salecsr.update(c.get('csr',{}))
    print('prev3 cache',c['date'],c['months'],'active',len(c['active']))
lines=collections.defaultdict(lambda:collections.defaultdict(list)); lastinv=''
divraw={};divmap={};divinv={};retlines=collections.defaultdict(lambda:collections.defaultdict(list))
for k,v in json.load(open(os.path.join(root,'robot','division.json'),encoding='utf-8')).items():
    for c in v.split(','):divmap[c]=k
saleinfo={}
with open(os.path.join(dl,'7634.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        ym=(r['Invoice_Date'] or '')[:7]
        if ym not in window: continue
        if not any(str(v or '').strip().lower() in {'mhlnoakhali0'+str(i) for i in range(1,8)} for v in r.values()): continue
        ct=next((str(v).strip() for k,v in r.items() if k and 'reat' in k.lower() and v and ':' in str(v)),'')
        cand=(r['Invoice_Date'] or '')[:10]+(' '+ct if ct else '')
        if cand>lastinv: lastinv=cand
        _rk=globals().get('_rk') or next((k for k in r if k and 'rate' in k.lower() and 'vat' in k.lower()),'');globals()['_rk']=_rk;_uk=globals().get('_uk') or next((k for k in r if k and 'upc' in k.lower()),'');globals()['_uk']=_uk;_bp=round(num(r.get(_rk))*num(r.get(_uk)),2) if _rk and _uk else 0
        if _bp>0: price.setdefault((r.get('Material_Code') or '').strip(),[(r.get('Material_Description') or '').strip(),{}])[1].setdefault((r['Invoice_Date'] or '')[:10],set()).add(_bp)
        _cd=(r.get('Material_Code') or '').strip();_dt=(r['Invoice_Date'] or '')[:10];_tb=round(num(r.get('TP_Per_Unit'))*num(r.get(_uk)),2) if _uk else 0
        if _bp>0 and _cd and (_cd not in plist or (_dt,_bp)>=(plist[_cd][0],plist[_cd][4])): plist[_cd]=[_dt,(r.get('Material_Description') or '').strip(),num(r.get(_uk)),_tb,_bp]
        oid=r['Outlet_ID'].strip(); sale4.add(oid)
        dk=((r['Invoice_Date'] or '')[:10],oid,(r.get('Material_Code') or '').strip());dv=divraw.setdefault(dk,[(r.get('Material_Description') or '').strip(),0,0,(r.get('Route') or '').strip(),(r.get('DSE_Code') or '').strip().lower(),0,0]);dv[1]+=num(r.get('TP_Value'));dv[5]+=num(r.get('Box'))
        divinv[r['Invoice_No'].strip()]=[(r['Invoice_Date'] or '')[:10],(r.get('Route') or '').strip(),(r.get('DSE_Code') or '').strip().lower(),oid,(r.get('Outlet_Name') or '').strip(),0,(r.get('SAP_Code') or '').strip()[:2]]
        _sb=(r.get('Route') or '').strip()
        if _sb and ym>=salebeat.get(oid,('',''))[0]: salebeat[oid]=(ym,_sb)
        _sc=(r.get('DSE_Code') or '').strip().lower()
        if _sc in {'mhlnoakhali0'+str(i) for i in range(1,8)}: salecsr[oid]=_sc
        if ym==YM and oid not in saleinfo: saleinfo[oid]={'outlet':oid,'name':(r.get('Outlet_Name') or '').strip(),'sun':(r.get('Outlet_Code') or '').strip(),'addr':(r.get('Town') or '').strip(),'owner':'','phone':'','type':(r.get('Outlet_Type') or '').strip(),'beat':(r.get('Route') or '').strip(),'csr':(r.get('DSE_Code') or '').strip().lower(),'created':''}
        if mode=='full' or ym==YM:
            ck=ym+'-'+str((int(r['Invoice_Date'][8:10])-1)//10+1)
            lines[ck][r['Invoice_No'].strip()].append([(r.get('Material_Code') or '').strip(),(r.get('Material_Description') or '').strip(),(r.get('Size') or '').strip(),(r.get('Batch') or '').strip(),(r.get('Expiry_Date') or '')[:10],num(r.get('Quantity')),num(r.get('Box')),round(num(r.get('TP_Per_Unit')),2),round(num(r.get('TP_Value')),2),round(num(r.get('Net_Discount_Value')),2),round(num(r.get('Net_Promotion_Value'))+num(r.get('Net_Free_Item_Value')),2),round(num(r.get('VAT(17.4%)')),2),round(num(r.get('Net_Line_Value')),2)])
        if ym in prev3: prevsale[oid]+=num(r.get('TP_Value')); activeprev.add(oid); inv3[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']),(r.get('SAP_Code') or '').strip()[:2])]+=num(r.get('TP_Value'));inv3n[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']),(r.get('SAP_Code') or '').strip()[:2])]+=num(r.get('Net_Line_Value'))
        if ym!=YM: continue
        inv[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']),(r.get('SAP_Code') or '').strip()[:2])]+=num(r.get('TP_Value'));invn[oid][(r['Invoice_No'].strip(),dstr(r['Invoice_Date']),(r.get('SAP_Code') or '').strip()[:2])]+=num(r.get('Net_Line_Value'))
        offer[oid]+=num(r['Net_Discount_Value'])+num(r['Net_Promotion_Value'])+num(r['Net_Free_Item_Value'])
for ck,v in lines.items():
    json.dump(v,open(os.path.join(outdir,'lines-'+ck+'.json'),'w',encoding='utf-8'),separators=(',',':'))
    print('lines',ck,len(v),'invoices')
_ev=[]
for _code,(_nm,_days) in price.items():
    _prev=None
    for _d in sorted(_days):
        _p=max(_days[_d])
        if _prev is not None and abs(_p-_prev)>=1: _ev.append({'date':_d,'name':_nm,'old':_prev,'new':_p})
        if _prev is None or abs(_p-_prev)>=1: _prev=_p
_seen=set();_ded=[]
for _e in sorted(_ev,key=lambda x:x['date']):
    _k=(_e['name'],round(min(_e['old'],_e['new'])),round(max(_e['old'],_e['new'])))
    if _k in _seen: continue
    _seen.add(_k);_ded.append(_e)
_ev=_ded
_ev.sort(key=lambda x:(x['date'],x['name']),reverse=True)
_td=lastinv[:10]
_f=lambda k:'%04d-%02d'%(int(YM[:4])-((int(YM[5:7])-k)<1),(int(YM[5:7])-k)%12 or 12)
try:
 _oldp=json.load(open(os.path.join(root,'price.json'),encoding='utf-8'))
 _have={(e['date'],e['name'],e['old'],e['new']) for e in _ev}
 for _e in _oldp.get('today',[])+_oldp.get('month',[])+_oldp.get('last3',[]):
  _k=(_e['date'],_e['name'],_e['old'],_e['new'])
  if _k not in _have and abs(_e['new']-_e['old'])>=1: _ev.append(_e);_have.add(_k)
 _ev.sort(key=lambda x:(x['date'],x['name']),reverse=True)
 if not _td: _td=_oldp.get('updated','')
except Exception as _ex: print('old price merge nai',_ex)
json.dump({'updated':_td,'today':[e for e in _ev if e['date']==_td],'month':[e for e in _ev if e['date'][:7]==YM],'last3':[e for e in _ev if _f(3)<=e['date'][:7]<_f(0)]},open(os.path.join(outdir,'price.json'),'w',encoding='utf-8'),separators=(',',':'))
print('price changes today',len([e for e in _ev if e['date']==_td]),'month',len(_ev))
try:
 _rd=csv.DictReader(open(os.path.join(dl,'7698.csv'),encoding='utf-8-sig'));_invrows=list(_rd)
 print('7698 rows',len(_invrows),'cols',_rd.fieldnames)
 _stock={};_invinfo={};_batches={};_mm=[];_byprice={}
 for _r in _invrows:
  _cd=(_r.get('SKU_Code') or '').strip()
  if not _cd:continue
  _q=num(_r.get('Salable Stock (Box)'));_stock[_cd]=round(_stock.get(_cd,0)+_q,2)
  if _q>0:
   _bk=next((k for k in _r if k.strip().lower()=='batch'),next((k for k in _r if 'batch' in k.lower() and 'id' not in k.lower()),''))
   _batches.setdefault(_cd,[]).append([(_r.get(_bk) or '').strip() if _bk else '',(_r.get('Expiry_Date') or '').strip(),_q,(_r.get('SAP_Code') or '').strip()])
   _gk=(round(num(_r.get('Mrp'))*num(_r.get('UPC')),2),round(num(_r.get('TP_Price_Without_Vat'))*num(_r.get('UPC')),2));_g=_byprice.setdefault(_cd,{}).setdefault(_gk,[0,[],num(_r.get('VAT(%)'))]);_g[0]=round(_g[0]+_q,2);_g[1].append(_batches[_cd][-1])
  _key=(num(_r.get('Salable Stock (Box)'))>0,_r.get('Expiry_Date') or '')
  if _cd not in _invinfo or _key>=_invinfo[_cd][0]:_invinfo[_cd]=[_key,(_r.get('SKU') or '').strip(),num(_r.get('UPC')),round(num(_r.get('Mrp'))*num(_r.get('UPC')),2),round(num(_r.get('TP_Price_Without_Vat'))*num(_r.get('UPC')),2),num(_r.get('VAT(%)'))]
 for _v in _batches.values():_v.sort(key=lambda x:x[1])
 print('7698 batch cols',[_k for _k in (_invrows[0] if _invrows else {}) if 'batch' in _k.lower() or 'sap' in _k.lower()])
 print('7698 stock codes',len(_stock),'positive',sum(1 for _v in _stock.values() if _v>0))
except Exception as _ex:
 _invrows=[];_stock={};_invinfo={};_batches={};_mm=[];_byprice={};print('7698 nai',_ex)
try:_old=json.load(open(os.path.join(root,'pricelist.json'),encoding='utf-8'))['rows']
except Exception:_old=[]
_rows=[];_seen=set();_chg=0
for _e in _old:
 _cd=_e['code'];_seen.add(_cd)
 if _cd in plist:
  _dt,_nm,_upc,_tp,_tot=plist[_cd];_tp=_tp or round(_tot/1.174,2)
  if abs(_tot-_e.get('total',0))>=0.01:_chg+=1;print('pricelist change',_cd,_nm,_e.get('total'),'->',_tot)
  _e=dict(_e,name=_nm or _e['name'],div=divmap.get(_cd,_e.get('div','')),upc=_upc,tp=_tp,vat=round(_tot-_tp,2),total=_tot,mrp=_e.get('mrp',0))
 if _cd in _invinfo and _stock.get(_cd,0)>0 and (abs(num(_e.get('tp'))-_invinfo[_cd][4])>0.01 or (_e.get('mrp') and abs(num(_e.get('mrp'))-_invinfo[_cd][3])>0.01)):_mm.append([_cd,_e.get('name'),'site tp/mrp',_e.get('tp'),_e.get('mrp'),'inv tp/mrp',_invinfo[_cd][4],_invinfo[_cd][3]])
 _e=dict(_e,stock=_stock.get(_cd,0),batches=_batches.get(_cd,[]),mrp=_e.get('mrp',0) or (_invinfo[_cd][3] if _cd in _invinfo else 0))
 _rows.append(_e)
for _cd in plist:
 if _cd not in _seen:
  _dt,_nm,_upc,_tp,_tot=plist[_cd];_tp=_tp or round(_tot/1.174,2)
  _rows.insert(0,{'code':_cd,'name':_nm,'div':divmap.get(_cd,'No Division'),'upc':_upc,'tp':_tp,'vat':round(_tot-_tp,2),'total':_tot,'mrp':(_invinfo[_cd][3] if _cd in _invinfo else 0),'stock':_stock.get(_cd,0),'batches':_batches.get(_cd,[])});_seen.add(_cd);print('pricelist new',_cd,_nm)
print('price mismatch count',len(_mm));[print('price mismatch',_m) for _m in _mm]
for _cd,_qty in _stock.items():
 if _qty>0 and _cd not in _seen and _cd in _invinfo:
  _k,_nm,_upc,_mrp,_tp,_vatp=_invinfo[_cd];_tot=round(_tp*(1+_vatp/100),2)
  _rows.insert(0,{'code':_cd,'name':_nm,'div':divmap.get(_cd,'No Division'),'upc':_upc,'tp':_tp,'vat':round(_tot-_tp,2),'total':_tot,'mrp':_mrp,'stock':_qty,'batches':_batches.get(_cd,[])});print('pricelist inventory new',_cd,_nm,_qty)
_exp=[];_seen2=set()
for _e in _rows:
 if _e['code'] in _seen2:continue
 _seen2.add(_e['code']);_gs=_byprice.get(_e['code'],{})
 if len(_gs)>1:
  for (_mrp,_tp),(_q,_bs,_vp) in sorted(_gs.items()):
   _tot=round(_tp*(1+_vp/100),2);_exp.append(dict(_e,mrp=_mrp,tp=_tp,vat=round(_tot-_tp,2),total=_tot,stock=_q,batches=sorted(_bs,key=lambda x:x[1])));print('dual price',_e['code'],_e['name'],'mrp',_mrp,'tp',_tp,'stock',_q)
 else:_exp.append(_e)
_rows=_exp
if _invrows:
 _prows=[];_pos=set();_latest={}
 try:
  _dov=json.load(open('robot/div_override.json',encoding='utf-8'))
 except Exception:
  _dov={}
 for _r in _invrows:
  _cd=(_r.get('SKU_Code') or '').strip()
  if not _cd:continue
  _exd=(_r.get('Expiry_Date') or '').strip()
  if _cd not in _latest or _exd>=_latest[_cd][0]:_latest[_cd]=[_exd,_r]
  _q=num(_r.get('Salable Stock (Box)'))
  if _q>0:
   _pos.add(_cd);_upc=num(_r.get('UPC'));_tp=round(num(_r.get('TP_Price_Without_Vat'))*_upc,2);_tot=round(_tp*(1+num(_r.get('VAT(%)'))/100),2);_bk=next((k for k in _r if k.strip().lower()=='batch'),'')
   _prows.append({'code':_cd,'name':(_r.get('SKU') or '').strip(),'div':_dov.get(_cd,divmap.get(_cd,'No Division')),'batch':(_r.get(_bk) or '').strip() if _bk else '','expiry':_exd,'upc':_upc,'tp':_tp,'vat':round(_tot-_tp,2),'total':_tot,'mrp':round(num(_r.get('Mrp'))*_upc,2),'stock':_q,'batches':[]})
 for _cd,(_exd,_r) in _latest.items():
  if _cd not in _pos:
   _upc=num(_r.get('UPC'));_tp=round(num(_r.get('TP_Price_Without_Vat'))*_upc,2);_tot=round(_tp*(1+num(_r.get('VAT(%)'))/100),2)
   _prows.append({'code':_cd,'name':(_r.get('SKU') or '').strip(),'div':_dov.get(_cd,divmap.get(_cd,'No Division')),'batch':'','expiry':'','upc':_upc,'tp':_tp,'vat':round(_tot-_tp,2),'total':_tot,'mrp':round(num(_r.get('Mrp'))*_upc,2),'stock':0,'batches':[]})
 _rows=_prows;print('pricelist batch rows',len(_rows),'unique',len(_latest),'zero',len(_latest)-len(_pos))
json.dump({'rows':_rows},open(os.path.join(outdir,'pricelist.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('pricelist',len(_rows),'from invoice',len(plist),'changed',_chg)
ret=collections.defaultdict(lambda:collections.defaultdict(float))
with open(os.path.join(dl,'7712.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        ym=(r['Invoice_Date'] or '')[:7]
        if ym not in window: continue
        oid=r['Outlet_ID'].strip()
        cd=next((v for k,v in r.items() if k and 'reat' in k.lower() and v),r['Invoice_Date'])
        dk=((r['Invoice_Date'] or '')[:10],oid,(r.get('Material_Code') or '').strip());dv=divraw.setdefault(dk,[(r.get('Material_Description') or '').strip(),0,0,(r.get('Route') or '').strip(),(r.get('DSE_Code') or r.get('Login_ID') or '').strip().lower(),0,0]);dv[2]+=num(r.get('TP_Value'));dv[6]+=num(r.get('Box'))
        divinv[r['Invoice_No'].strip()]=[(r['Invoice_Date'] or '')[:10],(r.get('Route') or '').strip(),(r.get('DSE_Code') or r.get('Login_ID') or '').strip().lower(),oid,(r.get('Outlet_Name') or '').strip(),1,(r.get('SAP_Code') or '').strip()[:2]]
        if mode=='full' or ym==YM:
            ck=cd[:7]+'-'+str((int(cd[8:10])-1)//10+1)
            retlines[ck][r['Invoice_No'].strip()].append([(r.get('Material_Code') or '').strip(),(r.get('Material_Description') or '').strip(),(r.get('Size') or '').strip(),(r.get('Batch') or '').strip(),(r.get('Expiry_Date') or '')[:10],num(r.get('Quantity')),num(r.get('Box')),round(num(r.get('TP_Per_Unit')),2),round(num(r.get('TP_Value')),2),0,0,0,round(num(r.get('TP_Value')),2)])
        if ym in prev3: prevret[oid]+=num(r.get('TP_Value')); ret3[oid][(r['Invoice_No'].strip(),dstr(cd),(r['Reason'] or '-').replace('Saleable - ',''),(r.get('SAP_Code') or '').strip()[:2],dstr(r['Invoice_Date']))]+=num(r.get('TP_Value'));ret3n[oid][(r['Invoice_No'].strip(),dstr(cd),(r['Reason'] or '-').replace('Saleable - ',''),(r.get('SAP_Code') or '').strip()[:2],dstr(r['Invoice_Date']))]+=num(r.get('Net_Line_Value'))
        if ym!=YM: continue
        ret[oid][(r['Invoice_No'].strip(),dstr(cd),(r['Reason'] or '-').replace('Saleable - ',''),(r.get('SAP_Code') or '').strip()[:2],dstr(r['Invoice_Date']))]+=num(r.get('TP_Value'));retn[oid][(r['Invoice_No'].strip(),dstr(cd),(r['Reason'] or '-').replace('Saleable - ',''),(r.get('SAP_Code') or '').strip()[:2],dstr(r['Invoice_Date']))]+=num(r.get('Net_Line_Value'))
for ck,v in retlines.items():
    json.dump(v,open(os.path.join(outdir,'retlines-'+ck+'.json'),'w',encoding='utf-8'),separators=(',',':'))
    print('retlines',ck,len(v),'invoices')
exp=collections.defaultdict(lambda:collections.defaultdict(float)); exp3=collections.defaultdict(lambda:collections.defaultdict(float)); explines=collections.defaultdict(dict)
with open(os.path.join(dl,'7862.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        ym=(r['Return_Date'] or '')[:7]
        if ym not in window: continue
        if not any(k and 'dse' in k.lower() and str(v or '').strip().lower() in {'mhlnoakhali0'+str(i) for i in range(1,8)} for k,v in r.items()): continue
        (exp if ym==YM else exp3)[r['Outlet_ID'].strip()][(r['Document_ID'].strip(),dstr(r['Return_Date']))]+=num(r['Return_Value'])
        keep=[(k,str(v).strip()) for k,v in r.items() if k and v and str(v).strip() and any(t in k.lower() for t in ('material','product','sku','item','batch','expiry','size','qty','quantity','box','tp','price','rate','value','amount','free','discount','vat','net','reason')) and not any(t in k.lower() for t in ('outlet','document','distributor','route','dse','login','phone','return_date'))]
        if keep: explines[ym].setdefault(r['Document_ID'].strip(),[]).append(keep)
[json.dump(v,open(os.path.join(outdir,'explines-'+k+'.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')) for k,v in explines.items()]
print('explines',{k:len(v) for k,v in explines.items()})
master={}
with open(os.path.join(dl,'6421.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        oid=(r.get('Outlet_ID') or '').strip()
        if not oid or oid in master: continue
        master[oid]={'outlet':oid,'name':(r.get('Outlet_Name') or '').strip(),'sun':(r.get('Outlet_Erp_ID') or '').strip(),'addr':(r.get('Address') or '').strip(),'owner':(r.get('Owner_Name') or '').strip(),'phone':(lambda p:'0'+p[-10:] if len(p)>=10 and p[-10]=='1' else p)(''.join(ch for ch in (r.get('Phone_No') or '') if ch.isdigit())),'type':(r.get('Type') or '').strip(),'beat':(r.get('Beat') or '').strip(),'csr':(r.get('Login_ID') or '').strip(),'created':(r.get('Created_Date') or '').strip()}
print('missing in master',[(o,saleinfo[o]['name'],saleinfo[o]['csr'],saleinfo[o]['beat']) for o in saleinfo if o not in master])
print('master',len(master),'sale4',len(sale4),'in master with sale',len(sale4 & set(master)))
divagg={};unmap={};divprods={}
for (dt,oid,code),(nm,ov,rv,rt,cs,ob,rb) in divraw.items():
    m=master.get(oid) or saleinfo.get(oid) or {}
    rt=rt or m.get('beat','');cs=cs or m.get('csr','')
    if cs not in {'mhlnoakhali0'+str(i) for i in range(1,8)}:continue
    dv=divmap.get(code,'')
    if not dv:unmap[code]=[nm,round(unmap.get(code,[nm,0])[1]+ov-rv,2)]
    divprods[code]=[nm,dv];a=divagg.setdefault((dt,rt,cs,code),[dt,rt,cs,code,0,0,0,0]);a[4]+=round(ov,2);a[5]+=round(rv,2);a[6]+=round(ob,2);a[7]+=round(rb,2)
if mode!='full':
    try:
        _old=json.load(open(os.path.join(root,'div.json'),encoding='utf-8'))
        for _row in _old['rows']:
            _d,_x,_y,_cd,_o,_r=_row[:6];_ob=_row[6] if len(_row)>6 else 0;_rb=_row[7] if len(_row)>7 else 0
            if _d[:7]==YM: continue
            _rt=_old['routes'][_x];_cs=_old['csrs'][_y]
            a=divagg.setdefault((_d,_rt,_cs,_cd),[_d,_rt,_cs,_cd,0,0,0,0]);a[4]+=_o;a[5]+=_r;a[6]+=_ob;a[7]+=_rb
            if _cd in _old.get('prods',{}): divprods.setdefault(_cd,_old['prods'][_cd])
        print('div cache merged',len(divagg))
    except Exception as e: print('div cache skip',e)
_inv=[]
for _no,(_d,_rt,_cs,_oid,_nm,_tp,*_x) in divinv.items():
    _m=master.get(_oid) or saleinfo.get(_oid) or {};_rt=_rt or _m.get('beat','');_cs=_cs or _m.get('csr','');_nm=_nm or _m.get('name','') or _oid
    if _cs in {'mhlnoakhali0'+str(i) for i in range(1,8)}:_inv.append([_d,_rt,_cs,_nm,_no,_tp,_x[0] if _x else ''])
if mode!='full':
    try:
        _seen={x[4] for x in _inv}
        for _x in _old.get('inv',[]):
            if _x[0][:7]!=YM and _x[4] not in _seen:_inv.append([_x[0],_old['routes'][_x[1]],_old['csrs'][_x[2]],_x[3],_x[4],_x[5],_x[6] if len(_x)>6 else ''])
    except Exception as e:print('inv cache skip',e)
_rts=sorted({a[1] for a in divagg.values()}|{x[1] for x in _inv});_css=sorted({a[2] for a in divagg.values()}|{x[2] for x in _inv});_ri={x:i for i,x in enumerate(_rts)};_ci={x:i for i,x in enumerate(_css)};_rows=[[a[0],_ri[a[1]],_ci[a[2]],a[3],round(a[4],2),round(a[5],2),round(a[6],2),round(a[7],2)] for a in divagg.values()]
json.dump({'rows':_rows,'routes':_rts,'csrs':_css,'prods':divprods,'unmapped':[[k]+v for k,v in sorted(unmap.items())],'inv':[[x[0],_ri[x[1]],_ci[x[2]],x[3],x[4],x[5],x[6] if len(x)>6 else ''] for x in _inv]},open(os.path.join(outdir,'div.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('div rows',len(divagg),'UNMAPPED',sorted(unmap.items()))
def lists(oid):
    i=[{'no':k[0],'date':k[1],'amt':round(v,2),'net':round(invn[oid].get(k,0),2),'sap':k[2] if len(k)>2 else ''} for k,v in sorted(inv[oid].items(),key=lambda x:x[0][1])]
    t=[{'no':k[0],'date':k[1],'reason':k[2],'amt':round(v,2),'net':round(retn[oid].get(k,0),2),'sap':k[3] if len(k)>3 else '','idate':k[4] if len(k)>4 else ''} for k,v in sorted(ret[oid].items(),key=lambda x:x[0][1])]
    e=[{'no':k[0],'date':k[1],'amt':round(v,2),'sap':k[2] if len(k)>2 else ''} for k,v in sorted(exp[oid].items(),key=lambda x:x[0][1])]
    return i,t,e
def lists3(oid):
    if oid in detail: return detail[oid][0],detail[oid][1],(detail[oid][2] if len(detail[oid])>2 else [])
    i=[{'no':k[0],'date':k[1],'amt':round(v,2),'net':round(inv3n[oid].get(k,0),2),'sap':k[2] if len(k)>2 else ''} for k,v in sorted(inv3[oid].items(),key=lambda x:x[0][1])]
    t=[{'no':k[0],'date':k[1],'reason':k[2],'amt':round(v,2),'net':round(ret3n[oid].get(k,0),2),'sap':k[3] if len(k)>3 else '','idate':k[4] if len(k)>4 else ''} for k,v in sorted(ret3[oid].items(),key=lambda x:x[0][1])]
    e3=[{'no':k[0],'date':k[1],'amt':round(v,2),'sap':k[2] if len(k)>2 else ''} for k,v in sorted(exp3[oid].items(),key=lambda x:x[0][1])]
    return i,t,e3
def figures(oid):
    i,t,e=lists(oid)
    order=round(sum(x['amt'] for x in i),2); cmret=round(sum(x['amt'] for x in t),2); gross=round(order-cmret,2)
    expiry=round(sum(x['amt'] for x in e),2)
    i3,t3,e3=lists3(oid)
    return i,t,e,gross,expiry,round(prevsale[oid]-prevret[oid],2),round(prevsale[oid],2),round(prevret[oid],2),order,cmret,i3,t3,e3,round(sum(x['amt'] for x in e3),2)
ref=json.load(open(os.path.join(root,'reference.json'),encoding='utf-8'))
_y,_m=int(YM[:4]),int(YM[5:7]); _pm=f'{_y-1}-12' if _m==1 else f'{_y}-{_m-1:02d}'
if ref.get('inc_month')!=_pm:
    for _c in ref['inc']: _c['lastinc']=0
cust=[]
for c in ref['inc']:
    oid=c['outlet']; i,t,e,gross,expiry,prev,l3mo,l3mr,order,cmret,i3,t3,e3,l3me=figures(oid)
    base=dict(c); base.update(master.get(oid,{}))
    if not base.get('beat'): base['beat']=(saleinfo.get(oid) or {}).get('beat','') or salebeat.get(oid,('',''))[1] or c.get('beat','')
    if not base.get('csr'): base['csr']=(saleinfo.get(oid) or {}).get('csr','') or salecsr.get(oid,'') or c.get('csr','')
    cust.append({**base,'two':'No','gross':gross,'order':order,'cmret':cmret,'offer':round(offer[oid],2),'expiry':expiry,'net':round(gross-round(offer[oid],2)-expiry-c['lastinc'],2),'prev3':prev,'l3mo':l3mo,'l3mr':l3mr,'inv':i,'ret':t,'inv3':i3,'ret3':t3,'exp':e,'exp3':e3,'l3me':l3me,'inc':'Yes'})
incmap={c['outlet']:c for c in cust}
refmap={c['outlet']:c for c in ref.get('all',[])}
allcust=[]
for oid in sale4|set(incmap)|{o for o in set(exp3)|set(detail) if master.get(o,{}).get('csr','').lower().split(',')[0] in {'mhlnoakhali0'+str(i) for i in range(1,8)}}|{o for o,m in master.items() if m['created'].startswith(YM) and m['csr'].lower() in {'mhlnoakhali0'+str(i) for i in range(1,8)}}:
    i,t,e,gross,expiry,prev,l3mo,l3mr,order,cmret,i3,t3,e3,l3me=figures(oid)
    fallback={k:incmap[oid].get(k,'') for k in ('outlet','name','sun','addr','owner','phone','type','beat','csr')} if oid in incmap else saleinfo.get(oid) or ({'owner':'','phone':'','type':'','created':'',**refmap[oid]} if oid in refmap else None)
    if oid not in master and not fallback: continue
    base={**master.get(oid,fallback),'gross':gross,'order':order,'cmret':cmret,'offer':round(offer[oid],2),'expiry':expiry,'lastinc':0,'net':round(gross-round(offer[oid],2)-expiry,2),'prev3':prev,'l3mo':l3mo,'l3mr':l3mr,'inv':i,'ret':t,'inv3':i3,'ret3':t3,'exp':e,'exp3':e3,'l3me':l3me,'inc':'No'}
    if oid in incmap:
        ic=incmap[oid]
        base.update({'sun':ic['sun'],'addr':ic['addr'],'gross':ic['gross'],'order':ic['order'],'cmret':ic['cmret'],'offer':ic['offer'],'expiry':ic['expiry'],'lastinc':ic['lastinc'],'net':ic['net'],'prev3':ic['prev3'],'l3mo':ic['l3mo'],'l3mr':ic['l3mr'],'inv3':ic.get('inv3',[]),'ret3':ic.get('ret3',[]),'exp3':ic.get('exp3',[]),'l3me':ic.get('l3me',0),'inc':'Yes'})
    if not base.get('beat'): base['beat']=(saleinfo.get(oid) or {}).get('beat','') or salebeat.get(oid,('',''))[1] or (incmap.get(oid) or {}).get('beat','')
    if not base.get('csr'): base['csr']=(saleinfo.get(oid) or {}).get('csr','') or salecsr.get(oid,'') or (incmap.get(oid) or {}).get('csr','')
    allcust.append(base)
allcust.sort(key=lambda x:x['name'])
if mode=='full':
    json.dump({'date':now.strftime('%Y-%m-%d'),'months':months[:3],'sale':dict(prevsale),'ret':dict(prevret),'active':sorted(activeprev),'beat':{o:b for o,(ym,b) in salebeat.items()},'csr':salecsr,'detail':{o:lists3(o) for o in set(inv3)|set(ret3)|set(exp3)}},open(os.path.join(outdir,'prev3.json'),'w',encoding='utf-8'),separators=(',',':'))
    print('prev3 cache saved',len(activeprev))
if not lastinv:
 try:lastinv=json.load(open(os.path.join(root,'all.json'),encoding='utf-8')).get('lastinv','')
 except:lastinv=''
lastinv=datetime.datetime.strptime(lastinv[:10],'%Y-%m-%d').strftime('%d %b %Y')+(datetime.datetime.strptime(lastinv[11:16],'%H:%M').strftime(', %I:%M %p') if len(lastinv)>15 else '') if lastinv and lastinv[4]=='-' else (lastinv or '')
json.dump({'updated':now.strftime('%d %b %Y, %I:%M %p'),'lastinv':lastinv,'cust':allcust},open(os.path.join(outdir,'all.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump({'updated':now.strftime('%d %b %Y, %I:%M %p'),'cust':cust},open(os.path.join(outdir,'data.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('built',len(cust),'inc,',len(allcust),'all, gross total',sum(c['gross'] for c in cust))
# --- cross check: recount Bizom CSV vs built report ---
def recount(fn):
    rows=0; docs=set(); amt=0.0
    with open(os.path.join(dl,fn),encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if (r['Invoice_Date'] or '')[:7]!=YM: continue
            rows+=1; docs.add(r['Invoice_No'].strip()); amt+=num(r.get('TP_Value'))
    return rows,len(docs),round(amt,2)
sr,si,sa=recount('7634.csv'); rr,ri,ra=recount('7712.csv')
outs={c['outlet'] for c in allcust}
bi=sum(len(c['inv']) for c in allcust); ba=sum(x['amt'] for c in allcust for x in c['inv'])
br=sum(x['amt'] for c in allcust for x in c['ret'])
di=sum(len(inv[o]) for o in inv if o not in outs); da=round(sum(sum(inv[o].values()) for o in inv if o not in outs),2)
dr=round(sum(sum(ret[o].values()) for o in ret if o not in outs),2)
dvs=sum(a[4] for a in divagg.values() if a[0][:7]==YM);dvr=sum(a[5] for a in divagg.values() if a[0][:7]==YM)
co=round(sum(c['order'] for c in allcust),2);cr=round(sum(c['cmret'] for c in allcust),2)
cso=round(sum(c['order'] for c in allcust if c.get('beat')),2);csrr=round(sum(c['cmret'] for c in allcust if c.get('beat')),2)
nbn=sum(1 for c in allcust if not c.get('beat') and (c['order'] or c['cmret']))
nbl=[c['outlet']+' '+str(c.get('name',''))[:18]+' '+str(round(c['order'])) for c in allcust if not c.get('beat') and (c['order'] or c['cmret'])][:10]
drl=[o+' '+str(round(sum(inv[o].values()))) for o in inv if o not in outs and inv[o]][:10]
nball=[c['outlet']+' '+str(c.get('name',''))[:22]+' '+str(round(c['order'])) for c in sorted(allcust,key=lambda x:x['outlet']) if not c.get('beat')]
ok=(not nbn and di==0 and abs(dr)<=1 and abs(co-ba)<=1 and abs(cr-br)<=1 and abs(dvs-co-da)<=1 and abs(dvr-cr-dr)<=1 and si==bi+di and abs(sa-ba-da)<=1 and abs(ra-br-dr)<=1 and abs(sa-dvs)<=1 and abs(ra-dvr)<=1 and not unmap)
chk={'ok':ok,'updated':now.strftime('%d %b %Y, %I:%M %p'),'sale_rows':sr,'sale_inv':si,'sale_amt':sa,'built_inv':bi,'built_amt':round(ba,2),'drop_inv':di,'drop_amt':da,'ret_rows':rr,'ret_amt':ra,'built_ret':round(br,2),'drop_ret':dr,'div_sale':round(dvs,2),'div_ret':round(dvr,2),'unmapped':len(unmap),'cust_order':co,'cust_ret':cr,'csr_order':cso,'csr_ret':csrr,'nobeat_amt':round(co-cso,2),'nobeat_ret':round(cr-csrr,2),'nobeat_n':nbn,'nobeat_list':nbl,'drop_list':drl,'nobeat_all':nball,'nobeat_total':len(nball)}
json.dump(chk,open(os.path.join(outdir,'check.json'),'w',encoding='utf-8'))
print('CHECK',chk)
# --- credit report 7719 ---
csrs={'mhlnoakhali0'+str(i) for i in range(1,8)}
credit=[]
with open(os.path.join(dl,'7719.csv'),encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        vals=[str(v or '').strip() for v in r.values()]
        low=[v.lower() for v in vals]
        csr=next((v for v in low if v in csrs),'')
        if not csr: continue
        typ=(r.get('Outlet_Type') or '').strip().lower()
        rem=(r.get('Remarks') or '').strip()
        if typ=='credit':
            if rem and 'credit' not in rem.lower() and not re.search(r'\bait\b',rem,re.I): continue
            rem='Credit'
        elif typ=='cash':
            if not re.fullmatch(r'[\s,;.\-]*cash\s*(over\s*)?due[\s,;.\-]*',rem,re.I): continue
            rem='Cash Overdue'
        else: continue
        credit.append({'inv':(r.get('Invoice_No') or '').strip(),'outlet':(r.get('Outlet_ID') or '').strip(),'name':(r.get('Outlet_Name') or '').strip(),'beat':(r.get('Beat') or '').strip(),'date':(r.get('Invoice_Date') or '').strip()[:10],'amt':round(num(r.get('Invoice_Amount')),2),'out':round(num(r.get('Total_Outstanding')),2),'days':int(num(r.get('Total_Credit_Days'))),'remarks':rem,'sap':(r.get('SAP_Code') or '').strip(),'csr':csr,'type':typ})
credit.sort(key=lambda x:-x['out'])
json.dump({'updated':now.strftime('%d %b %Y, %I:%M %p'),'rows':credit},open(os.path.join(outdir,'credit.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('credit',len(credit),'total',sum(x['out'] for x in credit),'types',sorted(set(x['type'] for x in credit)),'csr',sorted(set(x['csr'] for x in credit)))

