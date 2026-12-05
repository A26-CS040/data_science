import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="GoldTrack Dashboard", layout="wide")

# ------------------------------------------------------------------
# Konstanta
# ------------------------------------------------------------------
WARNA = ["#D4AF37", "#B87333", "#8C8577", "#E8C766", "#9C7A1E", "#A67C52"]
TEMPLATE = "plotly_dark" if st.get_option("theme.base") == "dark" else "plotly_white"
KOLOM_WAJIB = ["tanggal", "nama_barang", "kategori_barang", "jenis_emas", "ongkos_bikin",
               "berat_emas", "harga_emas", "total_harga_emas", "total_bayar"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


# ------------------------------------------------------------------
# Fungsi format
# ------------------------------------------------------------------
def angka(x, desimal=0):
    s = f"{x:,.{desimal}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def rupiah(x):
    a = abs(x)
    if a >= 1e9:
        teks = f"{angka(a / 1e9, 2)} miliar"
    elif a >= 1e6:
        teks = f"{angka(a / 1e6, 1)} juta"
    else:
        teks = angka(a)
    return ("-" if x < 0 else "") + "Rp" + teks


def tgl(ts, gran="Harian"):
    ts = pd.Timestamp(ts)
    if gran == "Bulanan":
        return f"{BULAN[ts.month - 1]} {ts.year}"
    if gran == "Mingguan":
        return f"minggu {ts.day} {BULAN[ts.month - 1]} {ts.year}"
    return f"{ts.day} {BULAN[ts.month - 1]} {ts.year}"


def kekuatan(r):
    if r is None or np.isnan(r):
        return "tidak dapat dihitung"
    a = abs(r)
    if a < 0.2:
        return "hampir tidak ada hubungan"
    arah = "searah" if r > 0 else "berlawanan arah"
    return ("hubungan lemah sampai sedang, " if a < 0.5 else "hubungan cukup kuat, ") + arah


def tampil(fig):
    fig.update_layout(template=TEMPLATE, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def analisis(teks):
    st.info("**Hasil analisis:** " + teks)


# ------------------------------------------------------------------
# Pemuatan data
# ------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def baca_path(path):
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def baca_bytes(isi):
    return pd.read_csv(io.BytesIO(isi))


BASE_DIR = Path(__file__).resolve().parent


def cari_file(nama):
    for lokasi in (BASE_DIR / "data" / nama, BASE_DIR / nama, Path("data") / nama, Path(nama)):
        if lokasi.exists():
            return str(lokasi)
    return None


def siapkan_transaksi(df):
    kurang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kurang:
        return None, None, "Kolom wajib tidak ditemukan: " + ", ".join(kurang)
    df = df.copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce").dt.normalize()
    for k in ["ongkos_bikin", "berat_emas", "harga_emas", "total_harga_emas", "total_bayar"]:
        df[k] = pd.to_numeric(df[k], errors="coerce")
    sebelum = len(df)
    df = df.dropna(subset=["tanggal", "total_bayar", "berat_emas"]).reset_index(drop=True)
    if df.empty:
        return None, None, "Tidak ada baris data yang valid."
    peringatan = None
    if len(df) < sebelum:
        peringatan = f"{sebelum - len(df)} baris dibuang karena tanggal atau nilainya tidak valid."
    return df, peringatan, None


def siapkan_prediksi(df, kolom):
    if df is None or not set(kolom).issubset(df.columns):
        return None
    df = df.copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce").dt.normalize()
    return df.dropna(subset=["tanggal"]).sort_values("tanggal").reset_index(drop=True)


def muat_opsional(berkas, nama):
    if berkas is not None:
        return baca_bytes(berkas.getvalue())
    path = cari_file(nama)
    return baca_path(path) if path else None


# ------------------------------------------------------------------
# Sidebar: pembaruan data
# ------------------------------------------------------------------
st.sidebar.title("GoldTrack")
st.sidebar.caption("Dasbor Toko Emas Cahaya Alam")

with st.sidebar.expander("Perbarui data"):
    berkas_trx = st.file_uploader("Data transaksi (CSV)", type=["csv"], key="up_trx")
    berkas_pt = st.file_uploader("Prediksi data uji (CSV, opsional)", type=["csv"], key="up_pt")
    berkas_p7 = st.file_uploader("Prediksi 7 hari (CSV, opsional)", type=["csv"], key="up_p7")
    st.caption("Kolom wajib data transaksi: " + ", ".join(KOLOM_WAJIB))

if berkas_trx is not None:
    mentah = baca_bytes(berkas_trx.getvalue())
    sumber = f"Sumber data: unggahan {berkas_trx.name}"
else:
    path_trx = cari_file("transaksi_bersih.csv")
    if path_trx is None:
        st.title("GoldTrack | Dasbor Toko Emas Cahaya Alam")
        st.info("Belum ada data. Buka menu Perbarui data di sidebar lalu unggah transaksi_bersih.csv.")
        st.stop()
    mentah = baca_path(path_trx)
    sumber = f"Sumber data: file bawaan {path_trx}"

df, peringatan, galat = siapkan_transaksi(mentah)
if galat:
    st.error(galat)
    st.stop()

pred_test = siapkan_prediksi(muat_opsional(berkas_pt, "prediksi_test.csv"),
                             ["tanggal", "total_pendapatan", "total_pendapatan_prediksi"])
pred_7 = siapkan_prediksi(muat_opsional(berkas_p7, "prediksi_7_hari.csv"),
                          ["tanggal", "prediksi_pendapatan_rupiah", "prediksi_jumlah_transaksi",
                           "prediksi_berat_gram"])

# ------------------------------------------------------------------
# Sidebar: filter
# ------------------------------------------------------------------
st.sidebar.header("Filter")
tmin, tmax = df["tanggal"].min().date(), df["tanggal"].max().date()
rentang = st.sidebar.date_input("Rentang tanggal", value=(tmin, tmax), min_value=tmin, max_value=tmax)
semua_kategori = sorted(df["kategori_barang"].dropna().unique())
semua_jenis = sorted(df["jenis_emas"].dropna().unique())
kategori = st.sidebar.multiselect("Kategori barang", semua_kategori, default=semua_kategori)
jenis = st.sidebar.multiselect("Jenis emas", semua_jenis, default=semua_jenis)
gran = st.sidebar.selectbox("Tingkat agregasi tren", ["Harian", "Mingguan", "Bulanan"], index=2)

st.title("GoldTrack | Dasbor Toko Emas Cahaya Alam")
st.caption("Data bersifat sintetis (dummy), bukan data operasional nyata toko. " + sumber)
if peringatan:
    st.warning(peringatan)

if not isinstance(rentang, (tuple, list)) or len(rentang) != 2:
    st.info("Pilih tanggal awal dan tanggal akhir pada filter Rentang tanggal.")
    st.stop()
if not kategori or not jenis:
    st.warning("Pilih minimal satu kategori barang dan satu jenis emas.")
    st.stop()

dasar = df[df["kategori_barang"].isin(kategori) & df["jenis_emas"].isin(jenis)]
awal, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])
cur = dasar[(dasar["tanggal"] >= awal) & (dasar["tanggal"] <= akhir)]
if cur.empty:
    st.warning("Tidak ada transaksi pada filter yang dipilih.")
    st.stop()

durasi = (akhir - awal).days + 1
prev = dasar[(dasar["tanggal"] >= awal - pd.Timedelta(days=durasi)) & (dasar["tanggal"] < awal)]

# Data harian pada rentang terpilih
hari_penuh = pd.date_range(awal, akhir, freq="D")
harian = (cur.groupby("tanggal")
          .agg(transaksi=("total_bayar", "count"), pendapatan=("total_bayar", "sum"),
               berat=("berat_emas", "sum"), harga=("harga_emas", "mean"))
          .reindex(hari_penuh))
harian[["transaksi", "pendapatan", "berat"]] = harian[["transaksi", "pendapatan", "berat"]].fillna(0)
harian.index.name = "tanggal"
harian = harian.reset_index()


def agregasi(h, g):
    d = h.copy()
    if g == "Harian":
        d["periode"] = d["tanggal"]
    elif g == "Mingguan":
        d["periode"] = d["tanggal"].dt.to_period("W").dt.start_time
    else:
        d["periode"] = d["tanggal"].dt.to_period("M").dt.start_time
    return (d.groupby("periode")
            .agg(transaksi=("transaksi", "sum"), pendapatan=("pendapatan", "sum"),
                 berat=("berat", "sum"), harga=("harga", "mean"))
            .reset_index())


agg = agregasi(harian, gran)

# ------------------------------------------------------------------
# Indikator utama
# ------------------------------------------------------------------
def delta_teks(nilai, sebelum):
    if sebelum is None or sebelum == 0 or pd.isna(sebelum):
        return None
    d = (nilai / sebelum - 1) * 100
    return f"{'+' if d >= 0 else '-'}{angka(abs(d), 1)}% vs periode sebelumnya"


total_pend, jml_trx, total_berat = cur["total_bayar"].sum(), len(cur), cur["berat_emas"].sum()
rata_trx = cur["total_bayar"].mean()
rata_hari = jml_trx / durasi
adaprev = not prev.empty

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total pendapatan", rupiah(total_pend),
          delta_teks(total_pend, prev["total_bayar"].sum() if adaprev else None))
k2.metric("Jumlah transaksi", angka(jml_trx), delta_teks(jml_trx, len(prev) if adaprev else None))
k3.metric("Total berat terjual", f"{angka(total_berat, 1)} gram",
          delta_teks(total_berat, prev["berat_emas"].sum() if adaprev else None))
k4.metric("Rata-rata per transaksi", rupiah(rata_trx),
          delta_teks(rata_trx, prev["total_bayar"].mean() if adaprev else None))
k5.metric("Rata-rata transaksi per hari", angka(rata_hari, 1))

tab_ringkas, tab_pola, tab_produk, tab_harga, tab_pred, tab_data = st.tabs(
    ["Ringkasan", "Pola Penjualan", "Produk", "Harga Emas", "Prediksi", "Data"])

# ------------------------------------------------------------------
# Tab Ringkasan
# ------------------------------------------------------------------
with tab_ringkas:
    st.subheader(f"Tren pendapatan {gran.lower()}")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=agg["periode"], y=agg["pendapatan"], mode="lines+markers" if gran != "Harian" else "lines",
                             name="Pendapatan", line=dict(color=WARNA[0])))
    if gran == "Harian" and len(agg) >= 7:
        fig.add_trace(go.Scatter(x=agg["periode"], y=agg["pendapatan"].rolling(7).mean(), mode="lines",
                                 name="Rata-rata 7 hari", line=dict(color=WARNA[1], width=3)))
    fig.update_layout(yaxis_title="Pendapatan (Rp)", xaxis_title=None)
    tampil(fig)

    s = agg.set_index("periode")["pendapatan"]
    t = [f"Total pendapatan pada periode terpilih {rupiah(s.sum())}.",
         f"Pendapatan {gran.lower()} tertinggi pada {tgl(s.idxmax(), gran)} ({rupiah(s.max())}) "
         f"dan terendah pada {tgl(s.idxmin(), gran)} ({rupiah(s.min())})."]
    if len(s) >= 4:
        a_, b_ = s.iloc[: len(s) // 2].mean(), s.iloc[len(s) // 2:].mean()
        if a_ > 0:
            d = (b_ / a_ - 1) * 100
            t.append(f"Rata-rata paruh akhir periode {'lebih tinggi' if d >= 0 else 'lebih rendah'} "
                     f"{angka(abs(d), 1)}% dibanding paruh awal.")
    if gran != "Harian":
        t.append("Periode pertama dan terakhir dapat belum penuh.")
    analisis(" ".join(t))

    st.subheader("Sebaran nilai transaksi")
    fig = px.histogram(cur, x="total_bayar", nbins=40, color_discrete_sequence=[WARNA[0]])
    fig.update_layout(xaxis_title="Nilai transaksi (Rp)", yaxis_title="Jumlah transaksi")
    tampil(fig)
    v = cur["total_bayar"]
    kondisi = ("Rata-rata di atas median, sehingga sebaran condong ke kanan: sebagian kecil transaksi bernilai jauh lebih besar."
               if v.mean() > v.median() * 1.05 else
               "Rata-rata dan median berdekatan, sehingga sebaran nilai relatif seimbang.")
    analisis(f"Median nilai transaksi {rupiah(v.median())}, rata-rata {rupiah(v.mean())}, dan tertinggi {rupiah(v.max())}. "
             f"Sebanyak 90% transaksi bernilai {rupiah(v.quantile(0.9))} atau kurang. {kondisi}")

# ------------------------------------------------------------------
# Tab Pola Penjualan
# ------------------------------------------------------------------
with tab_pola:
    st.subheader("Pola musiman: rata-rata pendapatan harian per bulan")
    pt = (harian.assign(tahun=harian["tanggal"].dt.year, bulan=harian["tanggal"].dt.month)
          .groupby(["tahun", "bulan"])["pendapatan"].mean().reset_index())
    pt["tahun"] = pt["tahun"].astype(str)
    fig = px.line(pt, x="bulan", y="pendapatan", color="tahun", markers=True, color_discrete_sequence=WARNA)
    fig.update_xaxes(tickmode="array", tickvals=list(range(1, 13)), ticktext=BULAN)
    fig.update_layout(xaxis_title=None, yaxis_title="Rata-rata pendapatan per hari (Rp)")
    tampil(fig)

    per_bulan = harian.assign(b=harian["tanggal"].dt.month).groupby("b")["pendapatan"].mean()
    if len(per_bulan) < 2:
        analisis("Data hanya mencakup satu bulan, sehingga pola musiman belum dapat dilihat.")
    else:
        tinggi, rendah = per_bulan.idxmax(), per_bulan.idxmin()
        t = (f"Rata-rata pendapatan harian tertinggi terjadi pada bulan {BULAN[tinggi - 1]} "
             f"({rupiah(per_bulan.max())} per hari) dan terendah pada {BULAN[rendah - 1]} "
             f"({rupiah(per_bulan.min())} per hari).")
        if per_bulan.min() > 0:
            sel = (per_bulan.max() / per_bulan.min() - 1) * 100
            t += f" Selisih keduanya {angka(sel, 1)}%" + (", tergolong kecil sehingga pola antarbulan lemah." if sel < 10 else ".")
        top_tahun = pt.loc[pt.groupby("tahun")["pendapatan"].idxmax()]
        if len(top_tahun) > 1:
            t += f" Bulan {BULAN[tinggi - 1]} menjadi bulan tertinggi pada {int((top_tahun['bulan'] == tinggi).sum())} dari {len(top_tahun)} tahun."
        analisis(t)

    st.subheader("Pola berdasarkan hari dalam seminggu")
    g = (harian.assign(d=harian["tanggal"].dt.dayofweek).groupby("d")[["transaksi", "pendapatan"]].mean()
         .reindex(range(7)))
    g.index = HARI
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(g.reset_index(), x="index", y="transaksi", color_discrete_sequence=[WARNA[0]])
        fig.update_layout(xaxis_title=None, yaxis_title="Rata-rata transaksi per hari", title="Jumlah transaksi")
        tampil(fig)
    with c2:
        fig = px.bar(g.reset_index(), x="index", y="pendapatan", color_discrete_sequence=[WARNA[1]])
        fig.update_layout(xaxis_title=None, yaxis_title="Rata-rata pendapatan per hari (Rp)", title="Pendapatan")
        tampil(fig)
    gg = g.dropna()
    if len(gg) < 2:
        analisis("Rentang tanggal terlalu pendek untuk membandingkan hari dalam seminggu.")
    else:
        t = (f"Rata-rata transaksi per hari tertinggi pada {gg['transaksi'].idxmax()} ({angka(gg['transaksi'].max(), 1)}) "
             f"dan terendah pada {gg['transaksi'].idxmin()} ({angka(gg['transaksi'].min(), 1)}).")
        ap, hk = harian[harian["tanggal"].dt.dayofweek >= 5], harian[harian["tanggal"].dt.dayofweek < 5]
        if len(ap) and len(hk) and hk["transaksi"].mean() > 0:
            d = (ap["transaksi"].mean() / hk["transaksi"].mean() - 1) * 100
            t += (f" Akhir pekan {'lebih ramai' if d >= 0 else 'lebih sepi'} {angka(abs(d), 1)}% dibanding hari kerja"
                  + (" (selisih kecil, pola mingguan lemah)." if abs(d) < 10 else "."))
        analisis(t)

# ------------------------------------------------------------------
# Tab Produk
# ------------------------------------------------------------------
with tab_produk:
    st.subheader("Kontribusi pendapatan per kategori")
    k = (cur.groupby("kategori_barang").agg(pendapatan=("total_bayar", "sum"), transaksi=("total_bayar", "count"))
         .sort_values("pendapatan", ascending=False))
    fig = px.bar(k.reset_index(), x="kategori_barang", y="pendapatan", color_discrete_sequence=[WARNA[0]])
    fig.update_layout(xaxis_title=None, yaxis_title="Pendapatan (Rp)")
    tampil(fig)
    tot = k["pendapatan"].sum()
    t = (f"Kategori {k.index[0]} paling besar: {rupiah(k['pendapatan'].iloc[0])} "
         f"({angka(k['pendapatan'].iloc[0] / tot * 100, 1)}% dari total) dengan {angka(k['transaksi'].iloc[0])} transaksi.")
    if len(k) > 1:
        sisa = k["pendapatan"].iloc[1:] / tot * 100
        t += f" Kategori lainnya berkontribusi {angka(sisa.min(), 1)}% sampai {angka(sisa.max(), 1)}%."
    analisis(t)

    st.subheader("10 barang dengan transaksi terbanyak")
    b = (cur.groupby("nama_barang").agg(transaksi=("total_bayar", "count"), pendapatan=("total_bayar", "sum"))
         .sort_values("transaksi", ascending=False).head(10))
    fig = px.bar(b.reset_index().iloc[::-1], x="transaksi", y="nama_barang", orientation="h",
                 color_discrete_sequence=[WARNA[0]])
    fig.update_layout(xaxis_title="Jumlah transaksi", yaxis_title=None)
    tampil(fig)
    t = f"{b.index[0]} paling banyak terjual ({angka(b['transaksi'].iloc[0])} transaksi)."
    if len(b) > 1:
        t += (f" {len(b)} barang teratas berkisar {angka(b['transaksi'].min())} sampai {angka(b['transaksi'].max())} transaksi, "
              + ("sehingga penjualan tersebar cukup merata." if b["transaksi"].iloc[0] / b["transaksi"].iloc[-1] < 1.3
                 else "sehingga ada barang yang jauh lebih laris dari lainnya."))
    t += f" Pendapatan terbesar di antara barang ini berasal dari {b['pendapatan'].idxmax()} ({rupiah(b['pendapatan'].max())})."
    analisis(t)

    st.subheader("Barang lama dan barang baru")
    j = cur.groupby("jenis_emas").agg(transaksi=("total_bayar", "count"), pendapatan=("total_bayar", "sum"))
    fig = px.pie(j.reset_index(), names="jenis_emas", values="pendapatan", hole=0.5, color_discrete_sequence=WARNA)
    tampil(fig)
    ongkos = (cur["total_bayar"] - cur["total_harga_emas"]).sum()
    bagian = [f"{n.capitalize()}: {angka(r['transaksi'] / j['transaksi'].sum() * 100, 1)}% transaksi dan "
              f"{angka(r['pendapatan'] / j['pendapatan'].sum() * 100, 1)}% pendapatan" for n, r in j.iterrows()]
    analisis("; ".join(bagian) + f". Total ongkos pembuatan {rupiah(ongkos)} atau "
             f"{angka(ongkos / total_pend * 100, 2)}% dari total pendapatan.")

# ------------------------------------------------------------------
# Tab Harga Emas
# ------------------------------------------------------------------
with tab_harga:
    st.subheader(f"Harga emas dan jumlah transaksi ({gran.lower()})")
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=agg["periode"], y=agg["transaksi"], name="Jumlah transaksi",
                         marker_color=WARNA[2], opacity=0.7), secondary_y=False)
    fig.add_trace(go.Scatter(x=agg["periode"], y=agg["harga"], name="Harga emas per gram",
                             mode="lines", line=dict(color=WARNA[0], width=3)), secondary_y=True)
    fig.update_yaxes(title_text="Jumlah transaksi", secondary_y=False)
    fig.update_yaxes(title_text="Harga emas per gram (Rp)", secondary_y=True)
    tampil(fig)
    a = agg.dropna(subset=["harga"])
    t = []
    if len(a) >= 2:
        d = (a["harga"].iloc[-1] / a["harga"].iloc[0] - 1) * 100
        h0, h1 = a['harga'].iloc[0] / 1e6, a['harga'].iloc[-1] / 1e6
        t.append(f"Harga emas per gram {'naik' if d >= 0 else 'turun'} {angka(abs(d), 1)}% dari Rp{angka(h0, 2)} juta "
                 f"pada {tgl(a['periode'].iloc[0], gran)} menjadi Rp{angka(h1, 2)} juta pada {tgl(a['periode'].iloc[-1], gran)}.")
    hh = harian.dropna(subset=["harga"])
    if len(hh) > 10:
        r_t, r_p = hh["harga"].corr(hh["transaksi"]), hh["harga"].corr(hh["pendapatan"])
        t.append(f"Korelasi harian harga dengan jumlah transaksi {angka(r_t, 2)} ({kekuatan(r_t)}) "
                 f"dan dengan pendapatan {angka(r_p, 2)} ({kekuatan(r_p)}).")
    analisis(" ".join(t) if t else "Rentang data terlalu pendek untuk menganalisis harga emas.")

# ------------------------------------------------------------------
# Tab Prediksi
# ------------------------------------------------------------------
with tab_pred:
    st.subheader("Prediksi pendapatan harian: aktual vs prediksi")
    st.caption("Prediksi berasal dari model peramalan total harian, sehingga tidak terpengaruh filter kategori dan jenis emas.")
    if pred_test is None:
        st.info("File prediksi_test.csv belum tersedia. Taruh di folder data atau unggah lewat menu Perbarui data.")
    else:
        p = pred_test[(pred_test["tanggal"] >= awal) & (pred_test["tanggal"] <= akhir)]
        if p.empty:
            st.info(f"Tidak ada data prediksi pada rentang tanggal terpilih. Data prediksi mencakup "
                    f"{tgl(pred_test['tanggal'].min())} sampai {tgl(pred_test['tanggal'].max())}.")
        else:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=p["tanggal"], y=p["total_pendapatan"], name="Aktual",
                                     line=dict(color=WARNA[2]), opacity=0.7))
            fig.add_trace(go.Scatter(x=p["tanggal"], y=p["total_pendapatan_prediksi"], name="Prediksi",
                                     line=dict(color=WARNA[0], width=3)))
            fig.update_layout(yaxis_title="Pendapatan (Rp)", xaxis_title=None)
            tampil(fig)
            y, yp = p["total_pendapatan"], p["total_pendapatan_prediksi"]
            wape = np.abs(y - yp).sum() / np.abs(y).sum() * 100
            bias = (yp.sum() / y.sum() - 1) * 100
            r = y.corr(yp) if len(p) > 2 else np.nan
            t = (f"Pada {len(p)} hari, WAPE {angka(wape, 1)}%: rata-rata selisih prediksi sekitar {angka(wape, 1)}% dari nilai aktual. "
                 f"Total prediksi {rupiah(yp.sum())} berbanding aktual {rupiah(y.sum())} (selisih {angka(bias, 1)}%).")
            if not np.isnan(r):
                t += f" Korelasi harian prediksi dengan aktual {angka(r, 2)} ({kekuatan(r)})."
            if y.std() > 0 and yp.std() / y.std() < 0.6:
                t += " Garis prediksi jauh lebih halus daripada data aktual, artinya model menangkap tingkat rata-rata tetapi tidak lonjakan harian."
            analisis(t)

    st.subheader("Prediksi 7 hari ke depan")
    if pred_7 is None:
        st.info("File prediksi_7_hari.csv belum tersedia. Taruh di folder data atau unggah lewat menu Perbarui data.")
    else:
        tampil_p7 = pd.DataFrame({
            "Tanggal": pred_7["tanggal"].dt.strftime("%d-%m-%Y"),
            "Prediksi pendapatan": pred_7["prediksi_pendapatan_rupiah"].map(rupiah),
            "Prediksi jumlah transaksi": pred_7["prediksi_jumlah_transaksi"].map(lambda x: angka(x, 1)),
            "Prediksi berat (gram)": pred_7["prediksi_berat_gram"].map(lambda x: angka(x, 1)),
        })
        fig = px.bar(pred_7, x="tanggal", y="prediksi_pendapatan_rupiah", color_discrete_sequence=[WARNA[0]])
        fig.update_layout(xaxis_title=None, yaxis_title="Prediksi pendapatan (Rp)")
        tampil(fig)
        st.dataframe(tampil_p7, hide_index=True)
        analisis(f"Total prediksi pendapatan {len(pred_7)} hari ke depan {rupiah(pred_7['prediksi_pendapatan_rupiah'].sum())}, "
                 f"rata-rata {rupiah(pred_7['prediksi_pendapatan_rupiah'].mean())} per hari. Angka ini perkiraan tingkat rata-rata, "
                 "bukan nilai pasti untuk setiap hari.")

# ------------------------------------------------------------------
# Tab Data
# ------------------------------------------------------------------
with tab_data:
    st.subheader("Data transaksi terfilter")
    st.caption(f"{angka(len(cur))} baris dari {angka(len(df))} baris.")
    st.dataframe(cur.head(500), hide_index=True)
    st.download_button("Unduh data terfilter (CSV)", cur.to_csv(index=False).encode("utf-8"),
                       file_name="transaksi_terfilter.csv", mime="text/csv")
    st.markdown(
        "**Catatan data**\n\n"
        "- Data bersifat sintetis (dummy) dan dibuat tim, bukan data operasional nyata Toko Emas Cahaya Alam.\n"
        "- Pola musiman pada data merupakan asumsi tim.\n"
        "- Total bayar = total harga emas + (berat x ongkos per gram)."
    )