/* Net&Tech šabloni: window.fill(data) popunjava tekst, fotografiju ili ilustraciju
   i vraća Promise sa {overflow: [imena polja]}. Tekst se uvek ubacuje kao tekst,
   osim *reči* koja postaje akcent u prelazu. */
(function(){
'use strict';
const DEV={
laptop:`<svg viewBox="0 0 900 560" width="100%" height="100%"><defs><linearGradient id="sc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1d2a4a"/><stop offset=".55" stop-color="#2b1f45"/><stop offset="1" stop-color="#0f3a3d"/></linearGradient><linearGradient id="bd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3f47"/><stop offset="1" stop-color="#1c1f24"/></linearGradient></defs>
<rect x="120" y="20" width="660" height="430" rx="22" fill="#0a0b0d" stroke="#3a3f47" stroke-width="4"/><rect x="146" y="46" width="608" height="378" rx="8" fill="url(#sc)"/>
<path d="M146 300 Q330 180 520 260 T754 200 V424 H146Z" fill="#E5208C" opacity=".18"/><path d="M146 360 Q380 250 560 330 T754 300 V424 H146Z" fill="#12B5B5" opacity=".18"/>
<path d="M40 458 H860 L820 520 H80Z" fill="url(#bd)"/><rect x="390" y="462" width="120" height="10" rx="5" fill="#0a0b0d"/></svg>`,
phone:`<svg viewBox="0 0 400 760" width="100%" height="100%"><defs><linearGradient id="pb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2c313a"/><stop offset="1" stop-color="#121418"/></linearGradient></defs>
<rect x="20" y="10" width="360" height="740" rx="64" fill="url(#pb)" stroke="#454b55" stroke-width="4"/>
<rect x="56" y="48" width="170" height="250" rx="44" fill="#0b0c0e" stroke="#3a3f47" stroke-width="3"/>
<circle cx="110" cy="112" r="40" fill="#050607" stroke="#5B6BD6" stroke-width="5"/><circle cx="110" cy="230" r="40" fill="#050607" stroke="#E5208C" stroke-width="5"/><circle cx="185" cy="170" r="30" fill="#050607" stroke="#12B5B5" stroke-width="5"/>
<circle cx="110" cy="112" r="14" fill="#1b2340"/><circle cx="110" cy="230" r="14" fill="#2a1730"/><circle cx="185" cy="170" r="10" fill="#0f2a2c"/></svg>`,
store:`<svg viewBox="0 0 960 520" width="100%" height="100%"><defs><linearGradient id="st" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2030"/><stop offset="1" stop-color="#0F1113"/></linearGradient></defs>
<rect width="960" height="520" fill="url(#st)"/><rect x="40" y="60" width="880" height="16" rx="8" fill="#5B6BD6" opacity=".6"/>
${[0,1,2,3,4].map(i=>`<rect x="${90+i*170}" y="150" width="120" height="240" rx="22" fill="#20252d" stroke="#3a3f47" stroke-width="3"/><rect x="${102+i*170}" y="168" width="96" height="190" rx="12" fill="${['#2b1f45','#1d2a4a','#0f3a3d','#2b1f45','#1d2a4a'][i]}"/>`).join('')}
<rect x="40" y="410" width="880" height="26" rx="6" fill="#2A2F35"/></svg>`,
person:`<svg viewBox="0 0 960 620" width="100%" height="100%"><defs><linearGradient id="vb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1a1d33"/><stop offset="1" stop-color="#0d2426"/></linearGradient></defs>
<rect width="960" height="620" fill="url(#vb)"/><circle cx="480" cy="250" r="110" fill="#262b35"/><path d="M250 620 Q260 420 480 400 Q700 420 710 620Z" fill="#262b35"/>
<rect x="560" y="330" width="90" height="170" rx="16" fill="#3a3f47"/></svg>`,
speedometer:`<svg viewBox="0 0 900 560" width="100%" height="100%"><defs><linearGradient id="gg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#E5208C"/><stop offset=".5" stop-color="#5B6BD6"/><stop offset="1" stop-color="#12B5B5"/></linearGradient></defs>
<path d="M130 460 A320 320 0 0 1 770 460" fill="none" stroke="#2A2F35" stroke-width="44" stroke-linecap="round"/>
<path d="M130 460 A320 320 0 0 1 700 252" fill="none" stroke="url(#gg)" stroke-width="44" stroke-linecap="round"/>
${[0,1,2,3,4].map(i=>{const a=Math.PI*(1-i/4);const x1=450+270*Math.cos(a),y1=460-270*Math.sin(a),x2=450+240*Math.cos(a),y2=460-240*Math.sin(a);return `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="#9AA3AD" stroke-width="5" stroke-linecap="round"/>`}).join('')}
<text x="130" y="530" fill="#9AA3AD" font-family="Ubuntu,Fira Sans,sans-serif" font-size="34" text-anchor="middle">500</text><text x="770" y="530" fill="#9AA3AD" font-family="Ubuntu,Fira Sans,sans-serif" font-size="34" text-anchor="middle">1000</text>
<line x1="450" y1="460" x2="665" y2="318" stroke="#F2F4F6" stroke-width="10" stroke-linecap="round"/><circle cx="450" cy="460" r="26" fill="#0F1113" stroke="#F2F4F6" stroke-width="8"/>
<text x="450" y="545" fill="#F2F4F6" font-family="Asap,Fira Sans,sans-serif" font-weight="800" font-size="56" text-anchor="middle">Mbps</text></svg>`
};

const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const acc=s=>esc(s).replace(/\*(.+?)\*/g,'<span class="a">$1</span>');

const LISTS={
  rows(el,items){
    el.innerHTML=items.map(x=>`<div data-item style="display:grid;grid-template-columns:1.1fr 1fr 1fr;height:174px;align-items:center;border-top:2px solid #2A2F35;font:400 36px Ubuntu,'Fira Sans',sans-serif"><span data-cell style="color:#9AA3AD">${acc(x.label||'')}</span><span data-cell class="row">${acc(x.a||'')}</span><span data-cell class="row">${acc(x.b||'')}</span></div>`).join('');
  },
  apps(el,items){
    const pos=[[60,420,465],[555,420,465],[60,800,300],[390,800,300],[720,800,300]];
    el.innerHTML=items.slice(0,5).map((x,i)=>{const p=pos[i];
      return `<div data-item class="card" style="left:${p[0]}px;top:${p[1]}px;width:${p[2]}px;height:330px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px"><div class="ico" style="width:150px;height:150px;border-radius:36px;background:#2A2F35;overflow:hidden">${x.icon?`<img alt="" style="width:100%;height:100%;object-fit:cover;display:block">`:''}</div><div data-cell style="font:500 32px Ubuntu,'Fira Sans',sans-serif;text-align:center;max-width:100%">${acc(x.name||'')}</div></div>`}).join('');
    el.querySelectorAll('.ico img').forEach((im,i)=>{im.src=items[i].icon});
  },
  options(el,items){
    el.innerHTML=items.map(x=>`<div data-item data-cell style="padding:0 40px;font:500 40px Ubuntu,'Fira Sans',sans-serif;color:#D5DAE0">${acc(x)}</div>`).join('');
  }
};

function slot(s,data){
  const key=s.getAttribute('data-photo')||'photo';
  s.innerHTML='';
  const url=data[key];
  if(url){const im=document.createElement('img');im.alt='';im.setAttribute('data-slotimg','');im.src=url;
    const fit=data[key+'_fit']==='cover'?'cover':'contain';im.style.objectFit=fit;s.appendChild(im);return 'photo'}
  if(typeof data.illustration==='string'&&Object.hasOwn(DEV,data.illustration)&&!s.hasAttribute('data-noill')){s.innerHTML=DEV[data.illustration];return 'ill'}
  return 'none';
}

function hit(a,b){return a.left<b.right-1&&a.right>b.left+1&&a.top<b.bottom-1&&a.bottom>b.top+1}

function fieldEls(name){
  const out=[];
  document.querySelectorAll('[data-f="'+name+'"]').forEach(el=>{
    if(el.hasAttribute('data-list')){el.querySelectorAll('[data-item]').forEach(i=>out.push(i))}
    else out.push(el);
  });
  return out;
}

function measure(){
  const fr=document.getElementById('frame').getBoundingClientRect();
  const logos=[...document.querySelectorAll('.logo')].map(l=>l.getBoundingClientRect());
  const obst=[...document.querySelectorAll('[data-obst]')].map(l=>l.getBoundingClientRect());
  const names=[...new Set([...document.querySelectorAll('[data-f]')].map(e=>e.getAttribute('data-f')))];
  const els={};names.forEach(n=>els[n]=fieldEls(n));
  const bad=[];
  for(const n of names){
    let flag=false;
    for(const el of els[n]){
      const r=el.getBoundingClientRect();
      if(r.width===0&&r.height===0)continue;
      if(r.left<fr.left-1||r.top<fr.top-1||r.right>fr.right+1||r.bottom>fr.bottom+1)flag=true;
      if(logos.some(l=>hit(r,l)))flag=true;
      if(obst.some(o=>hit(r,o)))flag=true;
      for(const m of names){if(m===n)continue;
        if(els[m].some(o=>!o.contains(el)&&!el.contains(o)&&hit(r,o.getBoundingClientRect())))flag=true;}
      if(el.scrollWidth>el.clientWidth+1)flag=true;
      if(el.matches('[data-item]')&&el.scrollHeight>el.clientHeight+1)flag=true;
      el.querySelectorAll('[data-cell]').forEach(c=>{
        const cr=c.getBoundingClientRect();
        if(cr.left<r.left-1||cr.right>r.right+1||cr.top<r.top-1||cr.bottom>r.bottom+1)flag=true;
        if(c.scrollWidth>c.clientWidth+1||c.scrollHeight>c.clientHeight+1)flag=true;
      });
      if(el.matches('[data-cell]')){/* celija je sama stavka liste */
        if(el.scrollWidth>el.clientWidth+1)flag=true;}
    }
    if(flag)bad.push(n);
  }
  return bad;
}

async function fill(data){
  data=data||{};
  const frame=document.getElementById('frame');
  frame.classList.remove('no-photo');
  const missing=[];
  document.querySelectorAll('[data-f]').forEach(el=>{
    if(el._def===undefined){el._def=el.innerHTML;el._disp=el.style.display}
    el.style.display=el._disp;
    const name=el.getAttribute('data-f');
    const v=data[name];
    const isList=el.hasAttribute('data-list');
    const blank=typeof v==='string'&&v.trim()==='';
    const empty=v===undefined||v===null||blank||(isList&&(!Array.isArray(v)||v.length===0));
    if(el.hasAttribute('data-req')&&empty)missing.push(name);
    if(isList&&blank){
      el.innerHTML='';el.style.display='none';
    }else if(isList){
      el.innerHTML=el._def;
      if(Array.isArray(v)&&v.length){
        if(!Object.hasOwn(LISTS,name))throw new Error('nepoznata lista '+name);
        LISTS[name](el,v);
      }
    }else if(blank){
      el.innerHTML='';el.style.display='none';
    }else{
      el.innerHTML=(v===undefined||v===null)?el._def:acc(v);
    }
  });
  const slots=[...document.querySelectorAll('.photo[data-photo]')];
  const states=slots.map(s=>slot(s,data));
  void frame.offsetHeight;
  await Promise.all([...document.images].map(i=>i.complete?Promise.resolve():new Promise(r=>{i.onload=i.onerror=r})));
  let photoFailed=false;
  slots.forEach((s,k)=>{
    const im=s.querySelector('img[data-slotimg]');
    if(im&&!(im.complete&&im.naturalWidth>0)){s.innerHTML='';states[k]='none';photoFailed=true}
    s.classList.toggle('empty',states[k]==='none');
  });
  if(states.length&&states.every(x=>x==='none'))frame.classList.add('no-photo');
  await document.fonts.ready;
  void frame.offsetHeight;
  return {overflow:measure(),photo_failed:photoFailed,missing};
}
window.DEV=DEV;
window.fill=fill;
})();
