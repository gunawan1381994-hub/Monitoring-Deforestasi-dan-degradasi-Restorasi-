import streamlit as st
import pandas as pd
import json
import folium
from streamlit_folium import folium_static
import matplotlib.pyplot as plt

# Konfigurasi Tampilan Halaman
st.set_page_config(
    page_title="Dashboard Monitoring Deforestasi & Degradasi",
    page_icon="🌳",
    layout="wide"
)

st.title("🌳 Dashboard Web Monitoring Deforestasi & Degradasi")
st.markdown("**Stasiun Pemantauan:** Area PKM Restorasi & Buffer 5 km")

# Load Data
@st.cache_data
def load_data():
    df = pd.read_csv('resume_perubahan_bulanan_dalam_luar_aoi.csv')
    with open('web_ground_check.geojson', 'r') as f:
        geojson = json.load(f)
    return df, geojson

try:
    df, geojson = load_data()
except Exception as e:
    st.error(f"Gagal memuat file data pendukung: {e}. Pastikan file CSV dan GeoJSON berada dalam satu folder yang sama.")
    st.stop()

# =========================================================================
# PANEL NAVIGASI / FILTER
# =========================================================================
st.sidebar.header("⚙️ Pengaturan Filter")

# Filter Bulan
list_bulan = sorted(df['bulan'].unique())
selected_ym = st.sidebar.selectbox("Pilih Bulan Kejadian:", list_bulan, index=len(list_bulan)-13 if len(list_bulan) > 12 else 0)

# Filter Jenis Alert Spasial
jenis_alert_filter = st.sidebar.multiselect(
    "Filter Jenis Alert di Peta:",
    options=["DEFORESTASI", "DEGRADASI"],
    default=["DEFORESTASI", "DEGRADASI"]
)

# Filter Wilayah
wilayah_filter = st.sidebar.multiselect(
    "Filter Wilayah Alert:",
    options=["PKM_restorasi", "aoi_buffer_5k"],
    default=["PKM_restorasi", "aoi_buffer_5k"]
)

# =========================================================================
# KARTU INDIKATOR RINGKASAN UTAMA (METRICS)
# =========================================================================
row_metrics = df[df['bulan'] == selected_ym]
if not row_metrics.empty:
    met = row_metrics.iloc[0]
    st.subheader(f"📊 Ringkasan Statistik Bulan: {selected_ym}")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Degradasi Dalam AOI (ha)", f"{met['deg_dalam_aoi_ha']:.2f} Ha")
    col2.metric("Deforestasi Dalam AOI (ha)", f"{met['def_dalam_aoi_ha']:.2f} Ha")
    col3.metric("Degradasi Luar AOI (ha)", f"{met['deg_luar_aoi_ha']:.2f} Ha")
    col4.metric("Deforestasi Luar AOI (ha)", f"{met['def_luar_aoi_ha']:.2f} Ha")

# =========================================================================
# LAYOUT UTAMA: PETA INTERAKTIF & TABEL
# =========================================================================
col_left, col_right = st.columns([7, 5])

with col_left:
    st.subheader("🗺️ Peta Interaktif Titik Ground Check")

    # Inisialisasi Peta
    m = folium.Map(location=[-2.077, 102.654], zoom_start=12, tiles="OpenStreetMap")

    # Filter fitur geojson berdasarkan input user
    filtered_features = []
    for feat in geojson['features']:
        props = feat['properties']
        if (
            props.get('bulan') == selected_ym
            and props.get('jenis_alert') in jenis_alert_filter
            and props.get('zona') in wilayah_filter
        ):
            filtered_features.append(feat)

            # Tambahkan Marker ke peta
            coords = feat['geometry']['coordinates']
            # Folium menggunakan [lat, lon], sedangkan GeoJSON menggunakan [lon, lat]
            lat, lon = coords[1], coords[0]

            color = 'red' if props.get('jenis_alert') == 'DEFORESTASI' else 'orange'

            popup_html = f"<b>Bulan:</b> {props.get('bulan')}<br><b>Zona:</b> {props.get('zona')}<br><b>Jenis:</b> <span style='color:{color}; font-weight:bold;'>{props.get('jenis_alert')}</span><br><b>Luas:</b> {props.get('estimasi_ha', 0):.4f} Ha<br><a href='https://www.google.com/maps/search/?api=1&query={props.get('gmaps_query')}' target='_blank'>🚗 Rute GMaps</a>"

            folium.Marker(
                location=[lat, lon],
                popup=folium.Popup(popup_html, max_width=250),
                icon=folium.Icon(color='red' if color=='red' else 'orange', icon='exclamation-triangle', prefix='fa')
            ).add_to(m)

    folium_static(m, width=700, height=450)
    st.caption(f"Menampilkan {len(filtered_features)} titik koordinat deteksi perubahan untuk bulan {selected_ym}.")

with col_right:
    st.subheader("📈 Perbandingan Tren Historis Perubahan")

    # Plot Tren Matplotlib
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(df['bulan'], df['deg_dalam_aoi_ha'], label='Deg Dalam AOI (ha)', color='#ff8c00', marker='o')
    ax.plot(df['bulan'], df['def_dalam_aoi_ha'], label='Def Dalam AOI (ha)', color='#d90429', marker='s')
    ax.plot(df['bulan'], df['deg_luar_aoi_ha'], label='Deg Luar AOI (ha)', color='#00b4d8', marker='^')
    ax.plot(df['bulan'], df['def_luar_aoi_ha'], label='Def Luar AOI (ha)', color='#1d3557', marker='d')

    ax.set_xticklabels(df['bulan'], rotation=90, fontsize=7)
    ax.set_ylabel('Luas (ha)')
    ax.set_title('Histori Degradasi & Deforestasi (2026-2027)')
    ax.legend(prop={'size': 7})
    plt.tight_layout()
    st.pyplot(fig)

# =========================================================================
# TABEL DATA SUMMARY
# =========================================================================
st.subheader("📋 Tabel Lengkap Riwayat Bulanan")
st.dataframe(df, use_container_width=True)