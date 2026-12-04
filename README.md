# Studio Cevher — web sitesi

`studiocevher.com` için tek sayfalık, düz HTML site. Ürün (ritüel kutusu) henüz yok; sayfa markayı, ritüeli ve hazırlanmakta olan kutuyu tanıtır, satış yapmaz.

Ölçüm ve analiz kayıtları bu repoda değil, `UstoyaAgent` reposunda (`clients/cevher`) durur.

## Kurallar

- Ürün görselleri yapay zekâ ile üretilmiş **konsept görselleridir**; her biri altyazıyla öyle etiketlenir. Ürün satışa çıkana kadar gerçek ürün gibi sunulmaz.
- Sonuç vaadi, mucize/sihirli düşünce dili ve tıbbi/terapötik iddia yoktur (marka kısıtları). "Tıbbi/terapötik" ifadeler yalnızca bu hizmetin olmadığını söyleyen cümlede geçer.
- Renkler marka paletinden gelir (altı renk: siyah, kömür, altın, krem, soluk altın, yağmur). Kaynak: `UstoyaAgent/clients/cevher/brand/MARKA_REHBERI.md`. `style.css` palet dışı renk içeremez; `tools/check_site.py` bunu denetler.
- Çerez, izleyici, dış yazı tipi, dış betik yoktur; bu yüzden çerez bildirimi gerekmez. Kişisel veri toplayan form yoktur. Form eklenecekse önce aydınlatma metni (KVKK) ve veri işleyen hizmet seçilir.
- Satış dili yoktur (sepet, fiyat, sipariş) çünkü ürün satışta değil.

## Diller

Türkçe sayfa `/`, İngilizce sayfa `/en/`. Başlıktaki bayraklar (`assets/bayrak_tr.svg`, `assets/bayrak_en.svg`) iki sayfayı birbirine bağlar; JS, çerez ve otomatik yönlendirme yoktur. İki sayfa `hreflang` ve sitemap ile eşlenir. Metin değişince iki dosya birlikte güncellenir. İngilizce sayfa YouTube düğmesini `@StudioCevherEN` kanalına, Instagram'ı tek hesaba (`studio_cevher`) bağlar; İngilizce Instagram açılınca burada ve `en/index.html` içinde güncellenir.

## Denetim

```
python3 tools/check_site.py
```

Yukarıdaki kuralları (yasaklı ifadeler, dış kaynak, alt metni, konsept etiketi, satış dili, meta etiketler, kırık bağlantı) denetler. Yayından önce temiz çıkmalıdır.

## Yerelde önizleme

```
python3 -m http.server 8000
```

ardından `http://127.0.0.1:8000/`.

## Yayın (GitHub Pages)

1. GitHub'da repo ayarları → **Pages** → kaynak: `main` dalı, `/ (root)`.
2. **Custom domain** alanına `studiocevher.com` yazılır (`CNAME` dosyası bunu zaten içerir). **Enforce HTTPS** açılır.
3. Alan adı sağlayıcısında DNS kayıtları (değerleri yayından önce GitHub Pages belgesinden doğrula):
   - `A` kayıtları (`@`): `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - `AAAA` kayıtları (`@`): `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
   - `CNAME` (`www`): `<github-kullanıcı-adı>.github.io`
4. Yayından sonra: Google Search Console'da alan adı DNS TXT kaydıyla doğrulanır ve `https://studiocevher.com/sitemap.xml` gönderilir (alan adı sahibi yapar).

## Alan adı sahipliği

Alan adı, marka sahibinin hesabında olmalı veya devredilebilir olmalıdır. Kimin adına kayıtlı olduğu yazılı olarak netleştirilir.

## Ürün hazır olduğunda

Konsept görselleri gerçek ürün fotoğraflarıyla değiştirilir, "hazırlanıyor" etiketi ve "satışta değil" cümlesi kaldırılır, `tools/check_site.py` içindeki satış dili kuralı bilinçli olarak güncellenir.
