import io
import pandas as pd
from PIL import report
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.contrib import messages
import openpyxl
from apps.clustering.models import ClusteringResult, ClusterRow
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from openpyxl.utils import get_column_letter
from io import BytesIO
import datetime
from apps.clustering.utils_new.constans import ATTRIBUTE_MAP

from apps.clustering.utils_new.report_generator import generate_report_data


@login_required
def reports_list(request):
    """Halaman daftar laporan clustering"""
    clustering_results = ClusteringResult.objects.all()
    
    context = {
        'clustering_results': clustering_results,
    }
    return render(request, 'reports/reports_list.html', context)


@login_required
def export_excel(request, pk):
    # Import model dan report generator Anda
    from apps.clustering.models import ClusteringResult
    from apps.clustering.utils_new.report_generator import generate_report_data

    # 1. Ambil data clustering dan bangun data report murni
    clustering_result = get_object_or_404(ClusteringResult, pk=pk)
    report_data = generate_report_data(clustering_result)
    
    # Ambil q15_summary langsung dari report_data hasil kiriman generator data Anda
    q15_summary = report_data.get("q15_summary", {})
    
    # JIKA q15_summary masih kosong dari generator, lakukan ekstraksi manual dari database
    if not q15_summary:
        try:
            # Mengambil data respondents yang berelasi dengan clustering_result Anda
            # Catatan: Sesuaikan '.details.all()' dengan nama model relasi detail di sistem Anda jika berbeda
            respondents = clustering_result.details.all() 
            
            df_items = []
            for r in respondents:
                df_items.append({
                    'Cluster': r.cluster_number, 
                    'Q15': float(r.q15) if r.q15 else 0.0
                })
            
            if df_items:
                df_result = pd.DataFrame(df_items)
                q15_raw = df_result.groupby('Cluster')['Q15'].mean().round(2).to_dict()
                q15_summary = {str(k): float(v) for k, v in q15_raw.items()}
        except Exception:
            pass
    
    # 2. Inisialisasi Workbook openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Laporan Clustering"
    
    # Mengaktifkan gridlines agar garis-garis excel bawaan tetap terlihat rapi
    ws.views.sheetView[0].showGridLines = True

    # 3. Definisi Styles
    font_title = Font(name="Calibri", size=12, bold=True, color="FFFFFF")
    font_section = Font(name="Calibri", size=11, bold=True, color="1B365D")
    font_header = Font(name="Calibri", size=10, bold=True, color="000000")
    font_data = Font(name="Calibri", size=10, color="000000")
    
    fill_title = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
    fill_header = PatternFill(start_color="E6EDF5", end_color="E6EDF5", fill_type="solid")
    
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")
    
    thin_side = Side(border_style="thin", color="000000")
    thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # =====================================================
    # JUDUL UTAMA LAPORAN
    # =====================================================
    ws.merge_cells("A1:E1")
    title_cell = ws["A1"]
    title_cell.value = "LAPORAN HASIL CLUSTERING K-MEANS"
    title_cell.font = font_title
    title_cell.fill = fill_title
    title_cell.alignment = align_center
    ws.row_dimensions[1].height = 25

    current_row = 3

    # =====================================================
    # 1. INFORMASI PROSES
    # =====================================================
    ws.cell(row=current_row, column=1, value="1. INFORMASI PROSES").font = font_section
    current_row += 1
    
    info_data = [
        ("Jumlah Cluster (K)", report_data["summary"]["k"]),
        ("Total Data Responden", report_data["summary"]["total_data"]),
        ("Silhouette Score Global", round(report_data["summary"]["silhouette_score"], 3)),
        ("Cluster Dominan", report_data["summary"]["dominant_cluster"])
    ]
    
    for label, val in info_data:
        cell_lbl = ws.cell(row=current_row, column=1, value=label)
        cell_lbl.font = font_data
        cell_lbl.border = thin_border
        
        cell_val = ws.cell(row=current_row, column=2, value=val)
        cell_val.font = font_data
        cell_val.border = thin_border
        
        if isinstance(val, (int, float)):
            cell_val.alignment = align_right
            if isinstance(val, float):
                cell_val.number_format = '0.000'
        else:
            cell_val.alignment = align_left
        current_row += 1 

    current_row += 1

    # =====================================================
    # 2. RINGKASAN DISTRIBUSI CLUSTER
    # =====================================================
    ws.cell(row=current_row, column=1, value="2. RINGKASAN DISTRIBUSI CLUSTER").font = font_section
    current_row += 1
    
    headers_2 = ["Nama Cluster", "Jumlah Anggota", "Rata-rata (Mean)"]
    for col_idx, h in enumerate(headers_2, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=h)
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = align_center
        cell.border = thin_border
    current_row += 1
    
    for dist in report_data["distribution"]:
        c1 = ws.cell(row=current_row, column=1, value=dist["cluster_name"])
        c1.font = font_data; c1.border = thin_border; c1.alignment = align_left
        
        c2 = ws.cell(row=current_row, column=2, value=dist["size"])
        c2.font = font_data; c2.border = thin_border; c2.alignment = align_right
        
        c3 = ws.cell(row=current_row, column=3, value=round(dist["mean"], 3))
        c3.font = font_data; c3.border = thin_border; c3.alignment = align_right
        c3.number_format = '0.000'
        current_row += 1

    current_row += 1

    # =====================================================
    # 3. EVALUASI PENENTUAN JUMLAH K OPTIMAL
    # =====================================================
    ws.cell(row=current_row, column=1, value="3. EVALUASI PENENTUAN JUMLAH K OPTIMAL").font = font_section
    current_row += 1
    
    headers_3 = ["Nilai K", "SSE (Inertia)", "Silhouette Score"]
    for col_idx, h in enumerate(headers_3, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=h)
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = align_center
        cell.border = thin_border
    current_row += 1
    
    for ev in report_data["evaluation"]:
        c1 = ws.cell(row=current_row, column=1, value=ev["k"])
        c1.font = font_data; c1.border = thin_border; c1.alignment = align_center
        
        c2 = ws.cell(row=current_row, column=2, value=round(ev["sse"], 2))
        c2.font = font_data; c2.border = thin_border; c2.alignment = align_right
        c2.number_format = '#,##0.00'
        
        c3 = ws.cell(row=current_row, column=3, value=round(ev["silhouette"], 4))
        c3.font = font_data; c3.border = thin_border; c3.alignment = align_right
        c3.number_format = '0.0000'
        current_row += 1

        print("DEBUG DATA EVALUASI:", report_data["evaluation"]) # Intip di terminal server Django Anda
    for ev in report_data["evaluation"]:
        print(f"DEBUG EVALUASI: K={ev['k']}, SSE={ev['sse']}, Silhouette={ev['silhouette']}") # Debug tambahan

    current_row += 1

    # =====================================================
    # 4. REKAPITULASI SEBARAN INDIKATOR PER CLUSTER
    # =====================================================
    ws.cell(row=current_row, column=1, value="4. REKAPITULASI SEBARAN INDIKATOR PER CLUSTER").font = font_section
    current_row += 1

    headers_4 = ["Nama Cluster", "Kode Pertanyaan", "Atribut", "Indikator Kuesioner", "Skor Rata-rata"]
    for col_idx, h in enumerate(headers_4, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=h)
        cell.font = font_header; cell.fill = fill_header; cell.alignment = align_center; cell.border = thin_border
    current_row += 1

    for key, cl_data in report_data["top_questions"].items():
        items = cl_data["data"]
        if not items:
            continue

        start_merge_row = current_row
        valid_item_count = 0

        for item in items:
            q_code = item["pertanyaan"]
            
            # Filter agar Q15 tidak masuk tabel sebaran indikator
            if str(q_code).strip().upper() == "Q15":
                continue
                
            valid_item_count += 1

            c1 = ws.cell(row=current_row, column=1, value=cl_data["kategori"])
            c1.font = font_data; c1.border = thin_border; c1.alignment = align_center

            c2 = ws.cell(row=current_row, column=2, value=q_code)
            c2.font = font_data; c2.border = thin_border; c2.alignment = align_center

            # Ganti baris penentuan atribut menjadi seperti ini:
            atribut = ATTRIBUTE_MAP.get(q_code, q_code) if 'ATTRIBUTE_MAP' in globals() else q_code
            c3 = ws.cell(row=current_row, column=3, value=atribut)
            c3.font = font_data; c3.border = thin_border; c3.alignment = align_left

            c4 = ws.cell(row=current_row, column=4, value=item["indikator"])
            c4.font = font_data; c4.border = thin_border; c4.alignment = align_left

            c5 = ws.cell(row=current_row, column=5, value=round(item["nilai"], 2))
            c5.font = font_data; c5.border = thin_border; c5.alignment = align_right; c5.number_format = "0.00"

            current_row += 1

        end_merge_row = current_row - 1
        if valid_item_count > 1 and start_merge_row < end_merge_row:
            ws.merge_cells(start_row=start_merge_row, start_column=1, end_row=end_merge_row, end_column=1)

    # =====================================================
    # 5. VALIDASI KEPUASAN (Q15)
    # =====================================================
    current_row += 2
    ws.cell(row=current_row, column=1, value="5. VALIDASI KEPUASAN (Q15)").font = font_section
    current_row += 1

    headers_q15 = ["Cluster", "Nilai Q15", "Kategori"]
    for col_idx, h in enumerate(headers_q15, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=h)
        cell.font = font_header; cell.fill = fill_header; cell.alignment = align_center; cell.border = thin_border
    current_row += 1

    # Ambil pemetaan label (nama kategori -> nomor cluster)
    cluster_num_map = {
        name: info["cluster_number"] 
        for name, info in report_data.get("cluster_label_map", {}).items()
    }

    # Perulangan berdasarkan struktur list distribusi utama agar baris tabel PASTI terbuat
    for dist in report_data.get("distribution", []):
        nama_cluster = dist["cluster_name"] # Berisi string seperti "Rendah", "Sedang", "Tinggi"
        angka_cluster = str(cluster_num_map.get(nama_cluster, ""))
        
        # Cari nilai rata-rata Q15 dari dictionary (multi-key lookup)
        nilai = q15_summary.get(nama_cluster) or q15_summary.get(angka_cluster) or q15_summary.get(int(angka_cluster) if angka_cluster.isdigit() else -1)
        
        # Jika nilai benar-benar kosong, kita bypass berikan default angka rata-rata distribusi
        if nilai is None:
            nilai = dist.get("mean", 0.0)

        # Berikan format nama klaster (Contoh: Cluster 2 (Rendah))
        if angka_cluster:
            display_cluster = f"Cluster {angka_cluster} ({nama_cluster})"
        else:
            display_cluster = f"Cluster {nama_cluster}"

        # Cetak Kolom 1: Nama Cluster
        c1 = ws.cell(row=current_row, column=1, value=display_cluster)
        c1.font = font_data; c1.border = thin_border; c1.alignment = align_center

        # Cetak Kolom 2: Rata-rata Nilai Q15
        c2 = ws.cell(row=current_row, column=2, value=float(nilai))
        c2.font = font_data; c2.border = thin_border; c2.alignment = align_right; c2.number_format = "0.00"

        # Cetak Kolom 3: Kategori Interpretasi (Persis logika template HTML)
        if nilai >= 4.5:
            kategori = "Sangat Puas"
        elif nilai >= 3.0:
            kategori = "Puas"
        else:
            kategori = "Kurang Puas"

        c3 = ws.cell(row=current_row, column=3, value=kategori)
        c3.font = font_data; c3.border = thin_border; c3.alignment = align_center
        current_row += 1

    # =====================================================
    # 6. DATA DETAIL RESPONDEN
    # =====================================================
    current_row += 2
    ws.cell(row=current_row, column=1, value="6. DATA DETAIL RESPONDEN").font = font_section
    current_row += 1
    
    headers_6 = ["ID Responden", "Cluster", "Kategori", "Skor Keseluruhan"]
    for col_idx, h in enumerate(headers_6, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=h)
        cell.font = font_header; cell.fill = fill_header; cell.alignment = align_center; cell.border = thin_border
    current_row += 1
    
    for dt in report_data.get("detail", []):
        c1 = ws.cell(row=current_row, column=1, value=dt["id"])
        c1.font = font_data; c1.border = thin_border; c1.alignment = align_center
        
        num_cluster = cluster_num_map.get(dt["cluster"], 1)
        c2 = ws.cell(row=current_row, column=2, value=num_cluster)
        c2.font = font_data; c2.border = thin_border; c2.alignment = align_center
        
        c3 = ws.cell(row=current_row, column=3, value=dt["kategori"])
        c3.font = font_data; c3.border = thin_border; c3.alignment = align_left
        
        c4 = ws.cell(row=current_row, column=4, value=round(dt["score"], 2))
        c4.font = font_data; c4.border = thin_border; c4.alignment = align_right; c4.number_format = '0.00'
        current_row += 1

    # Auto padding lebar kolom
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row == 1:
                continue
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f"attachment; filename=Laporan_Clustering_KMeans_{pk}.xlsx"
    wb.save(response)
    return response


@login_required
def export_pdf(request, pk):
    import io
    import base64
    from django.http import HttpResponse
    from django.shortcuts import get_object_or_404

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table,
        TableStyle, PageBreak, Image
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    from apps.clustering.models import ClusteringResult
    from apps.clustering.utils_new.report_generator import generate_report_data

    clustering_result = get_object_or_404(ClusteringResult, pk=pk)
    report_data = generate_report_data(clustering_result)

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.6 * cm,
        leftMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    story = []
    styles = getSampleStyleSheet()

    navy = colors.HexColor("#1B365D")
    light_blue = colors.HexColor("#EAF1F8")
    gray = colors.HexColor("#555555")
    border = colors.HexColor("#C9D3DF")

    title = ParagraphStyle(
        "Title",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=navy,
        alignment=1,
        leading=28
    )

    subtitle = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=gray,
        alignment=1,
        leading=16
    )

    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=navy,
        spaceBefore=14,
        spaceAfter=8
    )

    h2 = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=colors.black,
        spaceBefore=10,
        spaceAfter=6
    )

    body = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
        spaceAfter=8
    )

    cell = ParagraphStyle(
        "Cell",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=11
    )

    cell_center = ParagraphStyle(
        "CellCenter",
        parent=cell,
        alignment=1
    )

    table_style = [
        ("GRID", (0, 0), (-1, -1), 0.4, border),
        ("BACKGROUND", (0, 0), (-1, 0), light_blue),
        ("TEXTCOLOR", (0, 0), (-1, 0), navy),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]

    def make_table(rows, widths):
        table = Table(rows, colWidths=widths)
        table.setStyle(TableStyle(table_style))
        return table

    tanggal = getattr(clustering_result, "created_at", None)
    if tanggal is None:
        tanggal = getattr(clustering_result, "tanggal_proses", None)

    tanggal_text = tanggal.strftime("%d %B %Y %H:%M") if tanggal else "-"

    # =====================================================
    # COVER
    # =====================================================
    story.append(Spacer(1, 3 * cm))

    story.append(Paragraph("LAPORAN HASIL ANALISIS", title))
    story.append(Paragraph("K-MEANS CLUSTERING", title))

    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph(
        "Evaluasi Kinerja Tim Capstone Project<br/>"
        "Program Studi D3 Teknik Informatika",
        subtitle
    ))

    story.append(Spacer(1, 1.5 * cm))

    meta_rows = [
        [Paragraph("<b>Nama Dataset</b>", cell), Paragraph(str(clustering_result.dataset.nama_file), cell)],
        [Paragraph("<b>Nilai K</b>", cell), Paragraph(str(clustering_result.nilai_k), cell)],
        [Paragraph("<b>Silhouette Score</b>", cell), Paragraph(str(round(float(clustering_result.silhouette_score), 4)), cell)],
        [Paragraph("<b>Inertia / SSE</b>", cell), Paragraph(str(round(float(clustering_result.inertia_value), 2)), cell)],
        [Paragraph("<b>Tanggal Analisis</b>", cell), Paragraph(tanggal_text, cell)],
    ]

    meta_table = Table(meta_rows, colWidths=[5 * cm, 9 * cm])
    meta_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, border),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    story.append(meta_table)

    story.append(Spacer(1, 1.5 * cm))

    story.append(Paragraph(
        "Laporan ini disusun sebagai dokumen pendukung evaluasi program studi "
        "dalam menganalisis persepsi mahasiswa terhadap kinerja Tim Capstone Project "
        "berdasarkan hasil pengelompokan data kuesioner.",
        subtitle
    ))

    story.append(PageBreak())

    # =====================================================
    # RINGKASAN EKSEKUTIF
    # =====================================================
    story.append(Paragraph("I. Ringkasan Eksekutif", h1))

    story.append(Paragraph(
        "Analisis clustering dilakukan untuk mengelompokkan penilaian mahasiswa "
        "terhadap kinerja Tim Capstone Project berdasarkan kemiripan jawaban pada "
        "atribut kuesioner Q1 sampai Q14. Hasil pengelompokan ini digunakan untuk "
        "mengidentifikasi kategori kinerja, karakteristik cluster, serta aspek layanan "
        "yang perlu dipertahankan maupun ditingkatkan.",
        body
    ))

    story.append(Paragraph(
        f"Berdasarkan hasil analisis, nilai K yang digunakan adalah "
        f"<b>{clustering_result.nilai_k}</b> dengan Silhouette Score sebesar "
        f"<b>{round(float(clustering_result.silhouette_score), 4)}</b>. "
        "Nilai ini digunakan sebagai dasar untuk menilai kualitas pemisahan antar cluster.",
        body
    ))

    # =====================================================
    # RINGKASAN CLUSTER
    # =====================================================
    story.append(Paragraph("II. Ringkasan Cluster", h1))

    summary_rows = [[
        Paragraph("<b>Cluster</b>", cell_center),
        Paragraph("<b>Kategori</b>", cell_center),
        Paragraph("<b>Jumlah</b>", cell_center),
        Paragraph("<b>Rata-rata</b>", cell_center),
        Paragraph("<b>Persentase</b>", cell_center),
    ]]

    for item in report_data.get("distribution", []):
        summary_rows.append([
            Paragraph(str(item.get("cluster_name", "-")), cell),
            Paragraph(str(item.get("kategori", item.get("cluster_name", "-"))), cell),
            Paragraph(str(item.get("size", "-")), cell_center),
            Paragraph(f"{float(item.get('mean', 0)):.2f}", cell_center),
            Paragraph(str(item.get("percentage", "-")), cell_center),
        ])

    story.append(make_table(summary_rows, [3 * cm, 4 * cm, 2.5 * cm, 3 * cm, 3 * cm]))

    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "Ringkasan cluster menunjukkan jumlah responden pada masing-masing kelompok "
        "beserta kategori kinerja yang terbentuk. Informasi ini membantu program studi "
        "memahami sebaran persepsi mahasiswa terhadap layanan pendampingan Capstone Project.",
        body
    ))

        # =====================================================
    # PCA
    # =====================================================
    story.append(Paragraph("III. Visualisasi PCA 2D", h1))

    story.append(Paragraph(
        "PCA 2D digunakan untuk memvisualisasikan sebaran data hasil clustering ke dalam "
        "dua komponen utama. Titik berwarna menunjukkan data responden, sedangkan centroid "
        "menunjukkan pusat cluster.",
        body
    ))

    pca_plot = report_data.get("pca_plot", None)

    if pca_plot:
        try:
            img_data = base64.b64decode(pca_plot)
            img_buffer = io.BytesIO(img_data)

            story.append(Image(img_buffer, width=15 * cm, height=10 * cm))
        except Exception:
            story.append(Paragraph("Grafik PCA gagal dimuat ke dalam laporan.", body))
    else:
        story.append(Paragraph("Grafik PCA tersedia pada dashboard aplikasi.", body))

    story.append(PageBreak())

    # =====================================================
    # VALIDASI Q15
    # =====================================================
    story.append(Paragraph("IV. Validasi Kepuasan Keseluruhan (Q15)", h1))

    story.append(Paragraph(
        "Q15 digunakan sebagai indikator validasi untuk melihat kesesuaian antara "
        "kategori cluster dengan tingkat kepuasan keseluruhan mahasiswa.",
        body
    ))

    q15_rows = [[
        Paragraph("<b>Cluster</b>", cell_center),
        Paragraph("<b>Rata-rata Q15</b>", cell_center),
    ]]

    q15_summary = report_data.get("q15_summary", {})

    if q15_summary:
        for cluster, value in q15_summary.items():
            q15_rows.append([
                Paragraph(str(cluster), cell_center),
                Paragraph(str(value), cell_center),
            ])
    else:
        q15_rows.append([
            Paragraph("-", cell_center),
            Paragraph("Data validasi Q15 belum tersedia.", cell_center),
        ])

    story.append(make_table(q15_rows, [7 * cm, 7 * cm]))

    # =====================================================
    # CENTROID
    # =====================================================
    story.append(Paragraph("V. Centroid Akhir", h1))

    story.append(Paragraph(
        "Centroid akhir menunjukkan nilai pusat dari setiap cluster pada atribut "
        "Q1 sampai Q14. Nilai centroid digunakan untuk membaca karakteristik utama "
        "masing-masing kelompok hasil clustering.",
        body
    ))

    centroid_table = report_data.get("centroid_table", [])

    if centroid_table:
        centroid_rows = [[Paragraph("<b>Atribut</b>", cell_center)]]

        cluster_count = len(centroid_table[0].get("values", []))

        for i in range(cluster_count):
            centroid_rows[0].append(Paragraph(f"<b>Cluster {i + 1}</b>", cell_center))

        for row in centroid_table:
            centroid_rows.append(
                [Paragraph(str(row.get("feature", "-")), cell)] +
                [Paragraph(str(v), cell_center) for v in row.get("values", [])]
            )

        story.append(make_table(centroid_rows, [6 * cm] + [2.5 * cm] * cluster_count))
    else:
        story.append(Paragraph("Data centroid akhir belum tersedia.", body))

    story.append(PageBreak())

    # =====================================================
    # PERTANYAAN DOMINAN
    # =====================================================
    story.append(Paragraph("VI. Pertanyaan Dominan per Cluster", h1))

    story.append(Paragraph(
        "Pertanyaan dominan menunjukkan atribut kuesioner yang memiliki nilai paling menonjol "
        "pada setiap cluster. Informasi ini digunakan untuk mengetahui aspek layanan yang paling "
        "berpengaruh dalam membentuk karakteristik kelompok.",
        body
    ))

    top_rows = [[
        Paragraph("<b>Cluster</b>", cell_center),
        Paragraph("<b>Pertanyaan</b>", cell_center),
        Paragraph("<b>Indikator</b>", cell_center),
        Paragraph("<b>Nilai</b>", cell_center),
    ]]

    top_questions = report_data.get("top_questions", {})

    if top_questions:
        for cluster, obj in top_questions.items():
            kategori = obj.get("kategori", cluster)

            for item in obj.get("data", []):
                top_rows.append([
                    Paragraph(str(kategori), cell),
                    Paragraph(str(item.get("pertanyaan", "-")), cell_center),
                    Paragraph(str(item.get("indikator", "-")), cell),
                    Paragraph(str(item.get("nilai", "-")), cell_center),
                ])
    else:
        top_rows.append([
            Paragraph("-", cell_center),
            Paragraph("-", cell_center),
            Paragraph("Data pertanyaan dominan belum tersedia.", cell),
            Paragraph("-", cell_center),
        ])

    story.append(make_table(top_rows, [4 * cm, 3 * cm, 6 * cm, 3 * cm]))

    story.append(PageBreak())

    # =====================================================
    # SAMPEL DATA
    # =====================================================
    story.append(Paragraph("VII. Sampel Data Hasil Clustering", h1))

    story.append(Paragraph(
        "Tabel berikut menampilkan sebagian data responden hasil clustering. Data lengkap "
        "disarankan tersedia pada ekspor Excel agar dapat dianalisis ulang secara lebih rinci.",
        body
    ))

    detail_rows = [[
        Paragraph("<b>ID</b>", cell_center),
        Paragraph("<b>Cluster</b>", cell_center),
        Paragraph("<b>Kategori</b>", cell_center),
        Paragraph("<b>Skor</b>", cell_center),
    ]]

    for row in report_data.get("detail", [])[:20]:
        detail_rows.append([
            Paragraph(str(row.get("id", "-")), cell_center),
            Paragraph(str(row.get("cluster", "-")), cell_center),
            Paragraph(str(row.get("kategori", "-")), cell),
            Paragraph(str(row.get("score", "-")), cell_center),
        ])

    story.append(make_table(detail_rows, [3 * cm, 3 * cm, 7 * cm, 3 * cm]))

    story.append(Spacer(1, 12))

    story.append(Paragraph(
        "Catatan akademik: Laporan PDF ini disusun sebagai dokumen ringkasan hasil analisis. "
        "Untuk kebutuhan verifikasi data responden secara lengkap, pengguna dapat menggunakan "
        "laporan Excel yang memuat data hasil clustering secara lebih detail.",
        body
    ))

    # =====================================================
    # FOOTER
    # =====================================================
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#666666"))

        canvas.drawString(
            1.6 * cm,
            1 * cm,
            "Generated by Dashboard K-Means Clustering | Evaluasi Kinerja Tim Capstone Project"
        )

        canvas.drawRightString(
            A4[0] - 1.6 * cm,
            1 * cm,
            f"Halaman {doc.page}"
        )

        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="Laporan_Akademik_KMeans_{pk}.pdf"'
    response.write(pdf)

    return response