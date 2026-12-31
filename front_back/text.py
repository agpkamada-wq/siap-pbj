from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_BREAK
import os, textwrap

out="/mnt/data/Tutorial_ERD_Database_Sistem_Permohonan_Review_PBJ.docx"

doc=Document()
sec=doc.sections[0]
sec.top_margin=Inches(0.65); sec.bottom_margin=Inches(0.65)
sec.left_margin=Inches(0.7); sec.right_margin=Inches(0.7)

styles=doc.styles
styles["Normal"].font.name="Arial"; styles["Normal"].font.size=Pt(10)
for s in ["Title","Heading 1","Heading 2","Heading 3"]:
    styles[s].font.name="Arial"
styles["Title"].font.size=Pt(22)
styles["Heading 1"].font.size=Pt(16)
styles["Heading 2"].font.size=Pt(13)
styles["Heading 3"].font.size=Pt(11)

# helper
def shade(cell, fill="D9EAF7"):
    tcPr=cell._tc.get_or_add_tcPr()
    shd=OxmlElement("w:shd"); shd.set(qn("w:fill"),fill); tcPr.append(shd)

def set_cell_text(cell, text, bold=False):
    cell.text=""
    p=cell.paragraphs[0]
    r=p.add_run(str(text)); r.bold=bold; r.font.name="Arial"; r.font.size=Pt(9)
    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table(headers, rows, widths=None):
    t=doc.add_table(rows=1, cols=len(headers))
    t.style="Table Grid"; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,h in enumerate(headers):
        set_cell_text(t.rows[0].cells[i],h,True); shade(t.rows[0].cells[i],"B4C7E7")
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row): set_cell_text(cells[i],v)
    return t

def code(txt):
    p=doc.add_paragraph()
    p.paragraph_format.left_indent=Inches(.2)
    r=p.add_run(txt); r.font.name="Consolas"; r.font.size=Pt(8)
    return p

# cover
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p.add_run("\nTUTORIAL DESAIN DATABASE & ERD\n").bold=True
r=p.add_run("SISTEM PERMOHONAN REVIEW PBJ"); r.bold=True; r.font.size=Pt(20)
p.add_run("\n\nPanduan Perancangan Database untuk Aplikasi Django\n")
p.add_run("\nPPK Dinas → Admin PBJ → POKJA → Review → Hasil Review")
p.add_run("\n\nVersi Tutorial: 1.0 | September 2026")
doc.add_page_break()

doc.add_heading("1. Tujuan Tutorial",1)
doc.add_paragraph(
"Tutorial ini menjelaskan rancangan database untuk aplikasi permohonan review pengadaan barang/jasa (PBJ). "
"Fokus utamanya adalah memisahkan data pengguna, pegawai, OPD, PPK, POKJA, surat permohonan, "
"lampiran, penugasan, proses review, dokumen hasil review, dan riwayat status."
)
doc.add_paragraph("Prinsip utama:")
for x in [
"Data master dipisahkan dari data transaksi.",
"Satu permohonan dapat memiliki banyak dokumen pendukung.",
"Satu POKJA dapat memiliki 3–5 anggota atau lebih.",
"Role sistem dipisahkan dari keanggotaan POKJA.",
"Riwayat proses disimpan agar alur permohonan dapat dilacak.",
"Struktur dibuat agar mudah dipetakan ke Django Models."
]: doc.add_paragraph(x, style="List Bullet")

doc.add_heading("2. Gambaran Alur Bisnis",1)
doc.add_paragraph("Alur yang digunakan dalam desain ini:")
for x in [
"PPK dari OPD/dinas lain login ke sistem.",
"PPK membuat surat permohonan.",
"PPK mengisi data paket dan mengunggah beberapa dokumen pendukung.",
"Permohonan masuk ke Admin PBJ untuk verifikasi.",
"Admin dapat menerima, menolak, atau meneruskan permohonan.",
"Permohonan ditugaskan kepada POKJA.",
"POKJA melakukan proses review.",
"Hasil review dan dokumen hasil review disimpan.",
"Seluruh perubahan status dicatat dalam riwayat."
]: doc.add_paragraph(x, style="List Number")

doc.add_heading("3. ERD Final",1)
doc.add_paragraph("ERD konseptual:")
erd = """
GO_USER
   │
   │ 1 : 1
   ▼
PEGAWAI ─────────────── OPD
   │
   ├────────── PPK
   │             │
   │             ▼
   │      SURAT_PERMOHONAN
   │          │       │
   │          │       ├──────── DOKUMEN_PENDUKUNG
   │          │       │
   │          │       ├──────── PENUGASAN_POKJA ─────── POKJA
   │          │       │                                  │
   │          │       │                                  ▼
   │          │       │                            POKJA_ANGGOTA
   │          │       │
   │          │       ├──────── REVIEW_PERMOHONAN
   │          │       │                │
   │          │       │                ▼
   │          │       │        DOKUMEN_HASIL_REVIEW
   │          │       │
   │          │       └──────── RIWAYAT_STATUS
   │          │
   └──────────┴──────── Reviewer

GO_USER ───── GO_USER_GROUPS ───── GO_GROUP
"""
code(erd)
doc.add_paragraph("Catatan: GO_USER, GO_GROUP, dan GO_USER_GROUPS adalah tabel autentikasi/role yang sudah ada. "
                  "Tutorial ini merancang tabel bisnis yang terhubung dengannya.")

doc.add_heading("4. Daftar Tabel",1)
table(["No","Tabel","Fungsi"],
[
("1","go_user","Akun login pengguna"),
("2","go_group","Role/kelompok akses sistem"),
("3","go_user_groups","Relasi user dengan role"),
("4","opd","Master dinas/instansi"),
("5","pegawai","Identitas pegawai"),
("6","ppk","Data pegawai yang ditetapkan sebagai PPK"),
("7","pokja","Master kelompok kerja"),
("8","pokja_anggota","Anggota dan peran dalam POKJA"),
("9","surat_permohonan","Transaksi utama permohonan"),
("10","dokumen_pendukung","Lampiran permohonan, jumlah tidak dibatasi struktur"),
("11","penugasan_pokja","Riwayat penugasan permohonan ke POKJA"),
("12","review_permohonan","Proses dan hasil review"),
("13","dokumen_hasil_review","Dokumen keluaran review"),
("14","riwayat_status","Audit trail perubahan status")
])

doc.add_heading("5. Penjelasan Konsep Penting",1)
doc.add_heading("5.1 Mengapa ada tabel PPK?",2)
doc.add_paragraph(
"PPK adalah peran/fungsi khusus dari seorang pegawai. Karena tidak semua pegawai adalah PPK, "
"data PPK dipisahkan. Tabel PPK juga dapat menyimpan nomor dan tanggal SK serta OPD tempat penugasan."
)
doc.add_heading("5.2 Mengapa ada tabel POKJA dan pokja_anggota?",2)
doc.add_paragraph(
"Karena satu POKJA terdiri dari beberapa pegawai. Jangan membuat kolom pegawai1, pegawai2, pegawai3, dan seterusnya. "
"Gunakan tabel penghubung pokja_anggota. Dengan demikian jumlah anggota fleksibel."
)
doc.add_heading("5.3 Mengapa dokumen dibuat tabel terpisah?",2)
doc.add_paragraph(
"Satu surat dapat mempunyai banyak lampiran. Karena itu dokumen_pendukung menggunakan relasi 1:N terhadap surat_permohonan. "
"Hal yang sama diterapkan pada dokumen hasil review."
)
doc.add_heading("5.4 Role vs anggota POKJA",2)
doc.add_paragraph(
"Role sistem seperti ADMIN, PPK, POKJA, dan PIMPINAN berada pada go_group/go_user_groups. "
"Sedangkan KETUA atau ANGGOTA pada suatu POKJA berada di pokja_anggota. Keduanya tidak boleh dicampur."
)

doc.add_heading("6. Desain Tabel Detail",1)
schemas = {
"opd":[
("id","BIGINT","PK, AUTO_INCREMENT","ID OPD"),
("kode_opd","VARCHAR(50)","UNIQUE, NULL","Kode OPD"),
("nama_opd","VARCHAR(200)","NOT NULL","Nama dinas/instansi"),
("alamat","TEXT","NULL","Alamat"),
("email","VARCHAR(150)","NULL","Email OPD"),
("no_hp","VARCHAR(30)","NULL","Nomor kontak"),
("status","ENUM","AKTIF/NONAKTIF","Status"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"pegawai":[
("id","BIGINT","PK, AUTO_INCREMENT","ID pegawai"),
("user_id","BIGINT","FK, UNIQUE","Relasi ke go_user.id"),
("opd_id","BIGINT","FK, NULL","Relasi ke opd.id"),
("nip","VARCHAR(30)","UNIQUE, NOT NULL","NIP"),
("nama","VARCHAR(150)","NOT NULL","Nama pegawai"),
("gelar_depan","VARCHAR(30)","NULL","Gelar depan"),
("gelar_belakang","VARCHAR(50)","NULL","Gelar belakang"),
("jabatan","VARCHAR(150)","NULL","Jabatan"),
("unit_kerja","VARCHAR(200)","NULL","Unit kerja"),
("email","VARCHAR(150)","NULL","Email"),
("no_hp","VARCHAR(30)","NULL","Nomor HP"),
("foto","VARCHAR(255)","NULL","Path foto"),
("status","ENUM","AKTIF/NONAKTIF","Status"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"ppk":[
("id","BIGINT","PK, AUTO_INCREMENT","ID PPK"),
("pegawai_id","BIGINT","FK, NOT NULL","Pegawai yang menjadi PPK"),
("opd_id","BIGINT","FK, NOT NULL","OPD penugasan"),
("nomor_sk","VARCHAR(100)","NULL","Nomor SK PPK"),
("tanggal_sk","DATE","NULL","Tanggal SK"),
("status","ENUM","AKTIF/NONAKTIF","Status"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"pokja":[
("id","BIGINT","PK, AUTO_INCREMENT","ID POKJA"),
("kode_pokja","VARCHAR(50)","UNIQUE, NULL","Kode POKJA"),
("nama_pokja","VARCHAR(150)","NOT NULL","Nama POKJA"),
("keterangan","TEXT","NULL","Keterangan"),
("status","ENUM","AKTIF/NONAKTIF","Status"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"pokja_anggota":[
("id","BIGINT","PK, AUTO_INCREMENT","ID anggota"),
("pokja_id","BIGINT","FK, NOT NULL","Relasi POKJA"),
("pegawai_id","BIGINT","FK, NOT NULL","Relasi pegawai"),
("peran","ENUM","KETUA/ANGGOTA","Peran dalam POKJA"),
("status","ENUM","AKTIF/NONAKTIF","Status anggota"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"surat_permohonan":[
("id","BIGINT","PK, AUTO_INCREMENT","ID permohonan"),
("nomor_surat","VARCHAR(150)","NOT NULL","Nomor surat"),
("tanggal_surat","DATE","NOT NULL","Tanggal surat"),
("ppk_id","BIGINT","FK, NOT NULL","PPK pengaju"),
("perihal","VARCHAR(255)","NULL","Perihal surat"),
("nama_paket","VARCHAR(255)","NOT NULL","Nama paket"),
("pagu_anggaran","DECIMAL(18,2)","DEFAULT 0","Pagu"),
("hps","DECIMAL(18,2)","DEFAULT 0","HPS"),
("uraian","TEXT","NULL","Uraian permohonan"),
("status_alur","ENUM","DRAFT s.d. SELESAI","Status workflow"),
("catatan_admin","TEXT","NULL","Catatan verifikasi"),
("tanggal_pengajuan","DATETIME","NULL","Tanggal pengajuan"),
("tanggal_verifikasi_admin","DATETIME","NULL","Tanggal verifikasi"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"dokumen_pendukung":[
("id","BIGINT","PK, AUTO_INCREMENT","ID dokumen"),
("surat_permohonan_id","BIGINT","FK, NOT NULL","Relasi surat"),
("nama_dokumen","VARCHAR(255)","NOT NULL","Nama dokumen"),
("jenis_dokumen","VARCHAR(100)","NULL","Jenis dokumen"),
("nama_file","VARCHAR(255)","NOT NULL","Nama file"),
("path_file","VARCHAR(500)","NOT NULL","Lokasi file"),
("ekstensi","VARCHAR(20)","NULL","Ekstensi"),
("ukuran_file","BIGINT","NULL","Ukuran byte"),
("keterangan","TEXT","NULL","Keterangan"),
("uploaded_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu upload")
],
"penugasan_pokja":[
("id","BIGINT","PK, AUTO_INCREMENT","ID penugasan"),
("surat_permohonan_id","BIGINT","FK, NOT NULL","Permohonan"),
("pokja_id","BIGINT","FK, NOT NULL","POKJA tujuan"),
("ditugaskan_oleh","BIGINT","FK, NULL","User yang menugaskan"),
("nomor_surat_tugas","VARCHAR(150)","NULL","Nomor surat tugas"),
("tanggal_surat_tugas","DATE","NULL","Tanggal surat tugas"),
("tanggal_penugasan","DATETIME","DEFAULT CURRENT_TIMESTAMP","Tanggal penugasan"),
("catatan","TEXT","NULL","Catatan"),
("status","ENUM","AKTIF/SELESAI/DIBATALKAN","Status"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"review_permohonan":[
("id","BIGINT","PK, AUTO_INCREMENT","ID review"),
("surat_permohonan_id","BIGINT","FK, NOT NULL","Permohonan"),
("penugasan_pokja_id","BIGINT","FK, NOT NULL","Penugasan"),
("hasil_review","ENUM","SESUAI/PERLU_PERBAIKAN/TIDAK_SESUAI","Hasil"),
("catatan","TEXT","NULL","Catatan review"),
("tanggal_mulai","DATETIME","NULL","Mulai review"),
("tanggal_selesai","DATETIME","NULL","Selesai review"),
("reviewer_id","BIGINT","FK, NULL","Pegawai reviewer"),
("status","ENUM","BELUM_REVIEW/DALAM_REVIEW/SELESAI","Status"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu dibuat"),
("updated_at","DATETIME","ON UPDATE","Waktu diperbarui")
],
"dokumen_hasil_review":[
("id","BIGINT","PK, AUTO_INCREMENT","ID dokumen hasil"),
("review_id","BIGINT","FK, NOT NULL","Relasi review"),
("nama_dokumen","VARCHAR(255)","NOT NULL","Nama dokumen"),
("nama_file","VARCHAR(255)","NOT NULL","Nama file"),
("path_file","VARCHAR(500)","NOT NULL","Lokasi file"),
("ekstensi","VARCHAR(20)","NULL","Ekstensi"),
("ukuran_file","BIGINT","NULL","Ukuran byte"),
("keterangan","TEXT","NULL","Keterangan"),
("uploaded_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu upload")
],
"riwayat_status":[
("id","BIGINT","PK, AUTO_INCREMENT","ID riwayat"),
("surat_permohonan_id","BIGINT","FK, NOT NULL","Permohonan"),
("status_lama","VARCHAR(50)","NULL","Status sebelumnya"),
("status_baru","VARCHAR(50)","NOT NULL","Status baru"),
("catatan","TEXT","NULL","Catatan"),
("user_id","BIGINT","FK, NULL","User yang mengubah"),
("created_at","DATETIME","DEFAULT CURRENT_TIMESTAMP","Waktu perubahan")
]
}
for name, rows in schemas.items():
    doc.add_heading(f"6.{list(schemas).index(name)+1} Tabel `{name}`",2)
    table(["Kolom","Tipe Data","Constraint","Keterangan"], rows)

doc.add_heading("7. Relasi Antar Tabel",1)
table(["Relasi","Kardinalitas","Penjelasan"],[
("go_user → pegawai","1 : 1","Satu akun dikaitkan dengan satu profil pegawai."),
("opd → pegawai","1 : N","Satu OPD memiliki banyak pegawai."),
("pegawai → ppk","1 : N","Seorang pegawai dapat memiliki data penugasan PPK; constraint bisnis dapat diperketat jika diperlukan."),
("opd → ppk","1 : N","Satu OPD dapat mempunyai beberapa PPK."),
("pokja → pokja_anggota","1 : N","Satu POKJA mempunyai banyak anggota."),
("pegawai → pokja_anggota","1 : N","Pegawai dapat tercatat sebagai anggota POKJA."),
("ppk → surat_permohonan","1 : N","Satu PPK dapat mengajukan banyak permohonan."),
("surat_permohonan → dokumen_pendukung","1 : N","Satu permohonan dapat memiliki banyak lampiran."),
("surat_permohonan → penugasan_pokja","1 : N","Penugasan dapat menyimpan histori pergantian/penugasan."),
("pokja → penugasan_pokja","1 : N","Satu POKJA menangani banyak permohonan."),
("penugasan_pokja → review_permohonan","1 : N","Penugasan dapat memiliki proses review."),
("review_permohonan → dokumen_hasil_review","1 : N","Satu review dapat menghasilkan beberapa dokumen."),
("surat_permohonan → riwayat_status","1 : N","Semua perubahan status dapat dilacak.")
])

doc.add_heading("8. Contoh Data",1)
doc.add_paragraph("Contoh skenario:")
for x in [
"OPD: Dinas PUPR Provinsi NTB.",
"PPK: Budi Santoso.",
"Permohonan: Review paket Pembangunan Gedung A.",
"Lampiran: KAK.pdf, HPS.pdf, RAB.pdf, Spesifikasi.pdf.",
"POKJA: POKJA 1.",
"Anggota: 1 ketua dan 3 anggota.",
"Hasil review: PERLU_PERBAIKAN.",
"Dokumen hasil: Surat Hasil Review.pdf dan Berita Acara Review.pdf."
]: doc.add_paragraph(x, style="List Bullet")

doc.add_heading("9. Alur Status Permohonan",1)
code("""
DRAFT
  ↓
DIAJUKAN
  ↓
VERIFIKASI_ADMIN
  ├──→ DITOLAK_ADMIN
  │
  └──→ DITERUSKAN_POKJA
            ↓
       PROSES_REVIEW
            ├──→ REVISI
            │      ↓
            │  PROSES_REVIEW
            │
            └──→ SELESAI
""")
doc.add_paragraph("Status adalah kondisi terkini. Detail perubahan status disimpan pada riwayat_status.")

doc.add_heading("10. Struktur Folder Upload yang Disarankan",1)
code("""
media/
└── permohonan/
    └── 2026/
        └── 000001/
            ├── dokumen_pendukung/
            │   ├── kak.pdf
            │   ├── hps.pdf
            │   └── rab.pdf
            │
            └── hasil_review/
                ├── surat_hasil_review.pdf
                └── berita_acara.pdf
""")
doc.add_paragraph("Database menyimpan path_file; file fisik disimpan di media/storage aplikasi. Nama file sebaiknya dibuat unik untuk mencegah benturan.")

doc.add_heading("11. Catatan Implementasi Django",1)
doc.add_paragraph(
"Karena aplikasi menggunakan tabel user custom, model Django untuk tabel yang sudah ada harus disesuaikan dengan struktur database. "
"Untuk tabel bisnis baru, foreign key dapat diarahkan ke model pegawai, ppk, pokja, dan surat_permohonan."
)
doc.add_paragraph("Urutan implementasi yang disarankan:")
for x in [
"Buat dan verifikasi database MySQL.",
"Pastikan go_user, go_group, dan go_user_groups sudah kompatibel.",
"Buat Django models untuk OPD dan Pegawai.",
"Buat model PPK dan POKJA.",
"Buat model Surat Permohonan dan Dokumen Pendukung.",
"Buat modul Penugasan dan Review.",
"Buat upload multiple file.",
"Buat workflow status dan riwayat.",
"Buat dashboard berdasarkan status permohonan."
]: doc.add_paragraph(x, style="List Number")

doc.add_heading("12. Checklist Database Sebelum Coding",1)
for x in [
"Semua tabel menggunakan InnoDB.",
"FK go_user.id menggunakan tipe yang sama dengan kolom user_id.",
"Semua tabel menggunakan utf8mb4_unicode_ci.",
"Index tersedia pada foreign key.",
"Dokumen pendukung menggunakan tabel terpisah.",
"Dokumen hasil review menggunakan tabel terpisah.",
"Role tidak disimpan di pegawai.",
"Keanggotaan POKJA disimpan di pokja_anggota.",
"Riwayat status disimpan terpisah.",
"Backup database dibuat sebelum import/perubahan struktur."
]: doc.add_paragraph(x, style="List Bullet")

doc.add_heading("13. Kesimpulan Desain",1)
doc.add_paragraph(
"Desain ini memisahkan data autentikasi, master organisasi, pegawai, PPK, POKJA, transaksi permohonan, "
"dokumen, penugasan, review, dan histori. Struktur 1:N pada dokumen membuat satu permohonan dapat memiliki "
"lampiran dalam jumlah fleksibel. Struktur pokja_anggota memungkinkan satu POKJA memiliki 3–5 anggota atau lebih "
"tanpa menambah kolom baru. Model ini juga mendukung pengembangan aplikasi Django secara bertahap."
)

# footer
for section in doc.sections:
    footer=section.footer.paragraphs[0]
    footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Tutorial ERD & Database Sistem Permohonan Review PBJ").font.size=Pt(8)

doc.save(out)
print(out)
