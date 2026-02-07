import streamlit as st
from supabase import create_client
from datetime import datetime

# --- KONFIGURACJA ---
st.set_page_config(page_title="Pro Magazyn v6", layout="wide")

# Funkcja pomocnicza do tworzenia grubych nagłówków
def stylizowany_naglowek(tekst):
    st.markdown(f"""
        <p style='font-size: 16px; font-weight: 900; color: #31333F; margin-bottom: -10px; text-transform: uppercase;'>
            {tekst}
        </p>
    """, unsafe_allow_html=True)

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
            kat = st.text_input("Kategoria")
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
    st.title("📦 Magazyn")

    if dane:
        # --- FILTROWANIE ---
        col_f1, col_f2 = st.columns([2, 1])
        szukaj = col_f1.text_input("🔍 Szukaj...", "")
        filtr_kat = col_f2.selectbox("📁 Filtruj kategorię", ["Wszystkie"] + istniejace_kategorie)

        produkty = [p for p in dane if szukaj.lower() in p['nazwa'].lower()]
        if filtr_kat != "Wszystkie":
            produkty = [p for p in produkty if p.get('kategoria') == filtr_kat]

        # --- STATYSTYKI NA GÓRZE (Mniej eksponowane) ---
        total_val = sum(p['ilosc'] * p['cena'] for p in produkty)
        total_items = sum(p['ilosc'] for p in produkty)
        
        st.write(f"Wartość produktów: **{total_val:,.2f} zł** | Łącznie: **{total_items} sztuk** | Pozycji: **{len(produkty)}**")
        st.divider()

        # --- NAGŁÓWKI TABELI ---
        # Szare tło dla paska nagłówków dla lepszej czytelności
        st.markdown("<div style='background-color: #f8f9fb; padding: 12px; border-radius: 4px; border: 1px solid #e6e9ef;'>", unsafe_allow_html=True)
        h_col1, h_col2, h_col3, h_col4, h_col5, h_col6 = st.columns([3, 1.5, 1.5, 1.5, 2, 2])
        with h_col1: stylizowany_naglowek("Produkt")
        with h_col2: stylizowany_naglowek("Ilość")
        with h_col3: stylizowany_naglowek("Cena")
        with h_col4: stylizowany_naglowek("Suma")
        with h_col5: stylizowany_naglowek("Data")
        with h_col6: stylizowany_naglowek("Akcje")
        st.markdown("</div>", unsafe_allow_html=True)
        st.write("") 

        # --- WIERSZE DANYCH ---
        for p in produkty:
            col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1.5, 1.5, 2, 2])
            
            with col1:
                st.markdown(f"**{p['nazwa']}**")
                st.caption(f"🏷️ {p.get('kategoria', 'Ogólne')}")
            
            col2.write(f"{p['ilosc']} szt.")
            col3.write(f"{p['cena']:.2f} zł")
            
            suma = p['ilosc'] * p['cena']
            col4.markdown(f"**{suma:.2f} zł**")
            
            col5.write(f"{p['data_dodania']}")
            
            with col6:
                b1, b2 = st.columns(2)
                with b1.popover("✏️"):
                    nowa_n = st.text_input("Nazwa", p['nazwa'], key=f"n_{p['id']}")
                    nowa_c = st.number_input("Cena", value=float(p['cena']), key=f"c_{p['id']}")
                    if st.button("Zapisz", key=f"s_{p['id']}"):
                        supabase.table("magazyn").update({"nazwa": nowa_n, "cena": nowa_c}).eq("id", p['id']).execute()
                        st.rerun()
                
                with b2.popover("🗑️"):
                    ile = st.number_input("Odejmij", 1, p['ilosc'], key=f"d_{p['id']}")
                    if st.button("OK", key=f"del_{p['id']}", use_container_width=True):
                        nowa_il = p['ilosc'] - ile
                        if nowa_il <= 0:
                            supabase.table("magazyn").delete().eq("id", p['id']).execute()
                        else:
                            supabase.table("magazyn").update({"ilosc": nowa_il}).eq("id", p['id']).execute()
                        st.rerun()
            st.divider()
        
    else:
        st.info("Magazyn jest pusty.")
