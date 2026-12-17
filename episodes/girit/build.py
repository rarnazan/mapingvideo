import json
M=json.load(open('metin.json'))
lines=[s for _,_,ss in M for s in ss]
GB="#2f7df6"
BL,R,G,Y,WH="#0d5eaf","#b22234","#2e9e5b","#ffdc38","#ffffff"
GRM={"country":"Greece","clip":[["lat",">",35.8]]}
CRETE={"country":"Greece","clip":[["lat","<",35.75],["lon",">",23.4],["lon","<",26.4]]}
TR={"country":"Turkey"}
CHANIA=[24.02,35.51]; THERISO=[23.98,35.40]; ATH=[23.73,37.98]; CC=[24.9,35.25]
wide={"center":[24.4,37.4],"fit":[[20.6,34.6],[28.4,34.6],[28.4,40.2],[20.6,40.2]]}
sea={"center":[23.2,37.1],"fit":[[17.5,34.4],[28.5,34.4],[28.5,39.0],[17.5,39.0]]}
crete={"center":CC,"fit":[[23.4,34.8],[26.4,34.8],[26.4,35.75],[23.4,35.75]]}
b=lambda at,do,**k:dict(at=at,do=do,**k)
LINK=[CHANIA,[23.9,36.8],ATH]
OZ=dict(pt=CC,dy=-95,rot=-7,size=52,color=0x1B2B44)
scenes=[
 ("Girit neden Yunan?",wide,["Greece"],[0],[
   b(0,"fill",id="gm",region=GRM,color=GB,alpha=0.8),b(0,"fill",id="cr",region=CRETE,color=Y,alpha=0.85,note=1),
   b("özerk","stamp",id="oz0",text="ÖZERK",**OZ)]),
 ("1898 · Büyük Güçler",sea,["Greece"],[1,2],[
   b("1898","remove",ids=["oz0"]),b("1898","year",value=1898),
   b("1898","fill",id="tr",region=TR,color=R,alpha=0.45,z=-1),
   b("Güçler","stamp",id="bg",text="İNGİLTERE · FRANSA · RUSYA · İTALYA",xy=[540,1150],rot=-4,size=34,color=0x1B2B44),
   b("donanma","arrow",id="fl",points=[[18.5,35.0],[21.0,35.2],[23.3,35.5]],color=WH,dur=1.2),
   b("Osmanlı","stamp",id="os",text="OSMANLI",pt=[28.0,38.2],rot=-6,size=46,color=0x8B1A1A),
   b("çıkarır","arrow",id="ex",points=[[25.2,35.45],[26.6,36.3],[27.6,37.2]],color=R,dur=1.0)]),
 ("Özerk Girit",wide,["Greece"],[1,2],[
   b("Ardından","remove",ids=["bg","fl","ex"]),
   b("bağını","line",id="lk",points=LINK,color=WH,dash=True,dur=1.0),
   b("kapatmak","cross",id="x1",pt=[23.9,36.8],size=40),
   b("Yorgi'yle","stamp",id="py",text="PRENS YORGİ",pt=CHANIA,dy=70,dx=-40,rot=-5,size=40,color=0x0D5EAF),
   b("sabitler","stamp",id="oz",text="ÖZERK",**OZ)]),
 ("Bir arada",crete,["Greece"],[1],[
   b("Özerk","remove",ids=["py","os"]),
   b("Müslüman","ring",id="r1",pt=CC,rx=330,ry=110,color=WH),
   b("bir","stamp",id="ba1",text="BİR ARADA",pt=CC,dy=95,rot=-5,size=50,color=0x1E7A47)]),
 ("1905 · Theriso",crete,["Greece"],[1,3],[
   b("Girit","remove",ids=["r1","ba1"]),
   b("gerilime","stamp",id="gr1",text="GERİLİM",pt=[25.6,35.25],dy=90,rot=6,size=46,color=0x8B1A1A),
   b("1905","year",value=1905),
   b("Theriso'da","ring",id="r2",pt=THERISO,rx=70,ry=60,color=WH),
   b("harekete","stamp",id="vz",text="VENİZELOS",pt=THERISO,dy=95,dx=40,rot=-6,size=42,color=0x0D5EAF)]),
 ("1908 · Birlik ilanı",wide,["Greece"],[2,3],[
   b("Ardından","remove",ids=["gr1","r2","vz"]),b("1908","year",value=1908),
   b("bağı","remove",ids=["x1","lk"]),b("1908","stamp",id="os2",text="OSMANLI",pt=[28.0,38.2],rot=-6,size=46,color=0x8B1A1A),
   b("bağı","line",id="lk2",points=LINK,color=BL,w=10,dur=1.0),
   b("ilan","stamp",id="bl",text="BİRLİK!",pt=[23.9,36.8],dx=150,rot=-6,size=50,color=0x0D5EAF)]),
 ("1912 · Atina",wide,["Greece"],[3],[
   b("Sonra","remove",ids=["bl"]),b("1912","year",value=1912),
   b("Atina'ya","arrow",id="ar",points=[[24.2,35.7],[24.6,36.9],[23.9,37.85]],color=Y,dur=1.2),
   b("meclisindeki","ring",id="r3",pt=ATH,rx=80,ry=70,color=WH),
   b("doldurur","stamp",id="at",text="ATİNA MECLİSİ",pt=ATH,dy=-95,rot=-5,size=40,color=0x1B2B44)]),
 ("1913 · Londra",sea,["Greece"],[4],[
   b("Ve","remove",ids=["ar","r3","at"]),b("1913","year",value=1913),
   b("Londra","stamp",id="ld",text="LONDRA ANTLAŞMASI",xy=[760,760],rot=-4,size=40,color=0x1B2B44),
   b("Londra","remove",ids=["os2"]),b("vazgeçtiği","remove",ids=["tr"]),
   b("Girit","fill",id="cr2",region=CRETE,color=GB,alpha=0.95),
   b("bir","stamp",id="ba2",text="BİR ARADA",pt=CC,dy=95,rot=-5,size=50,color=0x1E7A47)]),
 ("Özerklik kaldırıldı",crete,["Greece"],[4],[
   b("Ve","remove",ids=["ld","ba2"]),
   b("özerk","ring",id="r4",pt=CC,dy=-95,rx=150,ry=60,color=WH),
   b("kaldırılır","remove",ids=["oz","r4","cr"])]),
]
assert len(scenes)==len(lines),(len(scenes),len(lines))
j=dict(country="Greece",lang="tr",center=CC,title="Girit",hook="NEDEN YUNANİSTAN'IN?",flow=True,base=False,fills={},
 flags={"Greece":"gr"},timeline={"years":[1898,1905,1908,1912,1913],"y":452},
 note="Haritada bugünkü sınırlar",sfx_gain=0.6,
 sources=["https://en.wikipedia.org/wiki/Cretan_State","https://en.wikipedia.org/wiki/Theriso_revolt",
  "https://en.wikipedia.org/wiki/Union_of_Crete_with_Greece","https://en.wikipedia.org/wiki/Treaty_of_London_(1913)",
  "https://en.wikipedia.org/wiki/Prince_George_of_Greece_and_Denmark","https://www.naturalearthdata.com/"],
 calculation={"script":"İskele destekli süreç şablonu (mekanizmalar/iskele-destekli-surec.json), 60 sn, 113 kelime",
  "1898":"Great Powers (UK, France, Russia, Italy) force Ottoman troops out of Crete (Nov 1898); Cretan State under Ottoman suzerainty, Prince George High Commissioner (Dec 1898)",
  "1905":"Theriso revolt led by Eleftherios Venizelos against Prince George's administration",
  "1908":"Cretan assembly declares union with Greece (Oct 1908)",
  "1912":"Cretan deputies admitted to the Greek parliament (Oct 1912)",
  "1913":"Treaty of London (30 May 1913): Ottoman Empire renounces Crete; union formalised 1 Dec 1913 (Greek flag at Firkas, Chania)",
  "verified":"General knowledge; primary sources not reachable from this environment"})
j["scenes"]=[dict(mode="target",label=l,line=line,source=src,camera=cam,labels=lab,beats=bt,count=False)
             for (l,cam,lab,src,bt),line in zip(scenes,lines)]
json.dump(j,open('story.json','w'),ensure_ascii=False,indent=1)
print(len(j["scenes"]),"sahne",sum(len(s["beats"]) for s in j["scenes"]),"vuruş")
