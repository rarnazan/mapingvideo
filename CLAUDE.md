# Bu depoda çalışırken

- Önce `HAFIZA.md` dosyasını oku: proje, kararlar, ölçümler ve açık işler orada.
- Kullanıcı Türkçe yazar; Türkçe cevap ver.
- `skills/map-facts` ile `.agents/skills/map-facts` aynı tutulur: birinde yapılan değişiklik ötekine kopyalanır.
- Türkçe seslendirme hızı ≈ 113 kelime/dk (tr-TR-AhmetNeural); metin bütçesini buna göre kur.
- Doğrulanamayan bilgiyi doğrulanmış gibi sunma; yayından önce kontrol edilmesi gerekenleri ayrıca söyle.

## Kullanıcı "konu + süre" verdiğinde varsayılan iş akışı

En son kurulan düzen budur; kullanıcı başka bir şey söylemedikçe bunu uygula:

1. **Metin:** `mekanizmalar/iskele-destekli-surec.json` şablonuyla yaz. Önce uyum testini uygula; konu uymuyorsa (2 veya daha az "evet") bunu kullanıcıya söyle ve metni ilk "bağıntı motoru" ilkeleriyle (beklenti → tahmin → ipucu → cevap → yeni boşluk, durum sürekliliği, olgusal doğruluk) yaz. Kelime bütçesi 113 kelime/dk; kelimeleri kodla say.
2. **Kaynak:** bilgiyi araştır, kaynakları `sources` içine yaz, doğrulanamayanları ayrıca belirt.
3. **Video:** map-facts akış modu (`"flow": true`, `lang: "tr"`, sahne başına `labels`, kelimeye bağlı `beats`, gerekirse `timeline` ve `note`). Ses efektleri ve ses kontrolü açık kalır. Önce birkaç test karesi çıkarıp incele, sonra 720p render al, kontak sayfasını kontrol et.
4. **Panel:** claude.ai artifact'ında (slug `b7c72ef7-c467-42e2-99b8-32913ef88884`) bölüm için yeni sekme aç; render boyunca kare, hız, süre ve önizlemeyi canlı güncelle; ses kontrolü sonucunu `panel/tools/audio_to_panel.py` ile aktar.
5. **Teslim:** MP4, kapak ve SRT'yi gönder; dosyaları `episodes/<konu>/` altına koy, commit ve push yap.
