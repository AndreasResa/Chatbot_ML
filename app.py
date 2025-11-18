from flask import Flask, request, jsonify
import requests
import os
import google.generativeai as genai
from dotenv import load_dotenv

app = Flask(__name__)

# 1. Load Kunci Rahasia
load_dotenv()
FONNTE_TOKEN = os.getenv("FONNTE_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# 2. Konfigurasi AI
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

# 3. Fungsi Kirim Pesan ke WhatsApp
def kirim_balasan_fonnte(nomor, pesan):
    url = "https://api.fonnte.com/send"
    headers = {"Authorization": FONNTE_TOKEN}
    payload = {"target": nomor, "message": pesan}
    try:
        requests.post(url, headers=headers, data=payload)
    except Exception as e:
        print(f"Gagal kirim pesan: {e}")

# 4. Fungsi Analisis Penyakit (AI)
def analisis_kesehatan(keluhan):
    prompt = (
        "Anda adalah asisten medis AI profesional. Analisis keluhan berikut: "
        f"'{keluhan}'.\n\n"
        "Berikan jawaban dengan struktur tegas ini:\n"
        "1. *Analisis Penularan*: [Jelaskan apakah ini MENULAR atau TIDAK, dan alasannya]\n"
        "2. *Saran Dokter*: [Jelaskan apakah PERLU ke dokter segera atau bisa dirawat dirumah]\n"
        "3. *Solusi & Pengobatan*: [Berikan 3 langkah penanganan medis/alami yang tepat]\n\n"
        "Akhiri dengan disclaimer bahwa ini analisis AI."
    )
    try:
        response = model.generate_content(prompt)
        return response.text
    except:
        return "Maaf, server analisis sedang sibuk. Coba lagi nanti."

# 5. Otak Utama (Menerima & Memproses Pesan)
@app.route('/webhook-fonnte', methods=['POST'])
def webhook():
    data = request.json
    if not data: return "No Data", 200

    pesan_masuk = data.get('message', '').lower()
    nomor_pengirim = data.get('sender')
    
    # Filter Grup (Opsional: Abaikan pesan grup)
    if data.get('isGroup'): return "Ignored", 200

    print(f"Pesan dari {nomor_pengirim}: {pesan_masuk}")

    # Logika Jawaban
    if pesan_masuk in ['halo', 'hi', 'menu', 'test']:
        balasan = "Halo! 👋 Ceritakan sakit apa yang Anda rasakan, saya akan cek apakah sakit yang ada rasakan itu menular atau tidak dan saya akan memberikan solusi untuk sakit yang sedang anda rasakan."
    else:
        # Asumsikan semua pesan lain adalah keluhan kesehatan
        kirim_balasan_fonnte(nomor_pengirim, "Sedang menganalisis gejala Anda... mohon tunggu sebentar 🩺")
        balasan = analisis_kesehatan(pesan_masuk)

    kirim_balasan_fonnte(nomor_pengirim, balasan)
    return "OK", 200

if __name__ == '__main__':
    app.run(port=5000, debug=True)