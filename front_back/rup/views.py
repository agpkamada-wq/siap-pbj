from datetime import datetime
import requests
from django.contrib import messages
from django.db.models import Max, Q
from django.shortcuts import get_object_or_404, redirect, render
from apcore.decorators import custom_session_required
from .models import PbjRup


# Fungsi Helper untuk parsing tanggal
def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str.split("T")[0], "%Y-%m-%d").date()
    except ValueError:
        return None


# Fungsi Helper untuk parsing datetime/timestamp
def parse_datetime(dt_str):
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except ValueError:
        return None


@custom_session_required
def index_rup(request):
    search_query = request.GET.get("q", "")

    rup_list = PbjRup.objects.filter(
        Q(metode_pengadaan__icontains="Tender")
        | Q(metode_pengadaan__icontains="Seleksi")
        | Q(metode_pengadaan__icontains="E-Purchasing"),
        tahun_anggaran=2026  # Ini menjadi syarat WAJIB (AND)
    ).order_by("-tgl_tarik_data")

    if search_query:
        rup_list = rup_list.filter(
            Q(kd_rup__icontains=search_query)
            | Q(nama_paket__icontains=search_query)
            | Q(nama_satker__icontains=search_query)
            | Q(nama_ppk__icontains=search_query)
            | Q(nip_ppk__icontains=search_query)
        )

    last_sync = rup_list.aggregate(Max("tgl_tarik_data"))[
        "tgl_tarik_data__max"
    ]

    context = {
        "rup_list": rup_list,
        "search_query": search_query,
        "last_sync": last_sync,
    }
    return render(request, "rup/index_rup.html", context)


@custom_session_required
def detail_rup(request, pk):
    rup = get_object_or_404(PbjRup, pk=pk)
    context = {"rup": rup}
    return render(request, "detail_rup.html", context)


@custom_session_required
def add_sinkronisasi_api(request):
    """Fungsi untuk menarik data dari API dan langsung menyimpannya ke tabel pbj_rup"""
    url = "https://data.inaproc.id/api/legacy/rup/paket-penyedia-terumumkan?kode_klpd=D301&tahun=2026"
    api_token = "inprc4b95d747ec2044b08cafd9894892184f"

    # --- PASANG HEADERS DENGAN USER-AGENT DI SINI ---
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)

        if response.status_code == 200:
            data_json = response.json()
            items = (
                data_json
                if isinstance(data_json, list)
                else data_json.get("data", [])
            )

            if not items:
                messages.warning(
                    request,
                    "Sinkronisasi selesai, namun tidak ada data yang ditemukan dari API.",
                )
                return redirect("index_rup")

            count_sukses = 0
            for item in items:
                kd_rup = item.get("kd_rup")
                if not kd_rup:
                    continue


                # --- FILTER: HANYA AMBIL METODE TENDER DAN SELEKSI ---
                #metode = str(item.get("metode_pengadaan", "")).lower()
                #if "tender" not in metode and "seleksi" not in metode:
                #    continue  # Lewati paket jika bukan Tender atau Seleksi


                # Proses INSERT / UPDATE otomatis ke database saat tombol diklik
                PbjRup.objects.update_or_create(
                    kd_rup=kd_rup,
                    defaults={
                        "tahun_anggaran": item.get("tahun_anggaran"),
                        "kd_klpd": item.get("kd_klpd"),
                        "nama_klpd": item.get("nama_klpd"),
                        "kd_satker": item.get("kd_satker"),
                        "kd_satker_str": item.get("kd_satker_str"),
                        "nama_satker": item.get("nama_satker"),
                        "jenis_klpd": item.get("jenis_klpd"),
                        "jenis_pengadaan": item.get("jenis_pengadaan"),
                        "kd_jenis_pengadaan": item.get("kd_jenis_pengadaan"),
                        "nama_paket": item.get("nama_paket"),
                        "urarian_pekerjaan": item.get("urarian_pekerjaan"),
                        "spesifikasi_pekerjaan": item.get(
                            "spesifikasi_pekerjaan"
                        ),
                        "pagu": item.get("pagu") or 0,
                        "metode_pengadaan": item.get("metode_pengadaan"),
                        "kd_metode_pengadaan": item.get("kd_metode_pengadaan"),
                        "tipe_paket": item.get("tipe_paket"),
                        "status_aktif_rup": bool(
                            item.get("status_aktif_rup")
                        ),
                        "status_delete_rup": bool(
                            item.get("status_delete_rup")
                        ),
                        "status_dikecualikan": bool(
                            item.get("status_dikecualikan")
                        ),
                        "status_umumkan_rup": item.get("status_umumkan_rup"),
                        "status_konsolidasi": item.get("status_konsolidasi"),
                        "status_pradipa": item.get("status_pradipa"),
                        "status_pdn": item.get("status_pdn"),
                        "status_ukm": item.get("status_ukm"),
                        "volume_pekerjaan": item.get("volume_pekerjaan"),
                        "nomor_kontrak": item.get("nomor_kontrak"),
                        "tgl_awal_kontrak": parse_date(
                            item.get("tgl_awal_kontrak")
                        ),
                        "tgl_akhir_kontrak": parse_date(
                            item.get("tgl_akhir_kontrak")
                        ),
                        "tgl_awal_pemanfaatan": parse_date(
                            item.get("tgl_awal_pemanfaatan")
                        ),
                        "tgl_akhir_pemanfaatan": parse_date(
                            item.get("tgl_akhir_pemanfaatan")
                        ),
                        "tgl_awal_pemilihan": parse_date(
                            item.get("tgl_awal_pemilihan")
                        ),
                        "tgl_akhir_pemilihan": parse_date(
                            item.get("tgl_akhir_pemilihan")
                        ),
                        "tgl_pengumuman_paket": parse_datetime(
                            item.get("tgl_pengumuman_paket")
                        ),
                        "tgl_buat_paket": parse_datetime(
                            item.get("tgl_buat_paket")
                        ),
                        "kode_rup_tahun_pertama": item.get(
                            "kode_rup_tahun_pertama"
                        ),
                        "tahun_pertama": item.get("tahun_pertama"),
                        "kd_rup_lokal": item.get("kd_rup_lokal"),
                        "kd_rup_swakelola": item.get("kd_rup_swakelola"),
                        "nip_ppk": item.get("nip_ppk"),
                        "nama_ppk": item.get("nama_ppk"),
                        "username_ppk": item.get("username_ppk"),
                        "tgl_tarik_data": datetime.now(),
                    },
                )
                count_sukses += 1

            messages.success(
                request,
                f"Sinkronisasi Berhasil! {count_sukses} data paket RUP berhasil diinput/diperbarui ke dalam database.",
            )
        else:
            try:
                err_data = response.json()
                err_msg = (
                    err_data.get("message")
                    or err_data.get("error")
                    or response.text
                )
            except Exception:
                err_msg = response.text

            err_msg_trimmed = str(err_msg)[:200]

            messages.error(
                request,
                f"Gagal sinkronisasi (Status Code: {response.status_code}). Keterangan: {err_msg_trimmed}",
            )

    except requests.exceptions.RequestException as e:
        messages.error(
            request, f"Terjadi kesalahan koneksi jaringan saat sinkronisasi: {str(e)[:200]}"
        )
    except Exception as e:
        messages.error(
            request, f"Terjadi kesalahan sistem saat memproses data: {str(e)[:200]}"
        )

    return redirect("rup/index_rup")