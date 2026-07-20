import streamlit as st
import sqlite3
import pandas as pd

# Sahifa sozlamalari
st.set_page_config(page_title="AI Kuzatuv Paneli", layout="wide")
st.title("🛡️ Zamonaviy AI Kuzatuv - Admin Paneli")

# Bazaga ulanish
conn = sqlite3.connect('surveillance.db')

try:
    # Barcha ma'lumotlarni o'qib olish
    df = pd.read_sql_query("SELECT * FROM events ORDER BY id DESC", conn)
except:
    df = pd.DataFrame()

# Tepadagi asosiy statistikalar
st.markdown("### 📊 Qisqacha Statistika")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Jami holatlar (Bugun)", len(df))
with col2:
    st.metric("Oxirgi aniqlangan Xavf", df['vaqt'].iloc[0] if not df.empty else "Ma'lumot yo'q")
with col3:
    st.metric("Eng ko'p qoidabuzar ID", df['track_id'].mode()[0] if not df.empty else "N/A")

st.divider()

# Maxsus komandalar qismi
st.markdown("### 🤖 Maxsus Komanda orqali qidiruv")
komanda = st.text_input("Tizimdan nima bilmoqchisiz? (Masalan: 'oxirgi 5', 'id 1', 'barchasi')", placeholder="Buyruqni yozing va Enter bosing...")

# Komandalarni tahlil qilish logikasi
natija_df = df
if komanda:
    komanda = komanda.lower().strip()
    if komanda == 'oxirgi 5':
        natija_df = df.head(5)
        st.success("Tizim javobi: Mana, so'nggi 5 ta qoidabuzarlik ro'yxati.")
    elif 'id' in komanda:
        try:
            qidirilayotgan_id = int(komanda.replace('id', '').strip())
            natija_df = df[df['track_id'] == qidirilayotgan_id]
            st.success(f"Tizim javobi: ID {qidirilayotgan_id} ga tegishli barcha holatlar topildi.")
        except:
            st.warning("ID raqamini to'g'ri kiriting (masalan, 'id 1')")
    elif komanda == 'barchasi':
        natija_df = df
        st.success("Tizim javobi: Barcha ma'lumotlar yuklandi.")
    else:
        st.warning(f"Tizim javobi: '{komanda}' buyrug'i tushunarsiz. 'oxirgi 5', 'id 1' kabi so'zlar ishlating.")

# Jadvalni ko'rsatish
st.dataframe(natija_df, use_container_width=True, hide_index=True)