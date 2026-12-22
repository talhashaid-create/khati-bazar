"""
খাঁটি বাজার — Streamlit Admin Panel
====================================
Next.js স্টোরফ্রন্টের সাথে একই PostgreSQL ডাটাবেস ব্যবহার করে
অ্যাডমিন ড্যাশবোর্ড (Streamlit Community Cloud-এ ডিপ্লয় করা যাবে)।

চালানোর নিয়ম:
  pip install -r requirements.txt
  streamlit run streamlit_app.py
"""
import os
import streamlit as st
import pandas as pd

st.set_page_config(page_title="খাঁটি বাজার — Admin", page_icon="🌿", layout="wide")

st.title("🌿 খাঁটি বাজার — অ্যাডমিন প্যানেল")
st.caption("Khati Bazar Admin • Streamlit")

DATABASE_URL = os.environ.get("DATABASE_URL") or st.secrets.get("DATABASE_URL", "")

if not DATABASE_URL:
    st.error("DATABASE_URL সেট করা হয়নি। Streamlit Secrets-এ DATABASE_URL যোগ করুন।")
    st.stop()

try:
    import psycopg2
    conn = psycopg2.connect(DATABASE_URL)
except Exception as e:
    st.error(f"ডাটাবেস সংযোগ ব্যর্থ: {e}")
    st.stop()


def q(sql):
    return pd.read_sql(sql, conn)


# --- Stats ---
try:
    orders = q("SELECT * FROM orders ORDER BY id DESC")
    products = q("SELECT * FROM products ORDER BY id DESC")
    users = q("SELECT id, name, email, phone, role, created_at FROM users ORDER BY id DESC")
    coupons = q("SELECT * FROM coupons ORDER BY id DESC")

    total_sales = int(orders[orders["status"] != "cancelled"]["total"].sum()) if len(orders) else 0
    pending = int((orders["status"] == "pending").sum()) if len(orders) else 0
    completed = int(orders["status"].isin(["delivered", "completed"]).sum()) if len(orders) else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("মোট বিক্রি (৳)", f"{total_sales:,}")
    c2.metric("মোট অর্ডার", len(orders))
    c3.metric("অপেক্ষমাণ", pending)
    c4.metric("সম্পন্ন", completed)

    tab1, tab2, tab3, tab4 = st.tabs(["📦 পণ্য", "🛒 অর্ডার", "👥 ক্রেতা", "🎟️ কুপন"])

    with tab1:
        st.subheader("পণ্য তালিকা")
        if len(products):
            st.dataframe(products[["id", "name_bn", "name_en", "price", "stock", "origin"]], use_container_width=True)
        else:
            st.info("ডাটাবেসে এখনও পণ্য নেই। Next.js অ্যাডমিন প্যানেল থেকে যোগ করুন।")

        st.divider()
        st.subheader("নতুন পণ্য যোগ করুন")
        with st.form("add_product"):
            name_bn = st.text_input("বাংলা নাম *")
            name_en = st.text_input("English name *")
            price = st.number_input("দাম (৳) *", min_value=1, value=100)
            stock = st.number_input("স্টক", min_value=0, value=20)
            image = st.text_input("ছবির URL")
            origin = st.text_input("উৎপত্তি")
            desc = st.text_area("বিবরণ")
            submitted = st.form_submit_button("যোগ করুন")
            if submitted:
                if not name_bn or not name_en:
                    st.warning("বাংলা ও English নাম দিন")
                else:
                    slug = name_en.lower().replace(" ", "-")
                    cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO products (name_bn, name_en, slug, description, price, image, stock, origin) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (slug) DO NOTHING",
                        (name_bn, name_en, slug, desc, int(price), image or "https://images.unsplash.com/photo-1542838132-92c53300491e?q=80&w=800&auto=format&fit=crop", int(stock), origin),
                    )
                    conn.commit()
                    st.success("পণ্য যোগ হয়েছে! পেজ রিফ্রেশ করুন।")

    with tab2:
        st.subheader("অর্ডার তালিকা")
        if len(orders):
            st.dataframe(orders[["id", "order_number", "customer_name", "phone", "total", "status", "payment_method", "created_at"]], use_container_width=True)
            st.divider()
            st.subheader("অর্ডার স্ট্যাটাস আপডেট")
            oid = st.number_input("অর্ডার ID", min_value=1, value=int(orders.iloc[0]["id"]))
            new_status = st.selectbox("নতুন স্ট্যাটাস", ["pending", "confirmed", "shipped", "delivered", "cancelled"])
            if st.button("স্ট্যাটাস আপডেট করুন"):
                cur = conn.cursor()
                cur.execute("UPDATE orders SET status=%s, updated_at=NOW() WHERE id=%s", (new_status, int(oid)))
                conn.commit()
                st.success("আপডেট হয়েছে!")
        else:
            st.info("এখনও কোনো অর্ডার নেই।")

    with tab3:
        st.subheader("ক্রেতা তালিকা")
        if len(users):
            st.dataframe(users, use_container_width=True)
        else:
            st.info("এখনও কোনো ইউজার নেই।")

    with tab4:
        st.subheader("কুপন তালিকা")
        if len(coupons):
            st.dataframe(coupons, use_container_width=True)
        else:
            st.info("কোনো কুপন নেই। ডেমো কুপন: KHATI10")
        st.divider()
        with st.form("add_coupon"):
            code = st.text_input("কুপন কোড *")
            dtype = st.selectbox("ধরন", ["percent", "fixed"])
            dval = st.number_input("ছাড়ের পরিমাণ", min_value=1, value=10)
            min_order = st.number_input("সর্বনিম্ন অর্ডার (৳)", min_value=0, value=500)
            if st.form_submit_button("কুপন তৈরি করুন"):
                if code:
                    cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO coupons (code, discount_type, discount_value, min_order, active) VALUES (%s,%s,%s,%s,true) ON CONFLICT (code) DO NOTHING",
                        (code.upper(), dtype, int(dval), int(min_order)),
                    )
                    conn.commit()
                    st.success("কুপন তৈরি হয়েছে!")

    st.divider()
    st.caption("স্টোরফ্রন্ট: Next.js (Vercel) • অ্যাডমিন: Streamlit • ডাটাবেস: PostgreSQL")
except Exception as e:
    st.error(f"ডাটা লোডে সমস্যা: {e}")
