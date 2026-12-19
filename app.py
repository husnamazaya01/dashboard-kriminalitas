import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO
from supabase import create_client

st.set_page_config(
    page_title="Dashboard Kriminalitas Indonesia",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dashboard Big Data Kriminalitas Indonesia")
st.caption("Analisis tren pemberitaan kriminalitas Indonesia 2022–2026")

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

# Menghapus lokasi kosong untuk analisis wilayah
df_lokasi = df_lokasi.dropna(subset=["provinsi"])
df_kabupaten = df_kabupaten.dropna(
    subset=["kabupaten_kota", "provinsi"]
)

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

# Filter tahun
st.sidebar.header("Filter Dashboard")

tahun_tersedia = sorted(
    df_tahun["tahun"].dropna().unique().tolist()
)

tahun_pilihan = st.sidebar.multiselect(
    "Pilih Tahun",
    tahun_tersedia,
    default=tahun_tersedia
)

# Filter data berdasarkan tahun
df_tahun_filter = df_tahun[
    df_tahun["tahun"].isin(tahun_pilihan)
]

df_bulanan_filter = df_bulanan[
    df_bulanan["tahun"].isin(tahun_pilihan)
]

# Tren tahunan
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

st.plotly_chart(fig_tahun, use_container_width=True)

# Tren bulanan (grafik tumpang tindih per tahun)
st.subheader("📅 Tren Pemberitaan Bulanan")

df_bulanan_filter = df_bulanan_filter.copy()

# Pastikan bulan numerik, lalu urutkan
df_bulanan_filter["bulan"] = pd.to_numeric(
    df_bulanan_filter["bulan"], errors="coerce"
)
df_bulanan_filter = df_bulanan_filter.dropna(subset=["bulan"])
df_bulanan_filter = df_bulanan_filter.sort_values(["tahun", "bulan"])

# Tahun dijadikan string agar warna garis diskrit
df_bulanan_filter["tahun"] = df_bulanan_filter["tahun"].astype(str)

nama_bulan = [
    "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
]

fig_bulanan = px.line(
    df_bulanan_filter,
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
    ticktext=nama_bulan
)

fig_bulanan.update_layout(hovermode="x unified")

st.plotly_chart(fig_bulanan, use_container_width=True)

st.divider()

# Kategori kriminalitas
st.subheader("🚨 Pemberitaan Berdasarkan Kategori")

fig_kategori = px.pie(
    df_kategori,
    names="kategori_kriminalitas",
    values="total_berita",
    hole=0.4
)

st.plotly_chart(fig_kategori, use_container_width=True)

# Provinsi
st.subheader("📍 Pemberitaan Berdasarkan Provinsi")

top_n_provinsi = st.slider(
    "Jumlah provinsi yang ditampilkan",
    min_value=5,
    max_value=max(5, min(38, len(df_lokasi))),
    value=min(10, len(df_lokasi))
)

top_provinsi = df_lokasi.nlargest(
    top_n_provinsi, "total_berita"
)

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

# Kabupaten/kota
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

fig_kabupaten = px.bar(
    top_kabupaten.sort_values("total_berita"),
    x="total_berita",
    y="kabupaten_kota",
    orientation="h",
    color="provinsi",
    hover_data=["kode_wilayah"],
    labels={
        "kabupaten_kota": "Kabupaten/Kota",
        "total_berita": "Jumlah Berita",
        "provinsi": "Provinsi"
    }
)

st.plotly_chart(fig_kabupaten, use_container_width=True)

# Tabel kabupaten/kota
with st.expander("Lihat seluruh data kabupaten/kota"):
    st.dataframe(
        data_kabupaten.sort_values(
            "total_berita", ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

# Media teratas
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

st.divider()

st.caption(
    "Sumber: Dataset berita kriminalitas lokal Indonesia 2022–2026. "
    "Jumlah berita menunjukkan intensitas pemberitaan, bukan jumlah "
    "kejadian kriminalitas sebenarnya."
)
