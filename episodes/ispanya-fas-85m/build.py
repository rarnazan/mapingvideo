import json,math
M=json.load(open('metin.json'))
lines=[s for _,_,ss in M for s in ss]
ESC,MAC,WH,Y,SAND,CH="#f1bf00","#c1272d","#ffffff","#ffdc38","#e9c46a","#7fd3ff"
P=[-4.30,35.205]
ROCK={"poly":[[P[0]+0.02*math.cos(t*math.pi/12),P[1]+0.007*math.sin(t*math.pi/12)] for t in range(24)]}
box=lambda x0,x1,y0,y1:{"poly":[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]}
CHN=box(-4.312,-4.288,35.166,35.199)
SAND1={"poly":[[-4.316,35.166],[-4.284,35.167],[-4.296,35.181],[-4.304,35.181]]}
SAND2=box(-4.309,-4.291,35.166,35.2)
ISTH={"poly":[[-4.318,35.166],[-4.282,35.167],[-4.287,35.2],[-4.313,35.2]]}
BORDER=[[-4.322,35.185],[-4.278,35.185]]
MALAGA=[-4.42,36.72]
wide={"center":[-4.3,37.2],"fit":[[-9.6,34.0],[1.0,34.0],[1.0,41.0],[-9.6,41.0]]}
region={"center":[-4.3,35.8],"fit":[[-5.6,34.8],[-3.0,34.8],[-3.0,36.9],[-5.6,36.9]]}
close={"max_r":170000,"center":[-4.3,35.19],"fit":[[-4.37,35.13],[-4.23,35.13],[-4.23,35.25],[-4.37,35.25]]}
b=lambda at,do,**k:dict(at=at,do=do,**k)
KN=dict(pt=P,dx=210,dy=230,rot=-6,size=44,color=0x1B5E8C)
scenes=[
 ("85 metrelik sınır?",wide,["Spain","Morocco"],[0],[
   b(0,"fill",id="es",region={"country":"Spain"},color=ESC,alpha=0.7,note=1),
   b(0,"fill",id="ma",region={"country":"Morocco"},color=MAC,alpha=0.45),
   b("kanalı","ring",id="r0",pt=P,rx=70,ry=60,color=WH),
   b("kanalı","stamp",id="k0",text="KANAL",pt=P,dy=-90,rot=-6,size=44,color=0x1B5E8C)]),
 ("1564 · İspanya",region,["Spain","Morocco"],[0,1],[
   b("1564'te","remove",ids=["r0","k0"]),b("1564'te","year",value=1564),
   b("donanma","arrow",id="fl",points=[MALAGA,[-4.45,36.0],[-4.32,35.3]],color=WH,dur=1.2),
   b("geçirir","fill",id="rk",region=ROCK,color=ESC,alpha=1),
   b("geçirir","ring",id="r1",pt=P,rx=60,ry=50,color=WH)]),
 ("Kale ve sınır",close,["Morocco"],[0,1],[
   b("Adacığa","remove",ids=["fl","r1"]),
   b("kale","stamp",id="kl",text="KALE",pt=P,dy=-95,rot=-5,size=46,color=0xAA151B),
   b("kanalı","fill",id="ch",region=CHN,color=CH,alpha=0.9),
   b("kapatmak","cross",id="x1",pt=[-4.30,35.183],size=34),
   b("sınır","stamp",id="kn",text="KANAL = SINIR",**KN)]),
 ("≈ 370 yıl",close,["Morocco"],[1],[
   b("Kanal","remove",ids=["kl"]),
   b("yetmiş","ring",id="r2",pt=[-4.30,35.183],rx=60,ry=80,color=WH),
   b("yerinde","stamp",id="ye1",text="YERİNDE",pt=P,dx=-170,dy=60,rot=-6,size=44,color=0x1E7A47)]),
 ("Dalga gölgesi",close,["Morocco"],[2],[
   b("Kayalık","remove",ids=["r2","ye1"]),
   b("dalgaları","arrow",id="w1",points=[[-4.345,35.25],[-4.33,35.23],[-4.318,35.214]],color=WH,dur=0.9),
   b("dalgaları","arrow",id="w2",points=[[-4.30,35.255],[-4.30,35.235],[-4.30,35.216]],color=WH,dur=0.9),
   b("dalgaları","arrow",id="w3",points=[[-4.255,35.25],[-4.27,35.23],[-4.282,35.214]],color=WH,dur=0.9),
   b("gölgesinde","stamp",id="dg",text="DALGA GÖLGESİ",pt=P,dx=-150,dy=95,rot=-5,size=40,color=0x1B2B44)]),
 ("Kum birikir",close,["Morocco"],[2],[
   b("Bu","remove",ids=["w1","w2","w3","dg"]),
   b("kumu","arrow",id="s1",points=[[-4.36,35.158],[-4.34,35.163],[-4.318,35.168]],color=SAND,dur=1.0),
   b("kumu","arrow",id="s2",points=[[-4.24,35.185],[-4.26,35.177],[-4.283,35.17]],color=SAND,dur=1.0),
   b("yığmaya","fill",id="sd1",region=SAND1,color=SAND,alpha=1,z=2)]),
 ("1934 · Fırtına",close,["Morocco"],[2,3],[
   b("Ardından","remove",ids=["s1","s2"]),b("1934'te","year",value=1934),
   b("fırtına","stamp",id="ft",text="FIRTINA",pt=P,dy=-95,rot=-6,size=50,color=0x1B2B44),
   b("bağı","remove",ids=["x1"]),
   b("doldurur","fill",id="sd2",region=SAND2,color=SAND,alpha=1,z=2)]),
 ("Kıstak",close,["Morocco"],[3],[
   b("Sonra","remove",ids=["ft"]),
   b("kalınlaşmaya","fill",id="is",region=ISTH,color=SAND,alpha=1,z=2),
   b("kum","ring",id="r3",pt=[-4.30,35.183],rx=70,ry=90,color=WH),
   b("kıstak","stamp",id="ks",text="KISTAK",pt=[-4.30,35.183],dx=-170,dy=40,rot=-6,size=44,color=0x8A5A00)]),
 ("1956 · 85 metre",close,["Morocco"],[1,3],[
   b("Ve","remove",ids=["r3","ks"]),b("1956'da","year",value=1956),b("yarımadaya","stamp",id="ym",text="YARIMADA",pt=P,dy=-90,rot=-5,size=44,color=0x1B2B44),
   b("bağımsızlığını","fill",id="ma2",region={"country":"Morocco"},color=MAC,alpha=0.55,z=-1),
   b("85","line",id="bd",points=BORDER,color="#ff2d2d",w=9,dur=0.8),
   b("85","stamp",id="m85",text="85 m",pt=[-4.30,35.185],dx=-160,dy=30,rot=-6,size=60,color=0xAA151B),
   b("yerinde","stamp",id="ye2",text="YERİNDE",pt=[-4.30,35.185],dx=-160,dy=120,rot=-6,size=42,color=0x1E7A47)]),
 ("Kanal silindi",close,["Morocco"],[3],[
   b("Ve","remove",ids=["ye2","ym"]),
   b("kanal","ring",id="r4",pt=P,dx=210,dy=230,rx=170,ry=55,color=WH),
   b("silinir","remove",ids=["kn","r4","ch"])]),
]
assert len(scenes)==len(lines),(len(scenes),len(lines))
j=dict(country="Morocco",lang="tr",center=P,title="85 metrelik sınır",hook="NASIL OLUŞTU?",flow=True,base=False,fills={},rate="-5%",
 flags={"Spain":"es","Morocco":"ma"},timeline={"years":[1564,1934,1956],"y":452},
 note="Kayalık ve kıstak ölçeksiz çizildi",sfx_gain=0.6,
 sources=["https://en.wikipedia.org/wiki/Pe%C3%B1%C3%B3n_de_V%C3%A9lez_de_la_Gomera",
  "https://es.wikipedia.org/wiki/Pe%C3%B1%C3%B3n_de_V%C3%A9lez_de_la_Gomera",
  "https://en.wikipedia.org/wiki/Morocco%E2%80%93Spain_border","https://en.wikipedia.org/wiki/Tombolo",
  "https://www.naturalearthdata.com/"],
 calculation={"script":"İskele destekli süreç şablonu (mekanizmalar/iskele-destekli-surec.json), 80 sn, 147 kelime",
  "1564":"Spain takes (retakes) Peñón de Vélez de la Gomera; first taken 1508, lost 1522",
  "1934":"A storm deposits sand that joins the island to the Moroccan shore (tombolo)",
  "1956":"Moroccan independence; the Peñón stays Spanish",
  "85 m":"Land border about 85 m long, often cited as one of the world's shortest",
  "mechanism":"Wave shadow and sand build-up are the general tombolo mechanism, not documented step by step for this site",
  "verified":"General knowledge; primary sources not reachable from this environment"})
j["scenes"]=[dict(mode="target",label=l,line=line,source=src,camera=cam,labels=lab,beats=bt,count=False)
             for (l,cam,lab,src,bt),line in zip(scenes,lines)]
K,A=1.7,(-4.30,35.167)
T=lambda q:[round(A[0]+(q[0]-A[0])*K,5),round(A[1]+(q[1]-A[1])*K,5)]
for sc in j["scenes"]:
    for e in sc["beats"]:
        if "pt" in e: e["pt"]=T(e["pt"])
        if "points" in e: e["points"]=[T(q) for q in e["points"]]
        if "poly" in e.get("region",{}): e["region"]={"poly":[T(q) for q in e["region"]["poly"]]}
json.dump(j,open('story.json','w'),ensure_ascii=False,indent=1)
print(len(j["scenes"]),"sahne",sum(len(s["beats"]) for s in j["scenes"]),"vuruş")
