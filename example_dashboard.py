# Auto-generated Streamlit dashboard
# Source: tableau_to_streamlit.py
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Sales Performance Dashboard", layout="wide")

_data = None  # populated by <!-- data: path --> annotations

st.title("Sales Performance Dashboard")
st.header("Overview")
st.markdown("""This dashboard summarises quarterly sales performance across regions and product lines.""")
st.divider()
_data = pd.read_csv("sales_data.csv")
_col0, _col1, _col2 = st.columns(3)
with _col0:
    st.metric("Total Revenue", "$4.2M", "+12%")
with _col1:
    st.metric("Orders", "18,450", "+5%")
with _col2:
    st.metric("Avg Order Value", "$227", "+7%")
st.divider()
st.header("Filters")
if _data is not None and "Region" in _data.columns:
    _opts = ["(All)"] + _data["Region"].dropna().unique().tolist()
    _sel  = st.selectbox("Region", _opts)
    if _sel != "(All)":
        _data = _data[_data["Region"] == _sel]
else:
    st.warning("Filter column \"Region\" not found in data.")
if _data is not None and "Category" in _data.columns:
    _opts = _data["Category"].dropna().unique().tolist()
    _sel  = st.multiselect("Category", _opts, default=_opts)
    _data = _data[_data["Category"].isin(_sel)]
else:
    st.warning("Filter column \"Category\" not found in data.")
if _data is not None and "Quarter" in _data.columns:
    _opts = ["(All)"] + _data["Quarter"].dropna().unique().tolist()
    _sel  = st.selectbox("Quarter", _opts)
    if _sel != "(All)":
        _data = _data[_data["Quarter"] == _sel]
else:
    st.warning("Filter column \"Quarter\" not found in data.")
st.divider()
st.header("Revenue by Region")
st.subheader("Revenue by Region")
_chart_df = _data if _data is not None else pd.DataFrame(
    {"x": range(10), "y": [i**2 for i in range(10)]}
)
st.bar_chart(_chart_df, x="Region" if "Region" in _chart_df.columns else None, y="Revenue" if "Revenue" in _chart_df.columns else None)
st.header("Monthly Trend")
st.subheader("Monthly Revenue Trend")
_chart_df = _data if _data is not None else pd.DataFrame(
    {"x": range(10), "y": [i**2 for i in range(10)]}
)
st.line_chart(_chart_df, x="Month" if "Month" in _chart_df.columns else None, y="Revenue" if "Revenue" in _chart_df.columns else None)
st.divider()
st.header("Top Products")
_df = pd.DataFrame(
    [["Widget Alpha", "3,200", "$512,000", "+18%"], ["Widget Beta", "2,100", "$378,000", "+9%"], ["Gadget Pro", "1,850", "$296,000", "+22%"], ["Gadget Lite", "1,400", "$168,000", "-3%"]],
    columns=["Product", "Units Sold", "Revenue", "Growth"],
)
st.dataframe(_df, use_container_width=True)
st.divider()
st.header("Regional Breakdown")
st.subheader("North Region")
st.markdown("""Revenue for the North region grew 15% year-over-year, driven by strong enterprise
sales in Q3 and Q4.""")
st.subheader("North Region Trend")
_chart_df = _data if _data is not None else pd.DataFrame(
    {"x": range(10), "y": [i**2 for i in range(10)]}
)
st.area_chart(_chart_df, x="Month" if "Month" in _chart_df.columns else None, y="Revenue" if "Revenue" in _chart_df.columns else None)
st.subheader("South Region")
st.markdown("""The South region saw moderate growth of 8%, with consumer sales outperforming
the enterprise segment.""")
st.divider()
st.header("Notes")
st.info("""Strong Q4 performance was influenced by end-of-year promotions.""")
st.info("""Full raw data is available in the data warehouse.""")
st.code("""SELECT region, SUM(revenue) AS total
FROM sales
GROUP BY region
ORDER BY total DESC;""", language="sql")
