# Bu depoda çalışırken

- Önce `HAFIZA.md` dosyasını oku: proje, kararlar, ölçümler ve açık işler orada.
- Kullanıcı Türkçe yazar; Türkçe cevap ver.
- `skills/map-facts` ile `.agents/skills/map-facts` aynı tutulur: birinde yapılan değişiklik ötekine kopyalanır.
- Türkçe seslendirme hızı ≈ 113 kelime/dk (tr-TR-AhmetNeural); metin bütçesini buna göre kur.
- Doğrulanamayan bilgiyi doğrulanmış gibi sunma; yayından önce kontrol edilmesi gerekenleri ayrıca söyle.

## Kullanıcı "konu + süre" verdiğinde varsayılan iş akışı

Kullanıcı harita videosu istiyor ve metnin **her zaman** `mekanizmalar/iskele-destekli-surec.json` şablonuyla yazılmasını istiyor; kullanıcı değiştirene kadar bu geçerlidir.

1. **Metin (iskele şablonu):** konu için uyum testini uygula, 7 rolü doldur, `k`'yı hesapla, 6 modülü paylarına göre yaz (M1 %5,2 · M2 %20,8 · M3 %9,1 · M4 %44,2 · M5 %14,3 · M6 %6,5) ve 12 sabit kuralı uygula. Kelime bütçesi `uretim_ayarlari` bloğundaki 113 kelime/dk ile hesaplanır; modül başına kelimeleri kodla say, kontrol listesini çalıştır. Uyum testi 3 "evet" verirse `uyarlama_varyantlari` ile doldur; 2 veya daha az ise şablonu yine kullan ama zayıf uyan rolleri kullanıcıya açıkça söyle. Kullanıcı kendi metnini verirse metni değiştirme.
2. **Haritaya çevirme:** her modülü haritada gösterilebilecek bir sahneye bağla (yer, sınır, mesafe, tarih). ARAÇ, HEDEF_YÜZEYİ ve BİRLEŞTİRME_KELİMESİ vuruşlarla görünür olsun: ARAÇ M1'de belirsin, M6'da kaldırılsın.
3. **Kaynak:** kaynakları `sources` içine yaz, doğrulanamayanları ayrıca belirt.
4. **Video:** map-facts akış modu (`"flow": true`, `lang: "tr"`, sahne başına `labels`, kelimeye bağlı `beats`, gerekirse `timeline` ve `note`). Ses efektleri ve ses kontrolü açık kalır. Önce test kareleri, sonra 720p render, sonra kontak sayfası kontrolü.
5. **Panel:** claude.ai artifact'ında (slug `b7c72ef7-c467-42e2-99b8-32913ef88884`) bölüm için sekme aç; render boyunca kare, hız, süre ve önizlemeyi canlı güncelle; ses kontrolünü `panel/tools/audio_to_panel.py` ile aktar.
6. **Teslim:** MP4, kapak ve SRT'yi gönder; dosyaları `episodes/<konu>/` altına koy, commit ve push yap.
