import streamlit as st
from supabase import create_client
from datetime import datetime

# --- KONFIGURACJA ---
st.set_page_config(page_title="Magazyn Personalizowany", layout="wide")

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
        try:
            res = supabase.table("magazyn").select("*").order("data_dodania", desc=True).execute()
            return res.data if res.data else []
        except Exception as e:
            st.error(f"Błąd bazy: {e}")
            return []

    dane = pobierz_dane()
    
    # Dynamiczne wyciąganie kategorii z tego, co już jest w bazie
    istniejace_kategorie = sorted(list(set(p.get('kategoria', 'Ogólne') for p in dane))) if dane else ["Ogólne"]

    # --- PANEL BOCZNY (DODAWANIE) ---
    with st.sidebar:
        st.header("➕ Dodaj Produkt")
        with st.form("add_form", clear_on_submit=True):
            n = st.text_input("Nazwa produktu")
            
            # ZMIANA: Teraz wpisujesz kategorię ręcznie
            kat = st.text_input("Kategoria (wpisz nową lub istniejącą)", placeholder="np. Spożywcze, Narzędzia...")
            
            i = st.number_input("Ilość", min_value=1)
            c = st.number_input("Cena (zł)", min_value=0.0, format="%.2f")
            d = st.date_input("Data", value=datetime.now())
            
            if st.form_submit_button("Zapisz w magazynie"):
                if n and kat:
                    supabase.table("magazyn").insert({
                        "nazwa": n, "kategoria": kat.capitalize(), "ilosc": i, "cena": c, "data_dodania": str(d)
                    }).execute()
                    st.rerun()
                else:
                    st.warning("Uzupełnij nazwę i kategorię!")

    # --- WIDOK GŁÓWNY ---
    st.title("📦 System Zarządzania Magazynem")

    if dane:
        # --- WYSZUKIWANIE I DYNAMICZNE FILTROWANIE ---
        col_f1, col_f2 = st.columns([2, 1])
        szukaj = col_f1.text_input("🔍 Szukaj po nazwie...", "")
        
        # Filtr pokazuje tylko to, co faktycznie wpisałeś do bazy
        filtr_kat = col_f2.selectbox("📁 Wybierz kategorię z bazy", ["Wszystkie"] + istniejace_kategorie)

        # Logika filtrowania
        produkty = [p for p in dane if szukaj.lower() in p['nazwa'].lower()]
        if filtr_kat != "Wszystkie":
            produkty = [p for p in produkty if p.get('kategoria') == filtr_kat]

        # Statystyki
        total_val = sum(p['ilosc'] * p['cena'] for p in produkty)
        st.subheader(f"Wartość dla widoku: {total_val:,.2f} zł")
        st.divider()

        # --- LISTA PRODUKTÓW ---
        for p in produkty:
            c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
            with c1:
                st.write(f"**{p['nazwa']}**")
                st.caption(f"🏷️ {p.get('kategoria', 'Ogólne')} | 📅 {p['data_dodania']}")
            
            c2.write(f"{p['ilosc']} szt. x {p['cena']:.2f} zł")
            c3.write(f"Wartość: **{p['ilosc'] * p['cena']:.2f} zł**")
            
            with c4:
                b1, b2 = st.columns(2)
                # EDYCJA
                with b1.popover("✏️"):
                    nowa_n = st.text_input("Nazwa", p['nazwa'], key=f"n_{p['id']}")
                    nowa_k = st.text_input("Kategoria", p.get('kategoria', 'Ogólne'), key=f"k_{p['id']}")
                    nowa_c = st.number_input("Cena", value=float(p['cena']), key=f"c_{p['id']}")
                    if st.button("Zapisz", key=f"s_{p['id']}"):
                        supabase.table("magazyn").update({"nazwa": nowa_n, "kategoria": nowa_k, "cena": nowa_c}).eq("id", p['id']).execute()
                        st.rerun()

                # USUWANIE
                with b2.popover("🗑️"):
                    ile = st.number_input("Ile sztuk?", 1, p['ilosc'], key=f"d_{p['id']}")
                    if st.button("Odejmij", key=f"del_{p['id']}", use_container_width=True):
                        nowa_il = p['ilosc'] - ile
                        if nowa_il <= 0:
                            supabase.table("magazyn").delete().eq("id", p['id']).execute()
                        else:
                            supabase.table("magazyn").update({"ilosc": nowa_il}).eq("id", p['id']).execute()
                        st.rerun()
    else:
        st.info("Magazyn jest pusty. Wpisz pierwszy produkt i kategorię w bocznym panelu.")
