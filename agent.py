import os
import sys
import logging
from datetime import datetime
import usb.core
from flask import Flask, request, jsonify
from flask_cors import CORS
from escpos.printer import Usb
import libusb_package

# --- KONFIGURASI PATH UNTUK EXE ---
# Mendapatkan path folder tempat .exe berada (penting untuk logging & DLL)
if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

# --- SETUP LOGGING ---
log_file = os.path.join(base_path, "printer_agent.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout) # Tetap tampil di terminal jika dijalankan manual
    ]
)

logger = logging.getLogger(__name__)
logger.info("=== PRINTER AGENT STARTING ===")

# --- FIX LOGIC UNTUK LIBUSB (BACKEND) ---
try:
    # Mengutamakan libusb-1.0.dll yang berada di folder yang sama dengan skrip/exe
    dll_path = os.path.join(base_path, 'libusb-1.0.dll')
    
    if os.path.exists(dll_path):
        os.environ['PYUSB_LIBRARY_PATH'] = dll_path
        logger.info(f"Backend ditemukan di folder lokal: {dll_path}")
    else:
        # Fallback menggunakan package
        lib = libusb_package.find_library()
        if lib:
            os.environ['PYUSB_LIBRARY_PATH'] = lib
            logger.info(f"Backend ditemukan via libusb_package: {lib}")
        else:
            logger.error("CRITICAL: Backend libusb-1.0.dll tidak ditemukan!")
except Exception as e:
    logger.error(f"Gagal inisialisasi backend: {str(e)}")

app = Flask(__name__)

# Konfigurasi CORS
CORS(app, resources={r"/*": {
    "origins": "*",
    "methods": ["POST", "OPTIONS"],
    "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"],
    "supports_credentials": False
}})

@app.route('/print', methods=['POST', 'OPTIONS'])
def print_ticket():
    if request.method == 'OPTIONS':
        return '', 200

    try:
        data = request.json
        vid_raw = data.get('vid', '0x0416')
        pid_raw = data.get('pid', '0x5011')
        
        logger.info(f"Request diterima - VID: {vid_raw}, PID: {pid_raw}")
        
        vid = int(vid_raw, 16)
        pid = int(pid_raw, 16)
        lines = data.get('content', [])

        # Deteksi Device
        device = usb.core.find(idVendor=vid, idProduct=pid)
        if device is None:
            msg = f"Hardware tidak terdeteksi (VID:{vid_raw} PID:{pid_raw})"
            logger.error(msg)
            return jsonify({"status": "error", "message": msg}), 500
        
        # Inisialisasi Printer
        logger.info("Mencoba inisialisasi printer...")
        p = Usb(vid, pid)

        for line in lines:
            align = line.get('align', 'left')
            bold = line.get('bold', False)
            width = line.get('width', 1)
            height = line.get('height', 1)
            font = line.get('font', 'a')
            text = line.get('text', '')

            p.set(align=align, bold=bold, width=width, height=height, font=font)
            p.text(f"{text}\n")

        p.cut()
        p.close()
        
        logger.info("Berhasil mencetak ke printer.")
        return jsonify({"status": "success"})

    except Exception as e:
        error_msg = f"Kesalahan saat mencetak: {str(e)}"
        logger.error(error_msg, exc_info=True) # exc_info mencatat traceback lengkap
        return jsonify({"status": "error", "message": error_msg}), 500

if __name__ == '__main__':
    # Jika dijalankan sebagai service/exe, debug harus False
    is_debug = not getattr(sys, 'frozen', False)
    app.run(host='0.0.0.0', port=5000, debug=is_debug)