
import streamlit as st
import pandas as pd
import plotly.express as px
from supabase import create_client

# Konfigurasi halaman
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

# Membaca CSV dari Supabase Storage
@st.cache_data
def baca_csv(nama_file):
    supabase = koneksi_supabase()

    data = supabase.storage.from_(
        "kriminalitas-data-lake"
    ).download(f"analytics/{nama_file}")

    from io import BytesIO
    return pd.read_csv(BytesIO(data))

# Memuat data
try:
    df_tahun = baca_csv("agg_tahun.csv")
    df_kategori = baca_csv("agg_kategori.csv")
    df_lokasi = baca_csv("agg_lokasi.csv")
    df_bulanan = baca_csv("agg_bulanan.csv")
    df_media = baca_csv("agg_media.csv")

except Exception as e:
    st.error(f"Gagal mengambil data dari Supabase: {e}")
    st.stop()

# KPI
total_berita = int(df_tahun["total_berita"].sum())
total_kategori = df_kategori["kategori_kriminalitas"].nunique()
total_lokasi = df_lokasi["lokasi"].nunique()
total_media = df_media["media"].nunique()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Berita", f"{total_berita:,}")
col2.metric("Kategori Kriminalitas", total_kategori)
col3.metric("Lokasi Terdeteksi", total_lokasi)
col4.metric("Media", f"{total_media:,}")

st.divider()

# Tren tahunan
st.subheader("📈 Tren Pemberitaan per Tahun")

fig_tahun = px.bar(
    df_tahun,
    x="tahun",
    y="total_berita",
    text="total_berita",
    labels={
        "tahun": "Tahun",
        "total_berita": "Jumlah Berita"
    }
)

st.plotly_chart(fig_tahun, use_container_width=True)

# Tren bulanan
st.subheader("📅 Tren Pemberitaan Bulanan")

df_bulanan["periode"] = (
    df_bulanan["tahun"].astype(str)
    + "-"
    + df_bulanan["bulan"].astype(str).str.zfill(2)
)

fig_bulanan = px.line(
    df_bulanan,
    x="periode",
    y="total_berita",
    color="tahun",
    markers=True,
    labels={
        "periode": "Periode",
        "total_berita": "Jumlah Berita",
        "tahun": "Tahun"
    }
)

st.plotly_chart(fig_bulanan, use_container_width=True)

# Kategori kriminalitas
st.subheader("🚨 Pemberitaan Berdasarkan Kategori")

fig_kategori = px.pie(
    df_kategori,
    names="kategori_kriminalitas",
    values="total_berita",
    hole=0.4
)

st.plotly_chart(fig_kategori, use_container_width=True)

# Lokasi teratas
st.subheader("📍 10 Lokasi dengan Pemberitaan Terbanyak")

top_lokasi = df_lokasi.nlargest(10, "total_berita")

fig_lokasi = px.bar(
    top_lokasi.sort_values("total_berita"),
    x="total_berita",
    y="lokasi",
    orientation="h",
    labels={
        "lokasi": "Lokasi",
        "total_berita": "Jumlah Berita"
    }
)

st.plotly_chart(fig_lokasi, use_container_width=True)

# Media teratas
st.subheader("📰 10 Media dengan Pemberitaan Terbanyak")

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
