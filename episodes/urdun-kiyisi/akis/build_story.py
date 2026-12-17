import json
j=json.load(open('/tmp/claude-0/s/496373740062/scratchpad/jo/story.json'))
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
B_=lambda at,do,**k:dict(at=at,do=do,**k)
beats=[
 [B_(0,"fill",id="n",region=N,color=R,note=1),B_(0,"fill",id="s",region=S,color=R),B_(0,"fill",id="g",region=GN,color=R),
  B_("kapısı","ring",id="r1",pt=AQ,rx=110,ry=90,color=WH),B_("küçük","stamp",id="k1",text="NEDEN?",pt=AQ,dx=-170,dy=-30,color=0xE0242B)],
 [B_("haritasına","remove",ids=["r1","k1"]),B_("aslında","remove",ids=["s","g"]),B_("geçici","stamp",id="q1",text="1925 ÖNCESİ",pt=[36.7,32.2],rot=-6,size=52,color=0x1B2B44)],
 [B_("1925","year",value=1925),B_("1925","remove",ids=["q1"]),B_("İngiltere","stamp",id="uk",text="İNGİLİZ MANDASI",pt=[36.7,32.3],rot=-5,size=48,color=0x1B2B44),
  B_("Akabe","fill",id="s2",region=S,color=R),B_("Akabe","fill",id="c",region=C,color=R),B_("Maan","ring",id="r2",pt=MAAN,rx=90,ry=70,color=WH),B_("katar","remove",ids=["r2","uk"])],
 [B_("sınır","line",id="l25",points=L1925,color="#ffdc38",dash=True,dur=1.6),B_("kıyıyı","ring",id="r3",pt=AQ,rx=80,ry=64,color=WH),
  B_("bağlamak","remove",ids=["r3"]),B_("sabitler","stamp",id="gec",text="GEÇİCİ",pt=[37.0,29.5],dy=75,rot=-8)],
 [B_("İbni","fill",id="sa",region={"country":"Saudi Arabia"},color=G,alpha=0.42,z=-1),B_("tanımaz","cross",id="x1",pt=[36.9,29.62]),
  B_("1927","year",value=1927),B_("uyar","remove",ids=["x1"]),B_("uyar","stamp",id="uy",text="DURUMA UYAR",pt=[37.6,29.3],rot=-5,size=46,color=0x1E7A47),B_("elinde","remove",ids=["uy"])],
 [B_("1946","year",value=1946),B_("bağımsızlığını","stamp",id="bg",text="BAĞIMSIZ",pt=[36.7,32.2],rot=-7,color=0x1E7A47),
  B_("Akabe","ring",id="r4",pt=AQ,rx=80,ry=64,color=WH),B_("tek","stamp",id="tl",text="TEK LİMAN",pt=AQ,dx=-150,dy=40,rot=-6,size=46,color=0x1B2B44),
  B_("Çünkü","remove",ids=["bg"]),B_("kıyısı","remove",ids=["r4","tl"])],
 [B_("1949","year",value=1949),B_("İsrail","fill",id="il",region={"country":"Israel"},color=B,alpha=0.5),
  B_("Eilat","arrow",id="ar",points=[[34.80,30.35],[34.92,29.95],[34.95,29.60]],color=B,dur=1.0),B_("Böylece","ring",id="r7",pt=AQ,rx=70,ry=60,color=WH),B_("kapanır","cross",id="x2",pt=[34.93,29.56],size=34),
  B_("sıkışmaya","stamp",id="sk",text="SIKIŞIR",pt=AQ,dx=-190,dy=50,rot=-8,size=52)],
 [B_("1965","year",value=1965),B_("1965","remove",ids=["ar","x2","sk","r7"]),B_("masaya","stamp",id="t65",text="1965 TAKASI",xy=[540,590],rot=-5,size=50,color=0x1B2B44),
  B_("çölden","remove",ids=["c"]),B_("verir","stamp",id="vr",text="VERİR",pt=[37.35,29.8],rot=-8,size=44,color=0x1E7A47),
  B_("güneyde","fill",id="g2",region=GN,color=R),B_("kilometrelik","stamp",id="al",text="+ ≈18 km KIYI",pt=[35.3,29.2],dy=115,rot=-6,size=44),
  B_("alır","remove",ids=["t65"])],
 [B_("sınır","remove",ids=["vr","al"]),B_("kesinleşmiş","stamp",id="kes",text="KESİN",pt=[36.4,29.45],dy=-70,rot=-6,size=50,color=0x1E7A47),
  B_("Bugün","remove",ids=["kes"]),B_("26","line",id="cst",points=COAST,color="#ffdc38",w=12,dur=0.9),B_("26","ring",id="r5",pt=[34.97,29.46],rx=70,ry=120,color=WH),
  B_("tartışmasız","stamp",id="ts",text="≈ 26 km",pt=[34.97,29.46],dx=-200,rot=-6,size=56,color=0x1B2B44)],
 [B_("1925","remove",ids=["ts","r5"]),B_("geçici","ring",id="r6",pt=[37.0,29.5],dy=75,rx=150,ry=60,color=WH),B_("silinir","remove",ids=["l25","gec","r6"])],
]
cams=[wide,wide,wide,south,south,wide,coast,south,coast,wide]
labels=[["Jordan"],["Jordan"],["Jordan"],["Jordan"],["Jordan","Saudi Arabia"],["Jordan"],["Jordan","Israel"],["Jordan","Saudi Arabia"],["Jordan","Israel","Saudi Arabia"],["Jordan"]]
for i,s in enumerate(j["scenes"]):
    s["mode"]="pin" if i in (1,) else "target"
    if i==1: s["points"]=[AQ]
    elif "points" in s and i!=1: s.pop("points")
    s["camera"]=cams[i]; s["beats"]=beats[i]; s["labels"]=labels[i]; s.pop("card",None); s["count"]=False
j["flow"]=True; j["base"]=False; j["fills"]={}; j["flags"]={"Jordan":"jo"}
j["timeline"]={"years":[1925,1927,1946,1949,1965],"y":452}
j["note"]="1925 ve 1965 sınırları temsilidir"
j["calculation"]["map_borders"]="1925 and 1965 border pieces are schematic (clipped Natural Earth Jordan polygon and a drawn interior-desert polygon); not surveyed lines"
json.dump(j,open('/tmp/claude-0/s/496373740062/scratchpad/jo/story-flow.json','w'),ensure_ascii=False,indent=1)
print("ok")
