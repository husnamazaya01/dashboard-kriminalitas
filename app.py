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

NAMA_BULAN = [
    "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
]
NAMA_BULAN_PANJANG = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

SKEMA_WARNA = {
    "🔥 Hangat": ("YlOrRd", px.colors.qualitative.Bold),
    "🌊 Laut": ("Blues", px.colors.qualitative.Safe),
    "🌈 Pelangi": ("Turbo", px.colors.qualitative.Vivid),
    "🌿 Hijau": ("Viridis", px.colors.qualitative.Set2),
}

# =========================
# CSS
# =========================
st.markdown(
    """
<style>
.hero {
    background: linear-gradient(120deg, #1e3c72 0%, #2a5298 55%, #b83b5e 100%);
    padding: 28px 32px;
    border-radius: 18px;
    color: white;
    margin-bottom: 18px;
    box-shadow: 0 6px 24px rgba(0,0,0,0.25);
}
.hero h1 { margin: 0; font-size: 2rem; color: white; }
.hero p { margin: 6px 0 14px 0; opacity: 0.9; }
.chip {
    display: inline-block;
    background: rgba(255,255,255,0.18);
    border: 1px solid rgba(255,255,255,0.35);
    padding: 4px 12px;
    border-radius: 999px;
    margin-right: 8px;
    font-size: 0.85rem;
}
[data-testid="stMetric"] {
    background: rgba(128,128,128,0.08);
    border: 1px solid rgba(128,128,128,0.25);
    padding: 14px 16px;
    border-radius: 14px;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 18px rgba(0,0,0,0.25);
}
button[data-baseweb="tab"] { font-size: 1rem; }
</style>
""",
    unsafe_allow_html=True
)

# =========================
# DATA PROVINSI UNTUK PETA
# =========================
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


# =========================
# KONEKSI & DATA
# =========================
@st.cache_resource
def koneksi_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )


@st.cache_data(ttl=3600)
def baca_csv(nama_file):
    supabase = koneksi_supabase()
    data = supabase.storage.from_(
        "kriminalitas-data-lake"
    ).download(f"analytics/{nama_file}")

    return pd.read_csv(BytesIO(data))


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

for data in [
    df_tahun, df_kategori, df_lokasi,
    df_bulanan, df_media, df_kabupaten
]:
    data["total_berita"] = pd.to_numeric(
        data["total_berita"], errors="coerce"
    ).fillna(0)

df_tahun["tahun"] = pd.to_numeric(df_tahun["tahun"], errors="coerce")
df_tahun = df_tahun.dropna(subset=["tahun"])
df_tahun["tahun"] = df_tahun["tahun"].astype(int)

df_bulanan["tahun"] = pd.to_numeric(df_bulanan["tahun"], errors="coerce")
df_bulanan["bulan"] = pd.to_numeric(df_bulanan["bulan"], errors="coerce")
df_bulanan = df_bulanan.dropna(subset=["tahun", "bulan"])
df_bulanan["tahun"] = df_bulanan["tahun"].astype(int)
df_bulanan["bulan"] = df_bulanan["bulan"].astype(int)
df_bulanan = df_bulanan[df_bulanan["bulan"].between(1, 12)]
df_bulanan = df_bulanan.groupby(
    ["tahun", "bulan"], as_index=False
)["total_berita"].sum()

df_lokasi = df_lokasi.dropna(subset=["provinsi"])
df_kabupaten = df_kabupaten.dropna(subset=["kabupaten_kota", "provinsi"])
df_kabupaten["provinsi_baku"] = df_kabupaten["provinsi"].apply(
    cocokkan_provinsi
)

df_tahun = df_tahun.sort_values("tahun").reset_index(drop=True)
df_tahun["pertumbuhan_pct"] = df_tahun["total_berita"].pct_change() * 100

# Timeline seluruh bulan
df_ts = df_bulanan.copy()
df_ts["periode"] = pd.to_datetime(
    dict(year=df_ts["tahun"], month=df_ts["bulan"], day=1)
)
df_ts = df_ts.sort_values("periode").reset_index(drop=True)

bulan_per_tahun = df_bulanan.groupby("tahun")["bulan"].nunique()
tahun_tidak_lengkap = bulan_per_tahun[bulan_per_tahun < 12].index.tolist()

# =========================
# SIDEBAR
# =========================
st.sidebar.header("🎛️ Filter Dashboard")

tahun_tersedia = sorted(df_tahun["tahun"].unique().tolist())

if "tahun_pilihan" not in st.session_state:
    st.session_state["tahun_pilihan"] = tahun_tersedia


def pilih_semua_tahun():
    st.session_state["tahun_pilihan"] = tahun_tersedia


tahun_pilihan = st.sidebar.multiselect(
    "Pilih Tahun",
    tahun_tersedia,
    key="tahun_pilihan"
)
st.sidebar.button(
    "✅ Pilih semua tahun",
    on_click=pilih_semua_tahun,
    use_container_width=True
)

nama_skema = st.sidebar.selectbox("🎨 Skema warna", list(SKEMA_WARNA.keys()))
SKALA, PALET = SKEMA_WARNA[nama_skema]

tampil_interpretasi = st.sidebar.checkbox("📝 Tampilkan interpretasi", True)

if st.sidebar.button("🔄 Muat ulang data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

st.sidebar.caption(
    "Filter tahun berlaku untuk grafik tren. Kategori, wilayah, dan "
    "media ditampilkan untuk seluruh periode."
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
df_ts_filter = df_ts[df_ts["tahun"].isin(tahun_pilihan)].copy()

# =========================
# HELPER TAMPILAN
# =========================
def kotak_interpretasi(teks):
    if tampil_interpretasi:
        st.info(f"📝 **Interpretasi**\n\n{teks}")


def tampil(fig, tinggi=None):
    fig.update_layout(
        margin={"l": 10, "r": 10, "t": 40, "b": 10},
        hoverlabel={"font_size": 13},
        legend={"orientation": "h", "y": 1.12, "x": 0}
    )
    if tinggi:
        fig.update_layout(height=tinggi)
    st.plotly_chart(fig, use_container_width=True)


def tabel_progres(df, kolom_angka="total_berita", label="Jumlah Berita"):
    df = df.copy()
    df[kolom_angka] = df[kolom_angka].astype(int)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            kolom_angka: st.column_config.ProgressColumn(
                label,
                format="%d",
                min_value=0,
                max_value=max(1, int(df[kolom_angka].max()))
                if len(df) else 1
            )
        }
    )


def grafik_pareto(d, kol, n=15):
    p = d.sort_values("total_berita", ascending=False).head(n).copy()
    p["kum"] = p["total_berita"].cumsum() / d["total_berita"].sum() * 100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=p[kol], y=p["total_berita"],
            name="Jumlah Berita", marker_color=PALET[0]
        ),
        secondary_y=False
    )
    fig.add_trace(
        go.Scatter(
            x=p[kol], y=p["kum"], name="Kumulatif (%)",
            mode="lines+markers", line={"color": PALET[1]}
        ),
        secondary_y=True
    )
    fig.add_trace(
        go.Scatter(
            x=p[kol], y=[80] * len(p), name="Batas 80%",
            mode="lines", line={"dash": "dot", "color": "gray"}
        ),
        secondary_y=True
    )
    fig.update_yaxes(title_text="Jumlah Berita", secondary_y=False)
    fig.update_yaxes(
        title_text="Kumulatif (%)", range=[0, 100], secondary_y=True
    )
    return fig


def buat_peta(df_peta, gaya_peta, label, pusat, zoom):
    kwargs = dict(
        lat="lat",
        lon="lon",
        size="total_berita",
        color="total_berita",
        hover_name="provinsi_baku",
        hover_data={"total_berita": ":,", "lat": False, "lon": False},
        color_continuous_scale=SKALA,
        size_max=45,
        zoom=zoom,
        center=pusat,
        labels={"total_berita": "Jumlah Berita"}
    )
    if label:
        kwargs["text"] = "provinsi_baku"
    try:
        fig = px.scatter_map(df_peta, map_style=gaya_peta, **kwargs)
    except AttributeError:
        fig = px.scatter_mapbox(df_peta, mapbox_style=gaya_peta, **kwargs)
    fig.update_layout(height=560, margin={"l": 0, "r": 0, "t": 0, "b": 0})
    return fig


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
    tidak_lengkap = [int(t) for t in d["tahun"] if t in tahun_tidak_lengkap]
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


def interpretasi_timeline(ts, lonjakan):
    if ts.empty:
        return "Data tidak tersedia."
    terakhir = ts.iloc[-1]
    rata = ts["total_berita"].mean()
    arah = "di atas" if terakhir["total_berita"] >= rata else "di bawah"
    teks = (
        f"Bulan terakhir pada data ({NAMA_BULAN_PANJANG[int(terakhir['bulan']) - 1]} "
        f"{int(terakhir['tahun'])}) mencatat **{angka(terakhir['total_berita'])}** "
        f"berita, {arah} rata-rata bulanan periode ini "
        f"({angka(rata)} berita)."
    )
    if not lonjakan.empty:
        daftar = "; ".join(
            f"**{NAMA_BULAN_PANJANG[int(r.bulan) - 1]} {int(r.tahun)}** "
            f"(+{r.mom:.0f}%)"
            for r in lonjakan.itertuples()
        )
        teks += f" Lonjakan bulan-ke-bulan terbesar (tanda ⭐): {daftar}."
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
    return teks


def interpretasi_kumulatif(d):
    maks_bulan = d.groupby("tahun")["bulan"].max()
    m = int(maks_bulan.min())
    sub = d[d["bulan"] == m].sort_values("total_berita", ascending=False)
    urut = ", ".join(
        f"**{t}** ({angka(v)})"
        for t, v in zip(sub["tahun"], sub["total_berita"])
    )
    return (
        f"Sampai bulan ke-{m} ({NAMA_BULAN_PANJANG[m - 1]}), yaitu bulan "
        f"terakhir yang dimiliki semua tahun terpilih, total berita "
        f"terkumpul dari yang tertinggi: {urut}. Perbandingan ini adil "
        "karena periodenya sama."
    )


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


def interpretasi_banding(cmp, ta, tb):
    ok = cmp.dropna(subset=["A", "B"])
    if ok.empty:
        return "Tidak ada bulan yang sama-sama tersedia di kedua tahun."
    sa, sb = ok["A"].sum(), ok["B"].sum()
    naik = ok.loc[ok["selisih"].idxmax()]
    turun = ok.loc[ok["selisih"].idxmin()]
    n_naik = int((ok["selisih"] > 0).sum())
    teks = (
        f"Pada {len(ok)} bulan yang tersedia di kedua tahun, {tb} mencatat "
        f"**{angka(sb)}** berita dibanding **{angka(sa)}** pada {ta}"
    )
    if sa > 0:
        teks += f" (**{(sb / sa - 1) * 100:+.1f}%**)"
    teks += (
        f". Sebanyak {n_naik} dari {len(ok)} bulan mengalami kenaikan. "
        f"Selisih terbesar ada di **{NAMA_BULAN_PANJANG[int(naik['bulan']) - 1]}** "
        f"({naik['selisih']:+,.0f})."
    )
    if turun["selisih"] < 0:
        teks += (
            f" Penurunan terdalam ada di "
            f"**{NAMA_BULAN_PANJANG[int(turun['bulan']) - 1]}** "
            f"({turun['selisih']:+,.0f})."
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
    lokasi = (
        "seluruh Indonesia" if nama_provinsi == "Semua Provinsi"
        else nama_provinsi
    )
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


# =========================
# HERO + KPI
# =========================
total_berita = int(df_tahun["total_berita"].sum())
total_kategori = df_kategori["kategori_kriminalitas"].nunique()
total_provinsi = df_lokasi["provinsi"].nunique()
total_kabupaten = df_kabupaten["kabupaten_kota"].nunique()
total_media = df_media["media"].nunique()

periode_awal = df_ts.iloc[0]["periode"]
periode_akhir = df_ts.iloc[-1]["periode"]

st.markdown(
    f"""
<div class="hero">
  <h1>📊 Dashboard Big Data Kriminalitas Indonesia</h1>
  <p>Analisis tren pemberitaan kriminalitas lokal Indonesia
  {int(df_tahun['tahun'].min())}–{int(df_tahun['tahun'].max())}</p>
  <span class="chip">📰 {angka(total_berita)} berita</span>
  <span class="chip">🗞️ {angka(total_media)} media</span>
  <span class="chip">🗓️ {NAMA_BULAN[periode_awal.month - 1]} {periode_awal.year}
  – {NAMA_BULAN[periode_akhir.month - 1]} {periode_akhir.year}</span>
</div>
""",
    unsafe_allow_html=True
)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Berita", angka(total_berita))
col2.metric("Kategori", total_kategori)
col3.metric("Provinsi", total_provinsi)
col4.metric("Kabupaten/Kota", angka(total_kabupaten))
col5.metric("Media", angka(total_media))

st.write("")

tab_ringkasan, tab_tren, tab_banding, tab_kategori, tab_wilayah, tab_media = st.tabs([
    "💡 Ringkasan",
    "📈 Tren Waktu",
    "⚖️ Bandingkan Tahun",
    "🚨 Kategori",
    "📍 Wilayah & Peta",
    "📰 Media"
])

# =========================
# TAB 1: RINGKASAN
# =========================
with tab_ringkasan:
    st.subheader("💡 Ringkasan Cepat")

    fig_spark = px.area(
        df_ts,
        x="periode",
        y="total_berita",
        color_discrete_sequence=[PALET[0]],
        labels={"periode": "Periode", "total_berita": "Jumlah Berita"}
    )
    fig_spark.update_layout(height=230, hovermode="x unified")
    tampil(fig_spark)
    st.caption("Seluruh periode data, tidak terpengaruh filter tahun.")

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
        "🏆 Tahun Puncak",
        int(baris_puncak["tahun"]),
        f"{int(baris_puncak['total_berita']):,} berita",
        delta_color="off"
    )
    if pd.notna(baris_akhir["pertumbuhan_pct"]):
        i2.metric(
            f"🚀 Pertumbuhan {int(baris_akhir['tahun'])}",
            f"{baris_akhir['pertumbuhan_pct']:+.1f}%",
            "vs tahun sebelumnya",
            delta_color="off"
        )
    else:
        i2.metric("🚀 Pertumbuhan Tahun Terakhir", "-")
    i3.metric("📆 Bulan Rata-rata Tertinggi", NAMA_BULAN[bulan_puncak - 1])

    k1, k2, k3 = st.columns(3)
    with k1:
        with st.container(border=True):
            st.markdown("**🚨 Kategori Teratas**")
            st.markdown(f"### {kat_top['kategori_kriminalitas']}")
            st.caption(
                f"{kat_top['total_berita'] / total_kat:.1%} dari seluruh berita"
            )
    with k2:
        with st.container(border=True):
            st.markdown("**📍 Provinsi Teratas**")
            st.markdown(f"### {prov_top['provinsi']}")
            st.caption(
                f"{prov_top['total_berita'] / total_prov:.1%} dari berita "
                "yang terlokasi"
            )
    with k3:
        with st.container(border=True):
            st.markdown("**📰 Media Teratas**")
            st.markdown(f"### {media_top['media']}")
            st.caption(
                f"{media_top['total_berita'] / total_med:.1%} dari seluruh berita"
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
            labels={"tahun": "Tahun", "pertumbuhan_pct": "Pertumbuhan (%)"}
        )
        fig_growth.update_traces(texttemplate="%{text:.1f}%")
        fig_growth.update_xaxes(type="category")
        fig_growth.update_coloraxes(showscale=False)
        tampil(fig_growth)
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
        color="tahun",
        color_continuous_scale=SKALA,
        labels={"tahun": "Tahun", "total_berita": "Jumlah Berita"}
    )
    fig_tahun.update_xaxes(type="category")
    fig_tahun.update_coloraxes(showscale=False)
    tampil(fig_tahun)
    kotak_interpretasi(interpretasi_tahunan(df_tahun_filter))

    st.divider()
    st.subheader("🕒 Timeline Interaktif Bulanan")

    c1, c2 = st.columns([2, 1])
    gaya = c1.radio(
        "Gaya grafik", ["Garis", "Area", "Batang"], horizontal=True
    )
    ma = c2.slider("Rata-rata bergerak (bulan)", 1, 6, 3)

    ts = df_ts_filter.sort_values("periode").copy()
    ts["mom"] = ts["total_berita"].pct_change() * 100
    lonjakan = ts.dropna(subset=["mom"])
    lonjakan = lonjakan[lonjakan["mom"] > 0].nlargest(3, "mom")

    fig_ts = go.Figure()
    if gaya == "Garis":
        fig_ts.add_trace(go.Scatter(
            x=ts["periode"], y=ts["total_berita"],
            mode="lines+markers", name="Jumlah berita",
            line={"color": PALET[0]}
        ))
    elif gaya == "Area":
        fig_ts.add_trace(go.Scatter(
            x=ts["periode"], y=ts["total_berita"],
            mode="lines", fill="tozeroy", name="Jumlah berita",
            line={"color": PALET[0]}
        ))
    else:
        fig_ts.add_trace(go.Bar(
            x=ts["periode"], y=ts["total_berita"],
            name="Jumlah berita", marker_color=PALET[0]
        ))

    if ma > 1:
        fig_ts.add_trace(go.Scatter(
            x=ts["periode"],
            y=ts["total_berita"].rolling(ma, min_periods=1).mean(),
            mode="lines", name=f"Rata-rata {ma} bulan",
            line={"color": PALET[2], "width": 3, "dash": "dash"}
        ))

    if not lonjakan.empty:
        fig_ts.add_trace(go.Scatter(
            x=lonjakan["periode"], y=lonjakan["total_berita"],
            mode="markers", name="Lonjakan terbesar",
            marker={
                "symbol": "star", "size": 16, "color": "gold",
                "line": {"width": 1, "color": "black"}
            },
            customdata=lonjakan["mom"],
            hovertemplate="%{x|%b %Y}<br>%{y:,} berita<br>"
                          "Naik %{customdata:.0f}%<extra></extra>"
        ))

    fig_ts.update_xaxes(
        rangeslider_visible=True,
        rangeselector={
            "buttons": [
                {"count": 6, "label": "6 bln", "step": "month",
                 "stepmode": "backward"},
                {"count": 1, "label": "1 thn", "step": "year",
                 "stepmode": "backward"},
                {"step": "all", "label": "Semua"}
            ]
        }
    )
    fig_ts.update_layout(
        hovermode="x unified", yaxis_title="Jumlah Berita"
    )
    tampil(fig_ts, 520)
    kotak_interpretasi(interpretasi_timeline(ts, lonjakan))

    st.divider()
    st.subheader("📅 Perbandingan Antar Tahun (Tumpang Tindih)")

    mode_bulan = st.radio(
        "Mode", ["Per bulan", "Kumulatif"], horizontal=True
    )

    df_line = df_bulanan_filter.sort_values(["tahun", "bulan"]).copy()
    if mode_bulan == "Kumulatif":
        df_line["total_berita"] = df_line.groupby("tahun")[
            "total_berita"
        ].cumsum()
    df_line["tahun"] = df_line["tahun"].astype(str)

    fig_bulanan = px.line(
        df_line,
        x="bulan",
        y="total_berita",
        color="tahun",
        markers=True,
        color_discrete_sequence=PALET,
        labels={
            "bulan": "Bulan",
            "total_berita": "Jumlah Berita" if mode_bulan == "Per bulan"
            else "Berita Kumulatif",
            "tahun": "Tahun"
        }
    )
    fig_bulanan.update_xaxes(
        tickmode="array",
        tickvals=list(range(1, 13)),
        ticktext=NAMA_BULAN
    )
    fig_bulanan.update_layout(hovermode="x unified")
    tampil(fig_bulanan)
    if mode_bulan == "Per bulan":
        kotak_interpretasi(interpretasi_bulanan(df_bulanan_filter))
    else:
        kotak_interpretasi(
            interpretasi_kumulatif(
                df_bulanan_filter.assign(
                    total_berita=df_bulanan_filter.sort_values(
                        ["tahun", "bulan"]
                    ).groupby("tahun")["total_berita"].cumsum()
                )
            )
        )

    st.divider()
    st.subheader("🔥 Heatmap Intensitas Tahun × Bulan")

    pivot = df_bulanan_filter.pivot_table(
        index="tahun", columns="bulan",
        values="total_berita", aggfunc="sum"
    ).reindex(columns=range(1, 13))

    fig_heat = px.imshow(
        pivot,
        x=NAMA_BULAN,
        y=[str(t) for t in pivot.index],
        text_auto=True,
        aspect="auto",
        color_continuous_scale=SKALA,
        labels={"x": "Bulan", "y": "Tahun", "color": "Jumlah Berita"}
    )
    tampil(fig_heat)
    kotak_interpretasi(interpretasi_heatmap(pivot))

    st.subheader("🗓️ Pola Musiman: Rata-rata Berita per Bulan")

    musiman = (
        df_bulanan_filter
        .groupby("bulan", as_index=False)["total_berita"].mean()
    )
    musiman["nama_bulan"] = musiman["bulan"].apply(lambda b: NAMA_BULAN[b - 1])

    fig_musiman = px.bar(
        musiman,
        x="nama_bulan",
        y="total_berita",
        color="total_berita",
        color_continuous_scale=SKALA,
        labels={
            "nama_bulan": "Bulan",
            "total_berita": "Rata-rata Jumlah Berita"
        }
    )
    fig_musiman.update_coloraxes(showscale=False)
    tampil(fig_musiman)
    kotak_interpretasi(interpretasi_musiman(musiman))

    st.download_button(
        "⬇️ Download data bulanan (CSV)",
        data=df_bulanan_filter.sort_values(["tahun", "bulan"])
        .to_csv(index=False).encode("utf-8"),
        file_name="berita_bulanan.csv",
        mime="text/csv"
    )

# =========================
# TAB 3: BANDINGKAN TAHUN
# =========================
with tab_banding:
    st.subheader("⚖️ Bandingkan Dua Tahun")

    if len(tahun_tersedia) < 2:
        st.info("Butuh minimal dua tahun data untuk perbandingan.")
    else:
        b1, b2 = st.columns(2)
        ta = b1.selectbox(
            "Tahun A (pembanding)", tahun_tersedia,
            index=len(tahun_tersedia) - 2
        )
        tb = b2.selectbox(
            "Tahun B (target)", tahun_tersedia,
            index=len(tahun_tersedia) - 1
        )

        if ta == tb:
            st.warning("Pilih dua tahun yang berbeda.")
        else:
            pv = df_bulanan.pivot_table(
                index="bulan", columns="tahun",
                values="total_berita", aggfunc="sum"
            ).reindex(range(1, 13))

            cmp = pd.DataFrame({
                "bulan": range(1, 13),
                "A": pv[ta].values if ta in pv.columns else None,
                "B": pv[tb].values if tb in pv.columns else None
            })
            cmp["selisih"] = cmp["B"] - cmp["A"]
            cmp["persen"] = (cmp["B"] / cmp["A"] - 1) * 100
            cmp["nama_bulan"] = NAMA_BULAN

            ok = cmp.dropna(subset=["A", "B"])
            sa, sb = ok["A"].sum(), ok["B"].sum()

            m1, m2, m3 = st.columns(3)
            m1.metric(f"Total {ta}", angka(sa))
            m2.metric(f"Total {tb}", angka(sb))
            m3.metric(
                "Perubahan",
                f"{(sb / sa - 1) * 100:+.1f}%" if sa > 0 else "-",
                f"{angka(sb - sa)} berita",
                delta_color="off"
            )
            st.caption(
                f"Total dihitung hanya dari {len(ok)} bulan yang tersedia "
                "di kedua tahun agar perbandingannya adil."
            )

            fig_cmp = go.Figure()
            fig_cmp.add_trace(go.Bar(
                x=cmp["nama_bulan"], y=cmp["A"],
                name=str(ta), marker_color=PALET[0]
            ))
            fig_cmp.add_trace(go.Bar(
                x=cmp["nama_bulan"], y=cmp["B"],
                name=str(tb), marker_color=PALET[1]
            ))
            fig_cmp.update_layout(barmode="group", hovermode="x unified")
            fig_cmp.update_yaxes(title_text="Jumlah Berita")
            tampil(fig_cmp)

            warna = [
                "#e4572e" if v > 0 else "#3a86ff"
                for v in ok["selisih"]
            ]
            fig_sel = go.Figure(go.Bar(
                x=ok["nama_bulan"], y=ok["selisih"],
                marker_color=warna,
                text=ok["selisih"].apply(lambda v: f"{v:+,.0f}"),
                textposition="outside"
            ))
            fig_sel.update_layout(
                title=f"Selisih per bulan ({tb} − {ta})",
                yaxis_title="Selisih Berita"
            )
            tampil(fig_sel)
            st.caption("Merah = naik dibanding tahun A, biru = turun.")

            kotak_interpretasi(interpretasi_banding(cmp, ta, tb))

            with st.expander("Lihat tabel perbandingan"):
                tabel = cmp[["nama_bulan", "A", "B", "selisih", "persen"]]
                tabel = tabel.rename(columns={
                    "nama_bulan": "Bulan", "A": str(ta), "B": str(tb),
                    "selisih": "Selisih", "persen": "Perubahan (%)"
                })
                st.dataframe(
                    tabel.round(1),
                    use_container_width=True,
                    hide_index=True
                )

# =========================
# TAB 4: KATEGORI
# =========================
with tab_kategori:
    st.subheader("🚨 Pemberitaan Berdasarkan Kategori")

    tampilan_kat = st.radio(
        "Tampilan", ["Batang + Donut", "Treemap"], horizontal=True
    )

    if tampilan_kat == "Batang + Donut":
        kol_a, kol_b = st.columns(2)
        with kol_a:
            fig_kat_bar = px.bar(
                df_kategori.sort_values("total_berita"),
                x="total_berita",
                y="kategori_kriminalitas",
                orientation="h",
                text="total_berita",
                color="total_berita",
                color_continuous_scale=SKALA,
                labels={
                    "kategori_kriminalitas": "Kategori",
                    "total_berita": "Jumlah Berita"
                }
            )
            fig_kat_bar.update_coloraxes(showscale=False)
            tampil(fig_kat_bar)
        with kol_b:
            fig_kategori = px.pie(
                df_kategori,
                names="kategori_kriminalitas",
                values="total_berita",
                hole=0.45,
                color_discrete_sequence=PALET
            )
            fig_kategori.update_traces(
                textposition="inside", textinfo="percent"
            )
            tampil(fig_kategori)
    else:
        fig_kat_tree = px.treemap(
            df_kategori,
            path=["kategori_kriminalitas"],
            values="total_berita",
            color="total_berita",
            color_continuous_scale=SKALA
        )
        tampil(fig_kat_tree, 480)

    kotak_interpretasi(interpretasi_kategori(df_kategori))

    df_kat_tabel = df_kategori.sort_values(
        "total_berita", ascending=False
    ).copy()
    df_kat_tabel["persentase"] = (
        df_kat_tabel["total_berita"] / df_kat_tabel["total_berita"].sum() * 100
    ).round(2)

    with st.expander("Lihat tabel kategori dengan persentase"):
        tabel_progres(df_kat_tabel)

# =========================
# TAB 5: WILAYAH & PETA
# =========================
with tab_wilayah:
    st.subheader("🗺️ Peta Sebaran Pemberitaan per Provinsi")

    df_peta = df_lokasi.copy()
    df_peta["provinsi_baku"] = df_peta["provinsi"].apply(cocokkan_provinsi)

    tidak_cocok = df_peta[df_peta["provinsi_baku"].isna()]
    df_peta = df_peta.dropna(subset=["provinsi_baku"])
    df_peta = df_peta.groupby(
        "provinsi_baku", as_index=False
    )["total_berita"].sum()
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
        p1, p2, p3, p4 = st.columns(4)
        gaya_peta = p1.selectbox(
            "Gaya peta",
            ["carto-darkmatter", "carto-positron", "open-street-map"]
        )
        n_peta = p2.slider(
            "Jumlah provinsi di peta", 3, len(df_peta), len(df_peta)
        )
        label_peta = p3.checkbox("Tampilkan nama provinsi", False)
        sorot = p4.selectbox(
            "Sorot provinsi",
            ["(Semua Indonesia)"]
            + sorted(df_peta["provinsi_baku"].tolist())
        )

        df_peta_tampil = df_peta.nlargest(n_peta, "total_berita")
        if sorot != "(Semua Indonesia)":
            lat0, lon0 = KOORDINAT_PROVINSI[sorot]
            pusat, zoom = {"lat": lat0, "lon": lon0}, 5.3
        else:
            pusat, zoom = {"lat": -2.5, "lon": 118}, 3.3

        kolom_peta, kolom_rank = st.columns([3, 1])
        with kolom_peta:
            st.plotly_chart(
                buat_peta(df_peta_tampil, gaya_peta, label_peta, pusat, zoom),
                use_container_width=True
            )
        with kolom_rank:
            st.markdown("**🏅 Peringkat Provinsi**")
            rank = df_peta.sort_values(
                "total_berita", ascending=False
            )[["provinsi_baku", "total_berita"]].rename(
                columns={"provinsi_baku": "Provinsi"}
            )
            tabel_progres(rank.head(15))

        urut_peta = df_peta.sort_values("total_berita", ascending=False)
        total_peta = urut_peta["total_berita"].sum()
        daftar_top3 = ", ".join(
            f"**{r.provinsi_baku}** ({r.total_berita / total_peta:.1%})"
            for r in urut_peta.head(3).itertuples()
        )
        sepi = int(len(KOORDINAT_PROVINSI) - len(df_peta))
        teks_peta = (
            f"Lingkaran terbesar dan paling pekat warnanya menunjukkan "
            f"provinsi dengan pemberitaan terbanyak: {daftar_top3}. "
        )
        if sepi > 0:
            teks_peta += (
                f"Ada {sepi} provinsi yang tidak muncul di data sama sekali."
            )
        kotak_interpretasi(teks_peta)

        # Kartu detail provinsi
        if sorot != "(Semua Indonesia)":
            baris = urut_peta[urut_peta["provinsi_baku"] == sorot].iloc[0]
            peringkat = int(
                urut_peta.reset_index(drop=True)
                .index[urut_peta.reset_index(drop=True)["provinsi_baku"] == sorot][0]
            ) + 1
            with st.container(border=True):
                st.markdown(f"### 🔎 Detail: {sorot}")
                d1, d2, d3 = st.columns(3)
                d1.metric("Jumlah Berita", angka(baris["total_berita"]))
                d2.metric("Peringkat", f"#{peringkat} dari {len(urut_peta)}")
                d3.metric(
                    "Porsi Nasional",
                    f"{baris['total_berita'] / total_peta:.1%}"
                )
                kab_prov = df_kabupaten[
                    df_kabupaten["provinsi_baku"] == sorot
                ].nlargest(5, "total_berita")
                if kab_prov.empty:
                    st.caption("Data kabupaten/kota provinsi ini tidak tersedia.")
                else:
                    fig_det = px.bar(
                        kab_prov.sort_values("total_berita"),
                        x="total_berita",
                        y="kabupaten_kota",
                        orientation="h",
                        text="total_berita",
                        color_discrete_sequence=[PALET[0]],
                        labels={
                            "kabupaten_kota": "Kabupaten/Kota",
                            "total_berita": "Jumlah Berita"
                        }
                    )
                    fig_det.update_layout(
                        title="5 kabupaten/kota teratas", height=300
                    )
                    tampil(fig_det)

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
        color="total_berita",
        color_continuous_scale=SKALA,
        labels={"provinsi": "Provinsi", "total_berita": "Jumlah Berita"}
    )
    fig_provinsi.update_coloraxes(showscale=False)
    tampil(fig_provinsi)
    kotak_interpretasi(interpretasi_provinsi(df_lokasi, top_n_provinsi))

    st.markdown("#### Konsentrasi Pemberitaan Provinsi (Pareto)")
    tampil(grafik_pareto(df_lokasi, "provinsi"))
    kotak_interpretasi(
        interpretasi_pareto(df_lokasi, "provinsi", len(df_lokasi))
    )

    st.divider()
    st.subheader("🏙️ Pemberitaan Berdasarkan Kabupaten/Kota")

    pilih_provinsi = st.selectbox(
        "Pilih Provinsi",
        ["Semua Provinsi"]
        + sorted(df_kabupaten["provinsi"].dropna().unique().tolist())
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

    top_kabupaten = data_kabupaten.nlargest(top_n_kabupaten, "total_berita")

    hover_cols = (
        ["kode_wilayah"] if "kode_wilayah" in top_kabupaten.columns else []
    )

    fig_kabupaten = px.bar(
        top_kabupaten.sort_values("total_berita"),
        x="total_berita",
        y="kabupaten_kota",
        orientation="h",
        color="provinsi",
        color_discrete_sequence=PALET,
        hover_data=hover_cols,
        labels={
            "kabupaten_kota": "Kabupaten/Kota",
            "total_berita": "Jumlah Berita",
            "provinsi": "Provinsi"
        }
    )
    tampil(fig_kabupaten)
    kotak_interpretasi(interpretasi_kabupaten(data_kabupaten, pilih_provinsi))

    st.markdown("#### Proporsi Provinsi → Kabupaten/Kota")

    jenis_hirarki = st.radio(
        "Bentuk visual", ["Treemap", "Sunburst"], horizontal=True
    )
    df_tree = df_kabupaten[df_kabupaten["total_berita"] > 0].nlargest(
        100, "total_berita"
    )
    if jenis_hirarki == "Treemap":
        fig_tree = px.treemap(
            df_tree,
            path=["provinsi", "kabupaten_kota"],
            values="total_berita",
            color="total_berita",
            color_continuous_scale=SKALA
        )
    else:
        fig_tree = px.sunburst(
            df_tree,
            path=["provinsi", "kabupaten_kota"],
            values="total_berita",
            color="total_berita",
            color_continuous_scale=SKALA
        )
    tampil(fig_tree, 560)
    st.caption(
        "Menampilkan 100 kabupaten/kota dengan berita terbanyak. "
        "Klik sebuah blok untuk zoom ke dalamnya."
    )

    st.markdown("#### 🔍 Cari Kabupaten/Kota")
    kata = st.text_input("Ketik nama kabupaten/kota", "")
    tabel_kab = data_kabupaten.sort_values("total_berita", ascending=False)
    if kata.strip():
        tabel_kab = tabel_kab[
            tabel_kab["kabupaten_kota"].astype(str).str.contains(
                kata.strip(), case=False, na=False
            )
        ]
    tabel_progres(tabel_kab.drop(columns=["provinsi_baku"], errors="ignore"))

    st.download_button(
        "⬇️ Download data kabupaten/kota (CSV)",
        data=tabel_kab.drop(columns=["provinsi_baku"], errors="ignore")
        .to_csv(index=False).encode("utf-8"),
        file_name="berita_kabupaten_kota.csv",
        mime="text/csv"
    )

# =========================
# TAB 6: MEDIA
# =========================
with tab_media:
    st.subheader("📰 Media dengan Pemberitaan Terbanyak")

    top_n_media = st.slider("Jumlah media yang ditampilkan", 5, 30, 10)
    top_media = df_media.nlargest(top_n_media, "total_berita")

    m_a, m_b = st.columns([2, 1])
    with m_a:
        fig_media = px.bar(
            top_media.sort_values("total_berita"),
            x="total_berita",
            y="media",
            orientation="h",
            color="total_berita",
            color_continuous_scale=SKALA,
            labels={"media": "Media", "total_berita": "Jumlah Berita"}
        )
        fig_media.update_coloraxes(showscale=False)
        tampil(fig_media)
    with m_b:
        lainnya = df_media["total_berita"].sum() - top_media["total_berita"].sum()
        df_donut = pd.concat([
            top_media[["media", "total_berita"]],
            pd.DataFrame({"media": ["Media lainnya"], "total_berita": [lainnya]})
        ])
        fig_donut = px.pie(
            df_donut, names="media", values="total_berita",
            hole=0.5, color_discrete_sequence=PALET
        )
        fig_donut.update_traces(textinfo="percent")
        fig_donut.update_layout(showlegend=False, title="Porsi media teratas")
        tampil(fig_donut)

    kotak_interpretasi(interpretasi_media(df_media))

    st.markdown("#### Konsentrasi Media (Pareto)")
    tampil(grafik_pareto(df_media, "media"))
    kotak_interpretasi(
        interpretasi_pareto(df_media, "media", angka(len(df_media)))
    )

    st.markdown("#### 🔍 Cari Media")
    kata_media = st.text_input("Ketik nama media", "")
    tabel_media = df_media.sort_values("total_berita", ascending=False)
    if kata_media.strip():
        tabel_media = tabel_media[
            tabel_media["media"].astype(str).str.contains(
                kata_media.strip(), case=False, na=False
            )
        ]
    tabel_progres(tabel_media.head(200))
    st.caption("Tabel menampilkan maksimal 200 baris teratas hasil pencarian.")

st.divider()

st.caption(
    "Sumber: Dataset berita kriminalitas lokal Indonesia 2022–2026. "
    "Jumlah berita menunjukkan intensitas pemberitaan, bukan jumlah "
    "kejadian kriminalitas sebenarnya."
)
