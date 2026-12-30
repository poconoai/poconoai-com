(()=>{
const parse=c=>{const m=c.match(/[\d.]+/g);if(!m)return[0,0,0,0];const n=m.map(Number);if(c.startsWith('color(srgb'))return[n[0]*255,n[1]*255,n[2]*255,n[3]??1];return[n[0],n[1],n[2],n[3]??1]};
const over=(f,b)=>[0,1,2].map(i=>f[i]*f[3]+b[i]*(1-f[3])).concat(1);
const lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const ratio=(a,b)=>{const x=lum(a),y=lum(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const vis=el=>{if(!el.checkVisibility||!el.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))return false;const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
const srOnly=el=>{for(let n=el;n&&n!==document.body;n=n.parentElement){const r=n.getBoundingClientRect(),s=getComputedStyle(n);if((r.width<=2||r.height<=2)&&s.overflow!=='visible')return true;if(s.clipPath.includes('inset(50%'))return true}return false};
const path=el=>{const a=[];for(let n=el;n&&n!==document.body&&a.length<4;n=n.parentElement){a.unshift(n.tagName.toLowerCase()+(n.id?'#'+n.id:'')+(typeof n.className==='string'&&n.className.trim()?'.'+n.className.trim().split(/\s+/).slice(0,2).join('.'):''));if(n.id)break}return a.join('>')};
const name=el=>{const lb=el.getAttribute('aria-labelledby');if(lb){const t=lb.split(/\s+/).map(i=>document.getElementById(i)?.textContent||'').join(' ').trim();if(t)return t}
 const al=(el.getAttribute('aria-label')||'').trim();if(al)return al;
 if(['INPUT','SELECT','TEXTAREA'].includes(el.tagName)){if(el.labels&&el.labels.length){const t=[...el.labels].map(l=>l.textContent).join(' ').trim();if(t)return t}if(['submit','button','reset'].includes(el.type))return el.value||'x';return(el.title||'').trim()}
 let t='';const walk=n=>{for(const c of n.childNodes){if(c.nodeType===3)t+=c.textContent;else if(c.nodeType===1){if(c.getAttribute('aria-hidden')==='true')continue;if(c.tagName==='IMG')t+=' '+(c.alt||'');else if(c.tagName==='svg')t+=' '+(c.getAttribute('aria-label')||c.querySelector('title')?.textContent||'');else if(c.getAttribute('aria-label'))t+=' '+c.getAttribute('aria-label');else walk(c)}}};walk(el);return(t.trim()||(el.title||'').trim())};
const bgOf=el=>{const st=[];let n=el;while(n){const s=getComputedStyle(n);if(s.backgroundImage!=='none'){return{grad:s.backgroundImage,stack:st}}const c=parse(s.backgroundColor);if(c[3]>0){st.push(c);if(c[3]===1)break}n=n.parentElement}
 let b=[255,255,255,1];if(!n){const c=parse(getComputedStyle(document.documentElement).backgroundColor);if(c[3])b=c}for(let i=st.length-1;i>=0;i--)b=over(st[i],b);return{c:b}};
const solid=g=>{const cs=(g.grad.match(/(rgba?\([^)]*\)|color\([^)]*\))/g)||[]).map(parse);let n=document.body,b=parse(getComputedStyle(n).backgroundColor);if(b[3]<1)b=parse(getComputedStyle(document.documentElement).backgroundColor);if(b[3]<1)b=[255,255,255,1];if(cs.length){const q=over(cs[0],b);b=q}for(let i=g.stack.length-1;i>=0;i--)b=over(g.stack[i],b);return b};const opac=el=>{let o=1;for(let n=el;n;n=n.parentElement)o*=parseFloat(getComputedStyle(n).opacity);return o};
window.__audit=full=>{const W=innerWidth,o={over:[],target:[],fixed:[]};
 o.docw=document.documentElement.scrollWidth>W+1?document.documentElement.scrollWidth:0;
 const inScr=el=>{for(let n=el.parentElement;n;n=n.parentElement){const s=getComputedStyle(n);if(['auto','scroll'].includes(s.overflowX)&&n!==document.body&&n!==document.documentElement)return true;if(s.position==='fixed'){const r=n.getBoundingClientRect();if(r.right<=0||r.left>=W)return true}}return false};
 const all=[...document.body.querySelectorAll('*')];
 const text=all.filter(el=>!el.matches('[class*=skip]')&&[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&!['SCRIPT','STYLE','NOSCRIPT','OPTION'].includes(el.tagName)&&vis(el)&&!srOnly(el));
 for(const el of text){const r=el.getBoundingClientRect();if((r.right>W+1||r.left<-1)&&!inScr(el)&&!el.closest('svg'))o.over.push([path(el),el.textContent.trim().slice(0,50),Math.round(r.left),Math.round(r.right)])}
 const foc=[...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex],[role=button]')].filter(vis);
 for(const el of foc){if(srOnly(el)||el.matches('[tabindex="-1"]'))continue;const r=el.getBoundingClientRect();if(r.width>=24&&r.height>=24)continue;
  const s=getComputedStyle(el);if(el.tagName==='A'&&s.display==='inline'&&el.parentElement&&el.parentElement.textContent.trim().length>el.textContent.trim().length+3)continue;
  if(el.labels&&el.labels.length&&[...el.labels].some(l=>{const q=l.getBoundingClientRect();return q.height>=24&&q.width>=24}))continue;
  const cx=r.left+r.width/2,cy=r.top+r.height/2;const near=foc.some(f=>{if(f===el||f.contains(el)||el.contains(f))return false;const q=f.getBoundingClientRect();const dx=Math.max(q.left-cx,0,cx-q.right),dy=Math.max(q.top-cy,0,cy-q.bottom);return Math.hypot(dx,dy)<12});
  if(near)o.target.push([path(el),(name(el)||'').slice(0,40),Math.round(r.width),Math.round(r.height)])}
 for(const el of all){const s=getComputedStyle(el);if(s.position==='fixed'&&vis(el)&&s.pointerEvents!=='none'){const r=el.getBoundingClientRect();if(r.right>0&&r.left<W&&r.top<innerHeight&&r.bottom>0)o.fixed.push([path(el),Math.round(r.width*r.height/(W*innerHeight)*100)])}}
 if(full){o.contrast=[];o.gradient=0;for(const el of text){if(el.closest('[disabled],[aria-disabled=true]'))continue;if(el.closest('svg'))continue;const s=getComputedStyle(el);if(s.webkitTextFillColor==='rgba(0, 0, 0, 0)'||s.webkitBackgroundClip==='text')continue;const b=bgOf(el);let f=parse(s.color);f=[f[0],f[1],f[2],f[3]*opac(el)];
   const px=parseFloat(s.fontSize),big=px>=24||(px>=18.66&&+s.fontWeight>=700),need=big?3:4.5;let rs=[];
   if(b.grad){const cs=b.grad.match(/(rgba?\([^)]*\)|color\([^)]*\))/g);if(!cs||b.grad.includes('url(')){o.gradient++;continue}
     let base={c:[255,255,255,1]};let n=el;while(n&&getComputedStyle(n).backgroundImage==='none')n=n.parentElement;const own=parse(getComputedStyle(n).backgroundColor);const up=own[3]===1?{c:own}:(n.parentElement?bgOf(n.parentElement):base);const u=up.c||solid(up);
     for(const c of cs){let q=over(parse(c),over(own,u));for(let i=b.stack.length-1;i>=0;i--)q=over(b.stack[i],q);rs.push([ratio(over(f,q),q),q])}}
   else rs=[[ratio(over(f,b.c),b.c),b.c]];
   rs.sort((x,y)=>x[0]-y[0]);if(rs[0][0]<need-.05)o.contrast.push([path(el),el.textContent.trim().slice(0,40),+rs[0][0].toFixed(2),need,s.color,'rgb('+rs[0][1].slice(0,3).map(Math.round)+')',b.grad?'grad':''])}
  o.noname=foc.filter(el=>!name(el)&&!el.closest('[aria-hidden=true]')&&el.matches('a,button,input,select,textarea,summary,[role=button]')).map(el=>[path(el),el.outerHTML.slice(0,140)]);
  o.placeholderOnly=o.noname.filter(x=>x[1].includes('placeholder')).length;
  o.alt=[...document.images].filter(i=>!i.hasAttribute('alt')).map(i=>i.outerHTML.slice(0,120));
  o.iframe=[...document.querySelectorAll('iframe')].filter(i=>!i.title&&!i.getAttribute('aria-label')).map(i=>i.outerHTML.slice(0,120));
  o.svgimg=[...document.querySelectorAll('[role=img]')].filter(i=>!name(i)&&!i.querySelector('title')&&i.tagName!=='IMG').map(path);
  o.h1=[...document.querySelectorAll('h1,[role=heading][aria-level="1"]')].filter(vis).length;
  const hs=[...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(vis);o.skip=[];let p=0;for(const h of hs){const l=+(h.getAttribute('aria-level')||h.tagName[1]);if(p&&l>p+1)o.skip.push(['h'+p+'>h'+l,h.textContent.trim().slice(0,40)]);p=l}
  o.lang=document.documentElement.lang;o.title=document.title;o.main=document.querySelectorAll('main,[role=main]').length;
  o.ids=(()=>{const c={};document.querySelectorAll('[id]').forEach(e=>c[e.id]=(c[e.id]||0)+1);return Object.keys(c).filter(k=>c[k]>1)})();
  o.aria=[];document.querySelectorAll('[aria-labelledby],[aria-describedby],[aria-controls]').forEach(e=>['aria-labelledby','aria-describedby','aria-controls'].forEach(a=>{(e.getAttribute(a)||'').split(/\s+/).filter(Boolean).forEach(i=>{if(!document.getElementById(i))o.aria.push([a,i])})}));
  o.click=[...document.querySelectorAll('[onclick]')].filter(e=>!e.matches('a,button,input,select,summary,textarea,label')&&(!e.hasAttribute('tabindex')||!e.getAttribute('role'))&&vis(e)).map(e=>e.outerHTML.slice(0,120));
  o.hiddenfocus=[...document.querySelectorAll('[aria-hidden=true]')].flatMap(h=>[h,...h.querySelectorAll('a[href],button,input,select,textarea')]).filter(e=>e.matches('a[href],button,input,select,textarea')&&e.tabIndex>=0&&vis(e)&&!e.closest('[inert]')).map(path);
  o.tab=[...document.querySelectorAll('[tabindex]')].filter(e=>+e.getAttribute('tabindex')>0).map(path);
  o.scroll=all.filter(e=>{const s=getComputedStyle(e);return['auto','scroll'].includes(s.overflowX)&&e.scrollWidth>e.clientWidth+2&&vis(e)&&e!==document.body&&!e.hasAttribute('tabindex')&&!e.querySelector('a[href],button,input,select,textarea')&&e.tagName!=='TEXTAREA'}).map(path);
  o.video=[...document.querySelectorAll('video')].map(v=>({src:(v.currentSrc||v.querySelector('source')?.src||v.src||'').split('/').pop(),controls:v.controls,auto:v.autoplay,muted:v.muted,tracks:v.querySelectorAll('track').length,hidden:!!v.closest('[aria-hidden=true]')}));
  const vp=document.querySelector('meta[name=viewport]')?.content||'';o.vp=/user-scalable=no|maximum-scale=1/.test(vp.replace(/\s/g,''))?vp:(vp?'':'missing');
  o.unseen=[...document.querySelectorAll('main *')].filter(e=>getComputedStyle(e).opacity==='0'&&e.textContent.trim().length>20).slice(0,5).map(path);o.focus=[];const k=e=>{const s=getComputedStyle(e);return[s.outlineStyle==='none'||parseFloat(s.outlineWidth)===0?'none':s.outlineWidth+s.outlineColor,s.boxShadow,s.borderColor,s.backgroundColor,s.textDecorationLine,s.color,s.transform].join('|')};
  const st=document.createElement('style');st.textContent='*{transition:none!important;animation:none!important}';document.head.append(st);
  for(const e of foc){if(e.matches('[tabindex="-1"]')||e.disabled||e.closest('[inert]'))continue;document.activeElement?.blur?.();const a=k(e);e.focus({focusVisible:true,preventScroll:true});if(document.activeElement!==e)continue;if(k(e)===a)o.focus.push(path(e))}
  document.activeElement?.blur?.();st.remove();}
 return o}})()
