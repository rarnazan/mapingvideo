# Bu depoda çalışırken

- Önce `HAFIZA.md` dosyasını oku: proje, kararlar, ölçümler ve açık işler orada.
- Kullanıcı Türkçe yazar; Türkçe cevap ver.
- `skills/map-facts` ile `.agents/skills/map-facts` aynı tutulur: birinde yapılan değişiklik ötekine kopyalanır.
- Türkçe seslendirme hızı ≈ 113 kelime/dk (tr-TR-AhmetNeural); metin bütçesini buna göre kur.
- Doğrulanamayan bilgiyi doğrulanmış gibi sunma; yayından önce kontrol edilmesi gerekenleri ayrıca söyle.

## Kullanıcı "konu + süre" verdiğinde varsayılan iş akışı

Kullanıcı yalnızca **harita videosu** istiyor. Kullanıcı başka bir şey söylemedikçe bunu uygula:

1. **Konu → harita hikâyesi:** konuyu araştır, haritada gösterilebilecek yerlere, sınırlara, mesafelere, tarihlere çevir. Metni "bağıntı motoru" ilkeleriyle yaz (beklenti → tahmin → ipucu → cevap → yeni boşluk, durum sürekliliği, olgusal doğruluk). Kelime bütçesi 113 kelime/dk; kelimeleri kodla say. Kullanıcı kendi metnini verirse metni değiştirme.
2. **Kaynak:** kaynakları `sources` içine yaz, doğrulanamayanları ayrıca belirt.
3. **Video:** map-facts akış modu (`"flow": true`, `lang: "tr"`, sahne başına `labels`, kelimeye bağlı `beats`, gerekirse `timeline` ve `note`). Ses efektleri ve ses kontrolü açık kalır. Önce test kareleri, sonra 720p render, sonra kontak sayfası kontrolü.
4. **Panel:** claude.ai artifact'ında (slug `b7c72ef7-c467-42e2-99b8-32913ef88884`) bölüm için sekme aç; render boyunca kare, hız, süre ve önizlemeyi canlı güncelle; ses kontrolünü `panel/tools/audio_to_panel.py` ile aktar.
5. **Teslim:** MP4, kapak ve SRT'yi gönder; dosyaları `episodes/<konu>/` altına koy, commit ve push yap.

`mekanizmalar/iskele-destekli-surec.json` (süreç anlatımı metin şablonu) varsayılan değildir; yalnızca kullanıcı açıkça isterse kullan.
