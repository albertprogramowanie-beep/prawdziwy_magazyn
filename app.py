import streamlit as st
from supabase import create_client
from datetime import datetime

# --- KONFIGURACJA ---
st.set_page_config(page_title="Pro Magazyn Tabelaryczny", layout="wide")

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
    
    def pobierz_dane():
        try:
            # Pobieranie danych z bazy
            res = supabase.table("magazyn").select("*").order("data_dodania", desc=True).execute()
            return res.data if res.data else []
        except Exception as e:
            st.error(f"Błąd bazy: {e}")
            return []

    dane = pobierz_dane()
    istniejace_kategorie = sorted(list(set(p.get('kategoria', 'Ogólne') for p in dane))) if dane else ["Ogólne"]

    # --- PANEL BOCZNY ---
    with st.sidebar:
        st.header("➕ Dodaj Produkt")
        with st.form("add_form", clear_on_submit=True):
            n = st.text_input("Nazwa produktu")
            kat = st.text_input("Kategoria", placeholder="np. Dom, Praca...")
            i = st.number_input("Ilość", min_value=1)
            c = st.number_input("Cena za szt. (zł)", min_value=0.0, format="%.2f")
            d = st.date_input("Data", value=datetime.now())
            if st.form_submit_button("Zapisz"):
                if n and kat:
                    supabase.table("magazyn").insert({
                        "nazwa": n, "kategoria": kat.capitalize(), "ilosc": i, "cena": c, "data_dodania": str(d)
                    }).execute()
                    st.rerun()

    # --- WIDOK GŁÓWNY ---
    st.title("📦 Magazyn - Widok Tabeli")

    if dane:
        # Filtrowanie
        col_f1, col_f2 = st.columns([2, 1])
        szukaj = col_f1.text_input("🔍 Szukaj po nazwie...", "")
        filtr_kat = col_f2.selectbox("📁 Kategoria", ["Wszystkie"] + istniejace_kategorie)

        produkty = [p for p in dane if szukaj.lower() in p['nazwa'].lower()]
        if filtr_kat != "Wszystkie":
            produkty = [p for p in produkty if p.get('kategoria') == filtr_kat]

        # NAGŁÓWKI TABELI
        st.divider()
        h_col1, h_col2, h_col3, h_col4, h_col5, h_col6 = st.columns([3, 2, 2, 2, 2, 2])
        h_col1.markdown("**Nazwa i Kategoria**")
        h_col2.markdown("**Ilość**")
        h_col3.markdown("**Cena**")
        h_col4.markdown("**Suma**")
        h_col5.markdown("**Data dodania**")
        h_col6.markdown("**Akcje**")
        st.divider()

        # WIERSZE DANYCH
        for p in produkty:
            col1, col2, col3, col4, col5, col6 = st.columns([3, 2, 2, 2, 2, 2])
            
            # Kolumna 1: Nazwa i Kategoria
            with col1:
                st.write(f"**{p['nazwa']}**")
                st.caption(f"🏷️ {p.get('kategoria', 'Ogólne')}")
            
            # Kolumna 2: Ilość
            col2.write(f"{p['ilosc']} szt.")
            
            # Kolumna 3: Cena
            col3.write(f"{p['cena']:.2f} zł")
            
            # Kolumna 4: Wartość całkowita
            suma = p['ilosc'] * p['cena']
            col4.write(f"**{suma:.2f} zł**")
            
            # Kolumna 5: Data
            col5.write(f"{p['data_dodania']}")
            
            # Kolumna 6: Przyciski
            with col6:
                b1, b2 = st.columns(2)
                with b1.popover("✏️"):
                    # Formularz edycji
                    nowa_n = st.text_input("Nazwa", p['nazwa'], key=f"n_{p['id']}")
                    nowa_c = st.number_input("Cena", value=float(p['cena']), key=f"c_{p['id']}")
                    if st.button("Zapisz", key=f"s_{p['id']}"):
                        supabase.table("magazyn").update({"nazwa": nowa_n, "cena": nowa_c}).eq("id", p['id']).execute()
                        st.rerun()
                
                with b2.popover("🗑️"):
                    # Formularz usuwania
                    ile = st.number_input("Ile odjąć?", 1, p['ilosc'], key=f"d_{p['id']}")
                    if st.button("OK", key=f"del_{p['id']}", use_container_width=True):
                        nowa_il = p['ilosc'] - ile
                        if nowa_il <= 0:
                            supabase.table("magazyn").delete().eq("id", p['id']).execute()
                        else:
                            supabase.table("magazyn").update({"ilosc": nowa_il}).eq("id", p['id']).execute()
                        st.rerun()
        
        st.divider()
        total_all = sum(p['ilosc'] * p['cena'] for p in produkty)
        st.subheader(f"💰 Łączna wartość wyświetlanych towarów: {total_all:,.2f} zł")
        
    else:
        st.info("Magazyn jest pusty.")
