# 🎤 Aliwanchi Vocal Isolator

**AI destekli vokal / enstrümantal ayırıcı.** Şarkılardan vokalleri veya enstrümanları ayırın — sürükle-bırak kadar kolay, stüdyo kalitesinde sonuç. GPU hızlandırmalı, iOS tarzı "cam" arayüzlü Windows masaüstü uygulaması.

> _made by **uritchan**_

![Aliwanchi Vocal Isolator](docs/screenshot.png)

---

## ✨ Özellikler

- **3 ayırma motoru:**
  - **Demucs** (Meta) — hızlı, çok kaynaklı (vokal / davul / bas / diğer)
  - **Ultra Kalite** (UVR / Roformer) — en temiz vokal izolasyonu
  - **Ensemble** — birden fazla modeli birleştirir, en yüksek doğruluk
- **GPU hızlandırma** (NVIDIA CUDA) — bir şarkı saniyeler içinde ayrılır; GPU yoksa CPU'ya otomatik düşer
- **Toplu işleme** — birden fazla dosyayı sırayla ayırır
- **Esnek çıktı** — 16/24/32-bit WAV, FLAC (kayıpsız), MP3 320kbps
- **Sadece Vokal / Sadece Enstrümantal** tek dosya çıktısı
- **İptal edilebilir işlemler**, canlı ilerleme çubuğu ve log
- **Cam (glassmorphism) arayüz** — animasyonlu, koyu tema

---

## 🧠 Modeller

| Motor | Model | Vokal SDR | Not |
|-------|-------|:---------:|-----|
| Ultra | **Mel-Band Roformer** | **12.6** | En yüksek vokal kalitesi (önerilen) |
| Ultra | BS-Roformer | 11.8 | En iyi enstrümantal (16.5), dengeli |
| Ultra | MDX-Net Main | 10.2 | Hızlı, ONNX |
| Ultra | Kim Vocal 2 | 10.2 | Klasik, hızlı, ONNX |
| Ultra | VR Arch | 8.3 | Eski nesil, deneysel |
| Demucs | htdemucs / htdemucs_ft / mdx_extra | ~9–10 | Çok kaynaklı ayırma |

> _SDR = Signal-to-Distortion Ratio; yüksek = daha temiz. Değerler [audio-separator model listesinden](https://github.com/nomadkaraoke/python-audio-separator) alınmıştır._

**Modeller ilk kullanımda otomatik indirilir** (`models_ultra/` klasörüne önbelleklenir, ~80MB–1.7GB model başına). Repoya dahil değildirler.

---

## 📦 Gereksinimler

- **Windows 10/11**
- **Python 3.11** (64-bit) — [python.org](https://www.python.org/downloads/) veya `winget install Python.Python.3.11`
- **FFmpeg** — ses okuma için gerekli. `winget install Gyan.FFmpeg` ya da [ffmpeg.org](https://ffmpeg.org/) (PATH'e ekleyin)
- **(Opsiyonel ama önerilir)** NVIDIA GPU + güncel sürücü (CUDA hızlandırma için)

---

## 🚀 Kurulum

### En kolay: Setup ile (kurulum sihirbazı)

1. [**Releases**](https://github.com/aliwanchi/aliwanchi-vocal-isolator/releases) sayfasından **`Aliwanchi-Vocal-Isolator-Setup.exe`** dosyasını indirin.
2. Çalıştırın → sihirbazda **kurulum konumunu seçin**, "Gerekli bileşenleri şimdi kur" kutusunu işaretli bırakın, **Kur**'a basın.

Sihirbaz uygulamayı kurar, kısayol oluşturur ve gerekli bileşenleri (Python paketleri + AI modelleri) otomatik indirir. Başlat menüsünden veya masaüstü kısayolundan açabilirsiniz.

> Yönetici gerektirmez (kullanıcı klasörüne kurulur). **Python 3.11** ve internet gerekir; bileşen indirmesi GPU'lu makinelerde ~3 GB'dır ve bir kez iner.

### Alternatif: kaynaktan (kurulum.bat)

1. Depoyu indirin (**Code → Download ZIP**) veya klonlayın:
   ```bat
   git clone https://github.com/aliwanchi/aliwanchi-vocal-isolator.git
   ```
2. Klasördeki **`kurulum.bat`** dosyasına **çift tıklayın** — venv oluşturur, bağımlılıkları kurar, GPU tespit edip uygun torch'u indirir.

### ▶️ Çalıştırma

**`Aliwanchi Vocal Isolator.bat`** dosyasına (veya oluşturulan kısayola) çift tıklayın — konsolsuz açılır.

---

<details>
<summary>🔧 Manuel kurulum (script yerine elle yapmak isterseniz)</summary>

```bat
:: 1) Sanal ortam + bağımlılıklar (torch bu adımda CPU olarak gelir)
python -m venv venv
venv\Scripts\pip install -r requirements.txt

:: 2) (Yalnızca NVIDIA GPU'lu makineler) CUDA torch — CPU'da yavaş çalışmamak için
venv\Scripts\pip install --force-reinstall torch==2.11.0+cu128 torchaudio==2.11.0+cu128 torchvision==0.26.0+cu128 --index-url https://download.pytorch.org/whl/cu128

:: Doğrula (CUDA: True görmelisiniz)
venv\Scripts\python -c "import torch; print('CUDA:', torch.cuda.is_available())"

:: Çalıştır
venv\Scripts\pythonw app.py
```

**Neden CUDA torch ayrı kuruluyor?** `audio-separator` ve `demucs` bağımlılıkları PyPI'dan CPU sürümü torch çeker; GPU için torch/torchaudio/torchvision **üçünü birlikte** cu128 index'inden yeniden kurmak gerekir (uyumlu sürümler: torch 2.11 ↔ torchvision 0.26 ↔ torchaudio 2.11). Farklı CUDA sürümü için `cu128` yerine uygun etiketi seçin: [pytorch.org/get-started](https://pytorch.org/get-started/locally/)

</details>

### Kullanım
1. Şarkı dosyalarını pencereye **sürükleyip bırakın** veya **Dosya Ekle** ile seçin
2. **Motor** ve **Model** seçin (vokal için: Ultra Kalite → Mel-Band Roformer)
3. **Kalite** ve **Çıktı Formatı** ayarlayın
4. **Ayırmayı Başlat** — sonuçlar `output/` klasörüne yazılır

> _Sil tuşu seçili dosyayı listeden çıkarır. İşlem sırasında İptal Et ile durdurabilirsiniz._

---

## 📁 Çıktı

| Motor | Konum |
|-------|-------|
| Demucs | `output/<model>/<şarkı>/vocals.wav`, `no_vocals.wav` |
| Ultra | `output/ultra/<şarkı>_(Vocals)_<model>.wav` … |
| Ensemble | `output/ensemble/<şarkı>_(Vocals)_preset_<preset>.wav` … |

---

## 🙏 Teşekkürler

Bu uygulama şu harika açık kaynak projelerin üzerine kuruludur:

- **[Demucs](https://github.com/facebookresearch/demucs)** — Meta Research (MIT)
- **[python-audio-separator](https://github.com/nomadkaraoke/python-audio-separator)** — beveradb
- **[Ultimate Vocal Remover (UVR)](https://github.com/Anjok07/ultimatevocalremovergui)** — Anjok07 & topluluk
- Roformer / MDX-Net / Mel-Band model eğitmenleri: Kimberley Jensen, unwa, viperx, SYH99999 ve diğerleri

---

## 📄 Lisans

Bu uygulamanın kodu **MIT Lisansı** altındadır — bkz. [LICENSE](LICENSE).

Ayırma modelleri ve motorları kendi lisanslarına tabidir; ticari kullanım öncesi ilgili proje lisanslarını kontrol edin. Bu uygulama yalnızca **ücretsiz/açık** modelleri kullanır (UVR'nin Patreon-abonelerine özel "VIP" modelleri dahil edilmemiştir).
