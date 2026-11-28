# Kurulum

Önce hangi sürümü oynadığına bak:

- **The Ur-Quan Masters 0.8.0:** [sc2.sourceforge.net](https://sc2.sourceforge.net/) adresinden indirilen sürüm. Paket: `uqm-turkce.uqm`
- **Free Stars: The Ur-Quan Masters:** Steam'deki ücretsiz sürüm. Paket: `uqm-turkce.uqm`
- **UQM MegaMod 0.8.5:** [GitHub](https://github.com/JHGuitarFreak/UQM-MegaMod/releases) üzerinden kurulan sürüm. Paket: `mm-turkce.uqm`

Paketleri [Releases](https://github.com/Ehtisam/ur-quan-masters-tr/releases) sayfasından indir.

## The Ur-Quan Masters 0.8.0

1. Oyunu kurarken 3DO ses paketini (3DO Voice) de seç. Yama, sesli konuşmaların metnine göre hazırlandı.
2. `uqm-turkce.uqm` dosyasını oyun klasöründeki `content\addons` klasörüne kopyala.
3. Oyunu `--addon turkce` seçeneğiyle başlat. Bunun için masaüstüne oyunun bir kısayolunu oluştur, kısayola sağ tıkla ve Özellikler'i aç. Hedef satırının sonuna bir boşluk bırakıp `--addon turkce` ekle. Oyunu `C:\Oyunlar\UQM` klasörüne kurduysan hedef şöyle görünür:

```
"C:\Oyunlar\UQM\uqm.exe" --addon turkce
```

Oyunu bu kısayoldan açtığında menüler ve konuşmalar Türkçe görünür. Kısayol olmadan açtığında oyun İngilizce açılır.

## Free Stars: The Ur-Quan Masters (Steam)

1. Steam kitaplığında oyuna sağ tıkla, Yönet > Yerel dosyalara göz at'ı seç.
2. Açılan klasördeki `content\addons` klasörüne `uqm-turkce.uqm` dosyasını kopyala. `addons` klasörü yoksa oluştur.
3. Oyuna sağ tıkla, Özellikler > Genel > Başlatma Seçenekleri kutusuna `--addon turkce` yaz.

Steam sürümü oyunun 0.8.0 sürümüne dayanır. Yama bu sürümde henüz denenmedi.

## UQM MegaMod 0.8.5

1. MegaMod'u kurulum programıyla kur. Kurulumda 3DO ses paketi varsayılan olarak seçilidir, öyle bırak.
2. `mm-turkce.uqm` dosyasını MegaMod klasöründeki `content\addons` klasörüne kopyala.

Başka bir ayar gerekmez. MegaMod paketi kendiliğinden yükler. Orijinal görüntü modunda da HD modda da Türkçe görünür.

HD mod için MegaMod'un HD içerik paketi (`mm-0.8.5-hd-content.uqm`) de `content\addons` klasöründe olmalıdır. Kurulum programı onu oraya koyar.

## Kaldırma

Paketi `content\addons` klasöründen sil. 0.8.0 ve Steam sürümünde `--addon turkce` seçeneğini de kaldır. Yama oyunun kendi dosyalarına dokunmaz.

## Kayıtlar

Yama kayıt dosyalarını değiştirmez. İngilizce oynarken aldığın kayıtlar Türkçe yamayla da açılır.
