# Printer Agent POS

Agent lokal berbasis Flask untuk menjembatani aplikasi Web (Laravel/Vue) dengan Printer Thermal USB.

## Kebutuhan Sistem
1. Python 3.x
2. Driver **WinUSB** (Gunakan [Zadig](https://zadig.akeo.ie/) untuk replace driver printer).
3. `libusb-1.0.dll` harus ada di root folder atau System32.

## Cara Install (Development)
1. `python -m venv venv`
2. `venv\Scripts\activate`
3. `pip install -r requirements.txt`
4. `python agent.py`

## Cara Build ke EXE
`pyinstaller --noconfirm --onefile --console --name "PrinterAgent" --add-data "venv/Lib/site-packages/escpos/capabilities.json;escpos" agent.py`