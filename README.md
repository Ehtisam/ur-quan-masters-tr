# The Ur-Quan Masters Türkçe Yama

The Ur-Quan Masters (Star Control II) için bir Türkçe yama. Oyunun 0.8.0 sürümüyle ve MegaMod 0.8.5 ile çalışır. MegaMod'da hem orijinal görüntü modunu hem HD modu kapsar.

| | |
|---|---|
| ![Ana menü](ekran-goruntuleri/ana-menu.webp) | ![Ayarlar](ekran-goruntuleri/ayarlar.webp) |
| ![Açılış](ekran-goruntuleri/acilis.webp) | ![Güneş Sistemi](ekran-goruntuleri/gunes-sistemi.webp) |
| ![Karşılaşma](ekran-goruntuleri/karsilasma.webp) | ![Konuşma](ekran-goruntuleri/konusma.webp) |

Görüntüler MegaMod'un HD modundan alındı.

## Kapsam

| İçerik | Durum |
|---|---|
| Bütün ırkların diyalogları (sesli ve sessiz sürümler) | Çevrildi |
| Menüler, ayarlar ve oyun içi yazılar | Çevrildi |
| Gezegen yüzeyi raporları | Çevrildi |
| Açılış, bitiş ve oyun sonu altyazıları | Çevrildi |
| Jenerik (başlıklar ve görevler) | Çevrildi |
| Resim olarak duran arayüz yazıları | Türkçe yeniden çizildi |
| Bütün yazı tipleri | Türkçe harfler eklendi |
| MegaMod'un ek metinleri (ayar menüsü, yeni raporlar, gemi tanıtımları) | Çevrildi |

Oyunun metni yaklaşık 120 bin kelime. MegaMod bunun bir kısmını değiştirir ve yaklaşık 20 bin kelime de ekler. Bütün metin İngilizcesiyle satır satır karşılaştırılarak anlam ve üslup açısından kontrol edildi.

Her ırkın konuşma tarzı korundu. Ilwrath'lar Her Kelimeyi Büyük Harfle yazar. Orz'lar ve Umgah'lar bozuk konuşur. Yehat'ların İskoç ağzı hafif bir Karadeniz ağzıyla verildi.

Uydurma uzaylı kelimeleri, yıldız adları ve gemi sınıfı adları İngilizce kalır. Anlamlı kelimelerden oluşan adlar (lakaplar, unvanlar, kurum adları) Türkçeye çevrildi.

## Kurulum

[Releases](https://github.com/Ehtisam/ur-quan-masters-tr/releases) sayfasında iki paket var:

- `uqm-turkce.uqm`: The Ur-Quan Masters 0.8.0 ve Steam'deki Free Stars: The Ur-Quan Masters için.
- `mm-turkce.uqm`: UQM MegaMod 0.8.5 için.

`uqm-turkce.uqm` oyunun `content\packages` klasörüne, `mm-turkce.uqm` MegaMod'un `content\addons` klasörüne kopyalanır. İki paket de kendiliğinden yüklenir. Başlatma seçeneği ya da kısayol gerekmez.

MegaMod'da ayrıca `megamod-exe-duzeltme.ps1` bir kez çalıştırılmalı. MegaMod 0.8.5'teki bir hata, Türkçe harfli gezegen raporlarında oyunu donduruyor; betik bunu düzeltir.

Ayrıntılı anlatım: [KURULUM.md](KURULUM.md)

## Bilinen sınırlar

- Seslendirme İngilizcedir. Konuşmalar Türkçe altyazıyla görünür.
- Klavye tuş adları, kumanda etiketleri, oyun logoları ve tersanedeki ırk ve gemi adları İngilizce kalır.
- MegaMod'un rastgele yıldız haritası modunda (StarSeed) birkaç renk adı İngilizce çıkar. Bu adlar MegaMod'un kendi kodunda yazılıdır ve yamayla değişmez.
- Menü ve arayüz yazıları, oyunun kaynak kodundaki kutu genişliklerine göre piksel piksel ölçüldü (`araclar/sigma.py`). Ölçülmeyen bir yerde yine de taşan bir yazı kalmış olabilir. Bu oynanışı etkilemez.
- Steam sürümünde henüz denenmedi. Steam sürümü oyunun 0.8.0 sürümüne dayandığı için aynı paketin çalışması beklenir.

## Nasıl çalışır

The Ur-Quan Masters, içeriğini `.uqm` uzantılı zip paketlerinden okur. Bir paket, kaynak haritası (`.rmp`) aracılığıyla oyunun metin, yazı tipi ve resim kaynaklarını kendi dosyalarıyla değiştirebilir.

Yama da böyle bir pakettir. Oyunun dosyalarına dokunmaz. Paket silindiğinde oyun İngilizceye döner.

Oyun `content\packages` klasöründeki her paketi açılışta yükler ve kaynak haritalarını ad sırasıyla okur. Yamanın haritası `zz-turkce.rmp` adını taşır. Bu ad sayesinde oyunun kendi haritasından sonra okunur. 3DO ses paketi bundan sonra yüklenir ve konuşmaları kendi İngilizce metinlerine bağlar. Bu yüzden yama, ses paketinin klasörüne de ikinci bir harita koyar. Oyun ses paketini yüklerken bu haritayı da okur ve konuşmalar sesli modda da Türkçe kalır.

Oyunun yazı tiplerinde Türkçe harf yoktur. Yama, her yazı tipine `ç ğ ı İ ö ş ü` harflerini aynı yazı tipinin kendi harflerinden türeterek ekler. MegaMod'un HD yazı tiplerinde noktalar `i` harfinden, çengeller virgülden alınır.

MegaMod paketinde iki klasör bulunur: `automods-sd` orijinal görüntü modunda, `automods-hd` HD modda yüklenir. MegaMod bu iki adı kendiliğinden arar.

## Klasörler

```
ceviri/orijinal/   0.8.0 sürümünün Türkçe metinleri
ceviri/megamod/    MegaMod sürümünün Türkçe metinleri
araclar/           paketleri üreten betikler
megamod-exe-duzeltme.ps1  MegaMod'un rapor donması hatasının düzeltmesi
ekran-goruntuleri/ oyun içi ekran görüntüleri
KURULUM.md         ayrıntılı kurulum
DISCLAIMER.md      yasal durum
```

`araclar` klasöründeki betikler oyunun kendi dosyalarından yazı tiplerini ve resimleri üretir, sonra paketleri kurar. Oyun klasörleri `UQM_DIR` ve `MEGAMOD_DIR` ortam değişkenleriyle verilir.

## Teşekkür

Çeviri yapay zekâ destekli yapıldı ve İngilizcesiyle satır satır anlam ve üslup kontrolünden geçti. Oyunu açık kaynak olarak yaşatan The Ur-Quan Masters ekibine ve MegaMod'u geliştirenlere teşekkürler.

## Lisans

- Araçlar: [MIT](LICENSE)
- Çeviri metinleri ve paketler: [CC BY-NC-SA 2.5](https://creativecommons.org/licenses/by-nc-sa/2.5/) (oyun içeriğinin lisansı)

Bu proje Toys for Bob, Stardock, The Ur-Quan Masters ekibi ya da MegaMod ekibiyle ilişkili değildir. Ayrıntı: [DISCLAIMER.md](DISCLAIMER.md)
