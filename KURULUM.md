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
3. `megamod-exe-duzeltme.ps1` dosyasını MegaMod klasörüne (`UrQuanMasters.exe`'nin yanına) kopyala, sağ tıklayıp "PowerShell ile çalıştır"ı seç. Bunu bir kez yapman yeterli.

MegaMod paketi kendiliğinden yükler. Orijinal görüntü modunda da HD modda da Türkçe görünür.

HD mod için MegaMod'un HD içerik paketi (`mm-0.8.5-hd-content.uqm`) de `content\addons` klasöründe olmalıdır. Kurulum programı onu oraya koyar.

### Neden exe düzeltmesi gerekiyor

MegaMod 0.8.5'te gezegen yüzeyi raporlarını gösteren kodda bir hata var. Oyun raporun uzunluğunu harf yerine bayt olarak sayıyor. İngilizce metinde her harf 1 bayt olduğu için sorun çıkmıyor. Türkçe harfler 2 bayt tuttuğu için oyun metnin sonunu aşıp bellekteki başka verileri okuyor ve rapor ekranında donuyor (örneğin Ay'daki üste). Konsol penceresi "Invalid UTF8 sequence" uyarılarıyla dolar.

`megamod-exe-duzeltme.ps1` bu hatayı `UrQuanMasters.exe` içinde 8 bayt değiştirerek giderir: raporun uzunluğu, oyunda zaten bulunan ve harf sayan bir fonksiyonla ölçülür. Betik yalnızca resmi MegaMod 0.8.5 Windows exe'sini kabul eder, başka bir dosyaya dokunmaz. Orijinal exe aynı klasöre `UrQuanMasters.exe.orig` adıyla yedeklenir. Geri almak için bu yedeğin adını `UrQuanMasters.exe` yap.

MegaMod Program Files altına kurulduysa betiği, yönetici olarak açılmış bir PowerShell penceresinden MegaMod klasöründe çalıştır:

```
powershell -ExecutionPolicy Bypass -File megamod-exe-duzeltme.ps1
```

MegaMod'un sonraki bir sürümünde hata düzelirse bu adım gerekmez.

## 1.0 sürümünden geçiş

1.0 sürümünde 0.8.0 ve Steam paketi `content\addons` klasörüne konuyordu ve oyun `--addon turkce` seçeneğiyle başlatılıyordu. 1.1 sürümünde bunlara gerek kalmadı.

1. Eski `uqm-turkce.uqm` dosyasını `content\addons` klasöründen sil.
2. Yeni dosyayı `content\packages` klasörüne kopyala.
3. Kısayola ya da Steam'in başlatma seçeneklerine eklediğin `--addon turkce` yazısını kaldır.

MegaMod paketinin yeri değişmedi.

## Kaldırma

0.8.0 ve Steam sürümünde `uqm-turkce.uqm` dosyasını `content\packages` klasöründen sil. MegaMod'da `mm-turkce.uqm` dosyasını `content\addons` klasöründen sil. Paketler oyunun kendi dosyalarına dokunmaz. MegaMod exe düzeltmesi İngilizce oyunda da zararsızdır, yerinde kalabilir. Geri almak istersen `UrQuanMasters.exe`'yi sil ve `UrQuanMasters.exe.orig` yedeğinin adını `UrQuanMasters.exe` yap.

## Kayıtlar

Yama kayıt dosyalarını değiştirmez. İngilizce oynarken aldığın kayıtlar Türkçe yamayla da açılır.
