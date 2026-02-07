import streamlit as st
from supabase import create_client
from datetime import datetime

# --- KONFIGURACJA ---
st.set_page_config(page_title="Pro Magazyn", layout="wide")

# --- LISTA KATEGORII (Możesz tu dodać własne) ---
KATEGORIE = ["Spożywcze", "Narzędzia", "Elektronika", "Chemia", "Inne"]

def sprawdz_haslo():
    if "zalogowano" not in st.session_state:
        st.session_state["zalogowano"] = False
    if not st.session_state["zalogowano"]:
        st.title("🔒 Magazyn Chroniony")
        haslo = st.text_input("Hasło:", type="password")
        if st.button("Zaloguj"):
            if haslo == st.secrets["APP_PASSWORD"]:
                st.session_state["zalogowano"] = True
                st.rerun()
            else:
                st.error("❌ Błędne hasło!")
        return False
    return True

@st.cache_resource
def get_supabase():
    url = st.secrets["SUPABASE_URL"].strip()
    key = st.secrets["SUPABASE_KEY"].strip()
    return create_client(url, key)

if sprawdz_haslo():
    supabase = get_supabase()
    
    # --- FUNKCJE BAZY ---
    def pobierz_dane():
        res = supabase.table("magazyn").select("*").order("data_dodania", desc=True).execute()
        return res.data if res.data else []

    # --- PANEL BOCZNY (DODAWANIE) ---
    with st.sidebar:
        st.header("➕ Dodaj Produkt")
        with st.form("add_form", clear_on_submit=True):
            n = st.text_input("Nazwa")
            kat = st.selectbox("Kategoria", KATEGORIE)
            i = st.number_input("Ilość", min_value=1)
            c = st.number_input("Cena (zł)", min_value=0.0)
            d = st.date_input("Data", value=datetime.now())
            if st.form_submit_button("Zapisz"):
                if n:
                    supabase.table("magazyn").insert({
                        "nazwa": n, "kategoria": kat, "ilosc": i, "cena": c, "data_dodania": str(d)
                    }).execute()
                    st.rerun()

    # --- WIDOK GŁÓWNY ---
    st.title("📦 Panel Zarządzania Magazynem")
    dane = pobierz_dane()

    if dane:
        # --- WYSZUKIWANIE I FILTROWANIE ---
        col_f1, col_f2 = st.columns([2, 1])
        szukaj = col_f1.text_input("🔍 Szukaj po nazwie...", "")
        filtr_kat = col_f2.selectbox("📁 Filtruj kategorię", ["Wszystkie"] + KATEGORIE)

        # Logika filtrowania
        produkty = [p for p in dane if szukaj.lower() in p['nazwa'].lower()]
        if filtr_kat != "Wszystkie":
            produkty = [p for p in produkty if p['kategoria'] == filtr_kat]

        # Statystyki przefiltrowane
        total_val = sum(p['ilosc'] * p['cena'] for p in produkty)
        st.subheader(f"Wartość widocznych produktów: {total_val:,.2f} zł")
        st.divider()

        # --- LISTA ---
        for p in produkty:
            c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
            with c1:
                st.write(f"**{p['nazwa']}**")
                st.caption(f"🏷️ {p.get('kategoria', 'Ogólne')} | 📅 {p['data_dodania']}")
            
            c2.write(f"{p['ilosc']} szt. x {p['cena']:.2f} zł")
            c3.write(f"Suma: **{p['ilosc'] * p['cena']:.2f} zł**")
            
            with c4:
                btn_col1, btn_col2 = st.columns(2)
                # EDYCJA
                with btn_col1.popover("✏️ Edytuj"):
                    nowa_nazwa = st.text_input("Nowa nazwa", p['nazwa'], key=f"edit_n_{p['id']}")
                    nowa_kat = st.selectbox("Nowa kategoria", KATEGORIE, index=KATEGORIE.index(p['kategoria']) if p['kategoria'] in KATEGORIE else 0, key=f"edit_k_{p['id']}")
                    nowa_cena = st.number_input("Nowa cena", value=float(p['cena']), key=f"edit_c_{p['id']}")
                    if st.button("Zapisz zmiany", key=f"save_{p['id']}"):
                        supabase.table("magazyn").update({"nazwa": nowa_nazwa, "kategoria": nowa_kat, "cena": nowa_cena}).eq("id", p['id']).execute()
                        st.rerun()

                # ZDEJMOWANIE / USUWANIE
                with btn_col2.popover("🗑️ Usuń"):
                    ile = st.number_input("Ile odjąć?", 1, p['ilosc'], key=f"del_{p['id']}")
                    if st.button("Potwierdź", key=f"btn_{p['id']}", use_container_width=True):
                        nowa_il = p['ilosc'] - ile
                        if nowa_il <= 0:
                            supabase.table("magazyn").delete().eq("id", p['id']).execute()
                        else:
                            supabase.table("magazyn").update({"ilosc": nowa_il}).eq("id", p['id']).execute()
                        st.rerun()
    else:
        st.info("Brak produktów w magazynie.")
