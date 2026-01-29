import streamlit as st
import pandas as pd
import requests
from datetime import datetime

# -----------------------
# SABİTLER
# -----------------------
KG_TO_OUNCE = 32.1507466

METALS = {
    "Altın": "gc.f",
    "Gümüş": "si.f",
    "Bakır": "hg.f",
    "Platin": "pl.f",
    "Paladyum": "pa.f"
}

# -----------------------
# VERİ ÇEKME
# -----------------------
@st.cache_data(ttl=60)
def get_comex_price(symbol):
    url = f"https://stooq.pl/q/l/?s={symbol}&f=sd2t2ohlcv&h&e=csv"
    r = requests.get(url)
    lines = r.text.splitlines()
    headers = lines[0].split(",")
    values = lines[1].split(",")
    data = dict(zip(headers, values))
    return float(data["Close"])

@st.cache_data(ttl=300)
def get_usd_cny():
    url = "https://api.exchangerate.host/latest?base=USD&symbols=CNY"
    r = requests.get(url).json()
    return float(r["rates"]["CNY"])

# -----------------------
# ARBİTRAJ HESABI
# -----------------------
def calculate(shfe_cny_kg, comex_usd_oz, usd_cny, threshold):
    shfe_usd_oz = (shfe_cny_kg / KG_TO_OUNCE) / usd_cny
    diff = shfe_usd_oz - comex_usd_oz
    pct = diff / comex_usd_oz

    if pct > threshold:
        signal = "🔴 SAT"
    elif pct < -threshold:
        signal = "🟢 AL"
    else:
        signal = "⚪ NÖTR"

    return shfe_usd_oz, diff, pct, signal

# -----------------------
# STREAMLIT UI
# -----------------------
st.set_page_config(
    page_title="Emtia Arbitraj Dashboard",
    layout="wide"
)

st.title("📊 Profesyonel Emtia Arbitraj Dashboard")
st.caption("Shanghai (SHFE) – COMEX canlı arbitraj analizi")

usd_cny = get_usd_cny()
st.metric("USD / CNY", round(usd_cny, 4))

threshold = st.slider(
    "Arbitraj Alarm Eşiği (%)",
    min_value=0.2,
    max_value=3.0,
    value=1.0,
    step=0.1
) / 100

st.divider()

results = []

with st.form("shfe_prices"):
    st.subheader("🔢 SHFE Fiyatları (CNY / KG)")
    shfe_inputs = {}
    cols = st.columns(5)

    for col, metal in zip(cols, METALS.keys()):
        shfe_inputs[metal] = col.number_input(
            metal,
            min_value=0.0,
            step=100.0
        )

    submitted = st.form_submit_button("Hesapla")

if submitted:
    for metal, symbol in METALS.items():
        comex = get_comex_price(symbol)
        shfe = shfe_inputs[metal]

        if shfe <= 0:
            continue

        shfe_usd_oz, diff, pct, signal = calculate(
            shfe, comex, usd_cny, threshold
        )

        results.append({
            "Emtia": metal,
            "SHFE (CNY/KG)": round(shfe, 2),
            "COMEX (USD/ONS)": round(comex, 2),
            "SHFE (USD/ONS)": round(shfe_usd_oz, 2),
            "Fark ($)": round(diff, 2),
            "Fark (%)": round(pct * 100, 2),
            "Sinyal": signal
        })

    df = pd.DataFrame(results)

    st.subheader("📈 Arbitraj Sonuçları")
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    alarms = df[df["Sinyal"].str.contains("AL|SAT")]
    if not alarms.empty:
        st.error("🚨 ARBİTRAJ FIRSATI TESPİT EDİLDİ!")
        st.dataframe(alarms, use_container_width=True)

st.caption(f"Son güncelleme: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
