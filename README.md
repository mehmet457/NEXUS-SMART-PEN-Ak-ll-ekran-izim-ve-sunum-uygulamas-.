# NEXUS SMART PEN v0.1

Basit ekran üstü çizim prototipi.

## Özellikler
- Şeffaf ekran modu
- Ekranı dondurma modu
- Kalem, silgi, renk ve kalınlık
- Geri al, temizle ve PNG kaydet

## Kurulum
Python 3.10 veya üzeri önerilir.

```bash
python -m pip install -r requirements.txt
python main.py
```

Pardus'ta Python ve pip kurulu olmalıdır. Sistem paketleriyle kurulum gerekiyorsa dağıtımın Python/PySide6 paketleri kullanılabilir.

## Notlar
- Şeffaf mod, masaüstünü alttan göstermeyi hedefler. Masaüstü ortamı/Wayland kısıtlamalarına göre davranış değişebilir.
- Dondurma modu, uygulama gizlendikten sonra ekran görüntüsü almaya çalışır.
- Bu ilk prototip çizim katmanıdır; dokunmatik kalem basınç hassasiyeti, çoklu ekran ve tıklama-geçiş modu henüz eklenmemiştir.
