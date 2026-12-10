import json
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from pymongo import MongoClient


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="PIKACHU ENERGY PULSE | Energy Analytics",
    page_icon="⚡",
    layout="wide"
)

CSS_PATH = Path("assets/dashboard.css")

if not CSS_PATH.exists():
    st.error(
        "File CSS tidak ditemukan. Pastikan file berada di "
        "'assets/dashboard.css' di dalam folder proyek."
    )
    st.stop()

css = CSS_PATH.read_text(encoding="utf-8")

# CSS untuk halaman utama Streamlit
st.markdown(
    f"<style>{css}</style>",
    unsafe_allow_html=True
)


# =========================================================
# 2. MONGODB ATLAS CONNECTION
# =========================================================

@st.cache_resource
def connect_mongodb(uri):
    mongo_client = MongoClient(
        uri,
        serverSelectionTimeoutMS=10000
    )
    mongo_client.admin.command("ping")
    return mongo_client


try:
    mongo_uri = st.secrets["MONGO_URI"]
    client = connect_mongodb(mongo_uri)

    db = client["BigData_Energy"]
    collection = db["energy_monitoring"]

    documents = list(
        collection.find(
            {},
            {"_id": 0}
        ).sort("Unix", 1)
    )

    df = pd.DataFrame(documents)

    if df.empty:
        st.error("Tidak ada data pada collection energy_monitoring.")
        st.stop()

except Exception as error:
    st.error(f"Gagal terhubung atau membaca MongoDB Atlas: {error}")
    st.stop()


# =========================================================
# 3. DATA PREPARATION
# =========================================================

appliances = [f"Appliance{i}" for i in range(1, 10)]

required_columns = (
    ["Time", "Aggregate", "TotalAppliance"] + appliances
)

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    st.error(
        "Kolom berikut tidak ditemukan di MongoDB: "
        + ", ".join(missing_columns)
    )
    st.stop()

df["Time"] = pd.to_datetime(df["Time"], errors="coerce")

numeric_columns = ["Aggregate", "TotalAppliance"] + appliances

for column in numeric_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

df = df.dropna(subset=["Time", "Aggregate", "TotalAppliance"])

if df.empty:
    st.error("Data tidak valid setelah proses persiapan.")
    st.stop()


# =========================================================
# 4. DESCRIPTIVE ANALYTICS
# =========================================================

# Tren rata-rata daya per interval 5 menit
trend_df = (
    df.set_index("Time")[["Aggregate", "TotalAppliance"]]
    .resample("5min")
    .mean()
    .dropna()
    .reset_index()
)

# Rata-rata daya setiap appliance
appliance_mean = (
    df[appliances]
    .mean()
    .fillna(0)
)

# Frekuensi aktivitas: jumlah record dengan daya > 0
activity_percent = (
    (df[appliances] > 0)
    .mean()
    .fillna(0)
    .mul(100)
)

# Korelasi
correlation_columns = ["Aggregate", "TotalAppliance"] + appliances
correlation_matrix = (
    df[correlation_columns]
    .corr()
    .fillna(0)
)

# Ringkasan KPI
total_records = len(df)
average_aggregate = float(df["Aggregate"].mean())
maximum_aggregate = float(df["Aggregate"].max())
average_appliance = float(df["TotalAppliance"].mean())

start_time = df["Time"].min()
end_time = df["Time"].max()


# =========================================================
# 5. PREPARE DATA FOR FRONTEND
# =========================================================

payload = {
    "trend": {
        "time": trend_df["Time"].dt.strftime("%H:%M").tolist(),
        "aggregate": trend_df["Aggregate"].round(2).fillna(0).tolist(),
        "appliance": trend_df["TotalAppliance"].round(2).fillna(0).tolist()
    },
    "appliance": {
        "labels": appliance_mean.index.tolist(),
        "values": appliance_mean.round(2).tolist()
    },
    "activity": {
        "labels": activity_percent.index.tolist(),
        "values": activity_percent.round(2).tolist()
    },
    "correlation": {
        "labels": correlation_matrix.columns.tolist(),
        "values": correlation_matrix.round(3).values.tolist()
    },
    "table": (
        df.head(100)
        .assign(Time=lambda data: data["Time"].dt.strftime("%Y-%m-%d %H:%M:%S"))
        [["Time", "Aggregate"] + appliances + ["TotalAppliance"]]
        .round(2)
        .to_dict(orient="records")
    )
}

# JSON aman untuk disisipkan ke JavaScript
data_json = json.dumps(
    payload,
    ensure_ascii=False,
    allow_nan=False
).replace("</", "<\\/")


# =========================================================
# 6. DASHBOARD HEADER
# =========================================================

st.markdown(
    """
    <div class="hero">
        <div class="hero-mascot" aria-label="Maskot Pikachu">
            <svg viewBox="0 0 150 145" role="img" aria-label="Ilustrasi maskot Pikachu">
                <path d="M43 48 L25 5 Q22 -1 31 3 L65 29 Z" fill="#ffe600" stroke="#b88b00" stroke-width="3"/>
                <path d="M107 48 L125 5 Q128 -1 119 3 L85 29 Z" fill="#ffe600" stroke="#b88b00" stroke-width="3"/>
                <path d="M24 7 L31 3 L39 22 L30 25 Z M126 7 L119 3 L111 22 L120 25 Z" fill="#24200b"/>
                <ellipse cx="75" cy="82" rx="54" ry="49" fill="#ffe600" stroke="#b88b00" stroke-width="3"/>
                <ellipse cx="47" cy="88" rx="12" ry="10" fill="#ff5148"/>
                <ellipse cx="103" cy="88" rx="12" ry="10" fill="#ff5148"/>
                <ellipse cx="59" cy="69" rx="5" ry="8" fill="#211d0b"/>
                <ellipse cx="91" cy="69" rx="5" ry="8" fill="#211d0b"/>
                <circle cx="60" cy="66" r="2" fill="#fff8d6"/>
                <circle cx="92" cy="66" r="2" fill="#fff8d6"/>
                <path d="M71 82 Q75 78 79 82 Q75 88 71 82" fill="#35290a"/>
                <path d="M64 99 Q75 108 86 99" fill="none" stroke="#6d4b00" stroke-width="3" stroke-linecap="round"/>
                <path d="M15 113 L4 126 L22 124 L28 140 L40 121" fill="#ffe600" stroke="#b88b00" stroke-width="2"/>
                <path d="M135 113 L146 126 L128 124 L122 140 L110 121" fill="#ffe600" stroke="#b88b00" stroke-width="2"/>
            </svg>
            <span class="mascot-spark">⚡</span>
        </div>
        <div class="hero-copy">
            <div class="hero-eyebrow">⚡ PIKACHU POWERED • BIG DATA ANALYTICS</div>
            <h1>ENERGY <span>PULSE</span></h1>
            <p>
                Smart Household Energy Analytics<br>
                Monitoring dan Analisis Konsumsi Energi Listrik Rumah Tangga
            </p>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.success(
    f"MongoDB Atlas Connected • {total_records:,} records loaded"
)

st.caption(
    f"Periode sampel: {start_time:%d %b %Y %H:%M:%S} "
    f"sampai {end_time:%d %b %Y %H:%M:%S} "
    "| Analisis Deskriptif"
)


# =========================================================
# 7. KPI CARDS
# =========================================================

st.subheader("Ringkasan Konsumsi Listrik")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric("Total Data", f"{total_records:,}")
kpi2.metric("Rata-rata Aggregate", f"{average_aggregate:,.2f} W")
kpi3.metric("Daya Tertinggi", f"{maximum_aggregate:,.0f} W")
kpi4.metric("Rata-rata Total Appliance", f"{average_appliance:,.2f} W")


# =========================================================
# 8. FRONTEND: PLOTLY.JS + HTML TABLE + EXTERNAL CSS
# =========================================================

html = """
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>

<style>
""" + css + """
/* Layout khusus komponen dashboard */
.dashboard-content {
    display: grid;
    gap: 20px;
    color: #fffbe6;
}

.dashboard-content .chart-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
}

.dashboard-content .chart-panel {
    min-width: 0;
    overflow: hidden;
}

.dashboard-content .chart {
    width: 100%;
    height: 350px;
}

.dashboard-content .table-wrap {
    width: 100%;
    max-height: 520px;
    overflow: auto;
}

.dashboard-content table {
    width: 100%;
    border-collapse: collapse;
    white-space: nowrap;
    font-size: 12px;
}

.dashboard-content thead {
    position: sticky;
    top: 0;
    z-index: 2;
    background: #29240b;
}

.dashboard-content th {
    color: #ffe600;
    text-align: left;
    padding: 14px 12px;
    border-bottom: 1px solid #665717;
}

.dashboard-content td {
    color: #f3edc4;
    padding: 12px;
    border-bottom: 1px solid #3b3412;
}

.dashboard-content tbody tr:nth-child(even) {
    background: #211e0b;
}

.dashboard-content tbody tr:nth-child(odd) {
    background: #151509;
}

.dashboard-content tbody tr:hover {
    background: #40370b;
}

.dashboard-content .panel-heading {
    color: #fffbe6;
    font-size: 17px;
    font-weight: 750;
    margin: 0 0 12px 0;
}

.dashboard-content .panel-subtitle {
    color: #b7ad72;
    font-size: 12px;
    margin: -5px 0 12px 0;
}

@media (max-width: 850px) {
    .dashboard-content .chart-grid {
        grid-template-columns: 1fr;
    }
}
</style>
</head>

<body>

<div class="dashboard-content">

    <div class="chart-grid">

        <section class="panel chart-panel">
            <div class="panel-heading">01 · Tren Konsumsi Listrik</div>
            <div class="panel-subtitle">
                Rata-rata daya setiap interval lima menit
            </div>
            <div id="trendChart" class="chart"></div>
        </section>

        <section class="panel chart-panel">
            <div class="panel-heading">02 · Rata-rata Konsumsi Peralatan</div>
            <div class="panel-subtitle">
                Perbandingan rata-rata daya sembilan appliance
            </div>
            <div id="applianceChart" class="chart"></div>
        </section>

        <section class="panel chart-panel">
            <div class="panel-heading">03 · Frekuensi Aktivitas Peralatan</div>
            <div class="panel-subtitle">
                Persentase record dengan daya lebih besar dari nol
            </div>
            <div id="activityChart" class="chart"></div>
        </section>

        <section class="panel chart-panel">
            <div class="panel-heading">04 · Korelasi Konsumsi Listrik</div>
            <div class="panel-subtitle">
                Hubungan linear antarvariabel konsumsi
            </div>
            <div id="correlationChart" class="chart"></div>
        </section>

    </div>

    <section class="panel">
        <div class="panel-heading">05 · Riwayat Data Konsumsi</div>
        <div class="panel-subtitle">
            Menampilkan 100 record pertama dari MongoDB Atlas
        </div>
        <div class="table-wrap">
            <table>
                <thead id="tableHead"></thead>
                <tbody id="tableBody"></tbody>
            </table>
        </div>
    </section>

</div>

<script>
const DATA = """ + data_json + """;

const baseLayout = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {
        family: "Inter, Arial, sans-serif",
        color: "#fff8d6",
        size: 11
    },
    margin: {l: 55, r: 20, t: 15, b: 55},
    autosize: true,
    hoverlabel: {
        bgcolor: "#29240b",
        bordercolor: "#ffe600",
        font: {color: "#fffdf2"}
    }
};

const config = {
    responsive: true,
    displaylogo: false,
    modeBarButtonsToRemove: ["lasso2d", "select2d"]
};

const axisStyle = {
    gridcolor: "rgba(125,160,190,0.15)",
    zerolinecolor: "rgba(125,160,190,0.2)",
    linecolor: "rgba(125,160,190,0.2)"
};

// 1. CONSUMPTION TREND
Plotly.newPlot("trendChart", [
    {
        x: DATA.trend.time,
        y: DATA.trend.aggregate,
        type: "scatter",
        mode: "lines",
        name: "Aggregate",
        line: {color: "#ffe600", width: 2.7},
        fill: "tozeroy",
        fillcolor: "rgba(53,214,232,0.08)"
    },
    {
        x: DATA.trend.time,
        y: DATA.trend.appliance,
        type: "scatter",
        mode: "lines",
        name: "Total Appliance",
        line: {color: "#ffbd00", width: 2.5}
    }
], {
    ...baseLayout,
    xaxis: {title: "Waktu", ...axisStyle},
    yaxis: {title: "Daya (Watt)", ...axisStyle},
    legend: {orientation: "h", y: -0.25}
}, config);


// 2. AVERAGE APPLIANCE CONSUMPTION
Plotly.newPlot("applianceChart", [{
    x: DATA.appliance.labels,
    y: DATA.appliance.values,
    type: "bar",
    marker: {
        color: DATA.appliance.values,
        colorscale: [
            [0, "#8a7100"],
            [1, "#ffe600"]
        ],
        line: {color: "rgba(255,255,255,0.12)", width: 1}
    },
    text: DATA.appliance.values.map(v => v.toFixed(2)),
    textposition: "outside",
    cliponaxis: false,
    hovertemplate: "%{x}<br>Rata-rata: %{y:.2f} W<extra></extra>"
}], {
    ...baseLayout,
    xaxis: {title: "Peralatan", ...axisStyle},
    yaxis: {title: "Rata-rata daya (W)", ...axisStyle},
    margin: {l: 55, r: 20, t: 30, b: 55}
}, config);


// 3. ACTIVITY FREQUENCY
Plotly.newPlot("activityChart", [{
    x: DATA.activity.labels,
    y: DATA.activity.values,
    type: "bar",
    marker: {
        color: "#ffbd00",
        line: {color: "rgba(255,255,255,0.12)", width: 1}
    },
    text: DATA.activity.values.map(v => v.toFixed(2) + "%"),
    textposition: "outside",
    cliponaxis: false,
    hovertemplate: "%{x}<br>Aktivitas: %{y:.2f}%<extra></extra>"
}], {
    ...baseLayout,
    xaxis: {title: "Peralatan", ...axisStyle},
    yaxis: {
        title: "Frekuensi aktivitas (%)",
        range: [0, 110],
        ...axisStyle
    },
    margin: {l: 55, r: 20, t: 30, b: 55}
}, config);


// 4. CORRELATION HEATMAP
Plotly.newPlot("correlationChart", [{
    z: DATA.correlation.values,
    x: DATA.correlation.labels,
    y: DATA.correlation.labels,
    type: "heatmap",
    zmin: -1,
    zmax: 1,
    colorscale: [
        [0, "#8f7400"],
        [0.5, "#211e0b"],
        [1, "#ffdf00"]
    ],
    text: DATA.correlation.values.map(row =>
        row.map(value => value.toFixed(2))
    ),
    texttemplate: "%{text}",
    hovertemplate: "%{y} × %{x}<br>Korelasi: %{z:.3f}<extra></extra>",
    colorbar: {
        title: "Korelasi",
        tickfont: {color: "#fff8d6"}
    }
}], {
    ...baseLayout,
    margin: {l: 125, r: 25, t: 15, b: 105},
    xaxis: {
        tickangle: -45,
        ...axisStyle
    },
    yaxis: {
        autorange: "reversed",
        ...axisStyle
    }
}, config);


// 5. HTML DATA TABLE
const columns = Object.keys(DATA.table[0] || {});
const tableHead = document.getElementById("tableHead");
const tableBody = document.getElementById("tableBody");

const headerRow = document.createElement("tr");

columns.forEach(column => {
    const th = document.createElement("th");
    th.textContent = column;
    headerRow.appendChild(th);
});

tableHead.appendChild(headerRow);

DATA.table.forEach(row => {
    const tr = document.createElement("tr");

    columns.forEach(column => {
        const td = document.createElement("td");
        td.textContent = row[column] ?? "-";
        tr.appendChild(td);
    });

    tableBody.appendChild(tr);
});
</script>

</body>
</html>
"""

components.html(
    html,
    height=1600,
    scrolling=True
)


# =========================================================
# 9. FOOTER
# =========================================================

st.divider()

st.caption(
    "ENERGY PULSE | Big Data Project | Descriptive Analytics"
)
