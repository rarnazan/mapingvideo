# Hafıza: harita videoları projesi

Bu belge, bu depoda yapılan işin ve alınan kararların özetidir. Yeni bir oturum buradan devam edebilsin diye yazıldı. Son güncelleme: 2026-12-17.

## Proje

- Türkçe, dikey (9:16), seslendirmeli harita/coğrafya kısa videoları.
- Motor: `skills/map-facts` (kurulu kopyası `.agents/skills/map-facts`; ikisi her değişiklikte aynı tutulur).
- Kaynak kit: `npx skills add flowith-ai/viral-shorts-kit` ile kuruldu.
- Kullanıcı Türkçe yazıyor; cevaplar Türkçe.

## Üretilen videolar

| Bölüm | Klasör | Not |
|---|---|---|
| Dünyanın bütün suyu tek kürede | `episodes/su-kuresi/` | 62,7 sn |
| Türkiye ile Japonya yer değiştirse (v1, v3, v4) | `episodes/turkiye-japonya/` | v4 son: sadece konuyla ilgili ülke adları |
| Ürdün'ün denize kapısı | `episodes/urdun-kiyisi/` | 91 sn, kullanıcının metni değiştirilmeden |
| Ürdün, akış modu + ses efektleri | `episodes/urdun-kiyisi/akis/` | Son sürüm; ses kontrol raporları `ses/` ve `ses-oto/` |
| Ürdün, iskele şablonuyla | `episodes/urdun-kiyisi/iskele/` | 87,7 sn, 168 kelime; efektler `sfx_gain` 0,6 |
| Girit neden Yunanistan'ın? | `episodes/girit/` | 63,3 sn, 113 kelime, iskele şablonu (ARAÇ = özerk yönetim); `sfx_gain` 0,6 |
| İspanya–Fas 85 m sınır | `episodes/ispanya-fas-85m/` | 79,2 sn, 156 kelime, iskele (ARAÇ = kanal); `rate` −%5, yakın plan `max_r` |

MP4 dosyaları `videolar/` klasöründe (yalnızca mapingvideo deposunda).

## Şablona eklenenler (map-facts)

1. **Türkçe:** `lang: "tr"`, `assets/names_tr.json` (241 ülke adı), sahne başına `labels` (yalnız önemli ülkeler adlandırılır), `labels_at`.
2. **Referans videodan uyarlananlar:** `fills` (ülke boyama), `flags` (tr, jp, jo, gr, es, ma rozetleri), `card` (bilgi kartı, `hide` ile kaybolur), `buttons` (EVET/HAYIR), `count: false`.
3. **Akış modu (`flow.py`):** `"flow": true`. Kamera tepeden sabit durur, harita kelimeyle değişir. Sahnelere `beats` (kelimeye bağlı olaylar): `fill`, `line`, `arrow`, `stamp`, `ring`, `cross`, `year`, `remove`. Durum kalıcıdır. `timeline`, `note`, `base: false`. 5 sn'den uzun boşluk uyarısı (`Story.gaps()`).
4. **Ses efektleri (`sound.py` → `flow_sfx`):** her vuruşa kodla üretilmiş ses. Kalem sesi 4,5–11 kHz (konuşmanın üstünde), ok ve boya konuşma bandının altında. `"sfx": false` kapatır; `"sfx_gain"` (varsayılan 1,0) efekt seviyesini ayarlar. Kullanıcı "biraz kıs" dedi → 0,6 artık varsayılan tercih.
5. **Ses kontrolü (`audio_check.py`):** her render'dan sonra otomatik. Spektrogramlar, efekt başına duyulabilirlik, konuşma bandı örtme uyarısı, konuşma testi (faster_whisper small ile yazıya çevirip metinle karşılaştırma). `--no-asr`, `--no-audio-check`. Rapor engellemez.
6. **Doğrulama:** sahne `camera` içinde `center`, `fit` ve `max_r` geçerli. `max_r` (varsayılan 9000; r büyüdükçe kamera yaklaşır) ~1°'den yakın plan için; yakın planda boyalar görüntüye kırpılarak çizilir.
7. **Konuşma hızı:** hikâyede `"rate"` (ör. "-5%"): hedef süreye metni şişirmeden yaklaşmak için. Edge TTS bu konuda dakikada ~113–122 kelime arası değişebiliyor; süreyi her zaman ölç.

Ayrıntılar: `skills/map-facts/SKILL.md` ("Flow mode" ve "Audio check" bölümleri).

## Ölçümler ve kararlar

- **Konuşma hızı:** tr-TR-AhmetNeural ≈ 113 kelime/dk (Ürdün: 171 kelime / 90,5 sn). 60 sn için ≈ 110 kelime. Şablonlardaki 130–150 kelime/dk bu sesle metni uzun çıkarır.
- **Akıcılık:** referans videoda kamera karelerin %46'sında duruyor, ~3 sn'de bir yeni olay. Eski sürümümüzde kamera %1 duruyordu; akış modunda %79.
- **Konuşma testi (Ürdün):** yalnız anlatım %84,2, efektli karışım %85,4 kelime eşleşmesi.
- **Doğrulanamayanlar:** bu ortamdan USGS, NASA, CIA Factbook, Wikipedia açılamadı. Ertuğrul (69 kurtulan), 1985 Tahran tahliyesi, Ürdün tarihleri (1925, 1927, 1946, 1949, 1965, 18 km, 26 km) genel bilgiyle yazıldı; yayından önce kontrol edilmeli.
- **Ürdün 1925/1965 sınırları temsili:** bugünkü sınırdan kesilerek çizildi, videoda not var.
- Açık küçük sorun: Ürdün akış modu açılışında "NEDEN?" damgası sol kenarda kısmen kesik.

## Metin mekanizmaları

**Süre kararı:** kullanıcı süre vermezse konuya göre 40–90 sn seçilir (ayrıntı CLAUDE.md "Süre").

- `mekanizmalar/iskele-destekli-surec.json`: "İskele Destekli Süreç Anlatımı" (geçici araç konur → asıl işi iç süreçler yapar → araç kaldırılır). 6 modül (M1 %5,2 · M2 %20,8 · M3 %9,1 · M4 %44,2 · M5 %14,3 · M6 %6,5), 12 sabit kural. `uretim_ayarlari` bloğu ölçülen tempoyu (113 kelime/dk) ekler.
- **Kullanıcı kararı:** bu şablon, kullanıcı değiştirene kadar her metinde kullanılır.
- Kullanım: kullanıcı "KONU + SÜRE" verir → uyum testi → 7 rol → modül başına kelime bütçesi → metin → kelime sayımı kodla → kalite kontrol → istenirse akış modlu video.
- Kullanıcının ilk yapıştırdığı "bağıntı motoru" JSON'u (merak döngüsü: beklenti → tahmin → ipucu → cevap → yeni boşluk; durum sürekliliği; olgusal doğruluk) senaryolarda ilke olarak kullanıldı.

## Panel

- claude.ai artifact: "Harita videoları üretim paneli", slug `b7c72ef7-c467-42e2-99b8-32913ef88884`.
- Kaynak: `panel/index.html`, önizlemeler `panel/previews/`, yardımcı `panel/tools/audio_to_panel.py`.
- Canlı veri artifact veritabanında: `panel/state` (su küresi), `panel/turkiye-japonya`, `panel/urdun-kiyisi`, `panel/urdun-akis`. Alanlar: steps, frame, total, rate, start, end, at, times, duration, img, imgcap, qc, log.
- Kullanıcı tercihi: panelin "ilk hali" (sade üretim panosu + bölüm sekmeleri) ve render detayları (geçen/kalan süre, hız, bitiş saati).
- Sınır: panel konteynere bağlı değil; her adımda veri elle yazılır.

## Çalıştırma

```bash
cd skills/map-facts
python3 make.py --story <story.json> --voice tr-TR-AhmetNeural --width 720 --out <klasör>
```

- İlk kurulumda: `apt-get install -y libegl1`; Edge TTS için `speech.platform.bing.com` ağ izni; vekil sunucu sertifikası venv certifi paketine eklenir.
- Hız: 720p'de ≈ 6–8 kare/sn (91 sn'lik video ≈ 6 dk + ses kontrolü ≈ 30 sn).
