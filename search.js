/* ============================================================================
   Pocono AI — search.js  (v354)  whitepaper-and-global-search
   Self-contained site search as a single asset. Works on every page (root and
   self-contained) by injecting its own styles + command-palette modal.
   - Trigger: any [data-search-open] element, Cmd/Ctrl-K, or "/" (when not typing)
   - Reads window.POCONO_SEARCH_INDEX (from search-index.js)
   - Fuzzy/substring ranking across title > headings > description > url
   - Grouped results, match highlighting, full keyboard nav, ARIA combobox/listbox
   - Nothing that is typed is kept, not even in the visitor's own browser
   No external dependencies. Root-absolute result links resolve from any page depth.
   ============================================================================ */
(function () {
  "use strict";
  if (window.__poconoSearchLoaded) return;
  window.__poconoSearchLoaded = true;

  var IS_MAC = /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent || "");
  var KEYHINT = IS_MAC ? "\u2318K" : "Ctrl K";
  var MAX_RESULTS = 40;

  /* ---------- styles ---------- */
  var CSS = "" +
  ".pa-search-trigger{display:inline-flex;align-items:center;gap:8px;background:rgba(255,255,255,0.05);" +
  "border:1px solid rgba(255,255,255,0.14);color:#90a8ba;border-radius:999px;padding:7px 12px;font:600 13px/1 " +
  "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;cursor:pointer;transition:all .15s;}" +
  ".pa-search-trigger:hover{border-color:rgba(0,194,168,0.5);color:#cfe0ea;background:rgba(0,194,168,0.08);}" +
  ".pa-search-trigger svg{flex:0 0 auto;}" +
  ".pa-search-trigger .pa-st-label{display:inline;}" +
  ".pa-search-trigger kbd{font:700 11px/1 inherit;color:#7f93a4;background:rgba(255,255,255,0.06);" +
  "border:1px solid rgba(255,255,255,0.14);border-radius:6px;padding:3px 6px;margin-left:2px;}" +
  "@media(max-width:560px){.pa-search-trigger .pa-st-label,.pa-search-trigger kbd{display:none;}.pa-search-trigger{padding:9px;}}" +
  ".pa-search-icon-only{padding:9px;}.pa-search-icon-only .pa-st-label,.pa-search-icon-only kbd{display:none;}" +

  ".pa-search-overlay{position:fixed;inset:0;z-index:2147483600;display:none;align-items:flex-start;justify-content:center;" +
  "background:rgba(2,8,13,0.66);backdrop-filter:blur(4px);-webkit-backdrop-filter:blur(4px);padding:12vh 16px 16px;}" +
  ".pa-search-overlay.pa-open{display:flex;animation:pa-fade .14s ease;}" +
  "@keyframes pa-fade{from{opacity:0}to{opacity:1}}" +
  "@keyframes pa-rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}" +
  ".pa-search-box{width:100%;max-width:620px;background:#0a1f2e;border:1px solid rgba(255,255,255,0.12);" +
  "border-radius:16px;box-shadow:0 24px 80px rgba(0,0,0,0.55);overflow:hidden;animation:pa-rise .16s ease;" +
  "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;display:flex;flex-direction:column;max-height:74vh;}" +
  ".pa-search-head{display:flex;align-items:center;gap:11px;padding:14px 16px;border-bottom:1px solid rgba(255,255,255,0.09);}" +
  ".pa-search-head svg{flex:0 0 auto;color:#00c2a8;}" +
  ".pa-search-input{flex:1;background:transparent;border:0;outline:0;color:#e7f1f7;font-size:16px;font-weight:500;}" +
  ".pa-search-head:focus-within{box-shadow:inset 0 -2px 0 #00c2a8;}.pa-search-input:focus-visible{outline:2px solid #00c2a8!important;outline-offset:4px;border-radius:4px;}.pa-search-esc:focus-visible{outline:2px solid #00c2a8!important;outline-offset:2px;}" +
  ".pa-search-input::placeholder{color:#8ba0b1;}" +
  ".pa-search-esc{flex:0 0 auto;font:700 11px/1 inherit;color:#7f93a4;background:rgba(255,255,255,0.05);" +
  "border:1px solid rgba(255,255,255,0.14);border-radius:6px;padding:5px 8px;cursor:pointer;}" +
  ".pa-search-results{overflow-y:auto;padding:6px;flex:1;}" +
  ".pa-search-group{padding:10px 12px 4px;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#8ba0b1;}" +
  ".pa-search-opt{display:block;text-decoration:none;padding:9px 12px;border-radius:10px;cursor:pointer;border:1px solid transparent;}" +
  ".pa-search-opt .pa-opt-title{color:#e7f1f7;font-size:14px;font-weight:600;display:flex;align-items:center;gap:8px;}" +
  ".pa-search-opt .pa-opt-tag{flex:0 0 auto;font-size:10px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;" +
  "color:#7af0dc;background:rgba(0,194,168,0.12);border:1px solid rgba(0,194,168,0.3);border-radius:999px;padding:2px 8px;}" +
  ".pa-search-opt .pa-opt-desc{color:#90a8ba;font-size:12.5px;line-height:1.45;margin-top:3px;overflow:hidden;" +
  "display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;}" +
  ".pa-search-opt mark{background:rgba(0,194,168,0.22);color:#bff5ec;border-radius:3px;padding:0 1px;}" +
  ".pa-search-opt.pa-active,.pa-search-opt:hover{background:rgba(0,194,168,0.10);border-color:rgba(0,194,168,0.35);}" +
  ".pa-search-empty{padding:34px 20px;text-align:center;color:#7f93a4;font-size:14px;}" +
  ".pa-search-empty strong{color:#cfe0ea;}" +
  ".pa-search-foot{display:flex;gap:16px;flex-wrap:wrap;padding:10px 16px;border-top:1px solid rgba(255,255,255,0.09);" +
  "font-size:11px;color:#8ba0b1;}" +
  ".pa-search-foot kbd{font:700 10px/1 inherit;color:#90a8ba;background:rgba(255,255,255,0.06);" +
  "border:1px solid rgba(255,255,255,0.14);border-radius:5px;padding:3px 6px;margin-right:4px;}" +
  ".pa-sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);border:0;}" +
  "@media(max-width:560px){.pa-search-overlay{padding:0;}.pa-search-box{max-width:none;height:100%;max-height:100%;border-radius:0;}}";

  /* ---------- categorize result by URL ---------- */
  function categorize(url) {
    var u = (url || "").toLowerCase();
    if (/\.pdf($|\?)/.test(u)) return "White paper";
    if (u === "global/" || u.indexOf("global/") === 0) return "Global";
    var seg = [["/clinical","Clinical"],["/legal","Legal"],["/technical","Technical"],["/governance","Governance"],
               ["/tools","Tools"],["/investors","Investors"],["/research","Research"],["/transparency","Transparency"]];
    for (var i=0;i<seg.length;i++){ if (u.indexOf("documentation-hub"+seg[i][0])>=0) return seg[i][1]; }
    if (u === "documentation-hub/") return "Documentation";
    if (/^patient(s\.html|-demo\/)/.test(u)) return "Patients & Families";
    var m = [[/physician|nurse|clinic|medical|ehr|cardio|patient/,"Physicians"],
             [/attorney|legal|deposition|discovery|privilege|law/,"Attorneys"],
             [/pricing|pilot|roi/,"Pricing & Pilot"],
             [/trust|audit|transparen|receipt/,"Trust & Audit"],
             [/architecture|deploy|how-it-works|platform|sentinel/,"How It Works"],
             [/about|team|career|contact|founder/,"Company"]];
    for (var j=0;j<m.length;j++){ if (m[j][0].test(u)) return m[j][1]; }
    return "Pages";
  }
  function hrefFor(url){ return /^https?:/.test(url) ? url : "/" + String(url).replace(/^\//,""); }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];}); }
  function highlight(text, tokens){
    var out = esc(text || "");
    tokens.forEach(function(tk){
      if (!tk) return;
      var re = new RegExp("("+tk.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+")","ig");
      out = out.replace(re, '<mark role="none">$1</mark>');
    });
    return out;
  }

  /* ---------- scoring ---------- */
  // 2026-12: entries may carry "keywords" (synonyms, common misspellings, the words people actually type);
  // tokens also match on a light stem ("billing" -> "bill") or a near-prefix ("build" -> "buil…" finds "built");
  // and when no page holds every word, pages holding most of them are shown instead of nothing.
  function stem(tk){
    if (tk.length >= 6) { var m = tk.match(/^(.+?)(ing|ers|er|ed|es|s)$/); if (m && m[1].length >= 3) return m[1]; }
    if (tk.length >= 4 && /s$/.test(tk)) return tk.slice(0, -1);
    return tk;
  }
  function variants(tk){
    var v=[tk], st=stem(tk); if (st!==tk) v.push(st);
    if (tk.length >= 5) v.push(tk.slice(0, tk.length-1));
    return v;
  }
  function has(hay, tk){ var v=variants(tk); for (var i=0;i<v.length;i++){ if (hay.indexOf(v[i])>=0) return v[i]; } return null; }
  function score(item, tokens, qRaw, minHits){
    var title=(item.title||"").toLowerCase(), desc=(item.desc||"").toLowerCase(),
        url=(item.url||"").toLowerCase(), heads=(item.headings||[]).join(" ").toLowerCase(),
        keys=(Array.isArray(item.keywords)?item.keywords.join(" "):String(item.keywords||"")).toLowerCase();
    var hay = title+" "+heads+" "+keys+" "+desc+" "+url;
    var s=0, hits=0;
    for (var i=0;i<tokens.length;i++){
      var tk=tokens[i]; if(!tk) continue;
      var m=has(hay, tk); if (!m) continue;
      hits++;
      var exact = (m===tk) ? 1 : 0.7;
      if (title.indexOf(m)>=0) s+=40*exact;
      if (heads.indexOf(m)>=0) s+=16*exact;
      if (keys.indexOf(m)>=0)  s+=22*exact;
      if (desc.indexOf(m)>=0)  s+=8*exact;
      if (url.indexOf(m)>=0)   s+=6*exact;
      var wb = new RegExp("\\b"+m.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"));
      if (wb.test(title)) s+=14*exact;
    }
    if (hits < minHits) return 0;
    if (qRaw && title.indexOf(qRaw)===0) s+=30;        // prefix match on full query
    if (qRaw && title.indexOf(qRaw)>=0)  s+=12;
    if (qRaw && keys.indexOf(qRaw)>=0)   s+=40;        // the visitor typed one of the page's own phrases
    if (qRaw && (Array.isArray(item.keywords)?item.keywords:[]).some(function(k){ return String(k).toLowerCase()===qRaw; })) s+=60; // exactly that phrase
    if (/documentation-hub\//.test(url)) s*=0.6;       // W-541: the product's own page comes before its page in the documentation
    s += Math.max(0, 12 - title.length/8);             // mild preference for concise titles
    return s * (hits / tokens.length);
  }
  function run(idx, tokens, qRaw, minHits){
    var scored=[];
    for (var i=0;i<idx.length;i++){ var sc=score(idx[i],tokens,qRaw,minHits); if(sc>0) scored.push([sc,idx[i]]); }
    scored.sort(function(a,b){return b[0]-a[0];});
    return scored;
  }
  /* v410 (packet 6): the index (about 110 KB) loads only when someone opens search, or points at / focuses the
     search button, instead of on every page view. Same file, same version key as this script. */
  var SELF_SRC = (document.currentScript && document.currentScript.src) || "";
  var INDEX_URL = "/search-index.js" + ((SELF_SRC.match(/\?v=[^&#]+/) || [""])[0]);
  var indexState = window.POCONO_SEARCH_INDEX ? "ready" : "idle", indexWaiters = [];
  function ensureIndex(cb){
    if(window.POCONO_SEARCH_INDEX){ indexState="ready"; if(cb) cb(); return; }
    if(cb) indexWaiters.push(cb);
    if(indexState==="loading") return;
    indexState="loading";
    var sc=document.createElement("script"); sc.src=INDEX_URL; sc.async=true;
    sc.onload=function(){ indexState="ready"; var w=indexWaiters; indexWaiters=[]; w.forEach(function(f){ try{f();}catch(e){} }); };
    sc.onerror=function(){ indexState="failed"; indexWaiters=[];
      if(resultsEl) resultsEl.innerHTML='<div class="pa-search-empty">Search could not load. Browse the <a href="/sitemap.html" style="color:#00c2a8;">site map</a> instead.</div>'; };
    document.head.appendChild(sc);
  }
  function search(q){
    var idx = window.POCONO_SEARCH_INDEX || [];
    // W-544: "My lab-results?" is the same question as "my lab results"
    var qRaw=q.toLowerCase().replace(/[\u2018\u2019]/g,"'").replace(/[?!.,;:"()\-_\/]+/g," ").replace(/\s+/g," ").trim(); if(!qRaw) return [];
    var tokens=qRaw.split(/\s+/).filter(function(t){ return t && !/^(the|a|an|of|for|and|to|in|on|my|your|you|what|is|how|do|does|with)$/.test(t); });
    if (!tokens.length) tokens=qRaw.split(/\s+/).filter(Boolean);
    var scored=run(idx, tokens, qRaw, tokens.length);                       // every word
    if (!scored.length && tokens.length > 1) scored=run(idx, tokens, qRaw, Math.ceil(tokens.length/2)); // most words
    return scored.slice(0,MAX_RESULTS).map(function(x){return x[1];});
  }

  /* W-558: nobody is left at a dead end */
  var ROUTES=[["/patients.html","Help for patients"],["/solutions.html#products","All products"],["/pricing.html","Pricing"],["/contact.html","Contact"],["/sitemap.html","Every page"]]
    .map(function(r){ return '<a href="'+r[0]+'" style="color:#00c2a8;display:inline-block;padding:10px 8px;">'+r[1]+'</a>'; }).join(" ");
  /* the page "Not here" asks for the pages that sound like the address that failed */
  window.poconoFind=function(q,cb){ ensureIndex(function(){ cb(search(q).slice(0,3).map(function(it){ return {title:it.title,url:hrefFor(it.url)}; })); }); };

  /* ---------- suggested when empty ---------- */
  // 2026-12-09: the contractors page and Founder Mode join the suggestions shown before anything is typed.
  var SUGGEST = ["solutions.html","for-physicians.html","for-attorneys.html","for-contractors.html",
                 "tax-return.html","founder-node.html","bail-pi.html","living-memorials/","pricing.html","start-here.html","trust.html"];
  function suggestedItems(){
    var idx=window.POCONO_SEARCH_INDEX||[], byUrl={}; idx.forEach(function(it){byUrl[it.url]=it;});
    var out=[];
    SUGGEST.forEach(function(u){ if(byUrl[u]) out.push(byUrl[u]); });
    return out;
  }

  /* ---------- DOM ---------- */
  var overlay, boxEl, inputEl, resultsEl, liveEl, opts=[], active=-1, lastFocus=null;
  var SVG_SEARCH='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>';

  // v404 (2026-12): styles were injected only on first open, so the trigger's own rules (phone: icon only)
  // never applied before a visitor opened search. Inject once at start-up; build() reuses it.
  function injectStyle(){
    if(document.getElementById("pa-search-style")) return;
    var s=document.createElement("style"); s.id="pa-search-style"; s.textContent=CSS; document.head.appendChild(s);
  }
  function build(){
    injectStyle();
    overlay=document.createElement("div"); overlay.className="pa-search-overlay"; overlay.setAttribute("role","dialog");
    overlay.setAttribute("aria-modal","true"); overlay.setAttribute("aria-label","Search Pocono AI");
    overlay.innerHTML =
      '<div class="pa-search-box">' +
        '<div class="pa-search-head">'+SVG_SEARCH+
          '<input class="pa-search-input" type="search" role="combobox" aria-expanded="true" aria-autocomplete="list" '+
          'aria-controls="pa-search-listbox" placeholder="Search Pocono AI\u2026" autocomplete="off" spellcheck="false" enterkeyhint="search" aria-label="Search Pocono AI">' +
          '<button type="button" class="pa-search-esc" aria-label="Close search">Esc</button>' +
        '</div>' +
        '<div class="pa-search-results" id="pa-search-listbox" role="listbox" aria-label="Search results"></div>' +
        '<div class="pa-search-foot"><span><kbd>\u2191</kbd><kbd>\u2193</kbd> navigate</span><span><kbd>\u21B5</kbd> open</span>'+
        '<span><kbd>esc</kbd> close</span><span style="margin-left:auto;color:#8ba0b1;">Pocono AI search</span></div>' +
        '<div class="pa-sr-only" aria-live="polite"></div>' +
      '</div>';
    document.body.appendChild(overlay);
    boxEl=overlay.querySelector(".pa-search-box");
    inputEl=overlay.querySelector(".pa-search-input");
    resultsEl=overlay.querySelector(".pa-search-results");
    liveEl=overlay.querySelector(".pa-sr-only");
    overlay.addEventListener("mousedown", function(e){ if(e.target===overlay) close(); });
    overlay.querySelector(".pa-search-esc").addEventListener("click", close);
    var deb; inputEl.addEventListener("input", function(){ clearTimeout(deb); deb=setTimeout(render, 90); });
    inputEl.addEventListener("keydown", onKey);
    overlay.addEventListener("keydown", onTab);
  }

  function groupRows(items){
    resultsEl.innerHTML=""; opts=[]; active=-1;
    if(!items.length) return;
    var groups={}, order=[];
    items.forEach(function(it){ var c=categorize(it.url); if(!groups[c]){groups[c]=[];order.push(c);} groups[c].push(it); });
    var qTokens=(inputEl.value.trim().toLowerCase().split(/\s+/).filter(Boolean));
    var id=0;
    order.forEach(function(cat){
      var gh=document.createElement("div"); gh.className="pa-search-group"; gh.textContent=cat; gh.setAttribute("role","presentation");
      resultsEl.appendChild(gh);
      groups[cat].forEach(function(it){
        var a=document.createElement("a"); a.className="pa-search-opt"; a.href=hrefFor(it.url);
        a.setAttribute("role","option"); a.id="pa-opt-"+(id++); a.setAttribute("aria-selected","false");
        a.innerHTML='<div class="pa-opt-title"><span>'+highlight(it.title||it.url,qTokens)+
                    '</span><span class="pa-opt-tag"><span class="pa-sr-only">. </span>'+esc(cat)+'<span class="pa-sr-only">. </span></span></div>'+
                    (it.desc?'<div class="pa-opt-desc">'+highlight(it.desc,qTokens)+'</div>':'');
        a.addEventListener("mouseenter", function(){ setActive(opts.indexOf(a)); });
        resultsEl.appendChild(a); opts.push(a);
      });
    });
  }

  function render(){
    var q=inputEl.value.trim();
    if(!window.POCONO_SEARCH_INDEX){
      if(indexState!=="failed"){ resultsEl.innerHTML='<div class="pa-search-empty">Loading search…</div>'; announce("Loading search");
        ensureIndex(function(){ if(overlay && overlay.classList.contains("pa-open")) render(); }); }
      return;
    }
    if(!q){ renderEmpty(); return; }
    var items=search(q);
    if(!items.length){
      resultsEl.innerHTML='<div class="pa-search-empty">No results for <strong>'+esc(q)+'</strong>.<br>'+
        'Try fewer or different words. Or go to:<br>'+ROUTES+'</div>';
      opts=[]; active=-1; announce("No results"); inputEl.setAttribute("aria-expanded","false"); return;
    }
    groupRows(items); inputEl.setAttribute("aria-expanded","true");
    setActive(0); announce(items.length+(items.length===1?" result":" results"));
  }

  function renderEmpty(){
    resultsEl.innerHTML=""; opts=[]; active=-1; inputEl.setAttribute("aria-expanded","true");
    var sug=suggestedItems();
    if(sug.length){
      var sh=document.createElement("div"); sh.className="pa-search-group"; sh.textContent="Jump to";
      resultsEl.appendChild(sh);
      sug.forEach(function(it){
        var cat=categorize(it.url);
        var a=document.createElement("a"); a.className="pa-search-opt"; a.href=hrefFor(it.url); a.setAttribute("role","option");
        a.innerHTML='<div class="pa-opt-title"><span>'+esc(it.title||it.url)+'</span><span class="pa-opt-tag">'+esc(cat)+'</span></div>';
        a.addEventListener("mouseenter", function(){ setActive(opts.indexOf(a)); });
        resultsEl.appendChild(a); opts.push(a);
      });
    }
    if(opts.length) setActive(0);
  }

  function setActive(i){
    if(active>=0 && opts[active]){ opts[active].classList.remove("pa-active"); opts[active].setAttribute("aria-selected","false"); }
    active=i;
    if(active>=0 && opts[active]){ var el=opts[active]; el.classList.add("pa-active"); el.setAttribute("aria-selected","true");
      if(el.id) inputEl.setAttribute("aria-activedescendant", el.id);
      el.scrollIntoView({block:"nearest"});
    } else { inputEl.removeAttribute("aria-activedescendant"); }
  }
  function announce(t){ if(liveEl) liveEl.textContent=t; }

  function onKey(e){
    if(e.key==="ArrowDown"){ e.preventDefault(); if(opts.length) setActive((active+1)%opts.length); }
    else if(e.key==="ArrowUp"){ e.preventDefault(); if(opts.length) setActive((active-1+opts.length)%opts.length); }
    else if(e.key==="Home"){ if(opts.length){ e.preventDefault(); setActive(0); } }
    else if(e.key==="End"){ if(opts.length){ e.preventDefault(); setActive(opts.length-1); } }
    else if(e.key==="Enter"){ if(active>=0 && opts[active]){ e.preventDefault(); opts[active].click(); } }
    else if(e.key==="Escape"){ e.preventDefault(); close(); }
  }
  /* W-556: Tab goes round the search window: the field, Close, and any plain links (an answer is chosen with the arrows) */
  function onTab(e){
    if(e.key==="Escape" && e.target!==inputEl){ e.preventDefault(); close(); return; }
    if(e.key!=="Tab" || !overlay) return;
    var stops=[].filter.call(overlay.querySelectorAll('input,button,a[href]:not([role="option"])'),function(x){ return x.getClientRects().length>0; });
    if(!stops.length) return;
    var to=stops.indexOf(document.activeElement)+(e.shiftKey?-1:1);
    e.preventDefault(); stops[(to+stops.length)%stops.length].focus();
  }

  function open(){
    if(!overlay) build();
    lastFocus=document.activeElement;
    overlay.classList.add("pa-open");
    document.documentElement.style.overflow="hidden";
    inputEl.value=""; render();
    setTimeout(function(){ inputEl.focus(); }, 30);
    document.querySelectorAll("[data-search-open]").forEach(function(b){ b.setAttribute("aria-expanded","true"); });
  }
  function close(){
    if(!overlay) return;
    overlay.classList.remove("pa-open");
    document.documentElement.style.overflow="";
    document.querySelectorAll("[data-search-open]").forEach(function(b){ b.setAttribute("aria-expanded","false"); });
    if(lastFocus && lastFocus.focus){ try{lastFocus.focus();}catch(e){} }
  }
  window.PoconoSearch = { open: open, close: close };

  /* ---------- bindings ---------- */
  function bindTriggers(){
    document.querySelectorAll("[data-search-open]").forEach(function(btn){
      if(btn.__paBound) return; btn.__paBound=true;
      btn.addEventListener("click", function(e){ e.preventDefault(); open(); });
      ["pointerenter","focus","touchstart"].forEach(function(ev){ btn.addEventListener(ev, function(){ ensureIndex(); }, {passive:true, once:true}); });
    });
  }
  document.addEventListener("keydown", function(e){
    if((e.metaKey||e.ctrlKey) && (e.key==="k"||e.key==="K")){ e.preventDefault(); (overlay&&overlay.classList.contains("pa-open"))?close():open(); return; }
    if(e.key==="/" && !e.metaKey && !e.ctrlKey && !e.altKey){
      var t=e.target, tag=(t&&t.tagName||"").toLowerCase();
      if(tag==="input"||tag==="textarea"||tag==="select"||(t&&t.isContentEditable)) return;
      e.preventDefault(); open();
    }
  });

  function fillKeyhints(){ document.querySelectorAll("[data-pa-keyhint]").forEach(function(k){ k.textContent=KEYHINT; }); }
  function init(){ injectStyle(); bindTriggers(); fillKeyhints(); }
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded", init); else init();
  // re-bind in case triggers are injected after load
  setTimeout(bindTriggers, 800);
})();
