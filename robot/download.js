const puppeteer=require('puppeteer');const fs=require('fs');const path=require('path');const {execSync}=require('child_process');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const BRANCHES=['68','75','76','174','175','392','391','406','411'];
const DL=path.resolve(__dirname,'..','downloads');
const now=new Date();const pad=n=>String(n).padStart(2,'0');
const fmt=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const FROM=fmt(new Date(now.getFullYear(),now.getMonth(),1));
const TO=fmt(new Date(now.getFullYear(),now.getMonth()+1,0));
(async()=>{
 fs.mkdirSync(DL,{recursive:true});
 const browser=await puppeteer.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const page=await browser.newPage();
 const client=await page.createCDPSession();
 await client.send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:DL,eventsEnabled:true});
 for(const [id,elid] of [[7634,'warehousesunderSubZone'],[7712,'warehousesunderSubZone'],[7862,'distributorunderSubZone']]){
  console.log('Report',id,FROM,'to',TO);
  await page.goto('https://reports.bizom.in/reports/view/'+id,{waitUntil:'networkidle2',timeout:60000});
  if(page.url().includes('/users/login')){
   await page.type('#username',process.env.BIZOM_USERNAME);
   await page.type('#password',process.env.BIZOM_PASSWORD);
   console.log('user len',(process.env.BIZOM_USERNAME||'').length,'pass len',(process.env.BIZOM_PASSWORD||'').length);await page.click('#login');await sleep(8000);console.log('after login',page.url());console.log((await page.evaluate(()=>document.body.innerText)).slice(0,800));
   await page.goto('https://reports.bizom.in/reports/view/'+id,{waitUntil:'networkidle2',timeout:60000});
   if(page.url().includes('/users/login')){console.log('URL',page.url());console.log((await page.evaluate(()=>document.body.innerText)).slice(0,500));throw new Error('Login failed');}
  }
  await page.waitForSelector('#'+elid,{timeout:30000});await sleep(3000);
  const sel=await page.evaluate((elid,branches)=>{
   const el=document.getElementById(elid);
   [...el.options].forEach(o=>{o.selected=branches.includes(o.value);});
   el.dispatchEvent(new Event('change',{bubbles:true}));
   if(window.jQuery)window.jQuery(el).trigger('change');
   return [...el.selectedOptions].length;
  },elid,BRANCHES);
  console.log('Selected branches',sel);
  await page.evaluate((f,t)=>{document.getElementById('fromdate0').value=f;document.getElementById('todate0').value=t;},FROM,TO);
  await sleep(5000);
  let upd=null;
  for(let a=1;a<=10&&!upd;a++){
   const resp=page.waitForResponse(r=>r.url().includes('viewreportJson'),{timeout:65000}).catch(()=>null);
   await page.click('#reportsUpdateButton');
   upd=await Promise.race([resp,new Promise(r=>{const tm=setTimeout(()=>r('waiting'),60000);tm.unref();})]);
   if(upd==='waiting'){upd=null;console.log('Report load hocche na, abar Update');}
  }
  if(!upd)throw new Error('Report '+id+' did not load');
  await sleep(2000);
  const before=new Set(fs.readdirSync(DL));
  await page.$$eval('a',els=>{const el=els.find(e=>e.innerText.trim()==='Download');if(el)el.click();});
  let got=null;
  for(let i=0;i<90;i++){await sleep(2000);const n=fs.readdirSync(DL).filter(f=>!before.has(f)&&!f.endsWith('.crdownload'));if(n.length){got=n[0];break;}}
  if(!got)throw new Error('No download for '+id);
  await sleep(2000);
  const dest=path.join(DL,id+'.csv');
  if(got.toLowerCase().endsWith('.zip')){
   const tmp=path.join(DL,'unzipped_'+id);
   fs.rmSync(tmp,{recursive:true,force:true});fs.mkdirSync(tmp,{recursive:true});
   execSync('python3 -m zipfile -e "'+path.join(DL,got)+'" "'+tmp+'"');
   const findCsv=d=>{for(const f of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,f.name);if(f.isDirectory()){const r=findCsv(p);if(r)return r;}else if(f.name.toLowerCase().endsWith('.csv'))return p;}return null;};
   fs.copyFileSync(findCsv(tmp),dest);
   fs.rmSync(tmp,{recursive:true,force:true});fs.unlinkSync(path.join(DL,got));
  }else{
   if(fs.existsSync(dest))fs.unlinkSync(dest);
   fs.renameSync(path.join(DL,got),dest);
  }
  console.log('Saved downloads/'+id+'.csv',fs.statSync(dest).size);
 }
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1);});
