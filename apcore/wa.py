# apcore/wa.py
import requests
from django.conf import settings

def _kirim(data):
    url = f"https://graph.facebook.com/v21.0/{settings.WA_PHONE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {settings.WA_TOKEN}",
        "Content-Type": "application/json",
    }
    return requests.post(url, headers=headers, json=data, timeout=15).json()

def normalisasi_nomor(nomor):
    nomor = ''.join(c for c in str(nomor) if c.isdigit())
    if nomor.startswith('0'):
        nomor = '62' + nomor[1:]
    return nomor

def kirim_wa_template(nomor, nama_template='hello_world', bahasa='en_US'):
    return _kirim({
        "messaging_product": "whatsapp",
        "to": normalisasi_nomor(nomor),
        "type": "template",
        "template": {"name": nama_template, "language": {"code": bahasa}},
    })

def kirim_wa_text(nomor, pesan):
    # Hanya bisa kalau penerima sudah balas chat dalam 24 jam terakhir
    return _kirim({
        "messaging_product": "whatsapp",
        "to": normalisasi_nomor(nomor),
        "type": "text",
        "text": {"body": pesan},
    })