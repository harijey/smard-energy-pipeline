import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from smard_energy_pipeline.db.mysql import get_connection

st.set_page_config(
    page_title="SMARD Germany Grid Analytics",
    layout="wide",
)


@st.cache_data(ttl=300)
def load_energy_data() -> pd.DataFrame:
    query = """
        SELECT
            ts_utc,
            MAX(CASE WHEN filter_id = 410 THEN value END) AS load_mwh,
            MAX(CASE WHEN filter_id = 4068 THEN value END) AS solar_mwh,
            MAX(CASE WHEN filter_id = 4067 THEN value END) AS wind_onshore_mwh,
            MAX(CASE WHEN filter_id = 1225 THEN value END) AS wind_offshore_mwh
        FROM energy_measurements
        WHERE region = 'DE' AND resolution = 'hour'
        GROUP BY ts_utc
        ORDER BY ts_utc ASC;
    """
    with get_connection() as conn:
        df = pd.read_sql(query, conn)

    if df.empty:
        return df

    df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
    # Keep only rows where all four core series overlap
    df = df.dropna(
        subset=["load_mwh", "solar_mwh", "wind_onshore_mwh", "wind_offshore_mwh"]
    ).copy()

    df["renewables_mwh"] = (
        df["solar_mwh"] + df["wind_onshore_mwh"] + df["wind_offshore_mwh"]
    )
    df["renewable_share_pct"] = (df["renewables_mwh"] / df["load_mwh"]) * 100
    df["residual_load_mwh"] = df["load_mwh"] - df["renewables_mwh"]
    return df


st.title("Germany Electricity Grid: Load vs. Solar & Wind")
st.caption("Source: Bundesnetzagentur SMARD API • Stored in MySQL (`smard_energy`)")

df = load_energy_data()

if df.empty:
    st.warning(
        "No overlapping hourly records found in MySQL. Run `python -m smard_energy_pipeline.main` first."
    )
    st.stop()

# Sidebar date filter
min_date = df["ts_utc"].min().date()
max_date = df["ts_utc"].max().date()
date_range = st.sidebar.date_input(
    "Filter date range (UTC)",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if len(date_range) == 2:
    start_date, end_date = date_range
    mask = (df["ts_utc"].dt.date >= start_date) & (df["ts_utc"].dt.date <= end_date)
    filtered = df.loc[mask]
else:
    filtered = df

# KPI Row
avg_load = filtered["load_mwh"].mean()
avg_share = filtered["renewable_share_pct"].mean()
peak_load = filtered["load_mwh"].max()
avg_residual = filtered["residual_load_mwh"].mean()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Avg Hourly Load", f"{avg_load:,.0f} MWh")
col2.metric("Peak Hourly Load", f"{peak_load:,.0f} MWh")
col3.metric("Avg Renewable Share", f"{avg_share:.1f}%")
col4.metric("Avg Residual Load", f"{avg_residual:,.0f} MWh")

# Main Chart: Load vs Stacked Solar & Wind
fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=filtered["ts_utc"],
        y=filtered["solar_mwh"],
        mode="lines",
        name="Solar (PV)",
        stackgroup="renewables",
        line={"color": "#F4B400", "width": 1},
    )
)
fig.add_trace(
    go.Scatter(
        x=filtered["ts_utc"],
        y=filtered["wind_onshore_mwh"],
        mode="lines",
        name="Wind Onshore",
        stackgroup="renewables",
        line={"color": "#4285F4", "width": 1},
    )
)
fig.add_trace(
    go.Scatter(
        x=filtered["ts_utc"],
        y=filtered["wind_offshore_mwh"],
        mode="lines",
        name="Wind Offshore",
        stackgroup="renewables",
        line={"color": "#0F9D58", "width": 1},
    )
)
fig.add_trace(
    go.Scatter(
        x=filtered["ts_utc"],
        y=filtered["load_mwh"],
        mode="lines",
        name="Total Grid Load",
        line={"color": "#E8EAED", "width": 2.5},
    )
)

fig.update_layout(
    xaxis_title="Timestamp (UTC)",
    yaxis_title="Energy (MWh)",
    hovermode="x unified",
    legend={
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.08,
        "xanchor": "left",
        "x": 0,
    },
    margin={"l": 0, "r": 0, "t": 50, "b": 0},
)

st.plotly_chart(fig, use_container_width=True)

# Raw Data Expander
with st.expander("Inspect aligned hourly records"):
    st.dataframe(
        filtered.sort_values("ts_utc", ascending=False), use_container_width=True
    )
