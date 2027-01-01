let CALC=[];
function calcUniq(){const m={};(PLIST||[]).forEach(e=>{if(!m[e.code])m[e.code]=Object.assign({},e);else m[e.code].stock=(m[e.code].stock||0)+(e.stock||0);});return Object.values(m);}
function calcView(){const o=document.getElementById('out');if(!PLIST){o.innerHTML='<div class="card">Loading product list...</div>';setTimeout(calcView,600);return;}
o.innerHTML='<div class="card"><div class="name">List Calculator</div>'
+'<textarea id="calcTxt" rows="7" style="width:100%;box-sizing:border-box;padding:8px;border:1px solid #0b6e4f;border-radius:8px" placeholder="DEL 30 - 5&#10;ALZOLAM 0.25 - 10"></textarea>'
+'<div style="display:flex;gap:6px;margin-top:6px"><button onclick="calcRun()" style="flex:1;padding:10px;background:#0b6e4f;color:#fff;border:0;border-radius:8px;font-weight:700">Calculate</button>'
+'<label style="flex:1;padding:10px;background:#1565c0;color:#fff;border-radius:8px;font-weight:700;text-align:center;cursor:pointer">Camera / Photo<input type="file" accept="image/*" capture="environment" style="display:none" onchange="calcOCR(this)"></label></div>'
+'<div id="calcMsg" style="font-size:12px;margin-top:6px"></div><div id="calcOut" style="margin-top:8px"></div></div>';}
function lev(a,b){const m=a.length,n=b.length,d=Array.from({length:m+1},(_,i)=>[i,...Array(n).fill(0)]);for(let j=0;j<=n;j++)d[0][j]=j;for(let i=1;i<=m;i++)for(let j=1;j<=n;j++)d[i][j]=Math.min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]==b[j-1]?0:1));return d[m][n];}
function calcScore(q,p){const qt=q.split(' ').filter(Boolean),pt=p.name.toUpperCase().replace(/([A-Z])(\d)/g,'$1 $2').replace(/(\d)([A-Z])/g,'$1 $2').split(/[^A-Z0-9.]+/).filter(Boolean);let s=0;qt.forEach(t=>{if(/^[0-9.]+$/.test(t)){const pn=pt.filter(w=>/^[0-9.]+$/.test(w)).map(w=>parseFloat(w)),v=parseFloat(t);s+=pn.includes(v)?40:(Number.isInteger(v)&&(pn.includes(v/10)||pn.includes(v/100))?25:-60);return;}let best=0;pt.forEach((w,wi)=>{if(t.length==1&&wi>0)return;if(w==t)best=Math.max(best,30);else if(w.startsWith(t))best=Math.max(best,t.length==1?15:24);else if(t.startsWith(w)&&w.length>=3)best=Math.max(best,18);else{const d=lev(t,w);if(d<=2)best=Math.max(best,20-d*6);}});s+=best;});return s;}
function calcParse(line){let qty=1,q=line.toUpperCase().trim();let m=q.match(/[,;]\s*(\d+)\s*(BOX|BX)?$/)||q.match(/[-=xX*]\s*(\d+)\s*(BOX|BX)?$/);if(m){qty=+m[1];q=q.slice(0,m.index).trim();}else{const nums=q.match(/\d+(\.\d+)?/g)||[];m=q.match(/\s(\d+)\s*(BOX|BX)$/i)||(nums.length>=2?q.match(/\s(\d+)$/):null);if(m){qty=+m[1];q=q.slice(0,m.index).trim();}}q=q.replace(/([A-Z])(\d)/g,'$1 $2').replace(/(\d)([A-Z])/g,'$1 $2').replace(/\b(MG|MCG|ML|GM)\b/g,' ').replace(/[^A-Z0-9. ]/g,' ').replace(/\s+/g,' ').trim();return{q,qty};}
function calcRun(){const alias=JSON.parse(localStorage.getItem('calcAlias')||'{}');const prods=calcUniq();
CALC=document.getElementById('calcTxt').value.split('\n').map(x=>x.trim()).filter(Boolean).map(line=>{
const{q,qty}=calcParse(line);const cand=prods.map(p=>({p,s:calcScore(q,p)})).sort((a,b)=>b.s-a.s).slice(0,5);
let sel='',sure=false;if(alias[q]&&prods.some(p=>p.code==alias[q])){sel=alias[q];sure=true;}
else if(cand[0]){sel=cand[0].p.code;sure=cand[0].s>=24&&(cand.length<2||cand[0].s-cand[1].s>=8);}
return{line,q,qty,cand,sel,sure};});calcRender();}
function calcPick(i,code){CALC[i].sel=code;const alias=JSON.parse(localStorage.getItem('calcAlias')||'{}');alias[CALC[i].q]=code;CALC[i].sure=true;localStorage.setItem('calcAlias',JSON.stringify(alias));calcRender();}
function calcRender(){const prods=calcUniq();let tt=0,tm=0;
let h='<table style="width:100%;font-size:12px"><tr><th style="text-align:left">Line / Product</th><th>Box</th><th style="text-align:right">TP+VAT</th><th style="text-align:right">MRP</th></tr>';
CALC.forEach((r,i)=>{const p=prods.find(x=>x.code==r.sel);const a=p?p.total*r.qty:0,b=p?p.mrp*r.qty:0;tt+=a;tm+=b;
const opts='<option value="">-- select product --</option>'+r.cand.map(c=>'<option value="'+c.p.code+'"'+(c.p.code==r.sel?' selected':'')+'>'+c.p.name+' ('+fmt(c.p.total)+')</option>').join('');
h+='<tr style="background:'+(p?(r.sure?'#fff':'#fde8e8'):'#f8d7da')+'"><td><b>'+r.line+'</b><br><select onchange="calcPick('+i+',this.value)" style="max-width:190px;padding:4px">'+opts+'</select>'+(p&&!r.sure?'<br><span style="color:#c0392b;font-weight:700">Please check this product is correct or not</span>':'')+'</td>'
+'<td><input type="number" min="0" value="'+r.qty+'" style="width:48px;padding:4px" onchange="CALC['+i+'].qty=+this.value||0;calcRender()"></td>'
+'<td style="text-align:right">'+fmt(a)+'</td><td style="text-align:right">'+fmt(b)+'</td></tr>';});
h+='<tr style="font-weight:700;background:#dcefe6"><td>Total</td><td></td><td style="text-align:right">'+fmt(tt)+'</td><td style="text-align:right">'+fmt(tm)+'</td></tr></table>';
document.getElementById('calcOut').innerHTML=h;}
async function calcOCR(inp){const f=inp.files[0];if(!f)return;const msg=document.getElementById('calcMsg');msg.textContent='Photo portese, ektu wait...';
try{const data=await new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(r.result.split(',')[1]);r.onerror=rej;r.readAsDataURL(f);});
const r=await fetch('https://expiry-list-reader.noakhalibranchexpiry.workers.dev/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image:data,mime:f.type||'image/jpeg'})});
const d=await r.json();if(!d.text)throw new Error(d.error||r.status);
document.getElementById('calcTxt').value=d.text.trim();
msg.textContent='Photo theke text asche. Bhul thakle thik kore Calculate chapen.';
calcRun();}
catch(e){msg.textContent='Photo pora hoilo na: '+e;}}
