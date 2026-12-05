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

GOLD = "#D4AF37"
COPPER = "#B87333"
PALETTE = [GOLD, COPPER, "#8C8577", "#E8C766", "#9C7A1E", "#A67C52"]

# Direktori utama aplikasi
BASE_DIR = Path(__file__).resolve().parent

# Fungsi pencarian dataset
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


# Daftar lokasi dataset
FILES = {
    "transaksi": cari_file("transaksi_bersih.csv"),
    "prediksi": cari_file("prediksi_7_hari.csv"),
    "harian": cari_file("harian_agregat.csv"),
    "train": cari_file("fitur_harian_train.csv"),
    "test": cari_file("fitur_harian_test.csv"),
}


# ============================================================
# STYLE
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
    font-size: 2.3rem;
    font-weight: 800;
    margin-bottom: 0;
}
.gold-text {
    color: #D4AF37;
}
.subtitle {
    color: #a8a8a8;
    margin-top: 5px;
    margin-bottom: 20px;
}
div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #1b2029, #242832);
    border: 1px solid #343944;
    padding: 16px;
    border-radius: 13px;
}
div[data-testid="stMetricLabel"] p {
    color: #c4c7ce;
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# FORMAT
# ============================================================

def number(value, decimals=0):
    if pd.isna(value):
        return "—"
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def rupiah(value, compact=False):
    if pd.isna(value):
        return "—"

    value = float(value)

    if compact:
        if abs(value) >= 1e9:
            return f"Rp{number(value / 1e9, 2)} M"
        if abs(value) >= 1e6:
            return f"Rp{number(value / 1e6, 1)} jt"

    return "Rp" + number(value)


def load_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        return None

    return pd.read_csv(path, encoding="utf-8-sig")


@st.cache_data(show_spinner=False)
def load_excel(filename):
    path = DATA_DIR / filename

    if not path.exists():
        return {}

    return pd.read_excel(path, sheet_name=None)


def parse_dates(df):
    if df is None or "tanggal" not in df.columns:
        return df

    df = df.copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    return df.dropna(subset=["tanggal"])


def format_chart(fig, height=390):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=12, t=50, b=12),
        font=dict(color="#e8e8e8"),
        legend_title_text=""
    )
    return fig


def show_chart(fig, key=None):
    st.plotly_chart(
        format_chart(fig),
        use_container_width=True,
        config={"displaylogo": False},
        key=key
    )


# ============================================================
# LOAD DATASET
# ============================================================

tx = load_csv(FILES["transaksi"])
forecast = load_csv(FILES["prediksi"])
daily_agg = load_csv(FILES["agregat"])
train = load_csv(FILES["train"])
test = load_csv(FILES["test"])
excel_data = load_excel(FILES["mentah"])

# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.markdown("## 💛 GoldTrack")
st.sidebar.caption("Dashboard Analitik Toko Emas Cahaya Alam")
st.sidebar.divider()

with st.sidebar.expander("Unggah / Ganti Dataset"):
    upload_tx = st.file_uploader("Transaksi bersih", type=["csv"])
    upload_forecast = st.file_uploader("Prediksi 7 hari", type=["csv"])

if upload_tx:
    tx = pd.read_csv(upload_tx)

if upload_forecast:
    forecast = pd.read_csv(upload_forecast)

# ============================================================
# VALIDASI DATA TRANSAKSI
# ============================================================

if tx is None:
    st.error("File transaksi_bersih.csv tidak ditemukan.")
    st.info("Pastikan semua dataset berada dalam satu folder dengan app.py.")
    st.stop()

required = [
    "tanggal", "nama_barang", "kategori_barang",
    "jenis_emas", "ongkos_bikin", "berat_emas",
    "harga_emas", "total_harga_emas", "total_bayar"
]

missing = [col for col in required if col not in tx.columns]

if missing:
    st.error("Kolom transaksi tidak ditemukan: " + ", ".join(missing))
    st.stop()

tx = tx.copy()
tx["tanggal"] = pd.to_datetime(tx["tanggal"], errors="coerce")

numeric_columns = [
    "ongkos_bikin", "berat_emas", "harga_emas",
    "total_harga_emas", "total_bayar"
]

for col in numeric_columns:
    tx[col] = pd.to_numeric(tx[col], errors="coerce")

original_rows = len(tx)

tx = tx.dropna(
    subset=["tanggal", "total_bayar", "berat_emas"]
).copy()

tx["tanggal"] = tx["tanggal"].dt.normalize()

for col in ["nama_barang", "kategori_barang", "jenis_emas"]:
    tx[col] = tx[col].fillna("Tidak diketahui").astype(str)

tx = tx.sort_values("tanggal").reset_index(drop=True)

# ============================================================
# PERSIAPAN DATASET LAIN
# ============================================================

forecast = parse_dates(forecast)
daily_agg = parse_dates(daily_agg)
train = parse_dates(train)
test = parse_dates(test)

numeric_support = [
    "total_pendapatan",
    "jumlah_transaksi",
    "total_berat",
    "harga_emas",
    "total_ongkos"
]

for frame in [forecast, daily_agg, train, test]:
    if frame is not None:
        for col in numeric_support:
            if col in frame.columns:
                frame[col] = pd.to_numeric(frame[col], errors="coerce")

# ============================================================
# FILTER
# ============================================================

st.sidebar.header("Filter Analisis")

min_date = tx["tanggal"].min().date()
max_date = tx["tanggal"].max().date()

date_range = st.sidebar.date_input(
    "Periode transaksi",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

categories = sorted(tx["kategori_barang"].unique())
types = sorted(tx["jenis_emas"].unique())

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

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Pilih tanggal awal dan tanggal akhir.")
    st.stop()

if not selected_categories or not selected_types:
    st.warning("Pilih minimal satu kategori dan satu jenis emas.")
    st.stop()

start = pd.Timestamp(date_range[0])
end = pd.Timestamp(date_range[1])

base = tx[
    tx["kategori_barang"].isin(selected_categories)
    & tx["jenis_emas"].isin(selected_types)
]

current = base[base["tanggal"].between(start, end)].copy()

if current.empty:
    st.warning("Tidak ada transaksi pada filter yang dipilih.")
    st.stop()

duration = max((end - start).days + 1, 1)

previous = base[
    base["tanggal"].between(
        start - pd.Timedelta(days=duration),
        start - pd.Timedelta(days=1)
    )
]

# ============================================================
# AGREGASI HARIAN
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
    daily[["transaksi", "pendapatan", "berat"]].fillna(0)
)

daily = daily.reset_index()


def make_aggregate(data, mode):
    d = data.copy()

    if mode == "Harian":
        d["periode"] = d["tanggal"]

    elif mode == "Mingguan":
        d["periode"] = d["tanggal"].dt.to_period("W").dt.start_time

    else:
        d["periode"] = d["tanggal"].dt.to_period("M").dt.start_time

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
# KPI
# ============================================================

total_revenue = current["total_bayar"].sum()
total_transactions = len(current)
total_weight = current["berat_emas"].sum()
average_transaction = current["total_bayar"].mean()

previous_revenue = previous["total_bayar"].sum() if not previous.empty else None
previous_count = len(previous) if not previous.empty else None
previous_weight = previous["berat_emas"].sum() if not previous.empty else None


def metric_delta(now, old):
    if old is None or pd.isna(old) or old == 0:
        return None

    return f"{(now / old - 1) * 100:+.1f}% vs periode sebelumnya"


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="main-title">💛 <span class="gold-text">GoldTrack</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Dashboard Analitik Toko Emas Cahaya Alam</div>',
    unsafe_allow_html=True
)

st.caption(
    f"Periode data: {tx['tanggal'].min():%d %b %Y} – "
    f"{tx['tanggal'].max():%d %b %Y} | "
    f"{number(len(current))} transaksi terfilter"
)

if len(tx) < original_rows:
    st.warning(
        f"{original_rows - len(tx)} baris tidak digunakan karena data tidak valid."
    )

# ============================================================
# KPI CARDS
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

st.divider()

tabs = st.tabs([
    "📊 Ringkasan",
    "📈 Pola Penjualan",
    "💍 Analisis Produk",
    "🪙 Harga Emas",
    "🔮 Prediksi",
    "🗂️ Dataset & Model"
])

# ============================================================
# TAB 1 - RINGKASAN
# ============================================================

with tabs[0]:

    left, right = st.columns([1.6, 1])

    with left:
        st.subheader("Tren Pendapatan")

        fig = px.area(
            agg,
            x="periode",
            y="pendapatan",
            markers=True,
            color_discrete_sequence=[GOLD]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Pendapatan (Rp)"
        )

        show_chart(fig, "revenue_trend")

    with right:
        st.subheader("Komposisi Jenis Emas")

        mix = current.groupby(
            "jenis_emas",
            as_index=False
        )["total_bayar"].sum()

        fig = px.pie(
            mix,
            names="jenis_emas",
            values="total_bayar",
            hole=0.6,
            color_discrete_sequence=PALETTE
        )

        show_chart(fig, "gold_mix")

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

        show_chart(fig, "transaction_distribution")

    with c2:
        st.subheader("Ringkasan Transaksi")

        st.metric("Median transaksi", rupiah(current["total_bayar"].median()))
        st.metric("Transaksi tertinggi", rupiah(current["total_bayar"].max()))
        st.metric("Transaksi terendah", rupiah(current["total_bayar"].min()))
        st.metric("Rata-rata transaksi per hari", number(total_transactions / duration, 1))

    peak = agg.loc[agg["pendapatan"].idxmax()]
    low = agg.loc[agg["pendapatan"].idxmin()]

    st.info(
        f"Pendapatan tertinggi terjadi pada "
        f"{pd.Timestamp(peak['periode']):%d %b %Y} "
        f"({rupiah(peak['pendapatan'])}). "
        f"Pendapatan terendah terjadi pada "
        f"{pd.Timestamp(low['periode']):%d %b %Y} "
        f"({rupiah(low['pendapatan'])})."
    )

# ============================================================
# TAB 2 - POLA PENJUALAN
# ============================================================

with tabs[1]:

    st.subheader("Pola Pendapatan Berdasarkan Bulan")

    month_data = daily.assign(
        tahun=daily["tanggal"].dt.year,
        bulan=daily["tanggal"].dt.month
    )

    month_data = month_data.groupby(
        ["tahun", "bulan"],
        as_index=False
    ).agg(
        pendapatan_harian=("pendapatan", "mean"),
        transaksi_harian=("transaksi", "mean")
    )

    months = [
        "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
        "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
    ]

    month_data["nama_bulan"] = month_data["bulan"].map(
        dict(enumerate(months, 1))
    )

    fig = px.line(
        month_data,
        x="nama_bulan",
        y="pendapatan_harian",
        color="tahun",
        markers=True,
        category_orders={"nama_bulan": months},
        color_discrete_sequence=PALETTE
    )

    fig.update_layout(
        xaxis_title=None,
        yaxis_title="Rata-rata pendapatan harian (Rp)"
    )

    show_chart(fig, "monthly_sales")

    st.subheader("Pola Penjualan Berdasarkan Hari")

    weekdays = [
        "Senin", "Selasa", "Rabu", "Kamis",
        "Jumat", "Sabtu", "Minggu"
    ]

    weekday = daily.assign(
        hari=daily["tanggal"].dt.dayofweek
    ).groupby("hari", as_index=False).agg(
        transaksi=("transaksi", "mean"),
        pendapatan=("pendapatan", "mean")
    )

    weekday["nama_hari"] = weekday["hari"].map(
        dict(enumerate(weekdays))
    )

    c1, c2 = st.columns(2)

    with c1:
        fig = px.bar(
            weekday,
            x="nama_hari",
            y="transaksi",
            color_discrete_sequence=[GOLD]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Rata-rata transaksi"
        )

        show_chart(fig, "weekday_transactions")

    with c2:
        fig = px.bar(
            weekday,
            x="nama_hari",
            y="pendapatan",
            color_discrete_sequence=[COPPER]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Rata-rata pendapatan (Rp)"
        )

        show_chart(fig, "weekday_revenue")

    best_day = weekday.loc[
        weekday["pendapatan"].idxmax(), "nama_hari"
    ]

    st.info(
        f"Rata-rata pendapatan harian tertinggi terjadi pada hari {best_day}."
    )

    # Memanfaatkan dataset agregat harian
    st.subheader("Informasi Data Agregat Harian")

    if daily_agg is not None:

        c1, c2, c3 = st.columns(3)

        c1.metric("Jumlah data agregat", number(len(daily_agg)))

        if "total_pendapatan" in daily_agg.columns:
            c2.metric(
                "Total pendapatan agregat",
                rupiah(daily_agg["total_pendapatan"].sum(), True)
            )

        if "jumlah_transaksi" in daily_agg.columns:
            c3.metric(
                "Total transaksi agregat",
                number(daily_agg["jumlah_transaksi"].sum())
            )

        st.caption(
            "Data agregat harian digunakan sebagai sumber informasi "
            "fitur dan ringkasan historis."
        )

    else:
        st.warning("Dataset harian_agregat.csv belum ditemukan.")

# ============================================================
# TAB 3 - ANALISIS PRODUK
# ============================================================

with tabs[2]:

    st.subheader("Kontribusi Pendapatan per Kategori")

    category = current.groupby(
        "kategori_barang",
        as_index=False
    ).agg(
        pendapatan=("total_bayar", "sum"),
        transaksi=("total_bayar", "size"),
        berat=("berat_emas", "sum")
    ).sort_values("pendapatan", ascending=False)

    c1, c2 = st.columns([1.3, 1])

    with c1:
        fig = px.bar(
            category,
            x="kategori_barang",
            y="pendapatan",
            color_discrete_sequence=[GOLD],
            text_auto=".2s"
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Pendapatan (Rp)"
        )

        show_chart(fig, "category_revenue")

    with c2:
        fig = px.pie(
            category,
            names="kategori_barang",
            values="transaksi",
            hole=0.55,
            color_discrete_sequence=PALETTE
        )

        show_chart(fig, "category_share")

    st.subheader("10 Produk dengan Transaksi Terbanyak")

    products = current.groupby(
        "nama_barang",
        as_index=False
    ).agg(
        transaksi=("total_bayar", "size"),
        pendapatan=("total_bayar", "sum"),
        berat=("berat_emas", "sum")
    ).sort_values(
        "transaksi",
        ascending=False
    ).head(10)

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

    show_chart(fig, "top_products")

    st.dataframe(
        category,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Perbandingan Barang Lama dan Barang Baru")

    type_summary = current.groupby(
        "jenis_emas",
        as_index=False
    ).agg(
        transaksi=("total_bayar", "size"),
        pendapatan=("total_bayar", "sum"),
        total_ongkos=("ongkos_bikin", "sum"),
        berat=("berat_emas", "sum")
    )

    type_summary["kontribusi_pendapatan_%"] = (
        type_summary["pendapatan"]
        / type_summary["pendapatan"].sum()
        * 100
    )

    c1, c2 = st.columns(2)

    with c1:
        fig = px.pie(
            type_summary,
            names="jenis_emas",
            values="pendapatan",
            hole=0.55,
            color_discrete_sequence=PALETTE
        )

        show_chart(fig, "old_new_revenue")

    with c2:
        fig = px.bar(
            type_summary,
            x="jenis_emas",
            y="transaksi",
            color_discrete_sequence=[GOLD]
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Jumlah transaksi"
        )

        show_chart(fig, "old_new_transactions")

    st.dataframe(
        type_summary,
        use_container_width=True,
        hide_index=True
    )

# ============================================================
# TAB 4 - HARGA EMAS
# ============================================================

with tabs[3]:

    st.subheader("Pergerakan Harga Emas")

    price_data = daily.dropna(subset=["harga_emas"])

    if not price_data.empty:

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=price_data["tanggal"],
                y=price_data["harga_emas"],
                mode="lines",
                name="Harga emas per gram",
                line=dict(color=GOLD, width=3)
            )
        )

        fig.update_layout(
            xaxis_title=None,
            yaxis_title="Harga emas per gram (Rp)"
        )

        show_chart(fig, "gold_price")

        c1, c2 = st.columns(2)

        c1.metric(
            "Harga emas rata-rata",
            rupiah(price_data["harga_emas"].mean())
        )

        if len(price_data) > 1:
            change = (
                price_data["harga_emas"].iloc[-1]
                / price_data["harga_emas"].iloc[0] - 1
            ) * 100

            c2.metric(
                "Perubahan harga",
                f"{change:+.2f}%"
            )

        corr = price_data[
            ["harga_emas", "pendapatan", "transaksi"]
        ].corr()

        st.subheader("Korelasi Harga Emas dengan Penjualan")

        c1, c2 = st.columns(2)

        c1.metric(
            "Korelasi dengan pendapatan",
            number(corr.loc["harga_emas", "pendapatan"], 3)
        )

        c2.metric(
            "Korelasi dengan jumlah transaksi",
            number(corr.loc["harga_emas", "transaksi"], 3)
        )

        st.caption(
            "Korelasi merupakan hubungan statistik dan bukan bukti sebab-akibat."
        )

    else:
        st.info("Data harga emas tidak tersedia.")

# ============================================================
# TAB 5 - PREDIKSI
# ============================================================

with tabs[4]:

    st.subheader("Prediksi Pendapatan 7 Hari ke Depan")

    if forecast is None:

        st.warning("File prediksi_7_hari.csv tidak ditemukan.")

    else:

        required_forecast = [
            "tanggal",
            "total_pendapatan",
            "jumlah_transaksi",
            "total_berat"
        ]

        missing_forecast = [
            col for col in required_forecast
            if col not in forecast.columns
        ]

        if missing_forecast:

            st.error(
                "Kolom prediksi tidak ditemukan: "
                + ", ".join(missing_forecast)
            )

        else:

            forecast = forecast.dropna(
                subset=["tanggal"]
            ).sort_values("tanggal")

            if not forecast.empty:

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

                show_chart(fig, "forecast_chart")

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Total prediksi pendapatan",
                    rupiah(forecast["total_pendapatan"].sum(), True)
                )

                c2.metric(
                    "Rata-rata pendapatan per hari",
                    rupiah(forecast["total_pendapatan"].mean(), True)
                )

                c3.metric(
                    "Prediksi berat emas",
                    f"{number(forecast['total_berat'].sum(), 2)} gram"
                )

                display_forecast = forecast.rename(
                    columns={
                        "tanggal": "Tanggal",
                        "total_pendapatan": "Prediksi Pendapatan",
                        "jumlah_transaksi": "Prediksi Jumlah Transaksi",
                        "total_berat": "Prediksi Berat (Gram)"
                    }
                ).copy()

                display_forecast["Tanggal"] = (
                    display_forecast["Tanggal"].dt.strftime("%d-%m-%Y")
                )

                st.dataframe(
                    display_forecast,
                    use_container_width=True,
                    hide_index=True
                )

    st.divider()

    st.subheader("Informasi Data Training dan Testing")

    if train is not None and test is not None:

        c1, c2, c3 = st.columns(3)

        c1.metric("Jumlah data training", number(len(train)))
        c2.metric("Jumlah data testing", number(len(test)))
        c3.metric("Jumlah kolom fitur", number(len(train.columns) - 2))

        st.caption(
            "Data train dan test menyediakan fitur harian serta nilai aktual. "
            "File prediksi per baris untuk data test belum tersedia, "
            "sehingga metrik evaluasi model belum dihitung."
        )

        if "total_pendapatan" in train.columns:

            compare = pd.DataFrame({
                "Dataset": ["Training", "Testing"],
                "Rata-rata pendapatan aktual": [
                    train["total_pendapatan"].mean(),
                    test["total_pendapatan"].mean()
                ]
            })

            fig = px.bar(
                compare,
                x="Dataset",
                y="Rata-rata pendapatan aktual",
                color_discrete_sequence=[GOLD],
                text_auto=".2s"
            )

            fig.update_layout(
                xaxis_title=None,
                yaxis_title="Rata-rata pendapatan (Rp)"
            )

            show_chart(fig, "train_test")

    else:
        st.warning("Dataset train atau test belum ditemukan.")

# ============================================================
# TAB 6 - DATASET & MODEL
# ============================================================

with tabs[5]:

    st.subheader("Ringkasan Enam Dataset")

    dataset_list = [
        ("Transaksi Bersih", tx),
        ("Prediksi 7 Hari", forecast),
        ("Agregat Harian", daily_agg),
        ("Fitur Training", train),
        ("Fitur Testing", test)
    ]

    dataset_summary = []

    for name, frame in dataset_list:

        dataset_summary.append({
            "Dataset": name,
            "Jumlah Baris": len(frame) if frame is not None else 0,
            "Jumlah Kolom": len(frame.columns) if frame is not None else 0,
            "Status": "Tersedia" if frame is not None else "Tidak tersedia"
        })

    raw_excel = excel_data.get("Data Transaksi") if excel_data else None

    dataset_summary.append({
        "Dataset": "Transaksi Mentah Excel",
        "Jumlah Baris": len(raw_excel) if raw_excel is not None else 0,
        "Jumlah Kolom": len(raw_excel.columns) if raw_excel is not None else 0,
        "Status": "Tersedia" if raw_excel is not None else "Tidak tersedia"
    })

    st.dataframe(
        pd.DataFrame(dataset_summary),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Perbandingan Data Mentah dan Bersih")

    if raw_excel is not None:

        raw_excel = raw_excel.copy()

        raw_excel["tanggal"] = pd.to_datetime(
            raw_excel["tanggal"],
            errors="coerce"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Transaksi mentah",
            number(len(raw_excel))
        )

        c2.metric(
            "Transaksi bersih",
            number(len(tx))
        )

        c3.metric(
            "Selisih jumlah baris",
            number(len(raw_excel) - len(tx))
        )

        raw_total = pd.to_numeric(
            raw_excel["total_bayar"],
            errors="coerce"
        ).sum()

        clean_total = tx["total_bayar"].sum()

        c1, c2 = st.columns(2)

        c1.metric(
            "Total nilai transaksi mentah",
            rupiah(raw_total, True)
        )

        c2.metric(
            "Total nilai transaksi bersih",
            rupiah(clean_total, True)
        )

        st.caption(
            "Selisih jumlah baris tidak otomatis berarti seluruh baris "
            "yang berbeda merupakan data error."
        )

    else:

        st.warning("File Excel transaksi mentah tidak ditemukan.")

    st.divider()

    st.subheader("Informasi Dataset Training dan Testing")

    if train is not None and test is not None:

        st.write("**Kolom pada dataset training:**")

        st.write(", ".join(train.columns.astype(str)))

        st.write("**Kolom pada dataset testing:**")

        st.write(", ".join(test.columns.astype(str)))

        c1, c2 = st.columns(2)

        with c1:
            st.write("Preview data training")
            st.dataframe(
                train.head(10),
                use_container_width=True,
                hide_index=True
            )

        with c2:
            st.write("Preview data testing")
            st.dataframe(
                test.head(10),
                use_container_width=True,
                hide_index=True
            )

    st.divider()

    st.subheader("Data Transaksi Terfilter")

    st.caption(f"Menampilkan {number(len(current))} transaksi.")

    st.dataframe(
        current.head(1000),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "⬇️ Download Data Transaksi",
        data=current.to_csv(index=False).encode("utf-8-sig"),
        file_name="goldtrack_transaksi_terfilter.csv",
        mime="text/csv"
    )

# ============================================================
# FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "GoldTrack | Toko Emas Cahaya Alam"
)

st.sidebar.caption(
    "Data sintetis/dummy untuk kebutuhan pembelajaran dan analisis."
)
