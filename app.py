#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🚀 মহাকাশ স্টুডিও — পাঠ্য'র বারান্দা
নাসা · ESA · SpaceX · চীন (CNSA) · জাপান (JAXA) · ভারত (ISRO) — সব মহাকাশ সংস্থার
আজকের ছবি, সর্বশেষ খবর, মঙ্গল-রোভারের ছবি, লঞ্চ — প্রতিদিন তাজা, বাংলায়।"""
import os, json, requests
from datetime import datetime, timedelta
import streamlit as st

def _now(): return datetime.utcnow()+timedelta(hours=6)
def _uk(name, default=""):
    try:
        v=(st.session_state.get("user_keys") or {}).get(name,"")
        if v: return v.strip()
    except Exception: pass
    return os.environ.get(name, default).strip()

NASA_KEY = lambda: _uk("NASA_API_KEY") or "DEMO_KEY"

# ── LLM (বাংলা অনুবাদ/ব্যাখ্যা) ──
def _gemini(system, prompt, temp=0.4, mt=1200):
    for k in ["GEMINI_API_KEY","GEMINI_API_KEY_1","GEMINI_API_KEY_2","GEMINI_API_KEY_3","GEMINI_API_KEY_4","GEMINI_API_KEY_5"]:
        key=_uk(k)
        if not key: continue
        try:
            import google.genai as genai
            cl=genai.Client(api_key=key)
            cfg={"temperature":temp,"max_output_tokens":mt+3000}
            if system: cfg["system_instruction"]=system
            r=cl.models.generate_content(model=_uk("GEMINI_MODEL") or "gemini-2.5-flash",
                contents=prompt, config=genai.types.GenerateContentConfig(**cfg))
            if r.text: return r.text.strip()
        except Exception: continue
    return ""
def _oai(base,key,model,system,prompt,temp,mt):
    r=requests.post(base+"/chat/completions",headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},
        json={"model":model,"messages":([{"role":"system","content":system}] if system else [])+[{"role":"user","content":prompt}],
              "temperature":temp,"max_tokens":mt},timeout=120)
    if r.status_code==200: return r.json()["choices"][0]["message"]["content"].strip()
    raise RuntimeError(str(r.status_code))
def llm(prompt, system=None, temp=0.4, mt=1200):
    try:
        r=_gemini(system,prompt,temp,mt)
        if r: return r
    except Exception: pass
    for base,kn,mn in [("https://api.mistral.ai/v1","MISTRAL_API_KEY","mistral-large-latest"),
                       ("https://api.groq.com/openai/v1","GROQ_API_KEY","llama-3.3-70b-versatile")]:
        key=_uk(kn)
        if not key: continue
        try: return _oai(base,key,mn,system,prompt,temp,min(mt,6000))
        except Exception: continue
    return ""

def bn(text, kind="খবর"):
    """ইংরেজি → সহজ সুন্দর বাংলা।"""
    if not text: return ""
    r=llm(f"নিচের মহাকাশ-বিষয়ক {kind} সহজ, প্রাঞ্জল বাংলায় অনুবাদ করো — বৈজ্ঞানিক তথ্য ঠিক রেখে। শুধু অনুবাদ দাও।\n\n{text[:2500]}",
          "তুমি নিখুঁত বিজ্ঞান-অনুবাদক। শুধু বাংলা অনুবাদ।", temp=0.3, mt=1400)
    return r or text

# ── ডেটা সোর্স (সব ফ্রি, অফিসিয়াল) ──
@st.cache_data(ttl=3600, show_spinner=False)
def apod(date=None):
    """নাসার আজকের ছবি (Astronomy Picture of the Day)।"""
    try:
        p={"api_key":NASA_KEY(),"thumbs":"true"}
        if date: p["date"]=date
        r=requests.get("https://api.nasa.gov/planetary/apod",params=p,timeout=20)
        if r.status_code==200: return r.json()
    except Exception: pass
    return {}

@st.cache_data(ttl=1800, show_spinner=False)
def space_news(query="", limit=18):
    """Spaceflight News API — নাসা/ESA/ISRO/JAXA/চীন/SpaceX সহ সব সংস্থার সর্বশেষ খবর+ছবি।"""
    try:
        p={"limit":limit,"ordering":"-published_at"}
        if query: p["search"]=query
        r=requests.get("https://api.spaceflightnewsapi.net/v4/articles/",params=p,timeout=20)
        if r.status_code==200: return r.json().get("results",[])
    except Exception: pass
    return []

@st.cache_data(ttl=3600, show_spinner=False)
def mars_photos(rover="perseverance"):
    try:
        r=requests.get(f"https://api.nasa.gov/mars-photos/api/v1/rovers/{rover}/latest_photos",
                       params={"api_key":NASA_KEY()},timeout=25)
        if r.status_code==200: return r.json().get("latest_photos",[])[:12]
    except Exception: pass
    return []

@st.cache_data(ttl=3600, show_spinner=False)
def spacex_launches():
    out={"latest":None,"next":None}
    try:
        out["latest"]=requests.get("https://api.spacexdata.com/v5/launches/latest",timeout=20).json()
        out["next"]=requests.get("https://api.spacexdata.com/v5/launches/next",timeout=20).json()
    except Exception: pass
    return out

@st.cache_data(ttl=3600, show_spinner=False)
def epic_earth():
    """নাসা EPIC — মহাকাশ থেকে পৃথিবীর সাম্প্রতিক ছবি।"""
    try:
        r=requests.get("https://api.nasa.gov/EPIC/api/natural/images",params={"api_key":NASA_KEY()},timeout=25)
        if r.status_code==200:
            ims=r.json()[:6]; out=[]
            for im in ims:
                d=im["date"].split(" ")[0].replace("-","/")
                out.append({"url":f"https://api.nasa.gov/EPIC/archive/natural/{d}/png/{im['image']}.png?api_key={NASA_KEY()}",
                            "cap":im.get("caption",""),"date":im.get("date","")})
            return out
    except Exception: pass
    return []

AGENCIES={"সব সংস্থা":"","🇺🇸 NASA":"NASA","🇪🇺 ESA (ইউরোপ)":"ESA","🚀 SpaceX":"SpaceX",
          "🇨🇳 চীন (CNSA)":"China","🇯🇵 জাপান (JAXA)":"JAXA","🇮🇳 ভারত (ISRO)":"ISRO",
          "🇷🇺 রাশিয়া":"Roscosmos","🌙 চাঁদ-অভিযান":"Moon","🔴 মঙ্গল":"Mars"}

CATALOG={
 "🌟 বিখ্যাত নক্ষত্র":["Sun","Betelgeuse","Sirius","Proxima Centauri","Polaris","Antares","Vega","Rigel"],
 "💥 সুপারনোভা ও অবশেষ":["Crab Nebula","SN 1987A","Tycho supernova remnant","Kepler supernova","Cassiopeia A","Veil Nebula"],
 "🌌 ছায়াপথ (গ্যালাক্সি)":["Milky Way","Andromeda galaxy","Whirlpool galaxy","Sombrero galaxy","Triangulum galaxy","Pinwheel galaxy"],
 "☁️ নীহারিকা (নেবুলা)":["Orion Nebula","Eagle Nebula","Helix Nebula","Ring Nebula","Carina Nebula","Horsehead Nebula"],
 "🕳️ ব্ল্যাকহোল ও চরম বস্তু":["Black hole","Sagittarius A*","M87 black hole","Pulsar","Quasar","Neutron star"],
 "🌐 গ্যালাক্সি-স্তবক ও মহাগঠন":["Virgo Cluster","Laniakea Supercluster","Coma Cluster","galaxy cluster","cosmic web"],
 "🪐 সৌরজগতের গ্রহ":["Jupiter","Saturn","Mars","Venus","Neptune","Uranus","Pluto"],
}

@st.cache_data(ttl=1800, show_spinner=False)
def nasa_search(q, media="image"):
    try:
        r=requests.get("https://images-api.nasa.gov/search",params={"q":q,"media_type":media},timeout=20)
        if r.status_code==200:
            items=r.json().get("collection",{}).get("items",[])[:24]; out=[]
            for it in items:
                dat=(it.get("data") or [{}])[0]; lnk=(it.get("links") or [{}])
                out.append({"title":dat.get("title",""),"desc":dat.get("description",""),
                            "date":(dat.get("date_created","") or "")[:10],"img":lnk[0].get("href","")})
            return out
    except Exception: pass
    return []
@st.cache_data(ttl=1800, show_spinner=False)
def upcoming_launches():
    try:
        r=requests.get("https://ll.thespacedevs.com/2.2.0/launch/upcoming/",params={"limit":15},timeout=25)
        if r.status_code==200: return r.json().get("results",[])
    except Exception: pass
    return []
@st.cache_data(ttl=120, show_spinner=False)
def iss_now():
    try:
        r=requests.get("https://api.wheretheiss.at/v1/satellites/25544",timeout=15)
        if r.status_code==200: return r.json()
    except Exception: pass
    return {}
@st.cache_data(ttl=3600, show_spinner=False)
def asteroids():
    try:
        today=_now().strftime("%Y-%m-%d")
        r=requests.get("https://api.nasa.gov/neo/rest/v1/feed",params={"start_date":today,"end_date":today,"api_key":NASA_KEY()},timeout=25)
        if r.status_code==200:
            neo=r.json().get("near_earth_objects",{}).get(today,[])
            def _md(x):
                try: return float(x.get("close_approach_data",[{}])[0].get("miss_distance",{}).get("kilometers",1e12))
                except Exception: return 1e12
            return sorted(neo,key=_md)[:12]
    except Exception: pass
    return []

# ── UI ──
st.set_page_config(page_title="মহাকাশ স্টুডিও", page_icon="🚀", layout="wide")
st.markdown("""<style>.stApp{background:#06080f;color:#dce6f5}h1,h2,h3{color:#7ab8ff}
.card{background:#0d1220;border:1px solid #1e2a45;border-radius:12px;padding:.8rem 1rem;margin:.4rem 0}
img{border-radius:10px}</style>""", unsafe_allow_html=True)
st.session_state.setdefault("user_keys",{})

st.title("🚀 মহাকাশ স্টুডিও")
st.caption("নাসা · ESA · SpaceX · চীন · জাপান · ভারত — সব মহাকাশ সংস্থার ছবি ও খবর, প্রতিদিন তাজা, বাংলায় · পাঠ্য'র বারান্দা")

with st.sidebar:
    st.markdown("### 🔑 নিজের API Key (ঐচ্ছিক)")
    st.caption("NASA key ফ্রি (api.nasa.gov) — না দিলে DEMO_KEY (সীমিত)। Gemini দিলে বাংলা অনুবাদ দ্রুত।")
    with st.form("kf"):
        for k,l in {"NASA_API_KEY":"NASA","GEMINI_API_KEY":"Gemini","GROQ_API_KEY":"Groq"}.items():
            st.session_state["user_keys"][k]=st.text_input(l,value=st.session_state["user_keys"].get(k,""),type="password",key="uk_"+k)
        st.form_submit_button("💾 সেভ")
    st.divider()
    st.caption(f"📅 আজ: {_now().strftime('%Y-%m-%d')}\n\nডেটা প্রতিদিন নিজে-নিজে হালনাগাদ হয় — অ্যাপ খুললেই সর্বশেষ।")

tabs=st.tabs(["🌌 আজকের মহাবিশ্ব","🔎 খোঁজ","📰 সর্বশেষ খবর","🚀 আসন্ন লঞ্চ (সব দেশ)","🛰️ ISS লাইভ","☄️ গ্রহাণু","🔴 মঙ্গল-রোভার","🚀 SpaceX","🌍 পৃথিবী","🌠 পরিচিতি"])

# ── 🌌 আজকের ছবি (APOD) ──
with tabs[0]:
    st.subheader("🌌 নাসার আজকের মহাবিশ্বের ছবি (APOD)")
    a=apod()
    if not a: st.error("এখন আনা গেল না — একটু পরে চেষ্টা করো (DEMO_KEY সীমা হলে সাইডবারে ফ্রি NASA key দাও)।")
    else:
        c1,c2=st.columns([3,2])
        with c1:
            if a.get("media_type")=="video":
                st.video(a.get("url",""))
            else:
                st.image(a.get("hdurl") or a.get("url",""), use_container_width=True)
            st.caption(f"📅 {a.get('date','')} · © {a.get('copyright','NASA')}")
        with c2:
            st.markdown(f"### {a.get('title','')}")
            if st.button("🇧🇩 বাংলায় ব্যাখ্যা শোনো", type="primary"):
                with st.spinner("অনুবাদ করছি..."):
                    st.session_state["apod_bn"]=bn(a.get("explanation",""),"ছবির ব্যাখ্যা")
            if st.session_state.get("apod_bn"):
                st.markdown(f"<div class='card' style='line-height:1.8'>{st.session_state['apod_bn']}</div>",unsafe_allow_html=True)
            else:
                with st.expander("English explanation"): st.write(a.get("explanation",""))
    st.divider()
    st.markdown("**📅 অন্য দিনের ছবি দেখো (প্রতিদিন নতুন — বৈচিত্র্যের জন্য):**")
    rc1,rc2=st.columns([2,1])
    pd_=rc1.date_input("তারিখ", _now()-timedelta(days=1), min_value=datetime(1995,6,16), max_value=_now())
    show=rc1.button("দেখাও")
    if rc2.button("🎲 চমক (এলোমেলো দিন)", use_container_width=True):
        import random
        start=datetime(1995,6,20); span=(_now()-start).days
        pd_=start+timedelta(days=random.randint(0,span)); show=True
    if show:
        old=apod(pd_.strftime("%Y-%m-%d"))
        if old.get("media_type")=="video": st.video(old.get("url",""))
        elif old.get("url"): st.image(old.get("hdurl") or old["url"], caption=f"{old.get('date','')} — {old.get('title','')}", use_container_width=True)
        if old.get("explanation"):
            with st.expander("🇧🇩 বাংলায় ব্যাখ্যা"):
                st.write(bn(old["explanation"],"ছবির ব্যাখ্যা"))

# ── 🔎 NASA ছবি/ভিডিও খোঁজ ──
with tabs[1]:
    st.subheader("🔎 যেকোনো মহাকাশ-বিষয় খোঁজো (NASA লাইব্রেরি)")
    st.caption("গ্রহ, নক্ষত্র, ছায়াপথ, নভোচারী, মিশন — যা খুঁজবে তার আসল ছবি। যেমন: Saturn, Black hole, Hubble, Apollo, Nebula।")
    q=st.text_input("কী খুঁজবে?", placeholder="যেমন: Andromeda galaxy / চাঁদ / Mars")
    if st.button("🔎 খোঁজো", type="primary") and q.strip():
        st.session_state["nsr"]=nasa_search(q.strip())
    res=st.session_state.get("nsr") or []
    if res:
        cols=st.columns(3)
        for i,it in enumerate(res):
            with cols[i%3]:
                if it.get("img"): st.image(it["img"], use_container_width=True)
                st.markdown(f"**{it.get('title','')}**")
                st.caption(it.get("date",""))
                if it.get("desc"):
                    with st.expander("বিবরণ"): st.write(it["desc"][:800])
    elif st.session_state.get("nsr")==[]:
        st.info("কিছু পাওয়া যায়নি — অন্য শব্দে খোঁজো (ইংরেজিতে ভালো ফল)।")

# ── 📰 সর্বশেষ খবর ──
with tabs[2]:
    st.subheader("📰 সর্বশেষ মহাকাশ-খবর — সব দেশ, সব সংস্থা")
    ag=st.selectbox("🏛️ সংস্থা/বিষয় বাছো", list(AGENCIES.keys()))
    arts=space_news(AGENCIES[ag])
    if not arts: st.info("খবর আনা গেল না — একটু পরে চেষ্টা করো।")
    trans=st.toggle("🇧🇩 শিরোনাম বাংলায় (AI)", value=False)
    cols=st.columns(3)
    for i,ar in enumerate(arts):
        with cols[i%3]:
            if ar.get("image_url"):
                st.image(ar["image_url"], use_container_width=True)
            ttl=ar.get("title","")
            if trans:
                ttl=bn(ttl,"শিরোনাম")
            st.markdown(f"**{ttl}**")
            st.caption(f"📰 {ar.get('news_site','')} · {ar.get('published_at','')[:10]}")
            with st.expander("সারাংশ"):
                st.write(ar.get("summary",""))
                if st.button("🇧🇩 বাংলায়", key=f"bn_{i}"):
                    st.markdown(f"<div class='card'>{bn(ar.get('summary',''))}</div>",unsafe_allow_html=True)
                st.markdown(f"[🔗 পুরো খবর]({ar.get('url','')})")

# ── 🚀 আসন্ন লঞ্চ (সব সংস্থা) ──
with tabs[3]:
    st.subheader("🚀 আসন্ন রকেট-লঞ্চ — সারা বিশ্বের")
    st.caption("নাসা, SpaceX, চীন, ISRO, JAXA, ESA, রাশিয়া — যেকোনো দেশের পরবর্তী লঞ্চ, তারিখসহ।")
    ls=upcoming_launches()
    if not ls: st.info("লঞ্চ-তালিকা আনা গেল না — একটু পরে চেষ্টা করো (ফ্রি API সীমা)।")
    def _s(x,*keys):
        for k in keys:
            x=x.get(k,{}) if isinstance(x,dict) else {}
        return x if isinstance(x,str) else (x.get("name","") if isinstance(x,dict) else "")
    for L in ls:
        if not isinstance(L,dict): continue
        prov=_s(L,"launch_service_provider","name") or _s(L,"launch_service_provider")
        pad=_s(L,"pad","location","name") or _s(L,"pad","name") or _s(L,"pad")
        net=str(L.get("net",""))[:16].replace("T"," ")
        img=L.get("image")
        if isinstance(img,dict): img=img.get("image_url") or img.get("thumbnail_url")
        cc=st.columns([1,3]) if img else [None,st.container()]
        if img:
            try: cc[0].image(img, use_container_width=True)
            except Exception: pass
        cc[1].markdown(f"<div class='card'>🚀 <b>{L.get('name','')}</b><br>🏛️ {prov or '—'} · 📅 {net} UTC<br><small style='color:#8ba0c0'>📍 {pad or '—'}</small></div>", unsafe_allow_html=True)

# ── 🛰️ ISS লাইভ ──
with tabs[4]:
    st.subheader("🛰️ আন্তর্জাতিক মহাকাশ স্টেশন (ISS) — এখন কোথায়")
    st.caption("প্রতি মুহূর্তে ঘণ্টায় ~২৮,০০০ কিমি বেগে পৃথিবীকে প্রদক্ষিণ করছে। এখন এটি এই বিন্দুর ঠিক উপরে:")
    if st.button("🔄 এখনকার অবস্থান দেখাও", type="primary"): st.session_state.pop("_iss_c",None)
    iss=iss_now()
    if iss:
        lat=iss.get("latitude"); lon=iss.get("longitude")
        c1,c2,c3=st.columns(3)
        c1.metric("অক্ষাংশ", round(lat,2) if lat is not None else "—")
        c2.metric("দ্রাঘিমাংশ", round(lon,2) if lon is not None else "—")
        c3.metric("উচ্চতা", f"{round(iss.get('altitude',0))} কিমি")
        c4,c5=st.columns(2)
        c4.metric("গতি", f"{round(iss.get('velocity',0))} কিমি/ঘণ্টা")
        try:
            import pandas as pd
            st.map(pd.DataFrame({"lat":[lat],"lon":[lon]}), zoom=2)
        except Exception: pass
    else: st.info("অবস্থান আনা গেল না — আবার চেষ্টা করো।")

# ── ☄️ গ্রহাণু (আজ পৃথিবীর কাছে) ──
with tabs[5]:
    st.subheader("☄️ আজ পৃথিবীর কাছ দিয়ে যাওয়া গ্রহাণু")
    st.caption("নাসার NeoWs ডেটা — আজ কোন কোন গ্রহাণু পৃথিবীর কাছ দিয়ে যাচ্ছে (⚠️ = সম্ভাব্য বিপজ্জনক শ্রেণি, তবে সাধারণত নিরাপদ দূরত্বে)।")
    ast=asteroids()
    if not ast: st.info("ডেটা আনা গেল না — NASA key দিলে ভালো কাজ করবে।")
    for a in ast:
        cad=(a.get("close_approach_data") or [{}])[0]
        miss=cad.get("miss_distance",{}).get("kilometers","")
        vel=cad.get("relative_velocity",{}).get("kilometers_per_hour","")
        dia=a.get("estimated_diameter",{}).get("meters",{})
        dmax=dia.get("estimated_diameter_max",0)
        haz="⚠️ " if a.get("is_potentially_hazardous_asteroid") else "🪨 "
        col="#f85149" if a.get("is_potentially_hazardous_asteroid") else "#1e2a45"
        try: missk=f"{round(float(miss)):,} কিমি"
        except Exception: missk=miss
        try: velk=f"{round(float(vel)):,} কিমি/ঘণ্টা"
        except Exception: velk=vel
        st.markdown(f"<div class='card' style='border-left:3px solid {col}'>{haz}<b>{a.get('name','')}</b><br>📏 ব্যাস ~{round(dmax)} মিটার · 🛸 দূরত্ব {missk} · ⚡ {velk}</div>", unsafe_allow_html=True)

# ── 🔴 মঙ্গল-রোভার ──
with tabs[6]:
    st.subheader("🔴 মঙ্গল থেকে সর্বশেষ ছবি (নাসার রোভার)")
    rov=st.radio("রোভার",["perseverance","curiosity"],horizontal=True)
    ph=mars_photos(rov)
    if not ph: st.info("ছবি আনা গেল না — NASA key দিলে ভালো কাজ করবে।")
    cols=st.columns(3)
    for i,p in enumerate(ph):
        cols[i%3].image(p.get("img_src",""), caption=f"📷 {p.get('camera',{}).get('full_name','')} · {p.get('earth_date','')}", use_container_width=True)

# ── 🚀 SpaceX ──
with tabs[7]:
    st.subheader("🚀 SpaceX — সর্বশেষ ও পরবর্তী লঞ্চ")
    sx=spacex_launches()
    c1,c2=st.columns(2)
    for col,key,lbl in [(c1,"latest","✅ সর্বশেষ লঞ্চ"),(c2,"next","⏳ পরবর্তী লঞ্চ")]:
        L=sx.get(key) or {}
        with col:
            st.markdown(f"### {lbl}")
            if not L: st.info("তথ্য আনা গেল না।"); continue
            imgs=(L.get("links",{}).get("flickr",{}).get("original") or [])
            patch=L.get("links",{}).get("patch",{}).get("large")
            if imgs: st.image(imgs[0], use_container_width=True)
            elif patch: st.image(patch, width=200)
            st.markdown(f"**{L.get('name','')}**")
            st.caption(f"📅 {str(L.get('date_utc',''))[:10]} · ফ্লাইট #{L.get('flight_number','')}")
            if L.get("details"):
                with st.expander("বিস্তারিত"):
                    st.write(L["details"])
                    if st.button("🇧🇩 বাংলায়", key=f"sx_{key}"):
                        st.markdown(f"<div class='card'>{bn(L['details'])}</div>",unsafe_allow_html=True)
            if L.get("links",{}).get("webcast"): st.markdown(f"[▶️ ভিডিও]({L['links']['webcast']})")

# ── 🌍 EPIC ──
with tabs[8]:
    st.subheader("🌍 মহাকাশ থেকে পৃথিবী (নাসা EPIC — ১০ লাখ মাইল দূর থেকে)")
    ims=epic_earth()
    if not ims: st.info("ছবি আনা গেল না — সাইডবারে ফ্রি NASA key দাও (api.nasa.gov)।")
    cols=st.columns(3)
    for i,im in enumerate(ims):
        cols[i%3].image(im["url"], caption=f"🌍 {im['date']}", use_container_width=True)

# ── 🌠 মহাকাশ পরিচিতি ──
with tabs[9]:
    st.subheader("🌠 মহাকাশ পরিচিতি — নক্ষত্র · ছায়াপথ · সুপারনোভা · নীহারিকা")
    st.caption("বিখ্যাত মহাজাগতিক বস্তু সম্পর্কে জানো — আসল ছবি + সহজ বাংলা পরিচিতি (কী, কত দূরে, কত বড়, কেন বিখ্যাত)।")
    pc1,pc2=st.columns(2)
    cat=pc1.selectbox("শ্রেণি", list(CATALOG.keys()))
    obj=pc2.selectbox("কোনটি জানতে চাও?", CATALOG[cat])
    if st.button("🔭 পরিচিতি দেখাও", type="primary"):
        with st.spinner("ছবি ও তথ্য আনছি..."):
            imgs=nasa_search(obj)
            intro=llm(f"'{obj}' সম্পর্কে সহজ, আকর্ষণীয় বাংলায় পরিচিতি দাও — এটা কী, পৃথিবী থেকে আনুমানিক কত দূরে, "
                      "কত বড়, কেন বিখ্যাত/গুরুত্বপূর্ণ, আর একটা মজার তথ্য। ৫-৭ বাক্য, সঠিক তথ্য।",
                      "তুমি আকর্ষণীয় বাংলা জ্যোতির্বিজ্ঞান-শিক্ষক। সহজ ভাষা, নির্ভুল তথ্য, অতিরঞ্জন নয়।", temp=0.5, mt=900)
        st.session_state["intro"]={"obj":obj,"img":(imgs[0]["img"] if imgs else ""),"more":imgs[1:5],"txt":intro or "তথ্য আনা গেল না।"}
    d=st.session_state.get("intro")
    if d:
        if d.get("img"): st.image(d["img"], use_container_width=True)
        st.markdown(f"### 🌠 {d['obj']}")
        st.markdown(f"<div class='card' style='line-height:1.9'>{d['txt']}</div>", unsafe_allow_html=True)
        if d.get("more"):
            st.markdown("**আরও ছবি:**")
            mc=st.columns(4)
            for i,m in enumerate(d["more"]):
                if m.get("img"): mc[i%4].image(m["img"], use_container_width=True)
        st.caption(f"🔎 আরও ছবি খুঁজতে '🔎 খোঁজ' ট্যাবে '{d['obj']}' লিখো।")
    else:
        st.info("শ্রেণি ও বস্তু বেছে '🔭 পরিচিতি দেখাও' চাপো।")

st.divider()
st.caption("🚀 মহাকাশ স্টুডিও · পাঠ্য'র বারান্দা · উৎস: NASA API · Spaceflight News API · SpaceX API — সব অফিসিয়াল/ফ্রি · ছবি স্ব-স্ব সংস্থার সৌজন্যে")
