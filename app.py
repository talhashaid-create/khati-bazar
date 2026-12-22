import io
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Credit Recovery Dashboard", layout="wide")
NAVY = "#0B2A4A"
COLS = ["Customer ID", "Territory", "Officer", "Outstanding", "Overdue Amount",
        "Overdue Days", "Collection", "Target", "Last Payment Date"]
NUM = ["Outstanding", "Overdue Amount", "Overdue Days", "Collection", "Target"]

# Password is kept in Streamlit secrets, never in the code
try:
    password = st.secrets["password"]
except Exception:
    st.error("Set a password in Streamlit secrets first: password = \"...\"")
    st.stop()
if not st.session_state.get("ok"):
    st.title("Credit Recovery Dashboard")
    entered = st.text_input("Password", type="password")
    if entered == password:
        st.session_state.ok = True
        st.rerun()
    elif entered:
        st.error("Wrong password. Try again.")
    st.stop()

@st.cache_data
def sample():
    r, n = np.random.default_rng(1), 200
    out = r.integers(50_000, 2_000_000, n)
    days = r.integers(0, 180, n)
    target = r.integers(10_000, 200_000, n)
    return pd.DataFrame({
        "Customer ID": [f"C{i:04d}" for i in range(1, n + 1)],
        "Territory": r.choice(["Dhaka", "Chattogram", "Rajshahi", "Khulna"], n),
        "Officer": r.choice([f"Officer {c}" for c in "ABCDEF"], n),
        "Outstanding": out,
        "Overdue Amount": np.where(days > 0, (out * r.uniform(0.05, 0.6, n)).astype(int), 0),
        "Overdue Days": days,
        "Collection": (target * r.uniform(0.3, 1.1, n)).astype(int),
        "Target": target,
        "Last Payment Date": pd.Timestamp("2026-12-01") - pd.to_timedelta(days, unit="D"),
    })

st.title("Credit Recovery Dashboard")
file = st.sidebar.file_uploader("Upload Excel or CSV", type=["xlsx", "csv"])
if file:
    df = pd.read_csv(file) if file.name.lower().endswith(".csv") else pd.read_excel(file)
    df.columns = df.columns.astype(str).str.strip()
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        st.error("Add these columns to your file: " + ", ".join(missing))
        st.stop()
else:
    df = sample()
    st.info("Showing dummy sample data. Upload a file to see your own.")

for c in NUM:
    df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
bad = int(df[NUM].isna().any(axis=1).sum())
if bad:
    st.warning(f"{bad} rows have blank or non-numeric values, counted as 0. Check your file.")
df[NUM] = df[NUM].fillna(0)
df[["Territory", "Officer"]] = df[["Territory", "Officer"]].fillna("Not set").astype(str)
df["Aging"] = pd.cut(df["Overdue Days"], [-np.inf, 0, 30, 60, 90, np.inf],
                     labels=["Current", "1-30", "31-60", "61-90", "90+"]).astype(str)
df["Risk"] = np.select([df["Overdue Days"] > 90, df["Overdue Days"] > 30], ["High", "Medium"], "Low")

for col in ["Territory", "Officer", "Risk"]:
    chosen = st.sidebar.multiselect(col, sorted(df[col].unique()))
    if chosen:
        df = df[df[col].isin(chosen)]
if df.empty:
    st.warning("No accounts match these filters. Remove a filter.")
    st.stop()

def taka(x):
    if x >= 1e7:
        return f"৳{x / 1e7:.2f} Cr"
    if x >= 1e5:
        return f"৳{x / 1e5:.2f} Lac"
    return f"৳{x:,.0f}"

target = df["Target"].sum()
k = st.columns(4)
k[0].metric("Total outstanding", taka(df["Outstanding"].sum()), border=True)
k[1].metric("Total overdue", taka(df["Overdue Amount"].sum()), border=True)
k[2].metric("Collection", taka(df["Collection"].sum()), border=True)
k[3].metric("Achievement", f"{df['Collection'].sum() / target:.1%}" if target else "N/A", border=True)

def show(fig, where):
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
    where.plotly_chart(fig, use_container_width=True)

a, b = st.columns(2)
aging = df.groupby("Aging")["Overdue Amount"].sum().reindex(["1-30", "31-60", "61-90", "90+"], fill_value=0).reset_index()
show(px.bar(aging, x="Aging", y="Overdue Amount", title="Overdue by age (days)",
            color_discrete_sequence=[NAVY]), a)
for col, where in [("Territory", b), ("Officer", st)]:
    g = df.groupby(col)[["Collection", "Target"]].sum().reset_index()
    show(px.bar(g, x=col, y=["Collection", "Target"], barmode="group",
                title=f"Collection vs target by {col.lower()}",
                color_discrete_sequence=[NAVY, "#9DB4CC"]), where)

st.subheader("Top 20 overdue accounts")
top = df[df["Overdue Amount"] > 0].nlargest(20, "Overdue Amount")[COLS + ["Risk"]]
st.dataframe(top, hide_index=True, use_container_width=True)

buf = io.BytesIO()
df.to_excel(buf, index=False)
st.download_button("Download filtered data (Excel)", buf.getvalue(), "recovery_report.xlsx")
