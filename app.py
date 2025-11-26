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
# Pastikan API Key valid
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')
else:
    print("Peringatan: GEMINI_API_KEY belum diatur di .env")

# 3. Fungsi Kirim Pesan ke WhatsApp
def kirim_balasan_fonnte(nomor, pesan):
    url = "https://api.fonnte.com/send"
    headers = {"Authorization": FONNTE_TOKEN}
    payload = {"target": nomor, "message": pesan}
    try:
        response = requests.post(url, headers=headers, data=payload)
        print(f"Status kirim ke {nomor}: {response.text}") # Debug log
    except Exception as e:
        print(f"Gagal kirim pesan: {e}")

# 4. Fungsi Analisis Penyakit (AI)
def analisis_kesehatan(keluhan):
    # Prompt diperbarui dengan filter relevansi topik dan instruksi jawaban SANGAT RINGKAS
    prompt = (
        "Anda adalah asisten medis AI profesional. Tugas utama Anda adalah menganalisis keluhan kesehatan.\n"
        f"Input Pengguna: '{keluhan}'.\n\n"
        "INSTRUKSI PENTING:\n"
        "1. Cek Relevansi: Apakah input pengguna di atas berkaitan dengan kesehatan, gejala penyakit, atau medis?\n"
        "   - Jika TIDAK (misalnya tentang cuaca, politik, curhat non-medis, matematika, dll), jawab PERSIS dengan kalimat ini: "
        "'Maaf, saya tidak mengerti dengan pertanyaan Anda karena saya adalah chatbot asisten kesehatan AI.'\n"
        "   - Jika YA (berkaitan dengan kesehatan), lanjutkan ke langkah 2.\n\n"
        "2. Struktur Jawaban Kesehatan (Hanya jika relevan, WAJIB SINGKAT & PADAT):\n"
        "   - *Analisis Penularan*: [Sebutkan MENULAR atau TIDAK MENULAR]. [Alasan dalam 1 kalimat singkat intinya saja].\n"
        "   - *Solusi & Pengobatan*: [Sebutkan poin-poin inti penanganan medis/alami. Jangan berikan penjelasan panjang lebar, langsung ke tindakan].\n\n"
        "3. Penutup: Akhiri dengan disclaimer singkat bahwa ini analisis AI.\n"
        "4. Gaya Bahasa: Langsung pada pokok permasalahan (to-the-point)."
    )
    try:
        response = model.generate_content(prompt)
        text = response.text
        
        # Logika pembatasan output di sisi Python menjadi 1000 kata (masih aman untuk jawaban pendek)
        words = text.split()
        if len(words) > 1000:
            text = ' '.join(words[:1000]) + '... (jawaban dipotong karena terlalu panjang)'
            
        return text
    except Exception as e:
        print(f"Error Gemini: {e}")
        return "Maaf, server analisis sedang sibuk atau terjadi kesalahan. Coba lagi nanti."

# 5. Otak Utama (Menerima & Memproses Pesan)
@app.route('/webhook-fonnte', methods=['POST'])
def webhook():
    data = request.json
    if not data: return "No Data", 200

    pesan_masuk = data.get('message', '').lower()
    nomor_pengirim = data.get('sender')
    
    # Filter Grup (Opsional: Abaikan pesan grup)
    if data.get('isGroup'): return "Ignored Group Message", 200

    print(f"Pesan dari {nomor_pengirim}: {pesan_masuk}")

    # Logika Jawaban
    if pesan_masuk in ['halo', 'hi', 'menu', 'test', 'p', 'selamat pagi', 'assalamualaikum']:
        balasan = (
            "Halo! 👋 Saya asisten kesehatan AI.\n\n"
            "Silakan ceritakan gejala atau sakit apa yang Anda rasakan.\n"
            "Saya akan menganalisis apakah itu menular dan memberikan solusi pengobatan.\n\n"
            "Contoh: 'Saya demam tinggi 3 hari dan muncul bintik merah.'"
        )
    else:
        # Kirim pesan tunggu (opsional, bisa dihapus jika ingin respon langsung tanpa notif tunggu)
        kirim_balasan_fonnte(nomor_pengirim, "Sedang membaca pesan Anda... mohon tunggu sebentar 🩺")
        
        # Proses AI
        balasan = analisis_kesehatan(pesan_masuk)

    kirim_balasan_fonnte(nomor_pengirim, balasan)
    return "OK", 200

if __name__ == '__main__':
    app.run(port=5000, debug=True)