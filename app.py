import streamlit as st
from supabase import create_client
from datetime import datetime

# --- LOGOWANIE HASŁEM ---
def sprawdz_haslo():
    if "zalogowano" not in st.session_state:
        st.session_state["zalogowano"] = False

    if not st.session_state["zalogowano"]:
        st.title("🔒 Magazyn Chroniony Hasłem")
        haslo = st.text_input("Podaj hasło dostępu:", type="password")
        if st.button("Zaloguj"):
            if haslo == st.secrets["APP_PASSWORD"]:
                st.session_state["zalogowano"] = True
                st.rerun()
            else:
                st.error("❌ Niepoprawne hasło!")
        return False
    return True

# --- POŁĄCZENIE Z BAZĄ ---
@st.cache_resource
def get_supabase():
    url = st.secrets["SUPABASE_URL"].strip()
    key = st.secrets["SUPABASE_KEY"].strip()
    return create_client(url, key)

# --- START APLIKACJI ---
if sprawdz_haslo():
    supabase = get_supabase()
    st.title("📦 System Zarządzania Magazynem v2")

    # Funkcja pobierania z poprawką sortowania
    def pobierz_produkty():
        res = supabase.table("magazyn").select("*").order("data_dodania", desc=True).execute()
        return res.data if res.data else []

    # PANEL BOCZNY: Dodawanie
    with st.sidebar:
        st.header("➕ Dodaj produkt")
        with st.form("dodaj_form", clear_on_submit=True):
            n = st.text_input("Nazwa")
            i = st.number_input("Ilość", min_value=1)
            c = st.number_input("Cena (PLN)", min_value=0.0)
            d = st.date_input("Data dodania", value=datetime.now())
            if st.form_submit_button("Zapisz w bazie"):
                if n:
                    supabase.table("magazyn").insert({"nazwa":n, "ilosc":i, "cena":c, "data_dodania":str(d)}).execute()
                    st.rerun()
        if st.button("Wyloguj"):
            st.session_state["zalogowano"] = False
            st.rerun()

    # WIDOK GŁÓWNY: Statystyki i Lista
    produkty = pobierz_produkty()
    if produkty:
        total_val = sum(p['ilosc'] * p['cena'] for p in produkty)
        total_qty = sum(p['ilosc'] for p in produkty)
        
        c1, c2 = st.columns(2)
        c1.metric("Łączna ilość", f"{total_qty} szt.")
        c2.metric("Wartość magazynu", f"{total_val:,.2f} zł")
        st.divider()

        for p in produkty:
            col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
            col1.write(f"**{p['nazwa']}** \n📅 {p['data_dodania']}")
            col2.write(f"{p['ilosc']} szt.")
            col3.write(f"{p['ilosc'] * p['cena']:.2f} zł")
            
            # CZĘŚCIOWE USUWANIE
            with col4.popover("⚙️ Zarządzaj"):
                ile_usun = st.number_input("Ile sztuk odjąć?", 1, p['ilosc'], key=f"d_{p['id']}")
                if st.button("Zdejmij ze stanu", key=f"b_{p['id']}", use_container_width=True):
                    nowa_ilosc = p['ilosc'] - ile_usun
                    if nowa_ilosc <= 0:
                        supabase.table("magazyn").delete().eq("id", p['id']).execute()
                    else:
                        supabase.table("magazyn").update({"ilosc": nowa_ilosc}).eq("id", p['id']).execute()
                    st.rerun()
                if st.button("Usuń całkowicie", key=f"all_{p['id']}", type="primary", use_container_width=True):
                    supabase.table("magazyn").delete().eq("id", p['id']).execute()
                    st.rerun()
    else:
        st.info("Magazyn jest pusty.")
