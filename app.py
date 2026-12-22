from __future__ import annotations

import hashlib
import hmac
from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="ঋণ আদায় ড্যাশবোর্ড",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

REQUIRED_COLUMNS = [
    "Customer ID",
    "Territory",
    "Officer",
    "Outstanding",
    "Overdue Amount",
    "Overdue Days",
    "Collection",
    "Target",
    "Last Payment Date",
]
NUMERIC_COLUMNS = [
    "Outstanding",
    "Overdue Amount",
    "Overdue Days",
    "Collection",
    "Target",
]
NAVY = "#102A43"
BLUE = "#2878B5"
MUTED = "#627D98"
BANGLA_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
DISPLAY_COLUMNS = {
    "Customer ID": "গ্রাহক আইডি",
    "Territory": "অঞ্চল",
    "Officer": "দায়িত্বপ্রাপ্ত কর্মকর্তা",
    "Outstanding": "মোট পাওনা",
    "Overdue Amount": "মেয়াদোত্তীর্ণ বকেয়া",
    "Overdue Days": "বকেয়ার দিন",
    "Collection": "আদায়",
    "Target": "লক্ষ্যমাত্রা",
    "Last Payment Date": "সর্বশেষ পরিশোধের তারিখ",
    "Risk Level": "ঝুঁকির স্তর",
    "Overdue": "বকেয়া",
    "Achievement": "লক্ষ্যমাত্রা অর্জন (%)",
    "Accounts": "গ্রাহক সংখ্যা",
}

st.markdown(
    f"""
    <style>
    .stApp {{ background: #F5F7FA; color: {NAVY}; }}
    [data-testid="stHeader"] {{ background: rgba(245,247,250,0.95); }}
    [data-testid="stSidebar"] {{ background: #FFFFFF; }}
    .block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; }}
    html, body, [class*="css"], [data-testid="stAppViewContainer"] {{
        font-family: "Noto Sans Bengali", "Hind Siliguri", "Nirmala UI", "Vrinda", sans-serif;
    }}
    .dashboard-title {{ color: {NAVY}; font-size: 2rem; font-weight: 750; margin: 0; }}
    .dashboard-subtitle {{ color: {MUTED}; margin-top: .2rem; margin-bottom: 1.25rem; }}
    [data-testid="stMetric"] {{
        background: #FFFFFF; border: 1px solid #D9E2EC; border-radius: 12px;
        padding: 1rem 1.1rem; box-shadow: 0 2px 6px rgba(16,42,67,.04);
    }}
    [data-testid="stMetricLabel"] {{ color: {MUTED}; }}
    [data-testid="stMetricValue"] {{ color: {NAVY}; }}
    div[data-testid="stDataFrame"] {{ border: 1px solid #D9E2EC; border-radius: 10px; }}
    h2, h3 {{ color: {NAVY}; }}
    @media (max-width: 640px) {{
        .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
        .dashboard-title {{ font-size: 1.55rem; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def show_login() -> None:
    """Require a password stored as a salted PBKDF2 hash in Streamlit secrets."""
    try:
        auth = st.secrets["auth"]
        expected_hash = str(auth["password_hash"]).strip().lower()
        salt = bytes.fromhex(str(auth["password_salt"]).strip())
        username = str(auth.get("username", "executive"))
    except (KeyError, FileNotFoundError):
        st.error(
            "লগইন এখনো সেটআপ করা হয়নি। ড্যাশবোর্ড চালুর আগে Streamlit Secrets-এ "
            "[auth] অংশে username, password_salt ও password_hash যোগ করুন।"
        )
        st.code(
            '[auth]\nusername = "executive"\n'
            'password_salt = "paste_your_generated_salt_here"\n'
            'password_hash = "paste_your_generated_hash_here"'
        )
        st.stop()

    st.markdown('<p class="dashboard-title">ঋণ আদায় ড্যাশবোর্ড</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="dashboard-subtitle">নিরাপদ নির্বাহী প্রবেশ</p>',
        unsafe_allow_html=True,
    )
    with st.form("login_form"):
        entered_username = st.text_input("ব্যবহারকারীর নাম", value=username)
        password = st.text_input("পাসওয়ার্ড", type="password")
        submitted = st.form_submit_button("লগ ইন", type="primary", width="stretch")
    if submitted:
        entered_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 310_000
        ).hex()
        valid_user = hmac.compare_digest(entered_username, username)
        valid_password = hmac.compare_digest(entered_hash, expected_hash)
        if valid_user and valid_password:
            st.session_state["authenticated"] = True
            st.rerun()
        st.error("ব্যবহারকারীর নাম অথবা পাসওয়ার্ড সঠিক নয়।")
    st.stop()


def normalize_column_name(value: object) -> str:
    return " ".join(str(value).replace("_", " ").strip().casefold().split())


def load_data(uploaded_file) -> pd.DataFrame:
    if uploaded_file.name.lower().endswith(".csv"):
        frame = pd.read_csv(uploaded_file)
    else:
        frame = pd.read_excel(uploaded_file)
    normalized_required = {normalize_column_name(column): column for column in REQUIRED_COLUMNS}
    rename_map = {
        column: normalized_required[normalize_column_name(column)]
        for column in frame.columns
        if normalize_column_name(column) in normalized_required
    }
    frame = frame.rename(columns=rename_map)
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError("প্রয়োজনীয় কলাম অনুপস্থিত: " + ", ".join(missing))
    return clean_data(frame[REQUIRED_COLUMNS].copy())


def clean_data(frame: pd.DataFrame) -> pd.DataFrame:
    frame["Customer ID"] = frame["Customer ID"].fillna("").astype(str).str.strip()
    frame["Territory"] = frame["Territory"].fillna("Unassigned").astype(str).str.strip()
    frame["Officer"] = frame["Officer"].fillna("Unassigned").astype(str).str.strip()
    frame["Territory"] = frame["Territory"].replace("", "Unassigned")
    frame["Officer"] = frame["Officer"].replace("", "Unassigned")
    for column in NUMERIC_COLUMNS:
        values = (
            frame[column]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("৳", "", regex=False)
            .str.replace("BDT", "", regex=False)
            .str.strip()
        )
        frame[column] = pd.to_numeric(values, errors="coerce")
    invalid_numeric = int(frame[NUMERIC_COLUMNS].isna().sum().sum())
    frame[NUMERIC_COLUMNS] = frame[NUMERIC_COLUMNS].fillna(0)
    frame["Last Payment Date"] = pd.to_datetime(
        frame["Last Payment Date"], errors="coerce", dayfirst=True
    )
    frame.attrs["invalid_numeric_count"] = invalid_numeric
    frame["Risk Level"] = frame.apply(
        lambda row: risk_level(row["Overdue Amount"], row["Overdue Days"]), axis=1
    )
    return frame


def risk_level(overdue_amount: float, days: float) -> str:
    if overdue_amount <= 0:
        return "বকেয়া নেই"
    if days >= 90:
        return "উচ্চ"
    if days >= 61:
        return "মাঝারি"
    return "নিম্ন"


def money(value: float) -> str:
    return f"৳{value:,.0f}".translate(BANGLA_DIGITS)


def format_amount(value: float) -> str:
    return money(value)


def format_percent(value: float) -> str:
    if pd.isna(value):
        return "—"
    return f"{value:,.1f}%".translate(BANGLA_DIGITS)


def build_export(frame: pd.DataFrame, territory_summary: pd.DataFrame, officer_summary: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.rename(columns=DISPLAY_COLUMNS).to_excel(
            writer, index=False, sheet_name="ফিল্টার করা হিসাব"
        )
        territory_summary.rename(columns=DISPLAY_COLUMNS).to_excel(
            writer, index=False, sheet_name="অঞ্চলভিত্তিক সারাংশ"
        )
        officer_summary.rename(columns=DISPLAY_COLUMNS).to_excel(
            writer, index=False, sheet_name="কর্মকর্তাভিত্তিক সারাংশ"
        )
    return output.getvalue()


if not st.session_state.get("authenticated", False):
    show_login()

with st.sidebar:
    st.markdown("### ঋণ আদায়")
    st.caption("নির্বাহী কর্মদক্ষতার সারসংক্ষেপ")
    if st.button("লগ আউট", width="stretch"):
        st.session_state["authenticated"] = False
        st.rerun()
    st.divider()
    data_source = st.radio("ডেটার উৎস", ["ফাইল আপলোড", "নমুনা ডেটা"])
    uploaded_file = None
    if data_source == "ফাইল আপলোড":
        uploaded_file = st.file_uploader(
            "Excel বা CSV ফাইল নির্বাচন করুন",
            type=["xlsx", "csv"],
            help="ফাইলে নির্ধারিত নয়টি কলাম থাকতে হবে।",
        )
    else:
        sample_path = Path(__file__).with_name("sample_credit_data.csv")
        if sample_path.exists():
            uploaded_file = sample_path.open("rb")
        else:
            st.error("sample_credit_data.csv ফাইলটি পাওয়া যায়নি।")

if uploaded_file is None:
    st.markdown('<p class="dashboard-title">ঋণ আদায় ড্যাশবোর্ড</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="dashboard-subtitle">আদায়ের অগ্রগতি দেখতে পোর্টফোলিও ডেটা আপলোড করুন।</p>',
        unsafe_allow_html=True,
    )
    st.info("সাইডবার থেকে Excel/CSV ফাইল আপলোড করুন অথবা নমুনা ডেটা ব্যবহার করে ড্যাশবোর্ড দেখুন।")
    st.stop()

try:
    data = load_data(uploaded_file)
except (ValueError, ImportError, OSError, pd.errors.ParserError) as error:
    st.error(f"নির্বাচিত ফাইলটি পড়া যায়নি: {error}")
    st.stop()
finally:
    if data_source == "নমুনা ডেটা" and uploaded_file is not None:
        uploaded_file.close()

invalid_count = data.attrs.get("invalid_numeric_count", 0)
if invalid_count:
    st.warning(
        f"{invalid_count:,}টি ফাঁকা বা সংখ্যাবহির্ভূত অর্থ/দিনের মান শূন্য হিসেবে ধরা হয়েছে।".translate(
            BANGLA_DIGITS
        )
    )
if data.empty:
    st.warning("আপলোড করা ফাইলে কোনো গ্রাহকের তথ্য নেই।")
    st.stop()

with st.sidebar:
    st.divider()
    st.markdown("#### ফিল্টার")
    territories = sorted(data["Territory"].unique())
    officers = sorted(data["Officer"].unique())
    selected_territories = st.multiselect("অঞ্চল", territories, default=territories)
    selected_officers = st.multiselect(
        "দায়িত্বপ্রাপ্ত কর্মকর্তা", officers, default=officers
    )
    selected_risks = st.multiselect(
        "ঝুঁকির স্তর",
        ["উচ্চ", "মাঝারি", "নিম্ন", "বকেয়া নেই"],
        default=["উচ্চ", "মাঝারি", "নিম্ন", "বকেয়া নেই"],
    )
    search = st.text_input("গ্রাহক আইডি দিয়ে খুঁজুন")

filtered = data[
    data["Territory"].isin(selected_territories)
    & data["Officer"].isin(selected_officers)
    & data["Risk Level"].isin(selected_risks)
]
if search.strip():
    filtered = filtered[
        filtered["Customer ID"].str.contains(search.strip(), case=False, na=False, regex=False)
    ]

st.markdown('<p class="dashboard-title">ঋণ আদায় ড্যাশবোর্ড</p>', unsafe_allow_html=True)
st.markdown(
    f'<p class="dashboard-subtitle">পোর্টফোলিওর কর্মদক্ষতা · {len(filtered):,}টি হিসাব</p>'.translate(
        BANGLA_DIGITS
    ),
    unsafe_allow_html=True,
)
if filtered.empty:
    st.info("নির্বাচিত ফিল্টারে কোনো হিসাব পাওয়া যায়নি। সাইডবারের ফিল্টার পরিবর্তন করুন।")
    st.stop()

total_outstanding = filtered["Outstanding"].sum()
total_overdue = filtered["Overdue Amount"].sum()
total_collection = filtered["Collection"].sum()
total_target = filtered["Target"].sum()
achievement = total_collection / total_target * 100 if total_target > 0 else None

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("মোট পাওনা", money(total_outstanding))
kpi2.metric("মেয়াদোত্তীর্ণ বকেয়া", money(total_overdue))
kpi3.metric("আদায়", money(total_collection))
kpi4.metric(
    "লক্ষ্যমাত্রা অর্জন",
    format_percent(achievement) if achievement is not None else "প্রযোজ্য নয়",
)

st.markdown("### বকেয়ার বয়সভিত্তিক বিশ্লেষণ")
st.caption("বয়সভিত্তিক পরিসরগুলো পরস্পর-অতিক্রম করে না; ৯০+ দিন থেকে শেষ স্তর শুরু।")
aging_labels = ["০-৩০ দিন", "৩১-৬০ দিন", "৬১-৮৯ দিন", "৯০+ দিন"]
aging = filtered.assign(
    Aging_Bucket=pd.cut(
        filtered["Overdue Days"],
        bins=[-float("inf"), 30, 60, 89, float("inf")],
        labels=aging_labels,
        right=True,
    )
)
aging["Aging_Bucket"] = aging["Aging_Bucket"].astype("object")
aging.loc[aging["Overdue Amount"] <= 0, "Aging_Bucket"] = "বকেয়া নেই"
aging_summary = (
    aging.groupby("Aging_Bucket", observed=False)["Overdue Amount"]
    .sum()
    .reindex(aging_labels)
    .fillna(0)
    .rename_axis("বকেয়ার মেয়াদ")
    .reset_index()
)
chart_col1, chart_col2 = st.columns([1.1, 1])
with chart_col1:
    fig = px.bar(
        aging_summary,
        x="বকেয়ার মেয়াদ",
        y="Overdue Amount",
        text="Overdue Amount",
        color_discrete_sequence=[BLUE],
        labels={
            "বকেয়ার মেয়াদ": "বকেয়ার মেয়াদ",
            "Overdue Amount": "বকেয়া (৳)",
        },
    )
    fig.update_traces(texttemplate="৳%{y:,.0f}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        height=330,
        margin=dict(l=10, r=10, t=15, b=10),
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_title=None,
        yaxis_title="বকেয়ার পরিমাণ (টাকা)",
        yaxis=dict(tickprefix="৳", tickformat=","),
        showlegend=False,
    )
    st.plotly_chart(fig, width="stretch")
with chart_col2:
    st.dataframe(
        aging_summary.rename(columns=DISPLAY_COLUMNS).style.format(
            {"মেয়াদোত্তীর্ণ বকেয়া": format_amount}
        ),
        hide_index=True,
        width="stretch",
    )
    st.caption("যেসব হিসাবে বকেয়া নেই, সেগুলো এই বিশ্লেষণে অন্তর্ভুক্ত নয়।")

st.markdown("### অঞ্চলভিত্তিক কর্মদক্ষতা")
territory_summary = (
    filtered.groupby("Territory", as_index=False)
    .agg(
        Outstanding=("Outstanding", "sum"),
        Overdue=("Overdue Amount", "sum"),
        Collection=("Collection", "sum"),
        Target=("Target", "sum"),
    )
)
territory_summary["Achievement"] = (
    territory_summary["Collection"].div(territory_summary["Target"].where(territory_summary["Target"] != 0))
    .mul(100)
)
territory_chart = px.bar(
    territory_summary.sort_values("Collection", ascending=False),
    x="Territory",
    y=["Collection", "Target"],
    barmode="group",
    color_discrete_sequence=[BLUE, "#A9C6DD"],
    labels={
        "Territory": "অঞ্চল",
        "Collection": "আদায়",
        "Target": "লক্ষ্যমাত্রা",
    },
)
territory_chart.update_layout(
    height=350,
    margin=dict(l=10, r=10, t=15, b=10),
    plot_bgcolor="white",
    paper_bgcolor="white",
    yaxis_title="পরিমাণ (টাকা)",
    yaxis=dict(tickprefix="৳", tickformat=","),
    legend_title=None,
)
st.plotly_chart(territory_chart, width="stretch")
territory_table = territory_summary.rename(columns=DISPLAY_COLUMNS)
st.dataframe(
    territory_table.style.format(
        {
            "মোট পাওনা": format_amount,
            "বকেয়া": format_amount,
            "আদায়": format_amount,
            "লক্ষ্যমাত্রা": format_amount,
            "লক্ষ্যমাত্রা অর্জন (%)": format_percent,
        }
    ),
    hide_index=True,
    width="stretch",
)

st.markdown("### কর্মকর্তাভিত্তিক কর্মদক্ষতা")
officer_summary = (
    filtered.groupby(["Officer", "Territory"], as_index=False)
    .agg(
        Accounts=("Customer ID", "nunique"),
        Outstanding=("Outstanding", "sum"),
        Overdue=("Overdue Amount", "sum"),
        Collection=("Collection", "sum"),
        Target=("Target", "sum"),
    )
)
officer_summary["Achievement"] = (
    officer_summary["Collection"].div(officer_summary["Target"].where(officer_summary["Target"] != 0))
    .mul(100)
)
officer_table = officer_summary.sort_values("Collection", ascending=False).rename(
    columns=DISPLAY_COLUMNS
)
st.dataframe(
    officer_table.style.format(
        {
            "মোট পাওনা": format_amount,
            "বকেয়া": format_amount,
            "আদায়": format_amount,
            "লক্ষ্যমাত্রা": format_amount,
            "লক্ষ্যমাত্রা অর্জন (%)": format_percent,
        }
    ),
    hide_index=True,
    width="stretch",
)

st.markdown("### সর্বোচ্চ বকেয়া ২০টি হিসাব")
overdue_accounts = filtered[filtered["Overdue Amount"] > 0].nlargest(
    20, "Overdue Amount"
)
display_columns = [
    "Customer ID",
    "Territory",
    "Officer",
    "Outstanding",
    "Overdue Amount",
    "Overdue Days",
    "Risk Level",
    "Last Payment Date",
]
overdue_table = overdue_accounts[display_columns].sort_values(
    "Overdue Amount", ascending=False
).rename(columns=DISPLAY_COLUMNS)
st.dataframe(
    overdue_table.style.format(
        {
            "মোট পাওনা": format_amount,
            "মেয়াদোত্তীর্ণ বকেয়া": format_amount,
            "বকেয়ার দিন": lambda value: f"{value:,.0f}".translate(BANGLA_DIGITS),
            "সর্বশেষ পরিশোধের তারিখ": lambda value: (
                value.strftime("%d/%m/%Y").translate(BANGLA_DIGITS)
                if pd.notna(value)
                else "—"
            ),
        }
    ),
    hide_index=True,
    width="stretch",
)
if overdue_accounts.empty:
    st.caption("বর্তমান নির্বাচনে কোনো বকেয়া হিসাব নেই।")

export_data = build_export(filtered, territory_summary, officer_summary)
st.download_button(
    "ফিল্টার করা প্রতিবেদন ডাউনলোড করুন (Excel)",
    data=export_data,
    file_name="credit_recovery_report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
    width="stretch",
)
st.caption("সব অর্থের পরিমাণ বাংলাদেশি টাকায় (৳)। ড্যাশবোর্ডের ডেটা এই অ্যাপে স্থায়ীভাবে সংরক্ষণ করা হয় না।")
