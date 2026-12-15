
import streamlit as st
import pandas as pd
import json
import folium
from streamlit_folium import st_folium
import matplotlib.pyplot as plt

# 1. Konfigurasi Halaman Web
st.set_page_config(
    page_title="Web Monitoring Deforestasi & Degradasi",
    page_icon="🌳",
    layout="wide"
)

# Header Utama
st.title("🌳 Sistem Web Monitoring Deforestasi & Degradasi")
st.markdown("**Area Pemantauan:** PKM Restorasi & Buffer 5 km")
st.write("--- ")

# 2. Memuat Data JSON & GeoJSON
@st.cache_data
def load_data():
    with open('web_monthly_summary.json', 'r') as f:
        summary_data = json.load(f)
    with open('web_ground_check.geojson', 'r') as f:
        geojson_data = json.load(f)
    return pd.DataFrame(summary_data), geojson_data

try:
    df, geo_data = load_data()
    data_loaded = True
except Exception as e:
    st.error(f"Gagal memuat file data: {e}. Pastikan file 'web_monthly_summary.json' dan 'web_ground_check.geojson' berada di direktori yang sama.")
    data_loaded = False

if data_loaded:
    # Filter Bulan
    selected_month = st.sidebar.selectbox("Pilih Bulan Evaluasi:", df['bulan'].unique(), index=11)
    row_month = df[df['bulan'] == selected_month].iloc[0]

    # 3. Fitur Sistem Alert / Peringatan Dini otomatis
    st.subheader("🚨 Alert & Notifikasi Pembukaan Baru")
    new_openings_in = int(row_month['lingkaran_dalam_aoi'])
    new_openings_out = int(row_month['lingkaran_luar_aoi'])

    if new_openings_in > 0:
        st.error(f"⚠️ ALERT: Terdeteksi {new_openings_in} Bukaan Lahan Baru di DALAM Area PKM Restorasi pada bulan {selected_month}!")
    if new_openings_out > 0:
        st.warning(f"⚠️ ALERT: Terdeteksi {new_openings_out} Bukaan Lahan Baru di Luar AOI (Area Buffer 5km) pada bulan {selected_month}.")
    if new_openings_in == 0 and new_openings_out == 0:
        st.success(f"✅ AMAN: Tidak ada indikasi pembukaan lahan baru terdeteksi pada bulan {selected_month}.")

    # 4. Ringkasan KPI Utama (Metrics)
    st.write(" ")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Degradasi Dalam AOI", f"{row_month['deg_dalam_aoi_ha']:.2f} ha")
    with col2:
        st.metric("Deforestasi Dalam AOI", f"{row_month['def_dalam_aoi_ha']:.2f} ha")
    with col3:
        st.metric("Degradasi Luar AOI (Buffer)", f"{row_month['deg_luar_aoi_ha']:.2f} ha")
    with col4:
        st.metric("Deforestasi Luar AOI (Buffer)", f"{row_month['def_luar_aoi_ha']:.2f} ha")

    st.write("--- ")

    # Layout Kolom Kiri (Grafik Historis) & Kanan (Peta Ground Check)
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.subheader("📈 Tren Perubahan Tutupan Lahan Bulanan")
        fig, ax = plt.subplots(figsize=(10, 5))
        x = range(len(df))
        w = 0.2
        ax.bar([i - 1.5 * w for i in x], df['deg_dalam_aoi_ha'], width=w, label='Deg Dalam AOI', color='#ff8c00')
        ax.bar([i - 0.5 * w for i in x], df['def_dalam_aoi_ha'], width=w, label='Def Dalam AOI', color='#d90429')
        ax.bar([i + 0.5 * w for i in x], df['deg_luar_aoi_ha'], width=w, label='Deg Luar AOI', color='#00b4d8')
        ax.bar([i + 1.5 * w for i in x], df['def_luar_aoi_ha'], width=w, label='Def Luar AOI', color='#1d3557')
        ax.set_xticks(list(x))
        ax.set_xticklabels(df['bulan'], rotation=45, ha='right', fontsize=8)
        ax.set_ylabel('Luas (ha)')
        ax.legend()
        st.pyplot(fig)

    with col_right:
        st.subheader("🗺️ Peta Interaktif & Titik Ground Check")
        st.write("Peta visualisasi sebaran poligon perubahan lahan dan titik sampel lapangan:")

        # Inisialisasi peta berpusat di AOI
        map_center = [-2.06, 102.65]
        m = folium.Map(location=map_center, zoom_start=12, control_scale=True)

        # 1. Menambahkan Lapisan Poligon Perubahan Lahan Berdasarkan Filter Bulan
        def style_function(feature):
            alert_type = feature['properties'].get('jenis_alert', 'DEGRADASI')
            color = '#d90429' if alert_type == 'DEFORESTASI' else '#ff8c00'
            return {
                'fillColor': color,
                'color': color,
                'weight': 2,
                'fillOpacity': 0.5
            }

        # Render fitur non-point (poligon) dari geo_data bila ada
        polygons_exist = any(f['geometry']['type'] in ['Polygon', 'MultiPolygon'] for f in geo_data.get('features', []))
        if polygons_exist:
            folium.GeoJson(
                geo_data,
                name="Poligon Perubahan Hutan",
                style_function=style_function,
                popup=folium.GeoJsonPopup(fields=['bulan', 'zona', 'jenis_alert', 'estimasi_ha'], aliases=['Bulan:', 'Zona:', 'Tipe:', 'Luas (Ha):'])
            ).add_to(m)

        # 2. Menambahkan Marker untuk Titik Ground Check dari GeoJSON
        for feature in geo_data.get('features', []):
            if feature['geometry']['type'] == 'Point':
                coords = feature['geometry']['coordinates']
                props = feature['properties']

                color = "red" if props['jenis_alert'] == "DEFORESTASI" else "orange"
                icon_type = "exclamation-sign" if props['jenis_alert'] == "DEFORESTASI" else "info-sign"

                popup_html = (
                    f"<b>Bulan:</b> {props['bulan']}<br>"
                    f"<b>Zona:</b> {props['zona']}<br>"
                    f"<b>Tipe Alert:</b> <span style='color:{color}'>{props['jenis_alert']}</span><br>"
                    f"<b>Luas Estimasi:</b> {props['estimasi_ha']:.4f} ha<br>"
                    f"<a href='https://www.google.com/maps/search/?api=1&query={props['gmaps_query']}' target='_blank'>Buka Google Maps</a>"
                )

                folium.Marker(
                    location=[coords[1], coords[0]],
                    popup=folium.Popup(popup_html, max_width=250),
                    icon=folium.Icon(color=color, icon=icon_type),
                ).add_to(m)

        st_folium(m, width=700, height=400, returned_objects=[])

    # 5. Tabel Data Lengkap
    st.write("--- ")
    st.subheader("📊 Tabel Historis Data Resume Bulanan")
    st.dataframe(df, use_container_width=True)
