import json,re
SURE=60; TEMPO=113
M=[("M1",5.2,["Girit'in özerk yönetimini haritada ilk gördüğünde,"]),
 ("M2",20.8,["1898'de Büyük Güçler, senin baktığın adaya donanma gönderir ve Osmanlı askerini adadan çıkarır.",
             "Ardından adanın Yunanistan'la bağını kapatmak için Prens Yorgi'yle özerk yönetimi sabitler."]),
 ("M3",9.1,["Özerk yönetim, Müslüman ve Hristiyan halkı adada bir arada tutarken,"]),
 ("M4.1",15.6,["Girit kısa sürede yeni bir gerilime girer; bu sırada genç Venizelos 1905'te Theriso'da yönetimi düzeltmek için harekete geçer."]),
 ("M4.2",11.7,["Ardından 1908'de Girit meclisi devreye girer, Yunanistan'la bağı yeniden kurmak için birliği ilan eder."]),
 ("M4.3",16.9,["Sonra 1912'de Giritli milletvekilleri, bu gelişmekte olan birliği beslemek için Atina'ya yola çıkar ve Yunan meclisindeki yerlerini doldurur."]),
 ("M5",14.3,["Ve birkaç ay içinde, 1913 Londra Antlaşması'yla Osmanlı'nın vazgeçtiği Girit, Yunanistan'la kalıcı olarak bir arada olmuştur."]),
 ("M6",6.5,["Ve 1913'ün sonunda özerk yönetim tamamen kaldırılır."])]
w=lambda s:len(s.split())
tot=0
for m,p,ss in M:
    n=sum(map(w,ss)); h=SURE*p/100*TEMPO/60; tot+=n
    print(f"{m:5} {n:3} hedef {h:5.1f} sapma {100*(n-h)/h:+.0f}%")
print("toplam",tot,"hedef",SURE*TEMPO/60,f"tahmini {tot/TEMPO*60:.0f} sn")
txt=" ".join(s for _,_,ss in M for s in ss)
print("K2 araç M1/M6:", "özerk yönetim" in M[0][2][0] and "özerk yönetim" in M[-1][2][0])
print("K3 bir arada M3/M5:", "bir arada" in M[2][2][0] and "bir arada" in M[6][2][0])
print("K4 bağ M2/M4.2:", "bağını kapatmak" in M[1][2][1] and "bağı yeniden kurmak" in M[4][2][0])
print("K8 bu gelişmekte:", "bu gelişmekte olan" in txt)
print("K9 hitap M3 sonrası yok:", not re.search(r"\bsen|senin\b"," ".join(s for _,_,ss in M[2:] for s in ss)))
json.dump(M,open('metin.json','w'),ensure_ascii=False)
