import json,re
SURE=90; TEMPO=113
M=[("M1",5.2,["Ürdün haritasında denize inen o geçici çizgiyi gördüğünde,"]),
 ("M2",20.8,["1925'te İngiltere, senin baktığın haritayı yeniden hazırlar ve Akabe ile Maan bölgesini kendi mandası altındaki Ürdün'e katar.",
             "Haritaya yeni bir sınır çizer ve Akabe'deki o dar kıyıyı Ürdün'de tutmak için bu geçici çizgiyi sıkıca sabitler."]),
 ("M3",9.1,["İbni Suud bu çizgiyi hiçbir zaman tanımaz; ama 1927'den sonra geçici çizgi o dar kıyıyı yerinde tutarken,"]),
 ("M4.1",15.6,["Ürdün 1946'da bağımsızlığa geçer; bu sırada Akabe, ülkenin denize açılan tek limanı olarak çalışmaya başlar.",
               "1949'da İsrail batıdaki Eilat'a ulaşır ve kıyının batı ucu kapanır."]),
 ("M4.2",11.7,["Ardından 1965'te Ürdün ve Suudi Arabistan, kıyıyı yeniden oluşturmak için masaya oturur; Ürdün karşılığında iç çölden geniş bir toprak verir."]),
 ("M4.3",16.9,["Sonra güneyde yaklaşık 18 kilometrelik yeni bir sahil, bu gelişmekte olan limanı beslemek için Ürdün'e katılır ve dar kıyıyı genişletir.",
               "Liman da bu yeni sahil boyunca güneye doğru büyümeye başlar."]),
 ("M5",14.3,["Ve kırk yıl içinde Ürdün'ün kıyısı tamamen kesinleşmiş, kalıcı olarak yerinde olacaktır.",
             "Bugün Akabe Körfezi'ndeki yaklaşık 26 kilometrelik bu kıyı, tartışmasız biçimde Ürdün'ündür."]),
 ("M6",6.5,["Ve 1925'ten kalan o geçici çizgi haritadan sonsuza dek silinir."])]
cnt=lambda s: len(re.findall(r"\S+",s))
tot=0
for mid,pay,ss in M:
    hedef=SURE*pay/100*TEMPO/60; n=sum(cnt(s) for s in ss); tot+=n
    print(f"{mid:5} hedef {hedef:5.1f}  gerçek {n:3}  sapma {100*(n-hedef)/hedef:+5.0f}%")
print("toplam",tot,"hedef",SURE*TEMPO/60, f"tahmini süre {tot/TEMPO*60:.0f} sn")
json.dump(M,open('metin.json','w'),ensure_ascii=False)
