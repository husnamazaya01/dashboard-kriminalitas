import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from io import BytesIO
from supabase import create_client
import re

st.set_page_config(
    page_title="Dashboard Kriminalitas Indonesia",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dashboard Big Data Kriminalitas Indonesia")
st.caption("Analisis tren pemberitaan kriminalitas Indonesia 2022–2026")

NAMA_BULAN = [
    "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
]
NAMA_BULAN_PANJANG = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

# Koordinat pusat provinsi (lat, lon)
KOORDINAT_PROVINSI = {
    "Aceh": (4.70, 96.75),
    "Sumatera Utara": (2.19, 99.38),
    "Sumatera Barat": (-0.74, 100.80),
    "Riau": (0.29, 101.71),
    "Jambi": (-1.61, 103.61),
    "Sumatera Selatan": (-3.32, 104.91),
    "Bengkulu": (-3.79, 102.26),
    "Lampung": (-4.56, 105.41),
    "Kepulauan Bangka Belitung": (-2.74, 106.44),
    "Kepulauan Riau": (3.95, 108.14),
    "DKI Jakarta": (-6.21, 106.85),
    "Jawa Barat": (-6.91, 107.61),
    "Jawa Tengah": (-7.15, 110.14),
    "DI Yogyakarta": (-7.80, 110.36),
    "Jawa Timur": (-7.54, 112.24),
    "Banten": (-6.41, 106.06),
    "Bali": (-8.34, 115.09),
    "Nusa Tenggara Barat": (-8.65, 117.36),
    "Nusa Tenggara Timur": (-8.66, 121.08),
    "Kalimantan Barat": (-0.28, 111.47),
    "Kalimantan Tengah": (-1.68, 113.38),
    "Kalimantan Selatan": (-3.09, 115.28),
    "Kalimantan Timur": (1.64, 116.42),
    "Kalimantan Utara": (3.07, 116.04),
    "Sulawesi Utara": (0.62, 123.97),
    "Sulawesi Tengah": (-1.43, 121.45),
    "Sulawesi Selatan": (-3.67, 119.97),
    "Sulawesi Tenggara": (-4.14, 122.17),
    "Gorontalo": (0.70, 122.45),
    "Sulawesi Barat": (-2.84, 119.23),
    "Maluku": (-3.24, 130.15),
    "Maluku Utara": (1.57, 127.81),
    "Papua": (-4.27, 138.08),
    "Papua Barat": (-1.34, 133.17),
    "Papua Selatan": (-7.50, 139.50),
    "Papua Tengah": (-3.90, 136.50),
    "Papua Pegunungan": (-4.10, 139.00),
    "Papua Barat Daya": (-1.00, 131.50),
}

ALIAS_PROVINSI = {
    "JAKARTA": "DKI Jakarta",
    "DAERAH KHUSUS IBUKOTA JAKARTA": "DKI Jakarta",
    "DKI": "DKI Jakarta",
    "YOGYAKARTA": "DI Yogyakarta",
    "DAERAH ISTIMEWA YOGYAKARTA": "DI Yogyakarta",
    "DIY": "DI Yogyakarta",
    "BANGKA BELITUNG": "Kepulauan Bangka Belitung",
    "KEP BANGKA BELITUNG": "Kepulauan Bangka Belitung",
    "KEP RIAU": "Kepulauan Riau",
    "NANGGROE ACEH DARUSSALAM": "Aceh",
    "NAD": "Aceh",
    "DI ACEH": "Aceh",
    "NTB": "Nusa Tenggara Barat",
    "NTT": "Nusa Tenggara Timur",
}


def normalisasi_nama(nama):
    teks = str(nama).upper().strip()
    teks = re.sub(r"[^A-Z ]", " ", teks)
    teks = re.sub(r"\bPROVINSI\b|\bPROV\b", " ", teks)
    teks = re.sub(r"\bKEPULAUAN\b", "KEP", teks)
    teks = re.sub(r"\s+", " ", teks).strip()
    return teks


LOOKUP_PROVINSI = {}
for _nama in KOORDINAT_PROVINSI:
    LOOKUP_PROVINSI[normalisasi_nama(_nama)] = _nama
for _alias, _nama in ALIAS_PROVINSI.items():
    LOOKUP_PROVINSI[normalisasi_nama(_alias)] = _nama


def cocokkan_provinsi(nama):
    return LOOKUP_PROVINSI.get(normalisasi_nama(nama))


def angka(n):
    return f"{int(round(n)):,}".replace(",", ".")


def kotak_interpretasi(teks):
    st.info(f"📝 **Interpretasi**\n\n{teks}")


# Koneksi Supabase
@st.cache_resource
def koneksi_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )


# Membaca data CSV
@st.cache_data
def baca_csv(nama_file):
    supabase = koneksi_supabase()
    data = supabase.storage.from_(
        "kriminalitas-data-lake"
    ).download(f"analytics/{nama_file}")

    return pd.read_csv(BytesIO(data))


# Memuat seluruh agregasi
try:
    df_tahun = baca_csv("agg_tahun.csv")
    df_kategori = baca_csv("agg_kategori.csv")
    df_lokasi = baca_csv("agg_lokasi.csv")
    df_bulanan = baca_csv("agg_bulanan.csv")
    df_media = baca_csv("agg_media.csv")
    df_kabupaten = baca_csv("agg_kabupaten.csv")

except Exception as e:
    st.error(f"Gagal mengambil data dari Supabase: {e}")
    st.stop()


# Menyesuaikan kolom hasil agregasi Spark
def siapkan_data(df):
    df = df.copy()
    if "count" in df.columns:
        df = df.rename(columns={"count": "total_berita"})
    return df


df_tahun = siapkan_data(df_tahun)
df_kategori = siapkan_data(df_kategori)
df_lokasi = siapkan_data(df_lokasi)
df_bulanan = siapkan_data(df_bulanan)
df_media = siapkan_data(df_media)
df_kabupaten = siapkan_data(df_kabupaten)

# Konversi numerik
for data in [
    df_tahun, df_kategori, df_lokasi,
    df_bulanan, df_media, df_kabupaten
]:
    data["total_berita"] = pd.to_numeric(
        data["total_berita"], errors="coerce"
    ).fillna(0)

# Tahun & bulan dipastikan numerik
df_tahun["tahun"] = pd.to_numeric(df_tahun["tahun"], errors="coerce")
df_tahun = df_tahun.dropna(subset=["tahun"])
df_tahun["tahun"] = df_tahun["tahun"].astype(int)

df_bulanan["tahun"] = pd.to_numeric(df_bulanan["tahun"], errors="coerce")
df_bulanan["bulan"] = pd.to_numeric(df_bulanan["bulan"], errors="coerce")
df_bulanan = df_bulanan.dropna(subset=["tahun", "bulan"])
df_bulanan["tahun"] = df_bulanan["tahun"].astype(int)
df_bulanan["bulan"] = df_bulanan["bulan"].astype(int)

# Menghapus lokasi kosong untuk analisis wilayah
df_lokasi = df_lokasi.dropna(subset=["provinsi"])
df_kabupaten = df_kabupaten.dropna(
    subset=["kabupaten_kota", "provinsi"]
)

# Pertumbuhan tahunan
df_tahun = df_tahun.sort_values("tahun").reset_index(drop=True)
df_tahun["pertumbuhan_pct"] = df_tahun["total_berita"].pct_change() * 100

# Tahun dengan data tidak lengkap (kurang dari 12 bulan)
bulan_per_tahun = df_bulanan.groupby("tahun")["bulan"].nunique()
tahun_tidak_lengkap = bulan_per_tahun[bulan_per_tahun < 12].index.tolist()

# Filter tahun (sidebar)
st.sidebar.header("Filter Dashboard")

tahun_tersedia = sorted(df_tahun["tahun"].unique().tolist())

tahun_pilihan = st.sidebar.multiselect(
    "Pilih Tahun",
    tahun_tersedia,
    default=tahun_tersedia
)

st.sidebar.caption(
    "Filter tahun berlaku untuk grafik tren (tahunan, bulanan, "
    "heatmap, musiman). Kategori, wilayah, dan media ditampilkan "
    "untuk seluruh periode."
)

if tahun_tidak_lengkap:
    st.sidebar.warning(
        "Data belum lengkap 12 bulan pada tahun: "
        + ", ".join(str(t) for t in tahun_tidak_lengkap)
    )

if not tahun_pilihan:
    st.warning("Pilih minimal satu tahun di sidebar.")
    st.stop()

df_tahun_filter = df_tahun[df_tahun["tahun"].isin(tahun_pilihan)]
df_bulanan_filter = df_bulanan[
    df_bulanan["tahun"].isin(tahun_pilihan)
].copy()

# KPI
total_berita = int(df_tahun["total_berita"].sum())
total_kategori = df_kategori["kategori_kriminalitas"].nunique()
total_provinsi = df_lokasi["provinsi"].nunique()
total_kabupaten = df_kabupaten["kabupaten_kota"].nunique()
total_media = df_media["media"].nunique()

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Berita", f"{total_berita:,}")
col2.metric("Kategori", total_kategori)
col3.metric("Provinsi", total_provinsi)
col4.metric("Kabupaten/Kota", total_kabupaten)
col5.metric("Media", f"{total_media:,}")

st.divider()


# =========================
# FUNGSI INTERPRETASI
# =========================
def interpretasi_tahunan(d):
    d = d.sort_values("tahun")
    puncak = d.loc[d["total_berita"].idxmax()]
    rendah = d.loc[d["total_berita"].idxmin()]
    teks = (
        f"Pemberitaan tertinggi terjadi pada **{int(puncak['tahun'])}** "
        f"({angka(puncak['total_berita'])} berita) dan terendah pada "
        f"**{int(rendah['tahun'])}** ({angka(rendah['total_berita'])} berita)."
    )
    if len(d) >= 2:
        awal, akhir = d.iloc[0], d.iloc[-1]
        selisih_tahun = int(akhir["tahun"] - awal["tahun"])
        if awal["total_berita"] > 0 and selisih_tahun > 0:
            perubahan = (akhir["total_berita"] / awal["total_berita"] - 1) * 100
            cagr = (
                (akhir["total_berita"] / awal["total_berita"])
                ** (1 / selisih_tahun) - 1
            ) * 100
            arah = "naik" if perubahan >= 0 else "turun"
            teks += (
                f" Dari {int(awal['tahun'])} ke {int(akhir['tahun'])}, "
                f"pemberitaan **{arah} {abs(perubahan):.1f}%** "
                f"(rata-rata {cagr:+.1f}% per tahun)."
            )
    tidak_lengkap = [
        int(t) for t in d["tahun"] if t in tahun_tidak_lengkap
    ]
    if tidak_lengkap:
        teks += (
            f" ⚠️ Data {', '.join(str(t) for t in tidak_lengkap)} belum "
            "mencakup 12 bulan, sehingga totalnya bisa lebih rendah dari "
            "kondisi sebenarnya."
        )
    return teks


def interpretasi_growth(d):
    naik = d.loc[d["pertumbuhan_pct"].idxmax()]
    turun = d.loc[d["pertumbuhan_pct"].idxmin()]
    teks = (
        f"Kenaikan terbesar terjadi pada **{int(naik['tahun'])}** "
        f"({naik['pertumbuhan_pct']:+.1f}%)."
    )
    if turun["pertumbuhan_pct"] < 0:
        teks += (
            f" Penurunan terdalam terjadi pada **{int(turun['tahun'])}** "
            f"({turun['pertumbuhan_pct']:+.1f}%)."
        )
    else:
        teks += " Tidak ada tahun yang mengalami penurunan pemberitaan."
    return teks


def interpretasi_bulanan(d):
    d = d.sort_values(["tahun", "bulan"])
    puncak = d.loc[d["total_berita"].idxmax()]
    rendah = d.loc[d["total_berita"].idxmin()]
    teks = (
        f"Bulan dengan berita terbanyak adalah "
        f"**{NAMA_BULAN_PANJANG[int(puncak['bulan']) - 1]} "
        f"{int(puncak['tahun'])}** ({angka(puncak['total_berita'])} berita), "
        f"sedangkan yang paling sedikit adalah "
        f"**{NAMA_BULAN_PANJANG[int(rendah['bulan']) - 1]} "
        f"{int(rendah['tahun'])}** ({angka(rendah['total_berita'])} berita)."
    )
    rata_tahun = d.groupby("tahun")["total_berita"].mean()
    if len(rata_tahun) >= 2:
        t_tinggi = int(rata_tahun.idxmax())
        t_rendah = int(rata_tahun.idxmin())
        teks += (
            f" Rata-rata bulanan tertinggi ada di **{t_tinggi}** "
            f"({angka(rata_tahun.max())}/bulan), terendah di **{t_rendah}** "
            f"({angka(rata_tahun.min())}/bulan)."
        )
    if len(d) >= 6:
        tiga_akhir = d["total_berita"].tail(3).mean()
        tiga_sebelum = d["total_berita"].iloc[-6:-3].mean()
        if tiga_sebelum > 0:
            ubah = (tiga_akhir / tiga_sebelum - 1) * 100
            arah = "naik" if ubah >= 0 else "turun"
            teks += (
                f" Dalam 3 bulan terakhir data, pemberitaan **{arah} "
                f"{abs(ubah):.1f}%** dibanding 3 bulan sebelumnya."
            )
    return teks


def interpretasi_heatmap(pv):
    stacked = pv.stack()
    if stacked.empty:
        return "Data tidak cukup untuk heatmap."
    (t_max, b_max) = stacked.idxmax()
    (t_min, b_min) = stacked.idxmin()
    kosong = int(pv.isna().sum().sum())
    teks = (
        f"Sel paling gelap (intensitas tertinggi) ada pada "
        f"**{NAMA_BULAN_PANJANG[int(b_max) - 1]} {int(t_max)}** "
        f"dengan {angka(stacked.max())} berita; yang paling terang pada "
        f"**{NAMA_BULAN_PANJANG[int(b_min) - 1]} {int(t_min)}** "
        f"dengan {angka(stacked.min())} berita."
    )
    if kosong > 0:
        teks += (
            f" Terdapat {kosong} sel kosong, artinya data bulan tersebut "
            "belum tersedia."
        )
    return teks


def interpretasi_musiman(m):
    urut = m.sort_values("total_berita", ascending=False)
    top3 = ", ".join(
        NAMA_BULAN_PANJANG[int(b) - 1] for b in urut["bulan"].head(3)
    )
    rendah = NAMA_BULAN_PANJANG[int(urut.iloc[-1]["bulan"]) - 1]
    teks = (
        f"Tiga bulan dengan rata-rata berita tertinggi: **{top3}**. "
        f"Bulan terendah: **{rendah}**."
    )
    if urut.iloc[-1]["total_berita"] > 0:
        rasio = urut.iloc[0]["total_berita"] / urut.iloc[-1]["total_berita"]
        teks += (
            f" Selisih bulan tertinggi dan terendah sekitar "
            f"**{rasio:.1f}x**."
        )
    teks += (
        " Pola ini sebaiknya dibaca hati-hati karena dipengaruhi tren "
        "kenaikan antar tahun."
    )
    return teks


def interpretasi_kategori(d):
    urut = d.sort_values("total_berita", ascending=False)
    total = urut["total_berita"].sum()
    top = urut.iloc[0]
    teks = (
        f"Kategori dominan adalah **{top['kategori_kriminalitas']}** "
        f"dengan {angka(top['total_berita'])} berita "
        f"({top['total_berita'] / total:.1%} dari total)."
    )
    if len(urut) >= 3:
        share3 = urut["total_berita"].head(3).sum() / total
        nama3 = ", ".join(urut["kategori_kriminalitas"].head(3))
        teks += (
            f" Tiga kategori teratas ({nama3}) menyumbang "
            f"**{share3:.1%}** seluruh berita."
        )
        bawah = urut.iloc[-1]
        teks += (
            f" Kategori paling jarang diberitakan: "
            f"**{bawah['kategori_kriminalitas']}** "
            f"({bawah['total_berita'] / total:.1%})."
        )
    return teks


def interpretasi_provinsi(d_all, n):
    urut = d_all.sort_values("total_berita", ascending=False)
    total = urut["total_berita"].sum()
    top = urut.iloc[0]
    teks = (
        f"**{top['provinsi']}** adalah provinsi dengan pemberitaan terbanyak "
        f"({angka(top['total_berita'])} berita, "
        f"{top['total_berita'] / total:.1%} dari berita yang terlokasi)."
    )
    if len(urut) >= 2 and urut.iloc[1]["total_berita"] > 0:
        rasio = top["total_berita"] / urut.iloc[1]["total_berita"]
        teks += (
            f" Angkanya {rasio:.1f}x lipat provinsi kedua, "
            f"**{urut.iloc[1]['provinsi']}**."
        )
    share_n = urut["total_berita"].head(n).sum() / total
    teks += f" {n} provinsi teratas menyumbang **{share_n:.1%}** dari total."
    return teks


def interpretasi_pareto(d_all, label, jumlah_total):
    urut = d_all.sort_values("total_berita", ascending=False)
    kum = urut["total_berita"].cumsum() / urut["total_berita"].sum()
    n80 = int((kum < 0.8).sum() + 1)
    return (
        f"Hanya **{n80} {label}** dari total {jumlah_total} yang sudah "
        f"mencakup 80% seluruh pemberitaan. Semakin kecil angkanya, "
        "semakin terkonsentrasi pemberitaan pada beberapa pihak saja."
    )


def interpretasi_kabupaten(d, nama_provinsi):
    urut = d.sort_values("total_berita", ascending=False)
    total = urut["total_berita"].sum()
    if total == 0 or urut.empty:
        return "Data kabupaten/kota tidak tersedia."
    top = urut.iloc[0]
    lokasi = "seluruh Indonesia" if nama_provinsi == "Semua Provinsi" \
        else nama_provinsi
    teks = (
        f"Di {lokasi}, **{top['kabupaten_kota']}** ({top['provinsi']}) "
        f"paling banyak diberitakan dengan {angka(top['total_berita'])} "
        f"berita ({top['total_berita'] / total:.1%} dari total wilayah ini)."
    )
    if len(urut) >= 5:
        share5 = urut["total_berita"].head(5).sum() / total
        teks += f" Lima wilayah teratas menyumbang **{share5:.1%}**."
    return teks


def interpretasi_media(d_all):
    urut = d_all.sort_values("total_berita", ascending=False)
    total = urut["total_berita"].sum()
    top = urut.iloc[0]
    share10 = urut["total_berita"].head(10).sum() / total
    return (
        f"**{top['media']}** adalah media paling aktif "
        f"({angka(top['total_berita'])} berita, "
        f"{top['total_berita'] / total:.1%} dari total). "
        f"Sepuluh media teratas menyumbang **{share10:.1%}** dari seluruh "
        f"berita, dari total {angka(len(urut))} media. Artinya sumber "
        "pemberitaan "
        + ("cukup terkonsentrasi pada beberapa media."
           if share10 > 0.5 else "relatif tersebar ke banyak media.")
    )


def buat_peta(df_peta):
    ukuran_maks = 45
    try:
        fig = px.scatter_map(
            df_peta,
            lat="lat",
            lon="lon",
            size="total_berita",
            color="total_berita",
            hover_name="provinsi_baku",
            hover_data={"total_berita": ":,", "lat": False, "lon": False},
            color_continuous_scale="YlOrRd",
            size_max=ukuran_maks,
            zoom=3.3,
            center={"lat": -2.5, "lon": 118},
            map_style="carto-darkmatter",
            labels={"total_berita": "Jumlah Berita"}
        )
    except AttributeError:
        fig = px.scatter_mapbox(
            df_peta,
            lat="lat",
            lon="lon",
            size="total_berita",
            color="total_berita",
            hover_name="provinsi_baku",
            hover_data={"total_berita": ":,", "lat": False, "lon": False},
            color_continuous_scale="YlOrRd",
            size_max=ukuran_maks,
            zoom=3.3,
            center={"lat": -2.5, "lon": 118},
            mapbox_style="carto-darkmatter",
            labels={"total_berita": "Jumlah Berita"}
        )
    fig.update_layout(
        height=550,
        margin={"l": 0, "r": 0, "t": 0, "b": 0}
    )
    return fig


# Tab
tab_ringkasan, tab_tren, tab_kategori, tab_wilayah, tab_media = st.tabs([
    "💡 Ringkasan & Insight",
    "📈 Tren Waktu",
    "🚨 Kategori",
    "📍 Wilayah & Peta",
    "📰 Media"
])

# =========================
# TAB 1: RINGKASAN & INSIGHT
# =========================
with tab_ringkasan:
    st.subheader("💡 Insight Otomatis")

    baris_puncak = df_tahun.loc[df_tahun["total_berita"].idxmax()]
    baris_akhir = df_tahun.iloc[-1]
    kat_top = df_kategori.nlargest(1, "total_berita").iloc[0]
    prov_top = df_lokasi.nlargest(1, "total_berita").iloc[0]
    media_top = df_media.nlargest(1, "total_berita").iloc[0]

    total_kat = df_kategori["total_berita"].sum()
    total_prov = df_lokasi["total_berita"].sum()
    total_med = df_media["total_berita"].sum()

    bulan_total = df_bulanan.groupby("bulan")["total_berita"].mean()
    bulan_puncak = int(bulan_total.idxmax())

    i1, i2, i3 = st.columns(3)
    i1.metric(
        "Tahun Puncak",
        int(baris_puncak["tahun"]),
        f"{int(baris_puncak['total_berita']):,} berita",
        delta_color="off"
    )

    if pd.notna(baris_akhir["pertumbuhan_pct"]):
        i2.metric(
            f"Pertumbuhan {int(baris_akhir['tahun'])} vs tahun sebelumnya",
            f"{baris_akhir['pertumbuhan_pct']:+.1f}%"
        )
    else:
        i2.metric("Pertumbuhan Tahun Terakhir", "-")

    i3.metric(
        "Bulan Rata-rata Tertinggi",
        NAMA_BULAN[bulan_puncak - 1]
    )

    st.markdown(
        f"""
- Kategori paling banyak diberitakan adalah **{kat_top['kategori_kriminalitas']}**
  ({kat_top['total_berita'] / total_kat:.1%} dari seluruh berita).
- Provinsi dengan pemberitaan terbanyak adalah **{prov_top['provinsi']}**
  ({prov_top['total_berita'] / total_prov:.1%} dari berita yang terlokasi).
- Media dengan pemberitaan terbanyak adalah **{media_top['media']}**
  ({media_top['total_berita'] / total_med:.1%} dari seluruh berita).
- Tahun **{int(baris_puncak['tahun'])}** memiliki jumlah berita tertinggi,
  yaitu **{int(baris_puncak['total_berita']):,}** berita.
        """
    )

    st.markdown("#### Pertumbuhan Pemberitaan Year-over-Year")

    df_growth = df_tahun_filter.dropna(subset=["pertumbuhan_pct"])

    if df_growth.empty:
        st.info(
            "Pertumbuhan tidak tersedia untuk tahun yang dipilih "
            "(tahun pertama tidak punya pembanding)."
        )
    else:
        fig_growth = px.bar(
            df_growth,
            x="tahun",
            y="pertumbuhan_pct",
            text="pertumbuhan_pct",
            color="pertumbuhan_pct",
            color_continuous_scale="RdYlGn_r",
            labels={
                "tahun": "Tahun",
                "pertumbuhan_pct": "Pertumbuhan (%)"
            }
        )
        fig_growth.update_traces(texttemplate="%{text:.1f}%")
        fig_growth.update_xaxes(type="category")
        fig_growth.update_coloraxes(showscale=False)
        st.plotly_chart(fig_growth, use_container_width=True)
        kotak_interpretasi(interpretasi_growth(df_growth))

# =========================
# TAB 2: TREN WAKTU
# =========================
with tab_tren:
    st.subheader("📈 Tren Pemberitaan per Tahun")

    fig_tahun = px.bar(
        df_tahun_filter,
        x="tahun",
        y="total_berita",
        text="total_berita",
        labels={
            "tahun": "Tahun",
            "total_berita": "Jumlah Berita"
        }
    )
    fig_tahun.update_xaxes(type="category")
    st.plotly_chart(fig_tahun, use_container_width=True)
    kotak_interpretasi(interpretasi_tahunan(df_tahun_filter))

    st.subheader("📅 Tren Pemberitaan Bulanan")

    df_line = df_bulanan_filter.sort_values(["tahun", "bulan"]).copy()
    df_line["tahun"] = df_line["tahun"].astype(str)

    fig_bulanan = px.line(
        df_line,
        x="bulan",
        y="total_berita",
        color="tahun",
        markers=True,
        labels={
            "bulan": "Bulan",
            "total_berita": "Jumlah Berita",
            "tahun": "Tahun"
        }
    )
    fig_bulanan.update_xaxes(
        tickmode="array",
        tickvals=list(range(1, 13)),
        ticktext=NAMA_BULAN
    )
    fig_bulanan.update_layout(hovermode="x unified")
    st.plotly_chart(fig_bulanan, use_container_width=True)
    kotak_interpretasi(interpretasi_bulanan(df_bulanan_filter))

    st.subheader("🔥 Heatmap Intensitas Tahun × Bulan")

    pivot = df_bulanan_filter.pivot_table(
        index="tahun",
        columns="bulan",
        values="total_berita",
        aggfunc="sum"
    ).reindex(columns=range(1, 13))

    fig_heat = px.imshow(
        pivot,
        x=NAMA_BULAN,
        y=[str(t) for t in pivot.index],
        text_auto=True,
        aspect="auto",
        color_continuous_scale="YlOrRd",
        labels={
            "x": "Bulan",
            "y": "Tahun",
            "color": "Jumlah Berita"
        }
    )
    st.plotly_chart(fig_heat, use_container_width=True)
    kotak_interpretasi(interpretasi_heatmap(pivot))

    st.subheader("🗓️ Pola Musiman: Rata-rata Berita per Bulan")

    musiman = (
        df_bulanan_filter
        .groupby("bulan", as_index=False)["total_berita"]
        .mean()
    )
    musiman["nama_bulan"] = musiman["bulan"].apply(
        lambda b: NAMA_BULAN[b - 1]
    )

    fig_musiman = px.bar(
        musiman,
        x="nama_bulan",
        y="total_berita",
        color="total_berita",
        color_continuous_scale="Blues",
        labels={
            "nama_bulan": "Bulan",
            "total_berita": "Rata-rata Jumlah Berita"
        }
    )
    fig_musiman.update_coloraxes(showscale=False)
    st.plotly_chart(fig_musiman, use_container_width=True)
    kotak_interpretasi(interpretasi_musiman(musiman))

    st.download_button(
        "⬇️ Download data bulanan (CSV)",
        data=df_bulanan_filter.sort_values(["tahun", "bulan"])
        .to_csv(index=False).encode("utf-8"),
        file_name="berita_bulanan.csv",
        mime="text/csv"
    )

# =========================
# TAB 3: KATEGORI
# =========================
with tab_kategori:
    st.subheader("🚨 Pemberitaan Berdasarkan Kategori")

    kol_a, kol_b = st.columns(2)

    with kol_a:
        fig_kat_bar = px.bar(
            df_kategori.sort_values("total_berita"),
            x="total_berita",
            y="kategori_kriminalitas",
            orientation="h",
            text="total_berita",
            labels={
                "kategori_kriminalitas": "Kategori",
                "total_berita": "Jumlah Berita"
            }
        )
        st.plotly_chart(fig_kat_bar, use_container_width=True)

    with kol_b:
        fig_kategori = px.pie(
            df_kategori,
            names="kategori_kriminalitas",
            values="total_berita",
            hole=0.4
        )
        st.plotly_chart(fig_kategori, use_container_width=True)

    kotak_interpretasi(interpretasi_kategori(df_kategori))

    df_kat_tabel = df_kategori.sort_values(
        "total_berita", ascending=False
    ).copy()
    df_kat_tabel["persentase"] = (
        df_kat_tabel["total_berita"] / df_kat_tabel["total_berita"].sum()
        * 100
    ).round(2)

    with st.expander("Lihat tabel kategori dengan persentase"):
        st.dataframe(
            df_kat_tabel,
            use_container_width=True,
            hide_index=True
        )

# =========================
# TAB 4: WILAYAH & PETA
# =========================
with tab_wilayah:
    st.subheader("🗺️ Peta Sebaran Pemberitaan per Provinsi")

    df_peta = df_lokasi.copy()
    df_peta["provinsi_baku"] = df_peta["provinsi"].apply(cocokkan_provinsi)

    tidak_cocok = df_peta[df_peta["provinsi_baku"].isna()]
    df_peta = df_peta.dropna(subset=["provinsi_baku"])
    df_peta = (
        df_peta.groupby("provinsi_baku", as_index=False)["total_berita"].sum()
    )
    df_peta["lat"] = df_peta["provinsi_baku"].map(
        lambda p: KOORDINAT_PROVINSI[p][0]
    )
    df_peta["lon"] = df_peta["provinsi_baku"].map(
        lambda p: KOORDINAT_PROVINSI[p][1]
    )

    if df_peta.empty:
        st.warning(
            "Nama provinsi pada data tidak ada yang cocok dengan daftar "
            "koordinat, sehingga peta tidak bisa ditampilkan."
        )
    else:
        st.plotly_chart(buat_peta(df_peta), use_container_width=True)

        urut_peta = df_peta.sort_values("total_berita", ascending=False)
        total_peta = urut_peta["total_berita"].sum()
        top3_peta = urut_peta.head(3)
        daftar_top3 = ", ".join(
            f"**{r.provinsi_baku}** ({r.total_berita / total_peta:.1%})"
            for r in top3_peta.itertuples()
        )
        sepi = int(len(KOORDINAT_PROVINSI) - len(df_peta))
        teks_peta = (
            f"Lingkaran terbesar dan termerah menunjukkan provinsi dengan "
            f"pemberitaan terbanyak: {daftar_top3}. "
        )
        if sepi > 0:
            teks_peta += (
                f"Ada {sepi} provinsi yang tidak muncul di data sama sekali."
            )
        kotak_interpretasi(teks_peta)

    if not tidak_cocok.empty:
        st.caption(
            "Nama provinsi yang tidak terpetakan (tidak dikenali): "
            + ", ".join(tidak_cocok["provinsi"].astype(str).unique()[:10])
        )

    st.divider()
    st.subheader("📍 Pemberitaan Berdasarkan Provinsi")

    top_n_provinsi = st.slider(
        "Jumlah provinsi yang ditampilkan",
        min_value=5,
        max_value=max(5, min(38, len(df_lokasi))),
        value=min(10, len(df_lokasi))
    )

    top_provinsi = df_lokasi.nlargest(top_n_provinsi, "total_berita")

    fig_provinsi = px.bar(
        top_provinsi.sort_values("total_berita"),
        x="total_berita",
        y="provinsi",
        orientation="h",
        labels={
            "provinsi": "Provinsi",
            "total_berita": "Jumlah Berita"
        }
    )
    st.plotly_chart(fig_provinsi, use_container_width=True)
    kotak_interpretasi(interpretasi_provinsi(df_lokasi, top_n_provinsi))

    st.markdown("#### Konsentrasi Pemberitaan Provinsi (Pareto)")

    pareto_prov = df_lokasi.sort_values(
        "total_berita", ascending=False
    ).head(15).copy()
    pareto_prov["kumulatif_pct"] = (
        pareto_prov["total_berita"].cumsum()
        / df_lokasi["total_berita"].sum() * 100
    )

    fig_pareto = make_subplots(specs=[[{"secondary_y": True}]])
    fig_pareto.add_trace(
        go.Bar(
            x=pareto_prov["provinsi"],
            y=pareto_prov["total_berita"],
            name="Jumlah Berita"
        ),
        secondary_y=False
    )
    fig_pareto.add_trace(
        go.Scatter(
            x=pareto_prov["provinsi"],
            y=pareto_prov["kumulatif_pct"],
            name="Kumulatif (%)",
            mode="lines+markers"
        ),
        secondary_y=True
    )
    fig_pareto.update_yaxes(
        title_text="Jumlah Berita", secondary_y=False
    )
    fig_pareto.update_yaxes(
        title_text="Kumulatif (%)", range=[0, 100], secondary_y=True
    )
    st.plotly_chart(fig_pareto, use_container_width=True)
    kotak_interpretasi(
        interpretasi_pareto(df_lokasi, "provinsi", len(df_lokasi))
    )

    st.divider()
    st.subheader("🏙️ Pemberitaan Berdasarkan Kabupaten/Kota")

    pilih_provinsi = st.selectbox(
        "Pilih Provinsi",
        ["Semua Provinsi"] +
        sorted(df_kabupaten["provinsi"].dropna().unique().tolist())
    )

    if pilih_provinsi == "Semua Provinsi":
        data_kabupaten = df_kabupaten.copy()
    else:
        data_kabupaten = df_kabupaten[
            df_kabupaten["provinsi"] == pilih_provinsi
        ].copy()

    top_n_kabupaten = st.slider(
        "Jumlah kabupaten/kota yang ditampilkan",
        min_value=5,
        max_value=max(5, min(30, len(data_kabupaten))),
        value=min(10, len(data_kabupaten))
    )

    top_kabupaten = data_kabupaten.nlargest(
        top_n_kabupaten, "total_berita"
    )

    hover_cols = (
        ["kode_wilayah"] if "kode_wilayah" in top_kabupaten.columns else []
    )

    fig_kabupaten = px.bar(
        top_kabupaten.sort_values("total_berita"),
        x="total_berita",
        y="kabupaten_kota",
        orientation="h",
        color="provinsi",
        hover_data=hover_cols,
        labels={
            "kabupaten_kota": "Kabupaten/Kota",
            "total_berita": "Jumlah Berita",
            "provinsi": "Provinsi"
        }
    )
    st.plotly_chart(fig_kabupaten, use_container_width=True)
    kotak_interpretasi(interpretasi_kabupaten(data_kabupaten, pilih_provinsi))

    st.markdown("#### Peta Proporsi Provinsi → Kabupaten/Kota (Treemap)")

    df_tree = df_kabupaten[df_kabupaten["total_berita"] > 0].nlargest(
        100, "total_berita"
    )

    fig_tree = px.treemap(
        df_tree,
        path=["provinsi", "kabupaten_kota"],
        values="total_berita"
    )
    st.plotly_chart(fig_tree, use_container_width=True)
    st.caption(
        "Treemap menampilkan 100 kabupaten/kota dengan berita terbanyak. "
        "Semakin luas kotaknya, semakin banyak beritanya."
    )

    with st.expander("Lihat seluruh data kabupaten/kota"):
        st.dataframe(
            data_kabupaten.sort_values(
                "total_berita", ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

    st.download_button(
        "⬇️ Download data kabupaten/kota (CSV)",
        data=data_kabupaten.sort_values(
            "total_berita", ascending=False
        ).to_csv(index=False).encode("utf-8"),
        file_name="berita_kabupaten_kota.csv",
        mime="text/csv"
    )

# =========================
# TAB 5: MEDIA
# =========================
with tab_media:
    st.subheader("📰 Media dengan Pemberitaan Terbanyak")

    top_media = df_media.nlargest(10, "total_berita")

    fig_media = px.bar(
        top_media.sort_values("total_berita"),
        x="total_berita",
        y="media",
        orientation="h",
        labels={
            "media": "Media",
            "total_berita": "Jumlah Berita"
        }
    )
    st.plotly_chart(fig_media, use_container_width=True)
    kotak_interpretasi(interpretasi_media(df_media))

    st.markdown("#### Konsentrasi Media (Pareto)")

    pareto_media = df_media.sort_values(
        "total_berita", ascending=False
    ).head(15).copy()
    pareto_media["kumulatif_pct"] = (
        pareto_media["total_berita"].cumsum()
        / df_media["total_berita"].sum() * 100
    )

    fig_pm = make_subplots(specs=[[{"secondary_y": True}]])
    fig_pm.add_trace(
        go.Bar(
            x=pareto_media["media"],
            y=pareto_media["total_berita"],
            name="Jumlah Berita"
        ),
        secondary_y=False
    )
    fig_pm.add_trace(
        go.Scatter(
            x=pareto_media["media"],
            y=pareto_media["kumulatif_pct"],
            name="Kumulatif (%)",
            mode="lines+markers"
        ),
        secondary_y=True
    )
    fig_pm.update_yaxes(title_text="Jumlah Berita", secondary_y=False)
    fig_pm.update_yaxes(
        title_text="Kumulatif (%)", range=[0, 100], secondary_y=True
    )
    st.plotly_chart(fig_pm, use_container_width=True)
    kotak_interpretasi(
        interpretasi_pareto(df_media, "media", angka(len(df_media)))
    )

st.divider()

st.caption(
    "Sumber: Dataset berita kriminalitas lokal Indonesia 2022–2026. "
    "Jumlah berita menunjukkan intensitas pemberitaan, bukan jumlah "
    "kejadian kriminalitas sebenarnya."
)
