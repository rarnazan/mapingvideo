import json
old=json.load(open('../jo/story-flow.json'))
M=json.load(open('metin.json'))
lines=[s for _,_,ss in M for s in ss]
R,G,B,WH=["#ce1126","#2e9e5b","#3a7bd5","#ffffff"]
JO=lambda *c:{"country":"Jordan","clip":[list(x) for x in c]}
N=JO(("lat",">",30.45)); S=JO(("lat","<",30.45),("lat",">",29.47)); GN=JO(("lat","<",29.47))
C={"poly":[[36.70,29.83],[36.93,29.90],[37.20,29.95],[37.47,30.00],[37.55,30.14],[37.63,30.31],[37.67,30.35],[37.95,30.10],[37.75,29.75],[37.2,29.55],[36.8,29.6]]}
L1925=[[34.982,29.47],[35.6,29.47],[36.45,29.47],[36.8,29.6],[37.2,29.55],[37.75,29.75],[37.95,30.10]]
COAST=[[34.973,29.555],[34.982,29.484],[34.951,29.354]]
AQ=[35.0,29.53]; MAAN=[35.73,30.2]
wide={"zoom":1.2,"center":[36.5,30.7],"fit":[[34.6,29.0],[39.3,29.0],[39.3,33.4],[34.6,33.4]]}
south={"center":[36.4,29.85],"fit":[[34.5,28.9],[38.3,28.9],[38.3,30.9],[34.5,30.9]]}
coast={"center":[35.05,29.55],"fit":[[34.55,29.05],[35.55,29.05],[35.55,30.05],[34.55,30.05]]}
b=lambda at,do,**k:dict(at=at,do=do,**k)
GEC=dict(pt=[37.0,29.5],dy=75)
scenes=[
 ("Denize kapısı neden küçük?",wide,["Jordan"],[0],[
   b(0,"fill",id="n",region=N,color=R,note=1),b(0,"fill",id="s",region=S,color=R),b(0,"fill",id="g",region=GN,color=R),
   b("denize","ring",id="r1",pt=AQ,rx=100,ry=80,color=WH),b("geçici","line",id="l0",points=L1925,color="#ffdc38",dash=True,dur=1.2)]),
 ("1925 · İngiltere",wide,["Jordan"],[1,2],[
   b("1925","remove",ids=["r1","l0","s","g"]),b("1925","year",value=1925),
   b("İngiltere","stamp",id="uk",text="İNGİLİZ MANDASI",pt=[36.7,32.3],rot=-5,size=48,color=0x1B2B44),
   b("Akabe","fill",id="s2",region=S,color=R),b("Akabe","fill",id="c",region=C,color=R),
   b("Maan","ring",id="r2",pt=MAAN,rx=90,ry=70,color=WH),b("katar","remove",ids=["r2","uk"])]),
 ("Geçici çizgi",south,["Jordan"],[1,2],[
   b("sınır","line",id="l25",points=L1925,color="#ffdc38",dash=True,dur=1.6),b("kıyıyı","ring",id="r3",pt=AQ,rx=80,ry=64,color=WH),
   b("tutmak","remove",ids=["r3"]),b("sabitler","stamp",id="gec",text="GEÇİCİ",rot=-8,**GEC)]),
 ("1927 · İbni Suud",south,["Jordan","Saudi Arabia"],[2,3],[
   b("İbni","fill",id="sa",region={"country":"Saudi Arabia"},color=G,alpha=0.42,z=-1),b("tanımaz","cross",id="x1",pt=[36.9,29.62]),
   b("1927","year",value=1927),b("1927","remove",ids=["x1"]),
   b("yerinde","stamp",id="ye1",text="YERİNDE",pt=AQ,dx=-150,dy=40,rot=-6,size=46,color=0x1E7A47)]),
 ("1946 · Bağımsızlık",wide,["Jordan"],[0,1],[
   b("1946","year",value=1946),b("1946","remove",ids=["ye1"]),
   b("bağımsızlığa","stamp",id="bg",text="BAĞIMSIZ",pt=[36.7,32.2],rot=-7,color=0x1E7A47),
   b("Akabe","ring",id="r4",pt=AQ,rx=80,ry=64,color=WH),b("tek","stamp",id="tl",text="TEK LİMAN",pt=AQ,dx=-150,dy=40,rot=-6,size=46,color=0x1B2B44)]),
 ("1949 · Eilat",coast,["Jordan","Israel"],[4],[
   b("1949","year",value=1949),b("1949","remove",ids=["bg","r4","tl"]),
   b("İsrail","fill",id="il",region={"country":"Israel"},color=B,alpha=0.5),
   b("Eilat","arrow",id="ar",points=[[34.80,30.35],[34.92,29.95],[34.95,29.60]],color=B,dur=1.0),
   b("kapanır","cross",id="x2",pt=[34.93,29.56],size=34)]),
 ("1965 · Sınır takası",south,["Jordan","Saudi Arabia"],[3],[
   b("1965","year",value=1965),b("1965","remove",ids=["ar","x2"]),
   b("masaya","stamp",id="t65",text="1965 TAKASI",xy=[790,610],rot=-5,size=50,color=0x1B2B44),
   b("çölden","remove",ids=["c"]),b("toprak","stamp",id="vr",text="VERİR",pt=[37.35,29.8],rot=-8,size=44,color=0x1E7A47)]),
 ("≈ 18 km yeni kıyı",south,["Jordan","Saudi Arabia"],[3],[
   b("güneyde","fill",id="g2",region=GN,color=R),b("18","stamp",id="al",text="+ ≈18 km KIYI",pt=[35.3,29.2],dy=115,rot=-6,size=44),
   b("limanı","ring",id="r7",pt=AQ,rx=70,ry=60,color=WH),b("genişletir","remove",ids=["t65","vr"])]),
 ("Liman güneye büyür",coast,["Jordan","Israel","Saudi Arabia"],[0,3],[
   b("Liman","remove",ids=["r7"]),b("güneye","arrow",id="pg",points=[[35.02,29.53],[35.0,29.45],[34.975,29.38]],color="#ffdc38",dur=1.2)]),
 ("Kesinleşti",south,["Jordan","Saudi Arabia"],[0,3],[
   b("kırk","remove",ids=["al","pg"]),b("kesinleşmiş","stamp",id="kes",text="KESİN",pt=[36.4,29.45],dy=-70,rot=-6,size=50,color=0x1E7A47),
   b("yerinde","stamp",id="ye2",text="YERİNDE",pt=AQ,dx=-150,dy=40,rot=-6,size=46,color=0x1E7A47)]),
 ("≈ 26 km",coast,["Jordan","Israel","Saudi Arabia"],[0,3],[
   b("Bugün","remove",ids=["kes","ye2"]),b("26","line",id="cst",points=COAST,color="#ffdc38",w=12,dur=0.9),
   b("26","ring",id="r5",pt=[34.97,29.46],rx=70,ry=120,color=WH),
   b("tartışmasız","stamp",id="ts",text="≈ 26 km",pt=[34.97,29.46],dx=-200,rot=-6,size=56,color=0x1B2B44)]),
 ("Geçici çizgi silindi",wide,["Jordan"],[1,3],[
   b("1925","remove",ids=["ts","r5"]),b("geçici","ring",id="r6",rx=150,ry=60,color=WH,**GEC),b("silinir","remove",ids=["l25","gec","r6"])]),
]
assert len(scenes)==len(lines),(len(scenes),len(lines))
j={k:old[k] for k in ("country","lang","center","sources","flags")}
j.update(title="Ürdün'ün kıyısı",hook="NEDEN BU KADAR KÜÇÜK?",flow=True,base=False,fills={},
 timeline={"years":[1925,1927,1946,1949,1965],"y":452},note="1925 ve 1965 sınırları temsilidir")
j["calculation"]=dict(old["calculation"],script="İskele destekli süreç şablonu (mekanizmalar/iskele-destekli-surec.json), 90 sn, 168 kelime",
 port="Aqaba port facilities extended southwards along the gained coast after 1965 (general knowledge, not verified here)")
j["scenes"]=[dict(mode="target",label=l,line=line,source=src,camera=cam,labels=lab,beats=bt,count=False)
             for (l,cam,lab,src,bt),line in zip(scenes,lines)]
j["sfx_gain"]=0.6
json.dump(j,open('story.json','w'),ensure_ascii=False,indent=1)
print(len(j["scenes"]),"sahne",sum(len(s["beats"]) for s in j["scenes"]),"vuruş")
