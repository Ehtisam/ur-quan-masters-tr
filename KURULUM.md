# Kurulum

Önce hangi sürümü oynadığına bak:

- **The Ur-Quan Masters 0.8.0:** [sc2.sourceforge.net](https://sc2.sourceforge.net/) adresinden indirilen sürüm. Paket: `uqm-turkce.uqm`
- **Free Stars: The Ur-Quan Masters:** Steam'deki ücretsiz sürüm. Paket: `uqm-turkce.uqm`
- **UQM MegaMod 0.8.5:** [GitHub](https://github.com/JHGuitarFreak/UQM-MegaMod/releases) üzerinden kurulan sürüm. Paket: `mm-turkce.uqm`

Paketleri [Releases](https://github.com/Ehtisam/ur-quan-masters-tr/releases) sayfasından indir.

## The Ur-Quan Masters 0.8.0

1. Oyunu kurarken 3DO ses paketini (3DO Voice) de seç. Yama, sesli konuşmaların metnine göre hazırlandı.
2. `uqm-turkce.uqm` dosyasını oyun klasöründeki `content\packages` klasörüne kopyala. Oyunun kendi içerik paketi (`uqm-0.8.0-content.uqm`) de bu klasördedir.

Başka bir ayar gerekmez. Oyun bu klasördeki paketleri kendiliğinden yükler.

## Free Stars: The Ur-Quan Masters (Steam)

1. Steam kitaplığında oyuna sağ tıkla, Yönet > Yerel dosyalara göz at'ı seç.
2. Açılan klasördeki `content\packages` klasörüne `uqm-turkce.uqm` dosyasını kopyala.

Başka bir ayar gerekmez. Oyunu Steam'den her zamanki gibi başlat.

Steam sürümü oyunun 0.8.0 sürümüne dayanır. Yama bu sürümde henüz denenmedi.

## UQM MegaMod 0.8.5

1. MegaMod'u kurulum programıyla kur. Kurulumda 3DO ses paketi varsayılan olarak seçilidir, öyle bırak.
2. `mm-turkce.uqm` dosyasını MegaMod klasöründeki `content\addons` klasörüne kopyala.

Başka bir ayar gerekmez. MegaMod paketi kendiliğinden yükler. Orijinal görüntü modunda da HD modda da Türkçe görünür.

HD mod için MegaMod'un HD içerik paketi (`mm-0.8.5-hd-content.uqm`) de `content\addons` klasöründe olmalıdır. Kurulum programı onu oraya koyar.

## 1.0 sürümünden geçiş

1.0 sürümünde 0.8.0 ve Steam paketi `content\addons` klasörüne konuyordu ve oyun `--addon turkce` seçeneğiyle başlatılıyordu. 1.1 sürümünde bunlara gerek kalmadı.

1. Eski `uqm-turkce.uqm` dosyasını `content\addons` klasöründen sil.
2. Yeni dosyayı `content\packages` klasörüne kopyala.
3. Kısayola ya da Steam'in başlatma seçeneklerine eklediğin `--addon turkce` yazısını kaldır.

MegaMod paketinin yeri değişmedi.

## Kaldırma

0.8.0 ve Steam sürümünde `uqm-turkce.uqm` dosyasını `content\packages` klasöründen sil. MegaMod'da `mm-turkce.uqm` dosyasını `content\addons` klasöründen sil. Yama oyunun kendi dosyalarına dokunmaz.

## Kayıtlar

Yama kayıt dosyalarını değiştirmez. İngilizce oynarken aldığın kayıtlar Türkçe yamayla da açılır.
