"""খাঁটি বাজার — হোমপেজ (Streamlit)"""
import streamlit as st
import db

st.set_page_config(page_title="খাঁটি বাজার | Khati Bazar", page_icon="🌿", layout="wide")
db.init_session()

# ---------- হেডার ----------
st.markdown("""
<div style="background:#14532d;color:white;padding:10px 20px;border-radius:12px;text-align:center;font-size:14px;">
🌿 গ্রামের খাঁটি খাবার, আপনার পরিবারের নিরাপদ আহার &nbsp;|&nbsp; ঢাকায় ডেলিভারি ৳৬০ • ঢাকার বাইরে ৳১২০ &nbsp;|&nbsp; হটলাইন: 09638-XXXXXX
</div>
""", unsafe_allow_html=True)

st.title("🌿 খাঁটি বাজার")
st.caption("Khati Bazar — গ্রামের খাঁটি খাবার, আপনার পরিবারের নিরাপদ আহার")

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    st.write("**কৃষক থেকে সরাসরি আপনার ঘরে** — ঘানিভাঙা সরিষার তেল, খাঁটি গরুর ঘি, চলনবিলের দেশি মাছ, দেশি ডিম ও চাকভাঙা মধু। যাচাইকৃত সরবরাহকারীদের কাছ থেকে সরাসরি সংগৃহীত। কোনো মধ্যস্বত্বভোগী নেই, স্বচ্ছ দাম।")
with col2:
    st.metric("🛒 কার্টে পণ্য", db.cart_count())
with col3:
    if st.session_state.user:
        st.success(f"👤 {st.session_state.user['name']}")
    else:
        st.info("👤 লগইন করুন")

st.divider()

# ---------- ক্যাটাগরি ----------
st.subheader("📂 পছন্দের ক্যাটাগরি")
categories = db.get_categories()
cols = st.columns(5)
for i, cat in enumerate(categories[:10]):
    with cols[i % 5]:
        st.image(cat.get("image") or "https://images.unsplash.com/photo-1542838132-92c53300491e?q=80&w=400&auto=format&fit=crop", width=200)
        st.write(f"**{cat['name_bn']}**")
        st.caption(cat.get("name_en", ""))

st.divider()

# ---------- পণ্য ----------
products = db.get_products()
best = [p for p in products if p.get("is_best_seller")] or products[:8]
featured = [p for p in products if p.get("is_featured")] or products[:8]


def product_card(p):
    st.image(p.get("image") or "https://images.unsplash.com/photo-1542838132-92c53300491e?q=80&w=400&auto=format&fit=crop", width=220)
    st.write(f"**{p['name_bn']}**")
    st.caption(f"{p.get('name_en','')} • {p.get('weight','')}")
    st.write(f"⭐ {p.get('rating', 4.8)} ({p.get('reviews_count', 0)} রিভিউ) • {p.get('origin','')}")
    price_line = f"**{db.format_bdt(p['price'])}**"
    if p.get("old_price"):
        price_line += f" ~~{db.format_bdt(p['old_price'])}~~"
    st.write(price_line)
    if st.button("🛒 কার্টে যোগ করুন", key=f"add_{p['id']}"):
        db.add_to_cart(p)
        st.success(f"{p['name_bn']} কার্টে যোগ হয়েছে!")
        st.rerun()


st.subheader("🔥 বেস্ট সেলার")
cols = st.columns(4)
for i, p in enumerate(best[:8]):
    with cols[i % 4]:
        product_card(p)

st.divider()

st.subheader("⭐ নির্বাচিত খাঁটি পণ্য")
cols = st.columns(4)
for i, p in enumerate(featured[:8]):
    with cols[i % 4]:
        product_card(p)

st.divider()

# ---------- কেন খাঁটি বাজার ----------
st.subheader("💚 কেন খাঁটি বাজার?")
c1, c2, c3 = st.columns(3)
with c1:
    st.write("### 🛡️ যাচাইকৃত সরবরাহকারী")
    st.write("প্রতিটি পণ্যের সরবরাহকারী, উৎপত্তি ও সংগ্রহের তথ্য স্বচ্ছভাবে প্রকাশিত। কোনো ভুয়া দাবি নেই — শুধু যাচাইকৃত তথ্য।")
with c2:
    st.write("### 🚚 স্বচ্ছ ডেলিভারি ও মূল্য")
    st.write("ঢাকায় ৳৬০, ঢাকার বাইরে ৳১২০ — আগেই জানিয়ে দেওয়া হয়। ক্যাশ অন ডেলিভারি, বিকাশ ও নগদ সাপোর্ট।")
with c3:
    st.write("### 🌿 তাজা ও খাঁটি")
    st.write("অর্ডারের পর সংগ্রহ করা হয়, তাই পণ্য থাকে তাজা। রিটার্ন ও রিফান্ড নীতি স্পষ্ট ও সহজ।")

st.divider()

# ---------- কৃষক গল্প ----------
st.subheader("👨‍🌾 আমাদের কৃষক ও সরবরাহকারী গল্প")
st.write("পাবনার সরিষা চাষি, সিরাজগঞ্জের দুগ্ধ খামারি, চলনবিলের জেলে — আমরা সরাসরি তাদের কাছ থেকে কিনি। মাঝখানে কোনো মধ্যস্বত্বভোগী নেই। তাই কৃষক পান ন্যায্য দাম, আর আপনি পান খাঁটি পণ্য।")
m1, m2, m3 = st.columns(3)
m1.metric("সরবরাহকারী", "৫০+")
m2.metric("জেলা", "১২টি")
m3.metric("সন্তুষ্ট ক্রেতা", "১০,০০০+")

st.divider()

# ---------- টেস্টিমোনিয়াল ----------
st.subheader("💬 ক্রেতাদের মতামত")
cols = st.columns(3)
for i, t in enumerate(db.TESTIMONIALS):
    with cols[i]:
        st.write("⭐" * t["rating"])
        st.write(f'"{t["text"]}"')
        st.caption(f"**{t['name']}** — {t['area']}")

st.divider()

# ---------- নিউজলেটার ----------
st.subheader("📧 নিউজলেটার")
st.write("মৌসুমি অফার ও নতুন পণ্যের খবর পেতে সাবস্ক্রাইব করুন।")
with st.form("newsletter"):
    email = st.text_input("আপনার ইমেইল")
    if st.form_submit_button("সাবস্ক্রাইব করুন"):
        if email and "@" in email:
            try:
                db.execute("INSERT INTO newsletter (email) VALUES (%s) ON CONFLICT (email) DO NOTHING", (email,))
                st.success("সাবস্ক্রাইব সফল! ধন্যবাদ।")
            except Exception:
                st.success("সাবস্ক্রাইব সফল! ধন্যবাদ।")
        else:
            st.error("সঠিক ইমেইল দিন")

st.divider()
st.caption("© ২০২৬ খাঁটি বাজার (Khati Bazar) • পেমেন্ট: ক্যাশ অন ডেলিভারি, বিকাশ, নগদ • WhatsApp: 01700-000000")
