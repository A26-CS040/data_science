from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# GOLDTRACK - DASHBOARD TOKO EMAS CAHAYA ALAM
# ============================================================

st.set_page_config(
    page_title="GoldTrack | Toko Emas Cahaya Alam",
    page_icon="💛",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# 1. KONFIGURASI DIREKTORI DATASET
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

def cari_file(nama):
    for lokasi in (
        BASE_DIR / "data" / nama,
        BASE_DIR / nama,
        Path("data") / nama,
        Path(nama)
    ):
        if lokasi.exists():
            return str(lokasi)

    return None


FILES = {
    "transaksi": cari_file("transaksi_bersih.csv"),
    "prediksi": cari_file("prediksi_7_hari.csv"),
    "agregat": cari_file("harian_agregat.csv"),
    "train": cari_file("fitur_harian_train.csv"),
    "test": cari_file("fitur_harian_test.csv"),
}

# Mencari file Excel transaksi mentah
excel_candidates = [
    BASE_DIR / "data",
    BASE_DIR,
    Path("data"),
    Path(".")
]

FILES["mentah"] = None

for folder in excel_candidates:
    if folder.exists():
        hasil = list(folder.glob("dummy_transaksi_toko_emas_*.xlsx"))
        if hasil:
            FILES["mentah"] = str(hasil[0])
            break


# ============================================================
# 2. KONFIGURASI WARNA
# ============================================================

GOLD = "#D4AF37"
COPPER = "#B87333"

PALETTE = [
    GOLD,
    COPPER,
    "#8C8577",
    "#E8C766",
    "#9C7A1E",
    "#A67C52"
]

# ============================================================
# 3. KOLOM WAJIB DATA TRANSAKSI
# ============================================================

REQUIRED_TX = [
    "tanggal",
    "nama_barang",
    "kategori_barang",
    "jenis_emas",
    "ongkos_bikin",
    "berat_emas",
    "harga_emas",
    "total_harga_emas",
    "total_bayar"
]


# ============================================================
# 4. STYLING DASHBOARD
# ============================================================

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
}

[data-testid="stSidebar"] {
    background-color: #171a21;
}

.main-title {
    font-size: 2.2rem;
    font-weight: 750;
    margin-bottom: 0;
}

.gold-text {
    color: #D4AF37;
}

.subtitle {
    color: #a8a8a8;
    margin-top: .15rem;
    margin-bottom: 1.2rem;
}

div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #1b2029, #242832);
    border: 1px solid #343944;
    padding: 15px 17px;
    border-radius: 13px;
}

div[data-testid="stMetricLabel"] p {
    color: #c4c7ce;
}

.section-note {
    color: #a8a8a8;
    font-size: .88rem;
}

div[data-testid="stTabs"] button {
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# 5. FUNGSI BANTU
# ============================================================

def rupiah(value, compact=False):
    if pd.isna(value):
        return "—"

    value = float(value)

    if compact:
        if abs(value) >= 1e9:
            hasil = f"{value/1e9:,.2f} M"
            return "Rp" + hasil.replace(",", "X").replace(".", ",").replace("X", ".")

        if abs(value) >= 1e6:
            hasil = f"{value/1e6:,.1f} jt"
            return "Rp" + hasil.replace(",", "X").replace(".", ",").replace("X", ".")

    return "Rp" + f"{value:,.0f}".replace(",", ".")


def number(value, decimals=0):
    if pd.isna(value):
        return "—"

    return (
        f"{value:,.{decimals}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def load_csv(filename):
    if filename is None:
        return None

    path = Path(filename)

    if not path.exists():
        return None

    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin1")
    except Exception as e:
        st.warning(f"Gagal membaca {path.name}: {e}")
        return None


@st.cache_data(show_spinner=False)
def load_excel(path_string):
    if path_string is None:
        return {}

    path = Path(path_string)

    if not path.exists():
        return {}

    try:
        return pd.read_excel(path, sheet_name=None)
    except Exception:
        return {}


def parse_dates(frame, col="tanggal"):
    if frame is None or col not in frame.columns:
        return frame

    result = frame.copy()
    result[col] = pd.to_datetime(result[col], errors="coerce")

    return result.dropna(subset=[col])


def to_numeric(frame, cols):
    if frame is None:
        return frame

    frame = frame.copy()

    for col in cols:
        if col in frame.columns:
            frame[col] = pd.to_numeric(
                frame[col], errors="coerce"
            )

    return frame


def style_fig(fig, height=390):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=12, t=55, b=12),
        font=dict(family="Arial", color="#e8e8e8"),
        legend_title_text="",
        hoverlabel=dict(bgcolor="#20242d")
    )

    return fig


def chart(fig, key=None):
    st.plotly_chart(
        style_fig(fig),
        use_container_width=True,
        config={"displaylogo": False},
        key=key
    )


def missing_file_message(filename):
    st.warning(
        f"File dataset belum ditemukan: {filename}"
    )


def metric_delta(now, old):
    if old is None or pd.isna(old) or old == 0:
        return None

    return f"{(now / old - 1) * 100:+.1f}% vs periode sebelumnya"


# ============================================================
# 6. MEMUAT DATASET
# ============================================================

raw_tx = load_csv(FILES["transaksi"])
forecast = load_csv(FILES["prediksi"])
daily_agg = load_csv(FILES["agregat"])
train = load_csv(FILES["train"])
test = load_csv(FILES["test"])

excel_sheets = load_excel(FILES["mentah"])


# ============================================================
# 7. SIDEBAR
# ============================================================

st.sidebar.markdown("## GoldTrack | Toko Emas Cahaya Alam")
st.sidebar.caption("Dashboard Analitik Toko Emas Cahaya Alam")
st.sidebar.divider()

with st.sidebar.expander("Perbarui data", expanded=False):

    uploaded_tx = st.file_uploader(
        "Transaksi bersih (CSV)",
        type="csv"
    )

    uploaded_forecast = st.file_uploader(
        "Prediksi 7 hari (CSV)",
        type="csv"
    )

    st.caption(
        "File yang diunggah hanya berlaku selama sesi aplikasi aktif."
    )

if uploaded_tx is not None:
    raw_tx = pd.read_csv(uploaded_tx)

if uploaded_forecast is not None:
    forecast = pd.read_csv(uploaded_forecast)


# ============================================================
# 8. VALIDASI DATA TRANSAKSI
# ============================================================

st.markdown("""
<div style="display:flex; align-items:center; gap:12px;">
    <h1 style="
        color:#D4AF37;
        font-size:2.5rem;
        font-weight:750;
        margin:0;
        letter-spacing:1px;
    ">
        GoldTrack | Toko Emas Cahaya Alam
    </h1>
</div>
<p style="
    color:#A8A8A8;
    font-size:1rem;
    margin-top:8px;
">
    Dashboard Analitik Toko Emas Cahaya Alam
</p>
""", unsafe_allow_html=True)

st.caption(
    "Data bersifat sintetis (dummy), bukan data operasional nyata toko."
)

if raw_tx is None:
    missing_file_message("transaksi_bersih.csv")
    st.stop()

missing = [
    col for col in REQUIRED_TX
    if col not in raw_tx.columns
]

if missing:
    st.error(
        "Kolom wajib tidak ditemukan: " + ", ".join(missing)
    )
    st.stop()


# ============================================================
# 9. PEMBERSIHAN DATA TRANSAKSI
# ============================================================

tx = raw_tx.copy()

tx["tanggal"] = pd.to_datetime(
    tx["tanggal"], errors="coerce"
)

numeric_tx = [
    "ongkos_bikin",
    "berat_emas",
    "harga_emas",
    "total_harga_emas",
    "total_bayar"
]

tx = to_numeric(tx, numeric_tx)

before = len(tx)

tx = tx.dropna(
    subset=["tanggal", "total_bayar", "berat_emas"]
).copy()

tx["tanggal"] = tx["tanggal"].dt.normalize()

tx["kategori_barang"] = (
    tx["kategori_barang"]
    .fillna("Tidak diketahui")
    .astype(str)
)

tx["jenis_emas"] = (
    tx["jenis_emas"]
    .fillna("Tidak diketahui")
    .astype(str)
)

tx["nama_barang"] = (
    tx["nama_barang"]
    .fillna("Tidak diketahui")
    .astype(str)
)

tx = tx.sort_values("tanggal")

if tx.empty:
    st.error("Tidak terdapat transaksi yang valid.")
    st.stop()


# ============================================================
# 10. NORMALISASI DATASET PENDUKUNG
# ============================================================

forecast = parse_dates(forecast)
daily_agg = parse_dates(daily_agg)
train = parse_dates(train)
test = parse_dates(test)

forecast = to_numeric(
    forecast,
    ["total_pendapatan", "jumlah_transaksi", "total_berat"]
)

daily_agg = to_numeric(
    daily_agg,
    ["jumlah_transaksi", "total_pendapatan",
     "total_berat", "harga_emas", "total_ongkos"]
)

train = to_numeric(
    train,
    ["jumlah_transaksi", "total_pendapatan",
     "total_berat", "harga_emas"]
)

test = to_numeric(
    test,
    ["jumlah_transaksi", "total_pendapatan",
     "total_berat", "harga_emas"]
)


# ============================================================
# 11. FILTER DATA
# ============================================================

st.sidebar.markdown("### Filter Analisis")

min_date = tx["tanggal"].min().date()
max_date = tx["tanggal"].max().date()

date_range = st.sidebar.date_input(
    "Periode transaksi",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

categories = sorted(
    tx["kategori_barang"].unique().tolist()
)

types = sorted(
    tx["jenis_emas"].unique().tolist()
)

selected_categories = st.sidebar.multiselect(
    "Kategori barang",
    categories,
    default=categories
)

selected_types = st.sidebar.multiselect(
    "Jenis emas",
    types,
    default=types
)

granularity = st.sidebar.selectbox(
    "Agregasi grafik",
    ["Harian", "Mingguan", "Bulanan"],
    index=2
)

st.sidebar.caption(
    "Filter memengaruhi analisis transaksi. "
    "Prediksi ditampilkan sesuai file prediksi."
)

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Pilih tanggal awal dan akhir.")
    st.stop()

if not selected_categories or not selected_types:
    st.warning(
        "Pilih minimal satu kategori dan satu jenis emas."
    )
    st.stop()

start = pd.Timestamp(date_range[0])
end = pd.Timestamp(date_range[1])

filtered_base = tx[
    tx["kategori_barang"].isin(selected_categories)
    & tx["jenis_emas"].isin(selected_types)
]

current = filtered_base[
    filtered_base["tanggal"].between(start, end)
].copy()

if current.empty:
    st.warning(
        "Tidak ada transaksi pada kombinasi filter dan periode yang dipilih."
    )
    st.stop()

days = max((end - start).days + 1, 1)

previous = filtered_base[
    filtered_base["tanggal"].between(
        start - pd.Timedelta(days=days),
        start - pd.Timedelta(days=1)
    )
]


# ============================================================
# 12. AGREGASI DATA HARIAN
# ============================================================

daily = (
    current.groupby("tanggal")
    .agg(
        transaksi=("total_bayar", "size"),
        pendapatan=("total_bayar", "sum"),
        berat=("berat_emas", "sum"),
        harga_emas=("harga_emas", "mean")
    )
    .reindex(pd.date_range(start, end, freq="D"))
)

daily.index.name = "tanggal"

daily[["transaksi", "pendapatan", "berat"]] = (
    daily[["transaksi", "pendapatan", "berat"]]
    .fillna(0)
)

daily = daily.reset_index()


def make_aggregate(data, mode):

    d = data.copy()

    if mode == "Harian":
        d["periode"] = d["tanggal"]

    elif mode == "Mingguan":
        d["periode"] = (
            d["tanggal"].dt.to_period("W").dt.start_time
        )

    else:
        d["periode"] = (
            d["tanggal"].dt.to_period("M").dt.start_time
        )

    return (
        d.groupby("periode", as_index=False)
        .agg(
            transaksi=("transaksi", "sum"),
            pendapatan=("pendapatan", "sum"),
            berat=("berat", "sum"),
            harga_emas=("harga_emas", "mean")
        )
    )


agg = make_aggregate(daily, granularity)


# ============================================================
# 13. PERHITUNGAN KPI
# ============================================================

total_revenue = current["total_bayar"].sum()
total_transactions = len(current)
total_weight = current["berat_emas"].sum()
average_transaction = current["total_bayar"].mean()

previous_revenue = (
    previous["total_bayar"].sum()
    if not previous.empty else None
)

previous_count = (
    len(previous) if not previous.empty else None
)

previous_weight = (
    previous["berat_emas"].sum()
    if not previous.empty else None
)


# ============================================================
# 14. HEADER DAN INFORMASI
# ============================================================

st.caption(
    f"Periode data: {tx['tanggal'].min():%d %b %Y} "
    f"– {tx['tanggal'].max():%d %b %Y} | "
    f"Menampilkan {len(current):,} transaksi terfilter"
    .replace(",", ".")
)

if len(tx) < before:
    st.warning(
        f"{before-len(tx)} baris transaksi tidak digunakan "
        "karena tanggal atau nilai transaksi tidak valid."
    )


# ============================================================
# 15. KPI DASHBOARD
# ============================================================

k1, k2, k3, k4 = st.columns(4)

k1.metric(
    "Total Pendapatan",
    rupiah(total_revenue, True),
    metric_delta(total_revenue, previous_revenue)
)

k2.metric(
    "Jumlah Transaksi",
    number(total_transactions),
    metric_delta(total_transactions, previous_count)
)

k3.metric(
    "Berat Emas Terjual",
    f"{number(total_weight, 2)} gram",
    metric_delta(total_weight, previous_weight)
)

k4.metric(
    "Rata-rata Transaksi",
    rupiah(average_transaction, True)
)

st.write("")


# ============================================================
# 16. NAVIGASI DASHBOARD
# ============================================================

tabs = st.tabs([
    "Ringkasan",
    "Pola Penjualan",
    "Produk",
    "Harga Emas",
    "Prediksi",
    "Data"
])


# ============================================================
# TAB 1 - RINGKASAN
# ============================================================

with tabs[0]:

    left, right = st.columns([1.65, 1])

    with left:

        st.subheader(
            f"Tren Pendapatan {granularity}"
        )

        fig = px.area(
            agg,
            x="periode",
            y="pendapatan",
            markers=True,
            color_discrete_sequence=[GOLD]
        )

        fig.update_traces(
            line_width=2,
            fillcolor="rgba(212,175,55,0.16)"
        )

        fig.update_layout(
            yaxis_title="Pendapatan (Rp)",
            xaxis_title=None
        )

        chart(fig, "overview_revenue")

    with right:

        st.subheader("Komposisi Jenis Emas")

        mix = (
            current.groupby("jenis_emas", as_index=False)
            ["total_bayar"].sum()
        )

        fig = px.pie(
            mix,
            names="jenis_emas",
            values="total_bayar",
            hole=.62,
            color_discrete_sequence=PALETTE
        )

        fig.update_layout(
            legend=dict(orientation="h", y=-.15)
        )

        chart(fig, "overview_mix")

    c1, c2 = st.columns(2)

    with c1:

        st.subheader("Distribusi Nilai Transaksi")

        fig = px.histogram(
            current,
            x="total_bayar",
            nbins=35,
            color_discrete_sequence=[COPPER]
        )

        fig.update_layout(
            xaxis_title="Nilai transaksi (Rp)",
            yaxis_title="Frekuensi"
        )

        chart(fig, "overview_hist")

    with c2:

        st.subheader("Ringkasan Periode")

        st.metric(
            "Median Transaksi",
            rupiah(current["total_bayar"].median())
        )

        st.metric(
            "Transaksi Tertinggi",
            rupiah(current["total_bayar"].max())
        )

        st.metric(
            "Transaksi Terendah",
            rupiah(current["total_bayar"].min())
        )

        st.metric(
            "Rata-rata Transaksi per Hari",
            number(total_transactions / days, 1)
        )

    peak = agg.loc[agg["pendapatan"].idxmax()]
    low = agg.loc[agg["pendapatan"].idxmin()]

    st.info(
        f"**Insight:** Pendapatan tertinggi terjadi pada "
        f"{pd.Timestamp(peak['periode']):%d %b %Y} "
        f"({rupiah(peak['pendapatan'])}), sedangkan terendah pada "
        f"{pd.Timestamp(low['periode']):%d %b %Y} "
        f"({rupiah(low['pendapatan'])})."
    )


# ============================================================
# TAB 2 - POLA PENJUALAN
# ============================================================

with tabs[1]:

    st.subheader("Pola Penjualan Berdasarkan Waktu")

    month_data = daily.assign(
        tahun=daily["tanggal"].dt.year,
        bulan=daily["tanggal"].dt.month
    )

    month_data = (
        month_data.groupby(
            ["tahun", "bulan"], as_index=False
        )
        .agg(
            pendapatan_harian=("pendapatan", "mean"),
            transaksi_harian=("transaksi", "mean")
        )
    )

    month_names = [
        "Jan", "Feb", "Mar", "Apr",
        "Mei", "Jun", "Jul", "Agu",
        "Sep", "Okt", "Nov", "Des"
    ]

    month_data["nama_bulan"] = (
        month_data["bulan"]
        .map(dict(enumerate(month_names, 1)))
    )

    fig = px.line(
        month_data,
        x="nama_bulan",
        y="pendapatan_harian",
        color="tahun",
        markers=True,
        category_orders={"nama_bulan": month_names},
        color_discrete_sequence=PALETTE
    )

    fig.update_layout(
        xaxis_title=None,
        yaxis_title="Rata-rata pendapatan harian (Rp)"
    )

    chart(fig, "monthly_pattern")

    weekday_names = [
        "Senin", "Selasa", "Rabu",
        "Kamis", "Jumat", "Sabtu", "Minggu"
    ]

    weekday = (
        daily.assign(hari=daily["tanggal"].dt.dayofweek)
        .groupby("hari", as_index=False)
        .agg(
            transaksi=("transaksi", "mean"),
            pendapatan=("pendapatan", "mean")
        )
    )

    weekday["nama_hari"] = (
        weekday["hari"].map(dict(enumerate(weekday_names)))
    )

    a, b = st.columns(2)

    with a:

        fig = px.bar(
            weekday,
            x="nama_hari",
            y="transaksi",
            color_discrete_sequence=[GOLD]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Rata-rata transaksi per hari"
        )

        chart(fig, "weekday_tx")

    with b:

        fig = px.bar(
            weekday,
            x="nama_hari",
            y="pendapatan",
            color_discrete_sequence=[COPPER]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Rata-rata pendapatan per hari (Rp)"
        )

        chart(fig, "weekday_rev")

    best_day = weekday.loc[
        weekday["pendapatan"].idxmax(),
        "nama_hari"
    ]

    st.info(
        f"**Insight:** Rata-rata pendapatan harian tertinggi "
        f"terjadi pada hari **{best_day}**."
    )


# ============================================================
# TAB 3 - ANALISIS PRODUK
# ============================================================

with tabs[2]:

    st.subheader("Kontribusi Kategori Barang")

    category_summary = (
        current.groupby("kategori_barang", as_index=False)
        .agg(
            pendapatan=("total_bayar", "sum"),
            transaksi=("total_bayar", "size"),
            berat=("berat_emas", "sum")
        )
        .sort_values("pendapatan", ascending=False)
    )

    a, b = st.columns([1.3, 1])

    with a:

        fig = px.bar(
            category_summary,
            x="kategori_barang",
            y="pendapatan",
            color_discrete_sequence=[GOLD],
            text_auto=".2s"
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Pendapatan (Rp)"
        )

        chart(fig, "category_revenue")

    with b:

        fig = px.pie(
            category_summary,
            names="kategori_barang",
            values="transaksi",
            hole=.55,
            color_discrete_sequence=PALETTE
        )

        fig.update_layout(
            legend=dict(orientation="h", y=-.15)
        )

        chart(fig, "category_mix")

    st.subheader("10 Produk dengan Transaksi Terbanyak")

    products = (
        current.groupby("nama_barang", as_index=False)
        .agg(
            transaksi=("total_bayar", "size"),
            pendapatan=("total_bayar", "sum"),
            berat=("berat_emas", "sum")
        )
        .sort_values("transaksi", ascending=False)
        .head(10)
    )

    fig = px.bar(
        products.sort_values("transaksi"),
        x="transaksi",
        y="nama_barang",
        orientation="h",
        color_discrete_sequence=[COPPER]
    )

    fig.update_layout(
        xaxis_title="Jumlah transaksi",
        yaxis_title=None
    )

    chart(fig, "top_products")

    st.dataframe(
        category_summary,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Perbandingan Barang Lama dan Barang Baru")

    type_summary = (
        current.groupby("jenis_emas", as_index=False)
        .agg(
            transaksi=("total_bayar", "size"),
            pendapatan=("total_bayar", "sum"),
            total_ongkos=("ongkos_bikin", "sum"),
            berat=("berat_emas", "sum")
        )
    )

    if not type_summary.empty:
        type_summary["kontribusi_pendapatan_%"] = (
            type_summary["pendapatan"]
            / type_summary["pendapatan"].sum() * 100
        )

    st.dataframe(
        type_summary,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# TAB 4 - HARGA EMAS
# ============================================================

with tabs[3]:

    st.subheader("Pergerakan Harga Emas dan Aktivitas Penjualan")

    price_data = daily.dropna(subset=["harga_emas"])

    if price_data.empty:

        st.info(
            "Data harga emas tidak tersedia pada periode yang dipilih."
        )

    else:

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=price_data["tanggal"],
                y=price_data["harga_emas"],
                mode="lines",
                name="Harga emas / gram",
                line=dict(color=GOLD, width=2.5)
            )
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Harga emas per gram (Rp)"
        )

        chart(fig, "gold_price")

        a, b = st.columns(2)

        a.metric(
            "Harga Emas Rata-rata",
            rupiah(price_data["harga_emas"].mean())
        )

        change = (
            (
                price_data["harga_emas"].iloc[-1]
                / price_data["harga_emas"].iloc[0] - 1
            ) * 100
            if len(price_data) > 1 else np.nan
        )

        b.metric(
            "Perubahan Harga dalam Periode",
            f"{change:+.2f}%" if pd.notna(change) else "—"
        )

        corr = price_data[
            ["harga_emas", "pendapatan", "transaksi"]
        ].corr()

        st.subheader("Korelasi Harga Emas dengan Penjualan")

        c1, c2 = st.columns(2)

        c1.metric(
            "Korelasi dengan Pendapatan",
            number(corr.loc["harga_emas", "pendapatan"], 3)
        )

        c2.metric(
            "Korelasi dengan Jumlah Transaksi",
            number(corr.loc["harga_emas", "transaksi"], 3)
        )

        st.caption(
            "Korelasi menunjukkan hubungan statistik, "
            "bukan bukti bahwa perubahan harga menyebabkan perubahan penjualan."
        )


# ============================================================
# TAB 5 - PREDIKSI
# ============================================================

with tabs[4]:

    st.subheader("Prediksi Pendapatan 7 Hari ke Depan")

    st.caption(
        "Prediksi ditampilkan berdasarkan file prediksi_7_hari.csv."
    )

    if forecast is None:

        missing_file_message(FILES["prediksi"])

    else:

        needed = [
            "tanggal",
            "total_pendapatan",
            "jumlah_transaksi",
            "total_berat"
        ]

        absent = [
            col for col in needed
            if col not in forecast.columns
        ]

        if absent:

            st.error(
                "Kolom prediksi tidak ditemukan: "
                + ", ".join(absent)
            )

        else:

            forecast = (
                forecast.dropna(subset=["tanggal"])
                .sort_values("tanggal")
            )

            if forecast.empty:

                st.info(
                    "File prediksi tidak memiliki tanggal yang valid."
                )

            else:

                fig = px.bar(
                    forecast,
                    x="tanggal",
                    y="total_pendapatan",
                    color_discrete_sequence=[GOLD],
                    text_auto=".2s"
                )

                fig.update_layout(
                    xaxis_title=None,
                    yaxis_title="Prediksi pendapatan (Rp)"
                )

                chart(fig, "forecast_revenue")

                m1, m2, m3 = st.columns(3)

                m1.metric(
                    "Total Prediksi Pendapatan",
                    rupiah(forecast["total_pendapatan"].sum(), True)
                )

                m2.metric(
                    "Rata-rata Pendapatan / Hari",
                    rupiah(forecast["total_pendapatan"].mean(), True)
                )

                m3.metric(
                    "Prediksi Berat Emas",
                    f"{number(forecast['total_berat'].sum(), 2)} gram"
                )

                display_forecast = forecast.rename(
                    columns={
                        "tanggal": "Tanggal",
                        "total_pendapatan": "Prediksi pendapatan (Rp)",
                        "jumlah_transaksi": "Prediksi jumlah transaksi",
                        "total_berat": "Prediksi berat (gram)"
                    }
                ).copy()

                display_forecast["Tanggal"] = (
                    display_forecast["Tanggal"]
                    .dt.strftime("%d-%m-%Y")
                )

                st.dataframe(
                    display_forecast,
                    use_container_width=True,
                    hide_index=True
                )

    st.divider()

    st.subheader("Informasi Dataset Pengujian Model")

    if test is not None:

        st.caption(
            f"Dataset pengujian tersedia: {len(test):,} baris."
        )

        if "total_pendapatan" in test.columns:

            fig = px.line(
                test,
                x="tanggal",
                y="total_pendapatan",
                color_discrete_sequence=[COPPER]
            )

            fig.update_layout(
                xaxis_title=None,
                yaxis_title="Pendapatan aktual (Rp)"
            )

            chart(fig, "test_actual")

        st.info(
            "Dataset test berisi nilai aktual dan fitur model. "
            "File prediksi aktual-versus-prediksi per baris "
            "belum tersedia, sehingga MAE, RMSE, dan WAPE "
            "belum dihitung."
        )

    else:

        missing_file_message(FILES["test"])


# ============================================================
# TAB 6 - DATASET & MODEL
# ============================================================

with tabs[5]:

    st.subheader("Ringkasan Enam Dataset")

    dataset_info = []

    datasets = [
        ("Transaksi bersih", tx),
        ("Prediksi 7 hari", forecast),
        ("Agregat harian", daily_agg),
        ("Fitur train", train),
        ("Fitur test", test)
    ]

    for label, frame in datasets:

        dataset_info.append({
            "Dataset": label,
            "Jumlah baris": len(frame) if frame is not None else 0,
            "Jumlah kolom": len(frame.columns) if frame is not None else 0,
            "Status": (
                "Tersedia" if frame is not None
                else "Tidak ditemukan"
            )
        })

    raw_excel = (
        excel_sheets.get("Data Transaksi")
        if excel_sheets else None
    )

    dataset_info.append({
        "Dataset": "Transaksi mentah (Excel)",
        "Jumlah baris": len(raw_excel) if raw_excel is not None else 0,
        "Jumlah kolom": len(raw_excel.columns) if raw_excel is not None else 0,
        "Status": (
            "Tersedia" if raw_excel is not None
            else "Tidak ditemukan"
        )
    })

    st.dataframe(
        pd.DataFrame(dataset_info),
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------------------------------
    # DATA MENTAH DAN BERSIH
    # --------------------------------------------------------

    st.subheader("Pemeriksaan Data Mentah dan Data Bersih")

    if raw_excel is not None:

        raw_excel = raw_excel.copy()

        if "tanggal" in raw_excel.columns:
            raw_excel["tanggal"] = pd.to_datetime(
                raw_excel["tanggal"],
                errors="coerce"
            )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Baris Transaksi Mentah",
            number(len(raw_excel))
        )

        c2.metric(
            "Baris Transaksi Bersih",
            number(len(tx))
        )

        c3.metric(
            "Selisih Jumlah Baris",
            number(len(raw_excel) - len(tx))
        )

        st.caption(
            "Selisih jumlah baris merupakan perbandingan jumlah record, "
            "bukan otomatis berarti seluruh record yang berbeda adalah data error."
        )

        if "total_bayar" in raw_excel.columns:

            raw_total = pd.to_numeric(
                raw_excel["total_bayar"],
                errors="coerce"
            ).sum()

            clean_total = tx["total_bayar"].sum()

            c1, c2 = st.columns(2)

            c1.metric(
                "Total Nilai Transaksi Mentah",
                rupiah(raw_total, True)
            )

            c2.metric(
                "Total Nilai Transaksi Bersih",
                rupiah(clean_total, True)
            )

    else:

        missing_file_message(FILES["mentah"])

    # --------------------------------------------------------
    # INFORMASI TRAINING DAN TESTING
    # --------------------------------------------------------

    st.subheader("Informasi Fitur Model")

    if train is not None and test is not None:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Jumlah Data Train",
            number(len(train))
        )

        c2.metric(
            "Jumlah Data Test",
            number(len(test))
        )

        c3.metric(
            "Jumlah Kolom Train",
            number(len(train.columns))
        )

        st.caption(
            "Dataset train dan test menyediakan fitur harian "
            "serta target aktual total_pendapatan."
        )

        if (
            "total_pendapatan" in train.columns
            and "total_pendapatan" in test.columns
        ):

            compare = pd.DataFrame({
                "Bagian": ["Train", "Test"],
                "Rata-rata pendapatan aktual": [
                    train["total_pendapatan"].mean(),
                    test["total_pendapatan"].mean()
                ]
            })

            fig = px.bar(
                compare,
                x="Bagian",
                y="Rata-rata pendapatan aktual",
                color_discrete_sequence=[GOLD],
                text_auto=".2s"
            )

            fig.update_layout(
                xaxis_title=None,
                yaxis_title="Rata-rata pendapatan (Rp)"
            )

            chart(fig, "train_test_compare")

    else:

        st.warning(
            "Dataset train dan/atau test belum tersedia."
        )

    # --------------------------------------------------------
    # PREVIEW TRANSAKSI
    # --------------------------------------------------------

    st.subheader("Pratinjau Data Transaksi")

    st.caption(
        f"Menampilkan maksimal 1.000 dari {len(current):,} transaksi terfilter."
    )

    st.dataframe(
        current.head(1000),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "⬇️ Unduh Transaksi Terfilter (CSV)",
        data=current.to_csv(index=False).encode("utf-8-sig"),
        file_name="goldtrack_transaksi_terfilter.csv",
        mime="text/csv"
    )


# ============================================================
# 17. FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "GoldTrack | Dashboard Analitik Toko Emas Cahaya Alam"
)

st.sidebar.caption(
    "Data sintetis/dummy untuk keperluan pembelajaran dan analisis."
)
