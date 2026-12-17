import json,re
SURE=80; TEMPO=113
M=[("M1",5.2,["Fas kıyısındaki o dar kanalı haritada ilk gördüğünde,"]),
 ("M2",20.8,["1564'te İspanya, senin baktığın kayalığa güçlü bir donanma gönderir ve Vélez de la Gomera adacığını yeniden ele geçirir.",
             "Adacığa bir kale kurar ve kayalığın kıyıyla bağını kapatmak için dar kanalı sınır olarak sabitler."]),
 ("M3",9.1,["Kanal, bu sınırı yaklaşık üç yüz yetmiş yıl boyunca denizin tam ortasında yerinde tutarken,"]),
 ("M4.1",15.6,["Kayalık, açık denizden gelen sert dalgaları kırar ve kanalın suları onun gölgesinde yavaşlar.",
               "Bu sırada akıntılar, kıyıdan koparılan ince kumu kanalın dibine yığmaya başlar."]),
 ("M4.2",11.7,["Ardından 1934'te büyük bir fırtına devreye girer ve kayalıkla kıyı arasındaki bağı yeniden oluşturmak için kanala kum doldurur."]),
 ("M4.3",16.9,["Sonra yeni kum dili, bu gelişmekte olan bağı beslemek için dalgalarla yavaş yavaş kalınlaşmaya başlar ve kayalığı Fas kıyısına bağlayan dar ama sağlam bir kıstak oluşturur."]),
 ("M5",14.3,["Ve 1956'da Fas bağımsızlığını kazandığında, kayalık karaya bağlı bir yarımadaya dönüşmüş; İspanya ile Fas arasındaki 85 metrelik kara sınırı artık yerinde olmuştur."]),
 ("M6",6.5,["Ve kayalığı yüzyıllarca kıyıdan ayıran o kanal, haritadan sonsuza dek silinir."])]
w=lambda s:len(s.split())
tot=0
for m,p,ss in M:
    n=sum(map(w,ss)); h=SURE*p/100*TEMPO/60; tot+=n
    print(f"{m:5} {n:3} hedef {h:5.1f} sapma {100*(n-h)/h:+.0f}%")
print("toplam",tot,"hedef",round(SURE*TEMPO/60,1),f"tahmini {tot/TEMPO*60:.0f} sn")
txt=" ".join(s for _,_,ss in M for s in ss)
print("K2 kanal M1/M6:", "kanal" in M[0][2][0] and "kanal" in M[-1][2][0])
print("K3 yerinde M3/M5:", "yerinde" in M[2][2][0] and "yerinde" in M[6][2][0])
print("K4 bağ M2/M4.2:", "bağını kapatmak" in M[1][2][1] and "bağı yeniden oluşturmak" in M[4][2][0])
print("K8:", "bu gelişmekte olan" in txt)
print("K9:", not re.search(r"\bsen(in)?\b"," ".join(s for _,_,ss in M[2:] for s in ss)))
json.dump(M,open('metin.json','w'),ensure_ascii=False)
