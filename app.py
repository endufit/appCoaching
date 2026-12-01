import streamlit as st
import streamlit.components.v1 as components
import datetime
import inspect
import re
import unicodedata
import gspread
import pandas as pd
import requests
import altair as alt
from google.oauth2.service_account import Credentials
from streamlit_cookies_controller import CookieController

# 1. CONFIGURAZIONE PAGINA
st.set_page_config(
    page_title="Diario Allenamento",
    page_icon="🏋️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 2. INIZIALIZZA IL CONTROLLER DEI COOKIE
controller = CookieController()

# --- TEMA ENDUFIT PREMIUM + AVATAR TONDO IN BARRA (100% CSS NATIVO) & TIMER AFFIANCATI ---
st.markdown(
    """
    <style>
        /* Forza dark mode nativo su iOS/Android ed elimina qualsiasi fascia bianca sotto/sopra la tastiera */
        :root, html, body, #root,
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stBottom"],
        [data-testid="stBottomBlockContainer"],
        section.main,
        [data-testid="stHeader"] {
            color-scheme: dark !important;
            background-color: #050A18 !important;
        }

        /* Nasconde solo l'iframe JS di servizio (height="0"), lasciando visibili i timer senza bordi bianchi */
        iframe[height="0"],
        div[data-testid="stElementContainer"]:has(iframe[height="0"]) {
            display: none !important;
            height: 0 !important;
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        div[data-testid="stExpander"] iframe {
            border: none !important;
            background: transparent !important;
            border-radius: 14px !important;
            display: block !important;
        }

        /* Spazio extra in fondo per poter traslare in alto anche l'ultimo esercizio/campo */
        section[data-testid="stMain"] .block-container,
        div[data-testid="stAppViewContainer"] .block-container,
        .main .block-container {
            padding-bottom: 80vh !important;
        }

        /* Colore testi globali */
        h1, h2, h3, h4, h5, label,
        div[data-testid="stWidgetLabel"] p,
        div[data-testid="stMarkdownContainer"] p {
            color: #ffffff !important;
        }

        /* --- CERCHIO CON IMMAGINE ESERCIZIO ACCANTO AL TITOLO NELLA BARRA EXPANDER --- */
        div[data-testid="stElementContainer"]:has(.es-avatar-hook) {
            height: 12px !important;
            min-height: 12px !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
        }
        .es-avatar-hook {
            display: none !important;
        }

        /* Rende il cerchio direttamente su summary::before passando l'URL via CSS variable dal div precedente */
        div[data-testid="stElementContainer"]:has(.es-avatar-hook) + div[data-testid="stElementContainer"] div[data-testid="stExpander"] summary::before {
            content: "" !important;
            display: inline-block !important;
            width: 44px !important;
            height: 44px !important;
            min-width: 44px !important;
            max-width: 44px !important;
            border-radius: 50% !important;
            background-color: #ffffff !important;
            background-image: var(--es-avatar-url, none) !important;
            background-size: cover !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            border: 2px solid #2997ff !important;
            box-shadow: 0 3px 10px rgba(0, 0, 0, 0.45) !important;
            margin-right: 12px !important;
            flex-shrink: 0 !important;
            order: 1 !important;
        }

        div[data-testid="stElementContainer"]:has(.es-avatar-hook) + div[data-testid="stElementContainer"] div[data-testid="stExpander"] summary > span:first-child {
            order: 0 !important;
            margin-right: 10px !important;
        }
        div[data-testid="stElementContainer"]:has(.es-avatar-hook) + div[data-testid="stElementContainer"] div[data-testid="stExpander"] summary > span:last-child {
            order: 2 !important;
            flex: 1 1 auto !important;
            min-width: 0 !important;
        }

        /* --- TABELLA SERIE 3 COLONNE PERFETTAMENTE ALLINEATE (SET | RIP | KG/MIN/SEC) --- */
        div[data-testid="stExpander"] div[data-testid="stHorizontalBlock"] {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 10px !important;
            margin: 0 0 8px 0 !important;
            padding: 0 !important;
        }

        div[data-testid="stExpander"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            min-width: 0 !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            padding: 0 !important;
        }

        div[data-testid="stExpander"] div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
        div[data-testid="stExpander"] div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
        div[data-testid="stExpander"] div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
        div[data-testid="stExpander"] div[data-testid="stHorizontalBlock"] div[data-testid="stNumberInput"] {
            margin: 0 !important;
            padding: 0 !important;
            width: 100% !important;
        }

        div[data-testid="stExpander"] div[data-testid="stVerticalBlock"] {
            gap: 0.35rem !important;
        }

        /* Intestazione colonne */
        .hevy-col-hdr {
            font-size: 11px !important;
            font-weight: 800 !important;
            letter-spacing: 1px !important;
            text-transform: uppercase !important;
            color: rgba(255, 255, 255, 0.55) !important;
            text-align: center !important;
            padding: 6px 0 8px 0 !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
            margin: 0 0 2px 0 !important;
            line-height: 1 !important;
        }

        /* Badge numero serie premium (stessa identica altezza 44px degli input) */
        .hevy-set-badge {
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            height: 44px !important;
            min-height: 44px !important;
            max-height: 44px !important;
            margin: 0 !important;
            padding: 0 !important;
            box-sizing: border-box !important;
            border-radius: 12px !important;
            background: linear-gradient(145deg, rgba(41, 151, 255, 0.22), rgba(16, 40, 62, 0.55)) !important;
            border: 1.5px solid rgba(41, 151, 255, 0.42) !important;
            color: #ffffff !important;
            font-weight: 800 !important;
            font-size: 16px !important;
            line-height: 1 !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
        }

        /* CONTENITORI CAMPI DI INPUT, TEXTAREA E TENDINE */
        div[data-baseweb="input"],
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"],
        div[data-baseweb="select"] > div,
        div[data-baseweb="textarea"],
        div[data-baseweb="textarea"] > div {
            background-color: #101a30 !important;
            border: 1.5px solid rgba(255, 255, 255, 0.16) !important;
            border-radius: 12px !important;
            color: #ffffff !important;
            transition: border-color 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease !important;
        }

        /* Altezza esatta 44px per i number_input dentro le card esercizio */
        div[data-testid="stExpander"] div[data-baseweb="input"],
        div[data-testid="stExpander"] div[data-baseweb="base-input"] {
            height: 44px !important;
            min-height: 44px !important;
            max-height: 44px !important;
            box-sizing: border-box !important;
            margin: 0 !important;
            padding: 0 !important;
            background: linear-gradient(180deg, #121e38 0%, #0d162b 100%) !important;
        }
        div[data-testid="stExpander"] div[data-baseweb="input"] > div {
            border: none !important;
            height: 100% !important;
            background: transparent !important;
        }

        /* EVIDENZIAZIONE CHIARA DEL CAMPO MENTRE LO STAI COMPILANDO */
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="input"] > div:focus-within,
        div[data-baseweb="base-input"]:focus-within,
        div[data-baseweb="select"] > div:focus-within,
        div[data-baseweb="textarea"]:focus-within,
        div[data-baseweb="textarea"] > div:focus-within {
            background-color: #162647 !important;
            border-color: #2997ff !important;
            box-shadow: 0 0 0 3px rgba(41, 151, 255, 0.3) !important;
        }

        /* TESTO E CURSORE BIANCHI SU TUTTI GLI INPUT + ANTI-ZOOM MOBILE */
        input, select, textarea,
        div[data-baseweb="input"] input,
        div[data-baseweb="base-input"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stTextArea"] textarea {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            caret-color: #F5D000 !important;
            font-size: 17px !important;
            font-weight: 700 !important;
            background-color: transparent !important;
        }

        /* Input numerici centrati */
        div[data-testid="stExpander"] div[data-testid="stNumberInput"] input {
            text-align: center !important;
            padding: 0 6px !important;
            height: 41px !important;
            line-height: 41px !important;
        }

        /* Nasconde i pulsantini -/+ dentro le righe compatte */
        div[data-testid="stExpander"] button[data-testid="stNumberInputStepDown"],
        div[data-testid="stExpander"] button[data-testid="stNumberInputStepUp"] {
            display: none !important;
        }

        /* ELEMENTI DENTRO LE TENDINE (SELECTBOX) */
        div[data-baseweb="select"] * {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }

        ul[role="listbox"], ul[data-baseweb="menu"] {
            background-color: #0f172a !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
        }
        ul[role="listbox"] *, ul[data-baseweb="menu"] * {
            color: #ffffff !important;
        }

        /* PLACEHOLDER LEGGIBILE SU SFONDO SCURO */
        input::placeholder, textarea::placeholder {
            color: rgba(255, 255, 255, 0.45) !important;
            -webkit-text-fill-color: rgba(255, 255, 255, 0.45) !important;
        }

        /* Linee orizzontali */
        hr {
            border-bottom: 1px solid rgba(255, 255, 255, 0.14) !important;
            margin: 1.5em 0 !important;
        }

        /* Icone calendario e tendine bianche */
        div[data-baseweb="icon"] svg {
            fill: #ffffff !important;
            color: #ffffff !important;
        }

        /* Banner Installazione Blu & Giallo ENDUFIT */
        .pwa-banner {
            background: linear-gradient(135deg, rgba(16, 40, 62, 0.94), rgba(11, 28, 46, 0.88));
            backdrop-filter: blur(12px);
            border: 1px solid rgba(245, 208, 0, 0.32);
            color: #ffffff !important;
            padding: 16px;
            border-radius: 16px;
            margin-bottom: 20px;
            font-size: 14px;
            line-height: 1.5;
            text-align: center;
            border-left: 4px solid #2997ff;
            border-right: 4px solid #F5D000;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.3);
        }
        .pwa-banner .hl-blue {
            color: #4db2ff !important;
            font-weight: 700 !important;
        }
        .pwa-banner .hl-yellow {
            color: #F5D000 !important;
            font-weight: 700 !important;
        }

        /* Pulsante Primario */
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] {
            background: linear-gradient(135deg, #e63946 0%, #b01e28 100%) !important;
            color: white !important;
            border: none !important;
            border-radius: 50px !important;
            font-weight: 800 !important;
            letter-spacing: 0.3px !important;
            box-shadow: 0 6px 20px rgba(230, 57, 70, 0.35) !important;
        }

        /* Pulsante Secondario (+ Aggiungi Serie / - Rimuovi Serie) */
        button[kind="secondary"],
        div[data-testid="stFormSubmitButton"] button:not([kind="primaryFormSubmit"]):not([kind="primary"]),
        div.stButton > button:not([kind="primary"]) {
            background: linear-gradient(145deg, rgba(41, 151, 255, 0.18), rgba(41, 151, 255, 0.08)) !important;
            border: 1px solid rgba(41, 151, 255, 0.42) !important;
            color: #7cc2ff !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
            font-size: 13.5px !important;
            min-height: 40px !important;
            padding: 4px 10px !important;
            transition: all 0.2s ease !important;
        }

        button[kind="secondary"]:hover,
        div[data-testid="stFormSubmitButton"] button:not([kind="primaryFormSubmit"]):not([kind="primary"]):hover,
        div.stButton > button:not([kind="primary"]):hover {
            background: rgba(41, 151, 255, 0.28) !important;
            color: #ffffff !important;
        }

        /* Card Esercizio stile Premium */
        div[data-testid="stExpander"] {
            background: linear-gradient(180deg, #0d172e 0%, #091021 100%) !important;
            border: 1px solid rgba(41, 151, 255, 0.2) !important;
            border-left: 3.5px solid #2997ff !important;
            border-radius: 18px !important;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35) !important;
            overflow: hidden !important;
        }
        div[data-testid="stExpander"] summary {
            background-color: rgba(255, 255, 255, 0.015) !important;
            padding: 12px 14px !important;
            display: flex !important;
            align-items: center !important;
        }
        div[data-testid="stExpander"] summary p {
            color: #ffffff !important;
            font-weight: 700 !important;
            font-size: 15px !important;
            letter-spacing: 0.2px !important;
            white-space: pre-line !important;
            line-height: 1.5 !important;
            margin: 0 !important;
        }
        div[data-testid="stExpander"] summary span[data-testid="stIconMaterial"] {
            color: #F5D000 !important;
        }

        /* Tabs */
        button[data-baseweb="tab"] p {
            font-weight: bold !important;
            color: rgba(255,255,255,0.5) !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] p {
            color: #2997ff !important;
        }
        div[data-baseweb="tab-highlight"] {
            background-color: #F5D000 !important;
        }

        @media all and (display-mode: standalone) {
            .pwa-banner { display: none !important; }
        }
        @media all and (display-mode: fullscreen) {
            .pwa-banner { display: none !important; }
        }
    </style>

    <!-- LOGO ENDUFIT IN ALTO -->
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; margin-top: -15px; margin-bottom: 22px;">
        <svg width="108" height="108" viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" style="filter: drop-shadow(0 6px 16px rgba(0, 0, 0, 0.45));">
            <circle cx="100" cy="100" r="95" fill="#10283E" stroke="rgba(245, 208, 0, 0.35)" stroke-width="2.5"/>
            <path d="M 94 38 C 79 38, 65 42, 54 49" fill="none" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
            <line x1="94" y1="34" x2="94" y2="166" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
            <line x1="56" y1="84" x2="94" y2="84" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
            <path d="M 94 162 C 79 162, 65 158, 54 151" fill="none" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
            <path d="M 106 38 C 121 38, 135 42, 146 49" fill="none" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
            <line x1="106" y1="34" x2="106" y2="165" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
            <line x1="106" y1="120" x2="142" y2="120" stroke="#F5D000" stroke-width="8.5" stroke-linecap="butt"/>
        </svg>
        <div style="margin-top: 8px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; font-size: 21px; letter-spacing: 4.5px; line-height: 1;">
            <span style="color: #ffffff; font-style: italic; font-weight: 400;">ENDU</span><span style="color: #F5D000; font-style: normal; font-weight: 600;">FIT</span>
        </div>
    </div>

    <div class="pwa-banner">
        📲 <span class="hl-yellow">Salva l'app sul telefono!</span><br><br>
        Tocca l'icona di condivisione del browser ( <span class="hl-blue">📤</span> ) e seleziona <span class="hl-yellow">"Aggiungi alla schermata Home"</span> per avere sempre la tua scheda a portata di mano.
    </div>
""",
    unsafe_allow_html=True,
)


# --- HELPER PARSING DURATE DEL COACH (RESTITUISCE None SE NON SPECIFICATO) ---
def parsa_durata_secondi(valore_str, richiedi_unita_tempo=False):
    if not valore_str:
        return None
    s = str(valore_str).strip().lower()
    if s in ["", "n/d", "nan", "?", "-", "none"]:
        return None

    # Se richiedi_unita_tempo=True (usato per le ripetizioni/serie), attiva il timer solo se c'è un indicatore di tempo (' , " , sec , min , s)
    if richiedi_unita_tempo:
        if not re.search(r"""(?:'|"|sec|min|\ds\b|\dm\b)""", s):
            return None

    # Formato 1'30" oppure 1:30
    m_min_sec = re.search(r"(\d+)\s*(?:'|min|:)\s*(\d+)", s)
    if m_min_sec:
        tot = int(m_min_sec.group(1)) * 60 + int(m_min_sec.group(2))
        return tot if tot > 0 else None

    # Solo minuti: es. 2' oppure 2 min
    m_min = re.search(r"(\d+)\s*(?:'(?!')|min|\bm\b)", s)
    if m_min:
        tot = int(m_min.group(1)) * 60
        return tot if tot > 0 else None

    # Solo secondi: es. 15" oppure 90s oppure 45 sec (o numero puro se in colonna recupero)
    m_sec = re.search(r'(\d+)\s*(?:""|"|sec|\bs\b)?', s)
    if m_sec:
        tot = int(m_sec.group(1))
        return tot if tot > 0 else None

    return None


def render_timer_esercizio(sec_serie, label_serie, sec_recupero, label_recupero):
    # Se né la serie né il recupero hanno una durata specificata dal coach, non mostrare nulla
    if sec_serie is None and sec_recupero is None:
        return

    timers_config = []
    if sec_serie is not None:
        lbl_s = str(label_serie).strip()
        timers_config.append(
            {
                "id": "work",
                "title": f"🔥 SERIE ({lbl_s})",
                "seconds": int(sec_serie),
                "accent": "#F5D000",
                "btnBg": "linear-gradient(135deg, #F5D000, #d4b200)",
                "btnColor": "#0b1326",
            }
        )
    if sec_recupero is not None:
        lbl_r = str(label_recupero).strip()
        timers_config.append(
            {
                "id": "rest",
                "title": f"⏱ RECUPERO ({lbl_r})",
                "seconds": int(sec_recupero),
                "accent": "#2997ff",
                "btnBg": "linear-gradient(135deg, #2997ff, #1a75d1)",
                "btnColor": "#ffffff",
            }
        )

    grid_cols = (
        "repeat(2, minmax(0, 1fr))" if len(timers_config) == 2 else "minmax(0, 1fr)"
    )

    cards_html = ""
    for t in timers_config:
        tid = t["id"]
        cards_html += f"""
            <div class="timer-card" style="border-color: {t['accent']}55;">
                <div class="timer-top">
                    <div class="timer-info">
                        <span class="timer-tag" style="color: {t['accent']};">{t['title']}</span>
                        <span id="display_{tid}" class="timer-digits">00:00</span>
                    </div>
                    <div class="timer-actions">
                        <button id="btn_{tid}" class="btn-start" style="background: {t['btnBg']}; color: {t['btnColor']};" onclick="toggleTimer('{tid}')">▶</button>
                        <button class="btn-reset" onclick="resetTimer('{tid}')" title="Azzera">↺</button>
                    </div>
                </div>
                <div class="progress-track">
                    <div id="bar_{tid}" class="progress-fill" style="background: {t['accent']};"></div>
                </div>
            </div>
        """

    js_init = ""
    for t in timers_config:
        tid = t["id"]
        js_init += f"timers['{tid}'] = {{ total: {t['seconds']}, remaining: {t['seconds']}, intervalId: null, endTime: null }};\n"

    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
            html, body {{ background-color: #0b1428; overflow: hidden; padding: 2px; }}
            .timers-wrap {{
                display: grid;
                grid-template-columns: {grid_cols};
                gap: 8px;
                width: 100%;
            }}
            .timer-card {{
                background: linear-gradient(135deg, #10243e, #0c182e);
                border: 1px solid rgba(41, 151, 255, 0.35);
                border-radius: 14px;
                padding: 9px 10px;
                display: flex;
                flex-direction: column;
                gap: 7px;
                min-width: 0;
            }}
            .timer-top {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 4px;
            }}
            .timer-info {{
                display: flex;
                flex-direction: column;
                gap: 2px;
                min-width: 0;
            }}
            .timer-tag {{
                font-size: 9.5px;
                font-weight: 800;
                letter-spacing: 0.4px;
                text-transform: uppercase;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}
            .timer-digits {{
                font-size: 20px;
                font-weight: 800;
                font-variant-numeric: tabular-nums;
                color: #ffffff;
                line-height: 1.1;
            }}
            .timer-digits.done {{ color: #10b981; }}
            .timer-actions {{
                display: flex;
                align-items: center;
                gap: 5px;
                flex-shrink: 0;
            }}
            button {{
                border: none;
                border-radius: 9px;
                font-weight: 800;
                font-size: 13px;
                cursor: pointer;
                height: 32px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                transition: transform 0.1s ease;
            }}
            button:active {{ transform: scale(0.95); }}
            .btn-start {{ width: 38px; padding: 0; }}
            .btn-reset {{
                background: rgba(255, 255, 255, 0.08);
                color: rgba(255, 255, 255, 0.85);
                border: 1px solid rgba(255, 255, 255, 0.15);
                width: 30px;
                padding: 0;
            }}
            .progress-track {{
                width: 100%;
                height: 4px;
                background: rgba(255, 255, 255, 0.1);
                border-radius: 99px;
                overflow: hidden;
            }}
            .progress-fill {{
                height: 100%;
                width: 100%;
                border-radius: 99px;
                transition: width 0.2s linear;
            }}
        </style>
        </head>
        <body>
            <div class="timers-wrap">
                {cards_html}
            </div>

            <script>
                const timers = {{}};
                {js_init}

                function formatTime(sec) {{
                    const s = Math.max(0, Math.ceil(sec));
                    const m = Math.floor(s / 60);
                    const r = s % 60;
                    return String(m).padStart(2, "0") + ":" + String(r).padStart(2, "0");
                }}

                function playBeep() {{
                    try {{
                        if (navigator.vibrate) navigator.vibrate([220, 100, 220]);
                        const ctx = new (window.AudioContext || window.webkitAudioContext)();
                        const osc = ctx.createOscillator();
                        const gain = ctx.createGain();
                        osc.type = "sine";
                        osc.frequency.setValueAtTime(880, ctx.currentTime);
                        gain.gain.setValueAtTime(0.2, ctx.currentTime);
                        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.45);
                        osc.connect(gain);
                        gain.connect(ctx.destination);
                        osc.start();
                        osc.stop(ctx.currentTime + 0.45);
                    }} catch (e) {{}}
                }}

                function updateUI(id) {{
                    const t = timers[id];
                    if (!t) return;
                    document.getElementById("display_" + id).textContent = formatTime(t.remaining);
                    const pct = t.total > 0 ? Math.max(0, Math.min(100, (t.remaining / t.total) * 100)) : 0;
                    document.getElementById("bar_" + id).style.width = pct + "%";
                }}

                function toggleTimer(id) {{
                    const t = timers[id];
                    if (!t) return;
                    const displayEl = document.getElementById("display_" + id);
                    const btnEl = document.getElementById("btn_" + id);

                    if (t.intervalId) {{
                        clearInterval(t.intervalId);
                        t.intervalId = null;
                        btnEl.textContent = "▶";
                        return;
                    }}

                    if (t.remaining <= 0) {{
                        t.remaining = t.total;
                        displayEl.classList.remove("done");
                    }}

                    t.endTime = Date.now() + t.remaining * 1000;
                    btnEl.textContent = "⏸";

                    t.intervalId = setInterval(() => {{
                        t.remaining = (t.endTime - Date.now()) / 1000;
                        if (t.remaining <= 0) {{
                            t.remaining = 0;
                            clearInterval(t.intervalId);
                            t.intervalId = null;
                            updateUI(id);
                            displayEl.classList.add("done");
                            btnEl.textContent = "▶";
                            playBeep();
                        }} else {{
                            updateUI(id);
                        }}
                    }}, 200);
                }}

                function resetTimer(id) {{
                    const t = timers[id];
                    if (!t) return;
                    if (t.intervalId) {{
                        clearInterval(t.intervalId);
                        t.intervalId = null;
                    }}
                    t.remaining = t.total;
                    document.getElementById("display_" + id).classList.remove("done");
                    document.getElementById("btn_" + id).textContent = "▶";
                    updateUI(id);
                }}

                Object.keys(timers).forEach(updateUI);
            </script>
        </body>
        </html>
        """,
        height=76,
    )


# --- 1. AUTENTICAZIONE GOOGLE (IN CACHE) ---
@st.cache_resource(ttl=3600)
def connetti_a_google():
    try:
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
        ]
        credentials = Credentials.from_service_account_info(
            st.secrets["gcp_service_account"], scopes=scope
        )
        return gspread.authorize(credentials)
    except Exception:
        return None


client = connetti_a_google()
if not client:
    st.error("Errore di autenticazione con Google. Controlla le chiavi segrete.")
    st.stop()


# --- 2. RECUPERO ID FOGLIO ---
id_foglio_url = st.query_params.get("id")
id_foglio_salvato = controller.get("id_salvato")

if id_foglio_url:
    st.session_state["id_foglio_attivo"] = id_foglio_url
    if st.session_state.get("ultimo_cookie_scritto") != id_foglio_url:
        controller.set("id_salvato", id_foglio_url, max_age=31536000)
        st.session_state["ultimo_cookie_scritto"] = id_foglio_url
elif "id_foglio_attivo" not in st.session_state and id_foglio_salvato:
    st.session_state["id_foglio_attivo"] = id_foglio_salvato

id_foglio = st.session_state.get("id_foglio_attivo")

if not id_foglio:
    st.info("🔄 Sincronizzazione scheda in corso...")
    st.markdown(
        "<p style='text-align: center; color: #475569; font-size: 12px;'>Se la schermata rimane bloccata, assicurati di aver aperto il link originale inviato dal coach almeno una volta.</p>",
        unsafe_allow_html=True,
    )
    st.stop()


# --- 3. CONNESSIONE AI FOGLI (SEMPRE LIVE) ---
def ottieni_fogli_google(foglio_id, _client_gspread):
    sp = _client_gspread.open_by_key(foglio_id)
    fogli_disponibili = sp.worksheets()

    sh_prog = None
    is_fit = False

    for ws in fogli_disponibili:
        if ws.title.lower().strip() == "programma coach":
            sh_prog = ws
            is_fit = True
            break

    if not sh_prog:
        for ws in fogli_disponibili:
            titolo = ws.title.lower().strip()
            if "macrociclo" in titolo or "programma" in titolo:
                sh_prog = ws
                break

    if not sh_prog:
        for ws in fogli_disponibili:
            titolo = ws.title.lower().strip()
            if titolo not in ["diario atleta", "report rpe", "test"]:
                sh_prog = ws
                break

    if not sh_prog:
        sh_prog = fogli_disponibili[0]

    nome_foglio_salvataggio = "Diario Atleta" if is_fit else "Report RPE"

    try:
        sh_stor = sp.worksheet(nome_foglio_salvataggio)
    except gspread.exceptions.WorksheetNotFound:
        sh_stor = sp.add_worksheet(title=nome_foglio_salvataggio, rows="1000", cols="20")

    return sp, sh_prog, sh_stor, is_fit


try:
    spreadsheet, sheet_programma, sheet_storico, is_fitness = ottieni_fogli_google(
        id_foglio, client
    )
except Exception as e:
    st.error(f"Impossibile accedere al foglio. Dettagli: {e}")
    st.stop()


# --- 4. LETTURA DIRETTA DELLE CELLE + IMPRONTA PER AUTO-SYNC SILENZIOSO ---
def scarica_dati_fogli_v2(_prog, _storico):
    return _prog.get_all_values(), _storico.get_all_values()


def calcola_impronta_fogli(prog, storico):
    return hash(
        (
            tuple(tuple(str(c) for c in r) for r in prog),
            tuple(tuple(str(c) for c in r) for r in storico),
        )
    )


dati_programma, dati_storico = scarica_dati_fogli_v2(
    sheet_programma, sheet_storico
)
st.session_state["impronta_fogli_attiva"] = calcola_impronta_fogli(
    dati_programma, dati_storico
)


# --- 5. LIBRERIA COMPLETA ESERCIZI (FREE EXERCISE DB: 870+ ESERCIZI CON FOTO) ---
@st.cache_data(ttl=604800)
def carica_libreria_free_exercise_db():
    url_json = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/dist/exercises.json"
    base_img = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"
    try:
        res = requests.get(url_json, timeout=6)
        if res.status_code == 200:
            lista = res.json()
            indice = []
            for item in lista:
                imgs = item.get("images") or []
                if not imgs:
                    continue
                nome_en = str(item.get("name", "")).lower().strip()
                tokens = set(re.findall(r"[a-z0-9]+", nome_en))
                indice.append(
                    {
                        "name": nome_en,
                        "tokens": tokens,
                        "url": base_img + imgs[0],
                    }
                )
            return indice
    except Exception:
        pass
    return []


def normalizza_testo_ricerca(testo):
    s = unicodedata.normalize("NFKD", str(testo).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Mappa completa italiano/errori comuni -> query inglese esatta per Free Exercise DB
DIZIONARIO_ITA_ENG = [
    # Cardio & Bici
    ("cyclette", "bicycling stationary"),
    ("ciclette", "bicycling stationary"),
    ("spin bike", "bicycling stationary"),
    ("spinning", "bicycling stationary"),
    ("bici", "bicycling stationary"),
    ("tapis roulant", "running treadmill"),
    ("corsa", "running treadmill"),
    ("camminata", "walking treadmill"),
    ("vogatore", "rowing stationary"),
    ("rower", "rowing stationary"),
    ("ellittica", "elliptical trainer"),
    ("stairmaster", "stairmaster"),
    ("salto con la corda", "rope jumping"),
    ("corda", "rope jumping"),
    ("burpee", "burpee"),
    ("jumping jack", "jumping jacks"),
    ("mountain climber", "mountain climbers"),
    # Petto
    ("panca piana bilanciere", "barbell bench press medium grip"),
    ("panca piana manubri", "dumbbell bench press"),
    ("panca piana", "barbell bench press medium grip"),
    ("panca inclinata bilanciere", "barbell incline bench press medium grip"),
    ("panca inclinata manubri", "incline dumbbell press"),
    ("panca inclinata", "incline dumbbell press"),
    ("panca declinata", "decline barbell bench press"),
    ("chest press", "machine bench press"),
    ("croci manubri", "dumbbell flyes"),
    ("croci inclinata", "incline dumbbell flyes"),
    ("croci cavi", "cable crossover"),
    ("croci", "dumbbell flyes"),
    ("pectoral machine", "butterfly"),
    ("piegamenti", "pushups"),
    ("push up", "pushups"),
    ("dip", "dips chest version"),
    # Schiena
    ("lat machine avanti", "wide grip lat pulldown"),
    ("lat machine presa inversa", "underhand cable pulldowns"),
    ("lat machine presa stretta", "close grip front lat pulldown"),
    ("lat machine", "wide grip lat pulldown"),
    ("pulldown", "wide grip lat pulldown"),
    ("trazioni", "pullups"),
    ("chin up", "chin up"),
    ("rematore bilanciere", "bent over barbell row"),
    ("rematore manubrio", "one arm dumbbell row"),
    ("rematore manubri", "bent over two dumbbell row"),
    ("rematore", "bent over barbell row"),
    ("pulley", "seated cable rows"),
    ("low row", "seated cable rows"),
    ("t bar", "lying t bar row"),
    ("iperestensioni", "hyperextensions back extensions"),
    ("hyperextension", "hyperextensions back extensions"),
    ("pullover", "bent arm dumbbell pullover"),
    # Gambe & Glutei
    ("squat bilanciere", "barbell full squat"),
    ("front squat", "front barbell squat"),
    ("goblet squat", "goblet squat"),
    ("bulgarian", "split squat with dumbbells"),
    ("squat bulgaro", "split squat with dumbbells"),
    ("hack squat", "hack squat"),
    ("squat", "barbell full squat"),
    ("leg press", "leg press"),
    ("pressa", "leg press"),
    ("leg extension", "leg extensions"),
    ("leg curl sdraiato", "lying leg curls"),
    ("leg curl seduto", "seated leg curl"),
    ("leg curl", "lying leg curls"),
    ("affondi manubri", "dumbbell lunges"),
    ("affondi bilanciere", "barbell lunge"),
    ("affondi camminati", "barbell walking lunge"),
    ("affondi", "dumbbell lunges"),
    ("stacco rumeno", "romanian deadlift"),
    ("stacco gambe tese", "stiff legged barbell deadlift"),
    ("stacco sumo", "sumo deadlift"),
    ("stacco", "barbell deadlift"),
    ("hip thrust", "barbell hip thrust"),
    ("ponte glutei", "barbell glute bridge"),
    ("abductor", "thigh abductor"),
    ("adductor", "thigh adductor"),
    ("calf in piedi", "standing calf raises"),
    ("calf seduto", "seated calf raise"),
    ("polpacci", "standing calf raises"),
    ("calf", "standing calf raises"),
    # Spalle
    ("military press", "standing military press"),
    ("lento avanti bilanciere", "barbell shoulder press"),
    ("lento avanti manubri", "dumbbell shoulder press"),
    ("lento avanti", "dumbbell shoulder press"),
    ("shoulder press", "dumbbell shoulder press"),
    ("arnold press", "arnold dumbbell press"),
    ("alzate laterali cavi", "cable seated lateral raise"),
    ("alzate laterali", "side lateral raise"),
    ("alzate frontali", "front dumbbell raise"),
    ("alzate posteriori", "bent over dumbbell rear delt raise"),
    ("croci inverse", "reverse machine flyes"),
    ("face pull", "face pull"),
    ("tirate al mento", "upright barbell row"),
    ("scrollate", "dumbbell shrug"),
    # Bicipiti
    ("curl bilanciere", "barbell curl"),
    ("curl ez", "close grip ez bar curl"),
    ("curl panca scott", "preacher curl"),
    ("panca scott", "preacher curl"),
    ("curl manubri", "dumbbell bicep curl"),
    ("curl alternato", "dumbbell alternate bicep curl"),
    ("curl inclinata", "incline dumbbell curl"),
    ("curl martello", "hammer curls"),
    ("hammer curl", "hammer curls"),
    ("curl concentrato", "concentration curls"),
    ("curl cavi", "cable hammer curls rope attachment"),
    ("curl", "dumbbell bicep curl"),
    # Tricipiti
    ("pushdown corda", "triceps pushdown rope attachment"),
    ("pushdown", "triceps pushdown"),
    ("push down", "triceps pushdown"),
    ("french press", "lying triceps press"),
    ("skull crusher", "lying triceps press"),
    ("estensioni tricipiti", "standing dumbbell triceps extension"),
    ("kickback", "tricep dumbbell kickback"),
    ("panca presa stretta", "close grip barbell bench press"),
    # Addome / Core
    ("plank laterale", "side bridge"),
    ("plank", "plank"),
    ("crunch cavi", "cable crunch"),
    ("crunch inverso", "reverse crunch"),
    ("crunch", "crunches"),
    ("sit up", "sit up"),
    ("russian twist", "russian twist"),
    ("leg raise", "hanging leg raise"),
    ("alzate gambe", "flat bench lying leg raise"),
    ("ab roller", "ab roller"),
    ("dead bug", "dead bug"),
]


@st.cache_data(ttl=86400)
def cerca_immagine_esercizio(nome_esercizio):
    libreria = carica_libreria_free_exercise_db()
    if not libreria:
        return None

    norm = normalizza_testo_ricerca(nome_esercizio)
    query_en = norm

    # 1. Traduzione mirata italiano -> inglese (ordinata per lunghezza chiave decrescente)
    for ita, eng in sorted(DIZIONARIO_ITA_ENG, key=lambda x: len(x[0]), reverse=True):
        if ita in norm:
            query_en = eng
            break

    # 2. Match diretto sul nome esatto nel dataset Free Exercise DB
    for item in libreria:
        if item["name"] == query_en:
            return item["url"]

    # 3. Scoring per token condivisi
    tokens_query = set(re.findall(r"[a-z0-9]+", query_en)) - {
        "con",
        "di",
        "da",
        "al",
        "alla",
        "ai",
        "e",
        "the",
        "with",
        "on",
        "in",
        "to",
    }
    if not tokens_query:
        return None

    best_url = None
    best_score = 0.0

    for item in libreria:
        inter = tokens_query & item["tokens"]
        if not inter:
            continue
        score = len(inter) / max(len(tokens_query), 1)
        if query_en in item["name"]:
            score += 0.5
        score -= 0.02 * max(0, len(item["tokens"]) - len(tokens_query))
        if score > best_score:
            best_score = score
            best_url = item["url"]

    if best_score >= 0.45:
        return best_url

    return None


def crea_data_uri_fallback_svg(nome_esercizio):
    s = normalizza_testo_ricerca(nome_esercizio)
    if any(k in s for k in ["cyclette", "ciclette", "bici", "spin"]):
        emoji = "🚴"
    elif any(k in s for k in ["corsa", "tapis", "camminata", "run", "corda", "cardio"]):
        emoji = "🏃"
    elif any(k in s for k in ["squat", "leg", "affond", "pressa", "stacco", "glute", "polpacc", "calf"]):
        emoji = "🦵"
    elif any(k in s for k in ["plank", "crunch", "addom", "core", "twist"]):
        emoji = "🧘"
    else:
        emoji = "🏋️"

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="88" height="88" viewBox="0 0 88 88">'
        f'<rect width="88" height="88" fill="#10283E"/>'
        f'<text x="44" y="54" font-size="40" text-anchor="middle">{emoji}</text>'
        f"</svg>"
    )
    from urllib.parse import quote
    return "data:image/svg+xml;utf8," + quote(svg)


# ==========================================
# PARSING DATI (DIVERSO PER FITNESS ED ENDURANCE)
# ==========================================
if is_fitness:
    riga_header = -1
    idx_es, idx_giorno = -1, -1
    idx_serie_coach, idx_rip_coach, idx_carico_coach, idx_recupero = -1, -1, -1, -1
    idx_note = -1

    for i, riga in enumerate(dati_programma):
        riga_pulita = [str(c).lower().strip() for c in riga]
        if "esercizio" in riga_pulita and "giorno" in riga_pulita:
            riga_header = i
            idx_es = riga_pulita.index("esercizio")
            idx_giorno = riga_pulita.index("giorno")
            for j, col_str in enumerate(riga_pulita):
                if "serie target" in col_str or "serie" in col_str:
                    idx_serie_coach = j
                elif (
                    "ripetizioni target" in col_str
                    or "ripetizioni" in col_str
                    or "rip" in col_str
                ):
                    idx_rip_coach = j
                elif "carico" in col_str or "kg" in col_str or "peso" in col_str:
                    idx_carico_coach = j
                elif "recupero" in col_str:
                    idx_recupero = j
                elif "note" in col_str:
                    idx_note = j
            break

    if riga_header == -1:
        st.error(
            "Errore: Impossibile trovare le colonne 'Esercizio' e 'Giorno' nel programma."
        )
        st.stop()

    esercizi_dict = {}
    giorni_disponibili = set()

    for riga in dati_programma[riga_header + 1 :]:
        nome = str(riga[idx_es]).strip() if idx_es < len(riga) else ""
        giorno = (
            str(riga[idx_giorno]).strip().upper() if idx_giorno < len(riga) else ""
        )
        serie_coach = (
            str(riga[idx_serie_coach]).strip()
            if idx_serie_coach != -1 and idx_serie_coach < len(riga)
            else "?"
        )
        rip_coach = (
            str(riga[idx_rip_coach]).strip()
            if idx_rip_coach != -1 and idx_rip_coach < len(riga)
            else "?"
        )
        carico_coach = (
            str(riga[idx_carico_coach]).strip()
            if idx_carico_coach != -1 and idx_carico_coach < len(riga)
            else ""
        )
        recupero_coach = (
            str(riga[idx_recupero]).strip()
            if idx_recupero != -1 and idx_recupero < len(riga)
            else ""
        )
        note_coach = (
            str(riga[idx_note]).strip()
            if idx_note != -1 and idx_note < len(riga)
            else ""
        )

        if nome != "":
            if giorno not in esercizi_dict:
                esercizi_dict[giorno] = []
            esercizi_dict[giorno].append(
                {
                    "nome": nome,
                    "serie_coach": serie_coach,
                    "rip_coach": rip_coach,
                    "carico_coach": carico_coach,
                    "recupero_coach": recupero_coach,
                    "note_coach": note_coach,
                }
            )
            if giorno != "":
                giorni_disponibili.add(giorno)

    giorni_disponibili = sorted(list(giorni_disponibili))

    riga_header_storico = -1
    for i, riga in enumerate(dati_storico):
        riga_lower = [str(c).lower().strip() for c in riga]
        if "esercizio" in riga_lower and any(
            col in riga_lower
            for col in [
                "kg sollevati",
                "kg sollevati / secondi",
                "kg sollevati / secondi / minuti",
                "data",
            ]
        ):
            riga_header_storico = i
            break

    offset_col_data = 0
    if riga_header_storico != -1 and len(dati_storico) > riga_header_storico + 1:
        header_storico = []
        for idx_col, h in enumerate(dati_storico[riga_header_storico]):
            testo_h = str(h).strip()
            testo_lower = testo_h.lower()
            if testo_lower == "data":
                offset_col_data = idx_col
                header_storico.append("Data")
            elif testo_lower == "esercizio":
                header_storico.append("Esercizio")
            elif testo_lower in [
                "kg sollevati",
                "kg sollevati / secondi",
                "kg sollevati / secondi / minuti",
            ]:
                header_storico.append("Kg Sollevati / Secondi / Minuti")
            elif "rpe" in testo_lower:
                header_storico.append("RPE")
            else:
                header_storico.append(testo_h)

        dati_storico_puliti = []
        for riga in dati_storico[riga_header_storico + 1 :]:
            riga_pad = list(riga) + [""] * max(0, len(header_storico) - len(riga))
            # Se Data sta in Colonna B (offset=1) ma la riga è stata scritta a partire da Colonna A, riallineala
            if (
                offset_col_data > 0
                and str(riga_pad[0]).strip() != ""
                and all(str(x).strip() == "" for x in riga_pad[-offset_col_data:])
            ):
                riga_pad = ([""] * offset_col_data) + riga_pad[:-offset_col_data]
            dati_storico_puliti.append(riga_pad[: len(header_storico)])

        df_storico = pd.DataFrame(dati_storico_puliti, columns=header_storico)
    else:
        df_storico = pd.DataFrame()

    def ottieni_testo_titolo(
        es_nome, serie_coach, rip_coach, carico_coach, recupero_coach
    ):
        s_val = (
            str(serie_coach).strip()
            if str(serie_coach).strip() not in ["", "N/D", "nan", "?"]
            else "?"
        )
        r_val = (
            str(rip_coach).strip()
            if str(rip_coach).strip() not in ["", "N/D", "nan", "?"]
            else "?"
        )
        rec_val = str(recupero_coach).strip()

        sep = " | "

        if s_val != "?" and r_val != "?":
            base_str = f"{s_val} x {r_val}"
        elif s_val != "?":
            base_str = f"{s_val} Set"
        elif r_val != "?":
            base_str = f"{r_val} rip"
        else:
            base_str = "Set liberi"

        str_recupero = (
            f"{sep}{rec_val}" if rec_val not in ["", "N/D", "nan", "?"] else ""
        )

        kg_finale = ""
        c_val = str(carico_coach).strip()

        if c_val not in ["", "N/D", "nan", "-1", "?"]:
            if any(simbolo in c_val.lower() for simbolo in ["kg", "'", '"']):
                kg_finale = f"{sep}{c_val}"
            else:
                kg_finale = f"{sep}{c_val} kg"

        return f"{base_str}{kg_finale}{str_recupero}"

else:
    # --- PARSING ENDURANCE ---
    programma_endurance = {}
    settimana_corrente = None
    giorni_colonne = {}

    for i, riga in enumerate(dati_programma):
        riga_testo_unito = " ".join(
            [str(c).lower().strip() for c in riga if str(c).strip()]
        )

        if not riga_testo_unito:
            continue

        if "settimana" in riga_testo_unito:
            if settimana_corrente and giorni_colonne:
                programma_endurance[settimana_corrente] = list(giorni_colonne.values())

            for cella in riga:
                if "settimana" in str(cella).lower():
                    settimana_corrente = str(cella).strip().replace("\n", " - ")
                    break
            giorni_colonne = {}
            continue

        is_riga_giorni = False
        for cella in riga:
            if str(cella).lower().strip().startswith("giorno "):
                is_riga_giorni = True
                break

        if is_riga_giorni and settimana_corrente:
            for j, cella in enumerate(riga):
                testo = str(cella).strip()
                if testo.lower().startswith("giorno"):
                    giorni_colonne[j] = {
                        "giorno": testo,
                        "titolo": "",
                        "descrizione": [],
                    }
            continue

        if settimana_corrente and giorni_colonne:
            for j in giorni_colonne:
                if j < len(riga):
                    testo = str(riga[j]).strip()
                    if testo:
                        if not giorni_colonne[j]["titolo"]:
                            giorni_colonne[j]["titolo"] = testo
                        else:
                            giorni_colonne[j]["descrizione"].append(testo)

    if settimana_corrente and giorni_colonne:
        programma_endurance[settimana_corrente] = list(giorni_colonne.values())

    if len(dati_storico) > 1:
        header_storico = dati_storico[0]
        dati_storico_puliti = [
            riga + [""] * (len(header_storico) - len(riga))
            for riga in dati_storico[1:]
        ]
        df_storico = pd.DataFrame(dati_storico_puliti, columns=header_storico)
    else:
        df_storico = pd.DataFrame()


# ==========================================
# INTERFACCIA A SCHEDE (TABS)
# ==========================================
tab_dash, tab_workout = st.tabs(
    [
        "📊 Dashboard",
        "🏃‍♂️ Scheda Allenamento" if not is_fitness else "🏋️‍♂️ Scheda Allenamento",
    ]
)


# ==========================================
# SEZIONE 1: DASHBOARD
# ==========================================
def parsa_date_miste(serie_date):
    s = (
        serie_date.astype(str)
        .str.replace("\xa0", " ", regex=False)
        .str.strip()
    )
    dt_iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    dt_ita = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    risultato = dt_iso.fillna(dt_ita)

    mancanti = risultato.isna()
    if mancanti.any():
        s_rem = s[mancanti]
        # Eventuali seriali numerici di Google Sheets (es. 46349)
        num_seriali = pd.to_numeric(s_rem, errors="coerce")
        mask_seriali = num_seriali.between(30000, 70000)
        if mask_seriali.any():
            risultato = risultato.fillna(
                pd.to_datetime(
                    num_seriali[mask_seriali], unit="D", origin="1899-12-30", errors="coerce"
                )
            )

        s_rem2 = s[risultato.isna()]
        if not s_rem2.empty:
            is_iso_like = s_rem2.str.match(r"^\d{4}[-/]\d{2}[-/]\d{2}")
            if is_iso_like.any():
                risultato = risultato.fillna(
                    pd.to_datetime(s_rem2[is_iso_like], errors="coerce", dayfirst=False)
                )
            if (~is_iso_like).any():
                risultato = risultato.fillna(
                    pd.to_datetime(s_rem2[~is_iso_like], errors="coerce", dayfirst=True)
                )
    return risultato


with tab_dash:
    if is_fitness:
        st.header("Dashboard Analitica 🚀")
        df_stat = df_storico.copy() if not df_storico.empty else pd.DataFrame()

        if not df_stat.empty and "Data" in df_stat.columns:
            df_stat["Data_dt"] = parsa_date_miste(df_stat["Data"])
            df_stat = df_stat.dropna(subset=["Data_dt"])
        if df_stat.empty:
            st.info("Nessun allenamento registrato. Inizia ad allenarti per sbloccare le metriche avanzate!")
        else:
            col_rpe = next((col for col in df_stat.columns if "rpe" in str(col).lower()), None)
            if col_rpe:
                df_stat["RPE_num"] = pd.to_numeric(
                    df_stat[col_rpe].astype(str).str.strip().str.replace(",", ".", regex=False),
                    errors="coerce",
                )
            else:
                df_stat["RPE_num"] = pd.NA

            df_rpe_validi = df_stat.dropna(subset=["RPE_num"])
            df_rpe_validi = df_rpe_validi[df_rpe_validi["RPE_num"] > 0]

            tot_allenamenti = df_stat["Data_dt"].nunique()
            rpe_medio_str = f"{df_rpe_validi['RPE_num'].mean():.1f}/10" if not df_rpe_validi.empty else "N/D"
            c1, c2, c3 = st.columns(3)
            c1.metric("Allenamenti", tot_allenamenti)
            c2.metric("Ultima Sessione", df_stat["Data_dt"].max().strftime("%d/%m/%Y"))
            c3.metric("RPE Medio", rpe_medio_str)

            st.divider()

            st.subheader("Costanza di Allenamento")
            st.markdown(
                "<p style='font-size: 13px;'>Ogni quadrato rappresenta un giorno. Più è scuro, maggiore è il volume (serie) completato.</p>",
                unsafe_allow_html=True,
            )

            df_giorni = (
                df_stat.groupby("Data_dt").size().reset_index(name="Volume (Serie)")
            )
            heatmap = (
                alt.Chart(df_giorni)
                .mark_rect()
                .encode(
                    x=alt.X(
                        "yearweek(Data_dt):O",
                        title="Settimana dell'anno",
                        axis=alt.Axis(
                            labelAngle=0, labelColor="rgba(255,255,255,0.5)"
                        ),
                    ),
                    y=alt.Y(
                        "day(Data_dt):O",
                        title="",
                        axis=alt.Axis(labelColor="rgba(255,255,255,0.7)"),
                    ),
                    color=alt.Color(
                        "Volume (Serie):Q",
                        scale=alt.Scale(scheme="blues"),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("Data_dt:T", title="Data", format="%d %b %Y"),
                        alt.Tooltip("Volume (Serie):Q", title="Serie Totali"),
                    ],
                )
                .properties(height=180)
                .configure_view(strokeWidth=0)
                .configure_axis(grid=False, domain=False)
                .configure(background="transparent")
            )

            st.altair_chart(heatmap, use_container_width=True)
            st.divider()

            st.write("**Fatica Percepita (RPE)**")
            if not df_rpe_validi.empty:
                df_rpe_trend = (
                    df_rpe_validi.groupby("Data_dt")["RPE_num"].mean().reset_index()
                )
                grafico_rpe = (
                    alt.Chart(df_rpe_trend)
                    .mark_line(
                        color="#e63946",
                        strokeWidth=3,
                        point=alt.OverlayMarkDef(
                            color="#ffffff", size=60, filled=True
                        ),
                    )
                    .encode(
                        x=alt.X(
                            "Data_dt:T",
                            title="",
                            axis=alt.Axis(labelAngle=-45, format="%d %b"),
                        ),
                        y=alt.Y(
                            "RPE_num:Q",
                            title="RPE (0-10)",
                            scale=alt.Scale(domain=[0, 10]),
                        ),
                        tooltip=[
                            alt.Tooltip("Data_dt:T", title="Data", format="%d %b"),
                            alt.Tooltip("RPE_num:Q", title="RPE", format=".1f"),
                        ],
                    )
                    .properties(height=250)
                    .configure_view(strokeWidth=0)
                    .configure_axis(
                        gridColor="rgba(255,255,255,0.1)",
                        domain=False,
                        labelColor="rgba(255,255,255,0.7)",
                    )
                    .configure(background="transparent")
                )
                st.altair_chart(grafico_rpe, use_container_width=True)
            else:
                st.info("Nessun dato RPE registrato.")

            st.divider()

            st.write("**Distribuzione Volume (Serie per Gruppo)**")
            mappa_muscoli = {
                "panca": "Petto",
                "spinte": "Petto",
                "croci": "Petto",
                "chest": "Petto",
                "dip": "Petto",
                "piegament": "Petto",
                "pectoral": "Petto",
                "push up": "Petto",
                "cavi": "Petto",
                "lat": "Schiena",
                "trazion": "Schiena",
                "rematore": "Schiena",
                "pulley": "Schiena",
                "pull down": "Schiena",
                "pull-down": "Schiena",
                "pullup": "Schiena",
                "pull up": "Schiena",
                "row": "Schiena",
                "dorso": "Schiena",
                "schiena": "Schiena",
                "t-bar": "Schiena",
                "chin up": "Schiena",
                "chin-up": "Schiena",
                "squat": "Gambe",
                "pressa": "Gambe",
                "leg press": "Gambe",
                "leg extension": "Gambe",
                "leg curl": "Gambe",
                "affond": "Gambe",
                "lunge": "Gambe",
                "polpacc": "Gambe",
                "stacco": "Gambe",
                "deadlift": "Gambe",
                "calf": "Gambe",
                "glute": "Gambe",
                "hip thrust": "Gambe",
                "bulgarian": "Gambe",
                "abductor": "Gambe",
                "adductor": "Gambe",
                "abd": "Gambe",
                "military": "Spalle",
                "lento": "Spalle",
                "alzate": "Spalle",
                "shoulder": "Spalle",
                "deltoid": "Spalle",
                "face pull": "Spalle",
                "tirate": "Spalle",
                "arnold": "Spalle",
                "curl": "Bicipiti",
                "bicipit": "Bicipiti",
                "bicep": "Bicipiti",
                "hammer": "Bicipiti",
                "french": "Tricipiti",
                "tricipit": "Tricipiti",
                "pushdown": "Tricipiti",
                "push down": "Tricipiti",
                "kickback": "Tricipiti",
                "tricep": "Tricipiti",
                "extension": "Tricipiti",
                "skullcrusher": "Tricipiti",
                "crunch": "Addome",
                "plank": "Addome",
                "addominal": "Addome",
                "sit up": "Addome",
                "sit-up": "Addome",
                "core": "Addome",
                "russian twist": "Addome",
                "leg raise": "Addome",
                "ab roller": "Addome",
                "deadbug": "Addome",
                "side bend": "Addome",
                "tapis roulant": "Cardio",
                "camminata": "Cardio",
                "corsa": "Cardio",
                "run": "Cardio",
                "bike": "Cardio",
                "cyclette": "Cardio",
                "ciclette": "Cardio",
                "vogatore": "Cardio",
                "rower": "Cardio",
                "ellittica": "Cardio",
                "stairmaster": "Cardio",
                "jump": "Cardio",
                "salto": "Cardio",
                "corda": "Cardio",
                "burpee": "Cardio",
                "jumping jack": "Cardio",
                "skipping": "Cardio",
            }

            def assegna_muscolo(es):
                es_lower = str(es).lower()
                for chiave, muscolo in mappa_muscoli.items():
                    if chiave in es_lower:
                        return muscolo
                return "Altro"

            df_stat["Gruppo"] = df_stat["Esercizio"].apply(assegna_muscolo)
            df_muscoli = (
                df_stat.groupby("Gruppo").size().reset_index(name="Serie Totali")
            )
            df_muscoli = df_muscoli[df_muscoli["Serie Totali"] > 0]

            if not df_muscoli.empty:
                totale_serie = df_muscoli["Serie Totali"].sum()
                df_muscoli["Percentuale"] = (
                    df_muscoli["Serie Totali"] / totale_serie
                ) * 100
                df_muscoli["Label"] = df_muscoli["Percentuale"].apply(
                    lambda x: f"{x:.0f}%" if x >= 3 else ""
                )

                color_scale = alt.Scale(
                    domain=[
                        "Petto",
                        "Schiena",
                        "Gambe",
                        "Spalle",
                        "Bicipiti",
                        "Tricipiti",
                        "Addome",
                        "Cardio",
                        "Altro",
                    ],
                    range=[
                        "#e63946",
                        "#2997ff",
                        "#10b981",
                        "#f59e0b",
                        "#8b5cf6",
                        "#ec4899",
                        "#14b8a6",
                        "#f43f5e",
                        "#64748b",
                    ],
                )

                base_chart = alt.Chart(df_muscoli).encode(
                    theta=alt.Theta(
                        field="Serie Totali", type="quantitative", stack=True
                    ),
                    color=alt.Color(
                        field="Gruppo",
                        type="nominal",
                        scale=color_scale,
                        legend=alt.Legend(
                            title="",
                            labelColor="rgba(255,255,255,0.7)",
                            orient="right",
                            labelFontSize=13,
                        ),
                    ),
                )
                ciambella = base_chart.mark_arc(
                    innerRadius=50, outerRadius=100, stroke="#050A18", strokeWidth=2
                ).encode(
                    tooltip=[
                        alt.Tooltip("Gruppo:N"),
                        alt.Tooltip("Serie Totali:Q", title="Serie Eseguite"),
                    ]
                )
                testo = base_chart.mark_text(
                    radius=125, fill="white", size=12, fontWeight="bold"
                ).encode(text="Label:N")

                grafico_finale = (
                    (ciambella + testo)
                    .properties(height=300)
                    .configure_view(strokeWidth=0)
                    .configure(background="transparent")
                )
                st.altair_chart(grafico_finale, use_container_width=True)
            else:
                st.info("Nessun volume registrato.")

    else:
        st.header("Dashboard Analitica 🏃‍♂️")
        df_stat = df_storico.copy() if not df_storico.empty else pd.DataFrame()

        if not df_stat.empty and len(df_stat.columns) >= 3:
            col_data = next(
                (col for col in df_stat.columns if "data" in str(col).lower()),
                df_stat.columns[0],
            )
            df_stat["Data_dt"] = parsa_date_miste(df_stat[col_data])
            df_stat = df_stat.dropna(subset=["Data_dt"])

        if df_stat.empty:
            st.info(
                "Nessun allenamento registrato. Registra la tua prima sessione Endurance!"
            )
        else:
            col_rpe = next(
                (col for col in df_stat.columns if "rpe" in str(col).lower()), None
            )
            if col_rpe:
                df_stat["RPE_num"] = pd.to_numeric(
                    df_stat[col_rpe].astype(str).str.strip().str.replace(",", ".", regex=False),
                    errors="coerce",
                )
            else:
                df_stat["RPE_num"] = pd.NA

            df_rpe_validi = df_stat.dropna(subset=["RPE_num"])
            df_rpe_validi = df_rpe_validi[df_rpe_validi["RPE_num"] > 0]

            tot_allenamenti = len(df_stat)
            rpe_medio_end = (
                f"{df_rpe_validi['RPE_num'].mean():.1f}/10"
                if not df_rpe_validi.empty
                else "N/D"
            )
            c1, c2, c3 = st.columns(3)
            c1.metric("Allenamenti Completati", tot_allenamenti)
            c2.metric("Ultima Sessione", df_stat["Data_dt"].max().strftime("%d/%m/%Y"))
            c3.metric("RPE Medio", rpe_medio_end)

            st.divider()
            st.subheader("Andamento Fatica (RPE)")

            df_rpe_trend = (
                df_rpe_validi.groupby("Data_dt")["RPE_num"].mean().reset_index()
                if not df_rpe_validi.empty
                else pd.DataFrame(columns=["Data_dt", "RPE_num"])
            )
            grafico_rpe = (
                alt.Chart(df_rpe_trend)
                .mark_line(
                    color="#2997ff",
                    strokeWidth=3,
                    point=alt.OverlayMarkDef(color="#ffffff", size=60, filled=True),
                )
                .encode(
                    x=alt.X(
                        "Data_dt:T",
                        title="",
                        axis=alt.Axis(labelAngle=-45, format="%d %b"),
                    ),
                    y=alt.Y(
                        "RPE_num:Q",
                        title="RPE (0-10)",
                        scale=alt.Scale(domain=[0, 10]),
                    ),
                    tooltip=[
                        alt.Tooltip("Data_dt:T", title="Data", format="%d %b"),
                        alt.Tooltip("RPE_num:Q", title="RPE", format=".1f"),
                    ],
                )
                .properties(height=250)
                .configure_view(strokeWidth=0)
                .configure_axis(
                    gridColor="rgba(255,255,255,0.1)",
                    domain=False,
                    labelColor="rgba(255,255,255,0.7)",
                )
                .configure(background="transparent")
            )

            st.altair_chart(grafico_rpe, use_container_width=True)


# Helper per gestire st.form_submit_button con chiave univoca su qualsiasi versione di Streamlit
_SUPPORTA_KEY_SUBMIT = "key" in inspect.signature(st.form_submit_button).parameters


def pulsante_form(label, key, tipo="secondary", full_width=True):
    if _SUPPORTA_KEY_SUBMIT:
        return st.form_submit_button(
            label, key=key, type=tipo, use_container_width=full_width
        )
    suffix = "\u200b" * (abs(hash(key)) % 40 + 1)
    return st.form_submit_button(
        f"{label}{suffix}", type=tipo, use_container_width=full_width
    )


# ==========================================
# SEZIONE 2: SCHEDA DI ALLENAMENTO (ISOLATA CON FRAGMENT + FORM)
# ==========================================
@st.fragment
def render_sezione_allenamento():
    if st.session_state.get("dati_salvati", False):
        st.markdown('<div id="endufit-saved-flag"></div>', unsafe_allow_html=True)
        st.success("Dati inviati al coach! 🔥 Puoi chiudere questa pagina.")
        if st.button("Inserisci un'altra scheda"):
            st.session_state.dati_salvati = False
            st.rerun(scope="fragment")
        return

    st.write("### Registra la sessione di oggi")
    try:
        data_sessione = st.date_input(
            "Data della sessione",
            value=datetime.date.today(),
            format="DD/MM/YYYY",
        )
    except TypeError:
        data_sessione = st.date_input("Data della sessione", datetime.date.today())

    if is_fitness:
        if not giorni_disponibili:
            st.warning(
                "Non ci sono esercizi assegnati o manca la lettera del 'Giorno' nel programma."
            )
            return

        giorno_scelto = st.selectbox(
            "Quale scheda (Giorno) vuoi allenare oggi?", giorni_disponibili
        )
        esercizi_assegnati = esercizi_dict[giorno_scelto]

        if "contatore_serie" not in st.session_state:
            st.session_state.contatore_serie = {}
        if "ultimo_giorno_scelto" not in st.session_state:
            st.session_state.ultimo_giorno_scelto = giorno_scelto
        if "es_aperto" not in st.session_state:
            st.session_state.es_aperto = None

        if st.session_state.ultimo_giorno_scelto != giorno_scelto:
            st.session_state.contatore_serie = {}
            st.session_state.ultimo_giorno_scelto = giorno_scelto
            st.session_state.es_aperto = None

        st.divider()
        st.write("### Scheda")

        # Costruisce CSS dinamico per assegnare l'immagine tonda (o icona fallback) a ogni expander
        css_avatars = ["<style>"]
        for idx_es, es_obj in enumerate(esercizi_assegnati):
            es = es_obj["nome"]
            img_url = cerca_immagine_esercizio(es) or crea_data_uri_fallback_svg(es)
            css_avatars.append(
                f'div[data-testid="stElementContainer"]:has(.es-hook-{idx_es}) + div[data-testid="stElementContainer"] div[data-testid="stExpander"] summary::before {{ background-image: url("{img_url}") !important; }}'
            )
        css_avatars.append("</style>")
        st.markdown("\n".join(css_avatars), unsafe_allow_html=True)

        with st.form(key=f"form_fitness_{giorno_scelto}", clear_on_submit=False):
            esercizio_da_aggiungere = None
            esercizio_da_rimuovere = None

            for idx_es, es_obj in enumerate(esercizi_assegnati):
                es = es_obj["nome"]
                serie_coach = es_obj["serie_coach"]
                rip_coach = es_obj["rip_coach"]
                carico_coach = es_obj["carico_coach"]
                recupero_coach = es_obj["recupero_coach"]
                note_coach = es_obj.get("note_coach", "")

                if es not in st.session_state.contatore_serie:
                    numeri = re.findall(r"\d+", str(serie_coach))
                    st.session_state.contatore_serie[es] = (
                        max(1, int(numeri[0])) if numeri else 1
                    )

                testo_titolo = ottieni_testo_titolo(
                    es, serie_coach, rip_coach, carico_coach, recupero_coach
                )
                tieni_aperto = st.session_state.es_aperto == es

                # Marcatore CSS adiacente che aggancia il cerchio con l'immagine alla barra dell'expander subito sotto
                st.markdown(
                    f'<div class="es-avatar-hook es-hook-{idx_es}"></div>',
                    unsafe_allow_html=True,
                )

                # Regola fissa: note esecuzione sempre a capo su una nuova riga
                if note_coach and note_coach.lower() not in ["nan", "n/d"]:
                    titolo_expander = f"{es} — {testo_titolo}  \nNote esec: {note_coach}"
                else:
                    titolo_expander = f"{es} — {testo_titolo}"

                img_url_reale = cerca_immagine_esercizio(es)

                with st.expander(titolo_expander, expanded=tieni_aperto):
                    if not img_url_reale:
                        st.markdown(
                            f"<div style='text-align:center;margin:4px 0 10px 0;'><a href='https://www.youtube.com/results?search_query=tutorial+esecuzione+{es.replace(' ', '+')}' target='_blank' style='text-decoration:none;font-size:13.5px;font-weight:bold;color:#2997ff;'>🎥 Guarda Tutorial Esecuzione</a></div>",
                            unsafe_allow_html=True,
                        )

                    # Timer serie (solo se rip_coach è espresso in tempo) e timer recupero (solo se recupero_coach è specificato)
                    sec_serie = parsa_durata_secondi(
                        rip_coach, richiedi_unita_tempo=True
                    )
                    sec_recupero = parsa_durata_secondi(
                        recupero_coach, richiedi_unita_tempo=False
                    )
                    render_timer_esercizio(
                        sec_serie, rip_coach, sec_recupero, recupero_coach
                    )

                    carico_vuoto = str(carico_coach).strip() in [
                        "",
                        "N/D",
                        "nan",
                        "-1",
                        "?",
                    ]
                    ha_minuti = "'" in str(rip_coach)
                    ha_secondi = '"' in str(rip_coach)

                    if not carico_vuoto:
                        etichetta_col2 = "KG"
                        step_col2 = 0.5
                    else:
                        if ha_minuti:
                            etichetta_col2 = "MIN"
                            step_col2 = 1.0
                        elif ha_secondi:
                            etichetta_col2 = "SEC"
                            step_col2 = 5.0
                        else:
                            etichetta_col2 = "KG"
                            step_col2 = 0.5

                    # Intestazione tabella 3 colonne: SET | RIP | KG/MIN/SEC
                    h_set, h_rip, h_kg = st.columns([0.9, 2.0, 2.0])
                    h_set.markdown(
                        "<div class='hevy-col-hdr'>SET</div>", unsafe_allow_html=True
                    )
                    h_rip.markdown(
                        "<div class='hevy-col-hdr'>RIP</div>", unsafe_allow_html=True
                    )
                    h_kg.markdown(
                        f"<div class='hevy-col-hdr'>{etichetta_col2}</div>",
                        unsafe_allow_html=True,
                    )

                    for i in range(st.session_state.contatore_serie[es]):
                        key_rip = f"inp_rip_{giorno_scelto}_{es}_{i}"
                        key_kg = f"inp_kg_{giorno_scelto}_{es}_{i}"
                        st.session_state.setdefault(key_rip, 0)
                        st.session_state.setdefault(key_kg, 0.0)

                        col_set, col_rip, col_kg = st.columns([0.9, 2.0, 2.0])

                        with col_set:
                            st.markdown(
                                f"<div class='hevy-set-badge'>{i + 1}</div>",
                                unsafe_allow_html=True,
                            )

                        with col_rip:
                            st.number_input(
                                "Ripetizioni",
                                min_value=0,
                                step=1,
                                key=key_rip,
                                label_visibility="collapsed",
                            )

                        with col_kg:
                            st.number_input(
                                etichetta_col2,
                                min_value=0.0,
                                step=step_col2,
                                key=key_kg,
                                label_visibility="collapsed",
                            )

                    st.markdown(
                        "<div style='margin-top: 10px;'></div>", unsafe_allow_html=True
                    )
                    btn_col1, btn_col2 = st.columns(2)
                    with btn_col1:
                        if pulsante_form(
                            "➕ Aggiungi Serie",
                            key=f"btn_add_{giorno_scelto}_{idx_es}_{es}",
                            tipo="secondary",
                            full_width=True,
                        ):
                            esercizio_da_aggiungere = es
                    with btn_col2:
                        if pulsante_form(
                            "➖ Rimuovi Serie",
                            key=f"btn_rem_{giorno_scelto}_{idx_es}_{es}",
                            tipo="secondary",
                            full_width=True,
                        ):
                            esercizio_da_rimuovere = es

            st.divider()
            st.write("### Fine Allenamento")
            rpe_globale = st.slider(
                "Fatica percepita (10 = massima, 0 = nessuna)",
                min_value=0.0,
                max_value=10.0,
                value=7.0,
                step=0.5,
            )
            feedback_globale = st.text_area(
                "Feedback / Dolori (Opzionale)",
                placeholder="Annotazioni sull'allenamento appena concluso",
            )

            st.divider()
            inviato = pulsante_form(
                "💾 Consegna Intero Allenamento",
                key=f"btn_submit_all_{giorno_scelto}",
                tipo="primary",
                full_width=True,
            )

        if esercizio_da_aggiungere is not None:
            es = esercizio_da_aggiungere
            idx_nuovo = st.session_state.contatore_serie[es]
            st.session_state[f"inp_rip_{giorno_scelto}_{es}_{idx_nuovo}"] = (
                st.session_state.get(
                    f"inp_rip_{giorno_scelto}_{es}_{idx_nuovo - 1}", 0
                )
            )
            st.session_state[f"inp_kg_{giorno_scelto}_{es}_{idx_nuovo}"] = (
                st.session_state.get(
                    f"inp_kg_{giorno_scelto}_{es}_{idx_nuovo - 1}", 0.0
                )
            )
            st.session_state.contatore_serie[es] += 1
            st.session_state.es_aperto = es
            st.rerun(scope="fragment")

        if esercizio_da_rimuovere is not None:
            es = esercizio_da_rimuovere
            if st.session_state.contatore_serie[es] > 1:
                st.session_state.contatore_serie[es] -= 1
                st.session_state.es_aperto = es
                st.rerun(scope="fragment")

        if inviato:
            righe_da_inserire = []

            if len(dati_storico) == 0:
                righe_da_inserire.append(
                    [
                        "Data",
                        "Esercizio",
                        "Serie",
                        "Ripetizioni",
                        "Kg Sollevati / Secondi / Minuti",
                        "Tonnellaggio",
                        "RPE",
                        "Feedback",
                    ]
                )

            primo_inserimento = True

            for es_obj in esercizi_assegnati:
                es = es_obj["nome"]
                rip_coach = es_obj["rip_coach"]
                carico_coach = es_obj["carico_coach"]

                carico_vuoto = str(carico_coach).strip() in [
                    "",
                    "N/D",
                    "nan",
                    "-1",
                    "?",
                ]
                ha_minuti = "'" in str(rip_coach)
                ha_secondi = '"' in str(rip_coach)

                if not carico_vuoto:
                    suffisso = " kg"
                else:
                    if ha_minuti:
                        suffisso = "'"
                    elif ha_secondi:
                        suffisso = "''"
                    else:
                        suffisso = " kg"

                for i in range(st.session_state.contatore_serie[es]):
                    rip = st.session_state.get(f"inp_rip_{giorno_scelto}_{es}_{i}", 0)
                    kg = st.session_state.get(f"inp_kg_{giorno_scelto}_{es}_{i}", 0.0)

                    kg_base = (
                        str(int(kg))
                        if kg == int(kg)
                        else str(kg).replace(".", ",")
                    )
                    kg_str = f"{kg_base}{suffisso}" if kg > 0 else "0"

                    tonnellaggio_str = (
                        str(int(rip * kg))
                        if (rip * kg) == int(rip * kg)
                        else str(rip * kg).replace(".", ",")
                    )

                    if rip > 0 or kg > 0:
                        if primo_inserimento:
                            val_rpe = str(rpe_globale).replace(".", ",")
                            val_feedback = feedback_globale
                            primo_inserimento = False
                        else:
                            val_rpe = ""
                            val_feedback = ""

                        righe_da_inserire.append(
                            ([""] * offset_col_data)
                            + [
                                data_sessione.strftime("%d/%m/%Y"),
                                es,
                                i + 1,
                                rip,
                                kg_str,
                                tonnellaggio_str,
                                val_rpe,
                                val_feedback,
                            ]
                        )

            if len(righe_da_inserire) > 0:
                try:
                    sheet_storico.append_rows(
                        righe_da_inserire, value_input_option="USER_ENTERED"
                    )
                    st.session_state.dati_salvati = True
                    st.session_state.contatore_serie = {}
                    st.session_state.es_aperto = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Errore durante il salvataggio: {e}")
            else:
                st.warning(
                    "⚠️ Non hai compilato nessuna serie valida. Nessun dato salvato."
                )

    else:
        # --- MODALITÀ ENDURANCE ---
        if not programma_endurance:
            st.warning(
                "⚠️ Impossibile generare le settimane. Assicurati che nel foglio ci sia scritto 'Settimana' e sotto 'Giorno X' per ogni allenamento."
            )
            return

        settimane_disponibili = list(programma_endurance.keys())
        settimana_scelta = st.selectbox(
            "📅 Seleziona la Settimana", settimane_disponibili
        )

        allenamenti_settimana = programma_endurance[settimana_scelta]
        giorni_validi = [
            a["giorno"]
            for a in allenamenti_settimana
            if a["titolo"] or a["descrizione"]
        ]

        if not giorni_validi:
            st.info("Nessun allenamento programmato per questa settimana.")
            return

        giorno_scelto = st.selectbox(
            "🎯 Quale allenamento vuoi registrare oggi?", giorni_validi
        )
        dettaglio_allenamento = next(
            a for a in allenamenti_settimana if a["giorno"] == giorno_scelto
        )

        st.divider()
        st.write("### 🏃‍♂️ Programma della seduta")

        titolo_all = dettaglio_allenamento["titolo"]
        if titolo_all:
            st.markdown(
                f"<p style='font-family: monospace; font-size: 22px; font-weight: 700; color: #2997ff; letter-spacing: 1px; text-transform: uppercase;'>{titolo_all}</p>",
                unsafe_allow_html=True,
            )

        for desc in dettaglio_allenamento["descrizione"]:
            st.info(desc)

        st.divider()

        with st.form(key="form_endurance_single"):
            st.write("### 📝 Com'è andata?")
            rpe_seduta = st.slider(
                "Fatica percepita (RPE)",
                min_value=0.0,
                max_value=10.0,
                value=7.0,
                step=0.5,
            )
            feedback_seduta = st.text_area(
                "Note / Feedback (Opzionale)",
                placeholder="Sensazioni, fatica, dolori...",
            )

            inviato_end = st.form_submit_button(
                "💾 Salva Allenamento", type="primary", use_container_width=True
            )

        if inviato_end:
            righe_da_inserire = []
            if len(dati_storico) == 0:
                righe_da_inserire.append(["Data", "RPE", "Feedback"])

            righe_da_inserire.append(
                [
                    data_sessione.strftime("%d/%m/%Y"),
                    str(rpe_seduta).replace(".", ","),
                    feedback_seduta,
                ]
            )

            try:
                sheet_storico.append_rows(
                    righe_da_inserire, value_input_option="USER_ENTERED"
                )
                st.session_state.dati_salvati = True
                st.rerun()
            except Exception as e:
                st.error(f"Errore durante il salvataggio: {e}")


with tab_workout:
    render_sezione_allenamento()


# ==========================================
# SEZIONE 3: AUTO-SYNC LIVE IN BACKGROUND (SENZA PULSANTI E SENZA INTERROMPERE LA TASTIERA)
# ==========================================
_SUPPORTA_RUN_EVERY = "run_every" in inspect.signature(st.fragment).parameters


def _controlla_aggiornamenti_fogli():
    try:
        nuovo_prog, nuovo_storico = scarica_dati_fogli_v2(
            sheet_programma, sheet_storico
        )
        nuova_impronta = calcola_impronta_fogli(nuovo_prog, nuovo_storico)
        impronta_corrente = st.session_state.get("impronta_fogli_attiva")
        if impronta_corrente is not None and nuova_impronta != impronta_corrente:
            st.session_state["impronta_fogli_attiva"] = nuova_impronta
            st.rerun()
    except Exception:
        pass


if _SUPPORTA_RUN_EVERY:
    sincronizza_automatica_fogli = st.fragment(run_every=5)(
        _controlla_aggiornamenti_fogli
    )
    sincronizza_automatica_fogli()


components.html(
    f"""
    <script>
    (function() {{
        const parentWin = window.parent;
        const parentDoc = parentWin.document;
        const SHEET_ID = {repr(str(id_foglio))};
        const DRAFT_KEY = "endufit_draft_" + SHEET_ID;

        // Svuota eventuali Service Worker / Cache Storage residui della PWA
        try {{
            if (parentWin.navigator && parentWin.navigator.serviceWorker) {{
                parentWin.navigator.serviceWorker.getRegistrations().then(regs => {{
                    regs.forEach(r => r.unregister());
                }});
            }}
            if (parentWin.caches) {{
                parentWin.caches.keys().then(keys => {{
                    keys.forEach(k => parentWin.caches.delete(k));
                }});
            }}
        }} catch (e) {{}}

        function ricaricaSenzaCache() {{
            if (!SHEET_ID) return;
            try {{
                const url = new URL(parentWin.location.href);
                url.searchParams.set("id", SHEET_ID);
                url.searchParams.set("_cb", String(Date.now()));
                parentWin.location.replace(url.toString());
            }} catch (e) {{
                parentWin.location.reload();
            }}
        }}

        // Forza 1 ricarica fresca ad ogni apertura a freddo della PWA / scheda
        try {{
            if (SHEET_ID && !parentWin.sessionStorage.getItem("endufit_boot_fresh")) {{
                parentWin.sessionStorage.setItem("endufit_boot_fresh", "1");
                ricaricaSenzaCache();
                return;
            }}
        }} catch (e) {{}}

        function impostaIconaApp(doc) {{
            if (!doc || doc.__endufitIconApplied) return;
            doc.__endufitIconApplied = true;
            try {{
                const canvas = doc.createElement("canvas");
                canvas.width = 512;
                canvas.height = 512;
                const ctx = canvas.getContext("2d");

                ctx.fillStyle = "#10283E";
                ctx.fillRect(0, 0, 512, 512);

                ctx.strokeStyle = "#F5D000";
                ctx.lineWidth = 22;
                ctx.lineCap = "butt";

                ctx.beginPath();
                ctx.moveTo(240, 98);
                ctx.quadraticCurveTo(185, 98, 138, 126);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(240, 88);
                ctx.lineTo(240, 424);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(144, 215);
                ctx.lineTo(240, 215);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(240, 414);
                ctx.quadraticCurveTo(185, 414, 138, 386);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(272, 98);
                ctx.quadraticCurveTo(327, 98, 374, 126);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(272, 88);
                ctx.lineTo(272, 422);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(272, 308);
                ctx.lineTo(364, 308);
                ctx.stroke();

                const iconUrl = canvas.toDataURL("image/png");
                doc.querySelectorAll('link[rel="shortcut icon"], link[rel="icon"], link[rel="apple-touch-icon"]').forEach(el => el.remove());

                const appleTouchIcon = doc.createElement("link");
                appleTouchIcon.rel = "apple-touch-icon";
                appleTouchIcon.href = iconUrl;
                doc.head.appendChild(appleTouchIcon);

                const favicon = doc.createElement("link");
                favicon.rel = "icon";
                favicon.type = "image/png";
                favicon.href = iconUrl;
                doc.head.appendChild(favicon);
            }} catch (e) {{}}
        }}

        function forzaSfondoScuroDocumento(doc) {{
            if (!doc) return;
            try {{
                doc.documentElement.style.setProperty("background-color", "#050A18", "important");
                doc.documentElement.style.setProperty("color-scheme", "dark", "important");
                if (doc.body) {{
                    doc.body.style.setProperty("background-color", "#050A18", "important");
                    doc.body.style.setProperty("color-scheme", "dark", "important");
                }}
                let metaTheme = doc.querySelector('meta[name="theme-color"]');
                if (!metaTheme) {{
                    metaTheme = doc.createElement("meta");
                    metaTheme.name = "theme-color";
                    doc.head.appendChild(metaTheme);
                }}
                metaTheme.content = "#050A18";

                let metaScheme = doc.querySelector('meta[name="color-scheme"]');
                if (!metaScheme) {{
                    metaScheme = doc.createElement("meta");
                    metaScheme.name = "color-scheme";
                    doc.head.appendChild(metaScheme);
                }}
                metaScheme.content = "dark";
            }} catch (e) {{}}
        }}

        forzaSfondoScuroDocumento(parentDoc);
        impostaIconaApp(parentDoc);
        try {{
            if (parentWin.top && parentWin.top.document) {{
                forzaSfondoScuroDocumento(parentWin.top.document);
                impostaIconaApp(parentWin.top.document);
            }}
        }} catch (e) {{}}

        // --- SALVATAGGIO BOZZA 100% LOCALE (PERSISTENTE ALL'USCITA DALLA SCHEDA) ---
        let isRestoringDraft = false;
        let initialRestoreCompleted = false;

        function leggiBozzaLocale() {{
            try {{
                const raw = parentWin.localStorage.getItem(DRAFT_KEY);
                return raw ? JSON.parse(raw) : {{}};
            }} catch (e) {{
                return {{}};
            }}
        }}

        function scriviBozzaLocale(obj) {{
            try {{
                if (Object.keys(obj).length === 0) {{
                    parentWin.localStorage.removeItem(DRAFT_KEY);
                }} else {{
                    parentWin.localStorage.setItem(DRAFT_KEY, JSON.stringify(obj));
                }}
            }} catch (e) {{}}
        }}

        function ottieniGiornoCorrente() {{
            const selects = parentDoc.querySelectorAll('div[data-baseweb="select"]');
            if (selects.length > 0) {{
                const txt = (selects[selects.length - 1].textContent || "").trim();
                if (txt) return txt;
            }}
            return "default";
        }}

        function impostaValoreReact(el, val) {{
            const proto = el.tagName === "TEXTAREA"
                ? parentWin.HTMLTextAreaElement.prototype
                : parentWin.HTMLInputElement.prototype;
            const setter = Object.getOwnPropertyDescriptor(proto, "value").set;
            const valPulito = el.tagName === "INPUT" ? String(val).replace(",", ".") : String(val);
            setter.call(el, valPulito);
            el.dispatchEvent(new Event("input", {{ bubbles: true }}));
            el.dispatchEvent(new Event("change", {{ bubbles: true }}));
            el.dispatchEvent(new FocusEvent("blur", {{ bubbles: true }}));
        }}

        function mappaCampiScheda() {{
            const campi = [];
            const giorno = ottieniGiornoCorrente();
            const expanders = parentDoc.querySelectorAll('div[data-testid="stExpander"]');
            expanders.forEach((exp, expIdx) => {{
                const titleEl = exp.querySelector("summary p");
                const rawTitle = titleEl ? titleEl.textContent.split("—")[0].trim() : ("es_" + expIdx);
                const rows = exp.querySelectorAll('div[data-testid="stHorizontalBlock"]');
                let setIdx = 0;
                rows.forEach((row) => {{
                    const inputs = row.querySelectorAll("input");
                    if (inputs.length >= 2) {{
                        campi.push({{ key: `ex::${{giorno}}::${{rawTitle}}::set::${{setIdx}}::rip`, el: inputs[0] }});
                        campi.push({{ key: `ex::${{giorno}}::${{rawTitle}}::set::${{setIdx}}::kg`, el: inputs[1] }});
                        setIdx++;
                    }}
                }});
            }});
            const textareas = parentDoc.querySelectorAll("textarea");
            textareas.forEach((ta, idx) => {{
                campi.push({{ key: `ta::${{giorno}}::${{idx}}`, el: ta }});
            }});
            return campi;
        }}

        function isValoreVuoto(v) {{
            const s = (v || "").trim();
            return s === "" || s === "0" || s === "0.0" || s === "0,0";
        }}

        function salvaBozzaCorrente(targetEl) {{
            if (isRestoringDraft) return;
            if (parentDoc.getElementById("endufit-saved-flag")) {{
                try {{ parentWin.localStorage.removeItem(DRAFT_KEY); }} catch (e) {{}}
                return;
            }}
            const bozza = leggiBozzaLocale();
            const campi = mappaCampiScheda();
            if (campi.length === 0) return;

            campi.forEach(({{ key, el }}) => {{
                if (targetEl && el !== targetEl) return;
                if (!isValoreVuoto(el.value)) {{
                    bozza[key] = el.value;
                }} else if (targetEl === el || initialRestoreCompleted) {{
                    delete bozza[key];
                }}
            }});
            scriviBozzaLocale(bozza);
        }}

        function ripristinaBozzaLocale() {{
            if (parentDoc.getElementById("endufit-saved-flag")) {{
                try {{ parentWin.localStorage.removeItem(DRAFT_KEY); }} catch (e) {{}}
                return;
            }}
            const bozza = leggiBozzaLocale();
            if (Object.keys(bozza).length === 0) {{
                initialRestoreCompleted = true;
                return;
            }}

            const campi = mappaCampiScheda();
            if (campi.length === 0) return;

            isRestoringDraft = true;
            try {{
                campi.forEach(({{ key, el }}) => {{
                    if (el.dataset.endufitRestored === "1") return;
                    if (Object.prototype.hasOwnProperty.call(bozza, key)) {{
                        if (isValoreVuoto(el.value)) {{
                            impostaValoreReact(el, bozza[key]);
                        }}
                        el.dataset.endufitRestored = "1";
                    }}
                }});
            }} finally {{
                isRestoringDraft = false;
                initialRestoreCompleted = true;
            }}
        }}

        if (!parentWin.__endufitLocalDraftBound) {{
            parentWin.__endufitLocalDraftBound = true;
            parentDoc.addEventListener("input", function(e) {{
                if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) {{
                    salvaBozzaCorrente(e.target);
                }}
            }}, true);
            parentDoc.addEventListener("change", function(e) {{
                if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) {{
                    salvaBozzaCorrente(e.target);
                }}
            }}, true);
            parentWin.addEventListener("pagehide", function() {{
                salvaBozzaCorrente(null);
            }});
            parentWin.addEventListener("beforeunload", function() {{
                salvaBozzaCorrente(null);
            }});
        }}

        if (parentWin.__endufitDraftObserver) {{
            try {{ parentWin.__endufitDraftObserver.disconnect(); }} catch (e) {{}}
        }}
        let restoreDebounce = null;
        const observer = new MutationObserver(() => {{
            if (restoreDebounce) clearTimeout(restoreDebounce);
            restoreDebounce = setTimeout(ripristinaBozzaLocale, 120);
        }});
        if (parentDoc.body) {{
            observer.observe(parentDoc.body, {{ childList: true, subtree: true }});
            parentWin.__endufitDraftObserver = observer;
        }}
        setTimeout(ripristinaBozzaLocale, 200);
        setTimeout(ripristinaBozzaLocale, 1000);
        setTimeout(ripristinaBozzaLocale, 2500);

        if (!parentWin.__endufitVisibilityBound) {{
            parentWin.__endufitVisibilityBound = true;
            parentDoc.addEventListener("visibilitychange", function() {{
                if (parentDoc.visibilityState === "hidden") {{
                    salvaBozzaCorrente(null);
                }} else if (parentDoc.visibilityState === "visible") {{
                    ripristinaBozzaLocale();
                }}
            }});
        }}

        if (parentWin.__endufitKeyboardScrollV3) return;
        parentWin.__endufitKeyboardScrollV3 = true;

        function getAncestors(el) {{
            const list = [];
            let curr = el ? el.parentElement : null;
            while (curr) {{
                list.push(curr);
                curr = curr.parentElement;
            }}
            return list;
        }}

        function portaCampoInAlto(el) {{
            if (!el) return;
            const tag = el.tagName;
            if (tag !== "INPUT" && tag !== "TEXTAREA") return;

            if (parentWin.scrollY !== 0) {{
                parentWin.scrollTo(0, 0);
            }}

            const widgetBox =
                el.closest('[data-testid="stHorizontalBlock"]') ||
                el.closest('[data-testid="stNumberInput"]') ||
                el.closest('[data-testid="stTextArea"]') ||
                el.closest('[data-baseweb="input"]') ||
                el;

            const vv = parentWin.visualViewport;
            const vvTop = vv ? vv.offsetTop : 0;
            const rect = widgetBox.getBoundingClientRect();

            const targetTop = vvTop + 65;
            const delta = rect.top - targetTop;

            if (Math.abs(delta) < 4) return;

            let remaining = delta;
            const candidates = [
                ...getAncestors(widgetBox),
                parentDoc.querySelector('section[data-testid="stMain"]'),
                parentDoc.querySelector('[data-testid="stAppViewContainer"]'),
                parentDoc.querySelector('.stApp'),
                parentDoc.scrollingElement || parentDoc.documentElement,
                parentDoc.body
            ];

            const seen = new Set();
            for (const scroller of candidates) {{
                if (!scroller || seen.has(scroller)) continue;
                seen.add(scroller);

                const maxScroll = scroller.scrollHeight - scroller.clientHeight;
                if (maxScroll > 5) {{
                    const before = scroller.scrollTop;
                    scroller.scrollTop = Math.max(0, Math.min(maxScroll, before + remaining));
                    const moved = scroller.scrollTop - before;
                    remaining -= moved;
                    if (Math.abs(remaining) < 2) break;
                }}
            }}
        }}

        function schedulaSpostamento(target) {{
            if (!target || (target.tagName !== "INPUT" && target.tagName !== "TEXTAREA")) return;
            [50, 180, 350, 550].forEach(delay => {{
                setTimeout(() => {{
                    if (parentDoc.activeElement === target) {{
                        portaCampoInAlto(target);
                    }}
                }}, delay);
            }});
        }}

        parentDoc.addEventListener("focusin", function(e) {{
            schedulaSpostamento(e.target);
        }}, true);

        parentDoc.addEventListener("click", function(e) {{
            const inp = e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")
                ? e.target
                : (e.target && e.target.closest ? e.target.closest("input, textarea") : null);
            if (inp) schedulaSpostamento(inp);
        }}, true);

        if (parentWin.visualViewport) {{
            const onViewportChange = () => {{
                if (parentWin.scrollY !== 0) {{
                    parentWin.scrollTo(0, 0);
                }}
                const active = parentDoc.activeElement;
                if (active && (active.tagName === "INPUT" || active.tagName === "TEXTAREA")) {{
                    portaCampoInAlto(active);
                }}
            }};
            parentWin.visualViewport.addEventListener("resize", onViewportChange);
            parentWin.visualViewport.addEventListener("scroll", onViewportChange);
        }}
    }})();
    </script>
    """,
    height=0,
    width=0,
)
