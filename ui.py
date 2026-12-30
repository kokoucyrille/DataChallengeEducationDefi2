"""Charte graphique et composants communs.
Gabarit : bandeau (titre, filtres, commandes), KPI pastel, tableau, deux grands graphiques et une carte en aplats de couleur."""
import base64
import json
import re
import time
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

# Couleurs de l'éducation : bleu marine académique, sarcelle (bouton), jaune « crayon », rouge cahier, vert tableau noir.
NAVY = "#0B2F4E"
TEAL = "#005566"
YELLOW = "#F7C600"
RED = "#D0103A"
BLUE = "#1F74C1"
GREEN = "#0B6B45"
ORANGE = "#F28C28"
GREY = "#A3A9B3"
INK = "#1A202C"       # titres et valeurs
INK2 = "#4A5568"      # textes secondaires
INK3 = "#718096"      # graduations, icône d'information
BG = "#F4F6F9"
# Dégradé indigo des graphiques et de la carte (clair = peu, foncé = beaucoup)
INDIGO = ["#EEF2FF", "#E0E7FF", "#C7D2FE", "#A5B4FC", "#818CF8", "#6366F1", "#4F46E5", "#4338CA", "#312E81"]
SEA, SEA_L = "#005566", "#7CC5C0"  # seconde teinte, quand il faut distinguer deux groupes (public / privé)
MUTED = "#E2E8F0"                  # barres hors sélection, valeurs non renseignées
ALERT = "#D11135"
SHADOW = "0 2px 4px rgba(0, 0, 0, .075)"

CARD_BG = "#DBEAFE"  # fond unique des cartes KPI ; une alerte ne colore que la valeur et l'icône

FONT = "'Century Gothic', CenturyGothic, AppleGothic, 'URW Gothic', 'URW Gothic L', Questrial, sans-serif"

CSS = f"""
<style>
html, body, .stApp, .stApp p, .stApp div, .stApp label, .stApp button, .stApp input, .stApp td, .stApp th {{ font-family: {FONT}; }}
[data-testid="stIconMaterial"], span[class*="material"] {{ font-family: "Material Symbols Rounded" !important; }}
.stApp {{ background: {BG}; color: #212529; font-size: 14px; }}
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"], footer,
[data-testid="stSidebarCollapsedControl"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display: none !important; }}
/* Les blocs <style> injectés ne doivent pas créer d'espace */
[data-testid="stElementContainer"]:has(style) {{ display: none !important; }}
/* La page occupe exactement la hauteur de l'écran (F11) : bandeau et pied fixes, le reste se partage la place.
   En dessous de 680 px de haut, le contenu deviendrait illisible : la page redevient alors déroulante. */
.stApp {{ --gap: clamp(8px, 1.3vh, 14px); --pied: clamp(24px, 3.4vh, 36px); }}
.block-container {{ height: max(100vh, 680px); box-sizing: border-box; padding: var(--gap) 20px calc(var(--pied) + var(--gap)) 20px !important;
    max-width: none !important; margin: 0; }}
[data-testid="stAppIframeResizerAnchor"] {{ display: none; }}
[data-testid="stVerticalBlock"], [data-testid="stHorizontalBlock"] {{ gap: var(--gap); }}
.block-container > [data-testid="stVerticalBlock"] {{ height: 100%; }}
.block-container > [data-testid="stVerticalBlock"] > * {{ flex: 0 0 auto; }}
[data-testid="stElementContainer"]:has(.pfoot) {{ position: absolute; }}
.block-container > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> [data-testid="stHorizontalBlock"]) {{ flex: 1 1 0 !important; min-height: 0; }}
.block-container > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {{ height: 100%; }}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > * > [class*="st-key-panel"]) {{ height: 100%; min-height: 0; }}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > * > [class*="st-key-panel"]) > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-panel_kpi) {{ flex: 0 0 auto; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-panel_top), [data-testid="stLayoutWrapper"]:has(> .st-key-panel_map) {{ flex: 1 1 0; min-height: 0; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-panel_dyn) {{ flex: 52 1 0; min-height: 0; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-panel_reg) {{ flex: 48 1 0; min-height: 0; }}
.st-key-panel_top, .st-key-panel_dyn, .st-key-panel_reg, .st-key-panel_map {{ height: 100%; min-height: 0; }}
[class*="st-key-panel"] [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) {{ flex: 1 1 0 !important; min-height: 0; }}

/* Cartes blanches */
[class*="st-key-panel"] {{ background: #FFFFFF; border-radius: 16px; padding: clamp(9px, 1.5vh, 16px) 18px clamp(8px, 1.3vh, 14px) 18px; box-shadow: {SHADOW}; }}
[class*="st-key-panel"], [class*="st-key-panel"] [data-testid="stVerticalBlock"] {{ gap: 6px; }}
/* Aucun texte ne doit sortir de son cadre : on annule la marge négative de Streamlit et on autorise le retour à la ligne */
[class*="st-key-panel"] [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
[class*="st-key-panel"] {{ overflow-wrap: anywhere; }}
.ptitle {{ overflow-wrap: break-word; white-space: normal; }}

/* Bandeau */
.st-key-panel_header {{ padding: clamp(5px, 1.1vh, 14px) 20px !important; }}
.hdr {{ display: flex; align-items: center; gap: 16px; }}
.hdr-logo {{ height: clamp(38px, 4.6vh, 48px); width: auto; flex: 0 0 auto; }}
.hdr-title {{ font-size: clamp(18px, 2.1vh, 22px); font-weight: 800; color: {INK}; line-height: 1.2; }}
.st-key-details button {{ background: {TEAL} !important; color: #fff !important; border: 0 !important; border-radius: 8px !important;
    padding: 9px 16px !important; box-shadow: 0 2px 4px rgba(0, 0, 0, .1); min-height: 39px; }}
.st-key-details {{ min-width: 118px; margin-left: auto; }}
.st-key-details button p {{ color: #fff !important; white-space: nowrap; font-weight: 600; font-size: 16px !important; }}

/* Filtres dans le bandeau : pas de ligne dédiée. Le titre prend la place libre, les commandes gardent leur largeur */
.st-key-panel_header [data-testid="stHorizontalBlock"] {{ gap: 12px; flex-wrap: nowrap; }}
.st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{ flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }}
.st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {{ flex: 1 1 0 !important; }}
.st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2),
.st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {{ flex: 0 0 172px !important; width: 172px !important; }}
.st-key-panel_header [data-baseweb="select"] > div {{ background: #fff; border: .8px solid #CBD5E1; border-radius: 4px; min-height: 34px; font-size: 13px; }}
.st-key-panel_header [data-baseweb="select"] div {{ font-size: 13px; }}
.st-key-reset button {{ min-height: 34px; height: 34px; width: 36px; border: 1px solid #CBD5E1; border-radius: 4px; background: #fff; color: {TEAL}; padding: 0; }}
.st-key-auto_scroll {{ min-height: 34px; display: flex; align-items: center; }}
.st-key-auto_scroll label p {{ white-space: nowrap; font-size: 13px !important; color: {INK}; }}

/* Cartes KPI : 50 à 68 px selon l'écran, valeur 21 px, libellé 12 px, icône sarcelle 22 px */
.kpi {{ position: relative; background: {CARD_BG}; border-radius: 12px; padding: 4px 16px; display: flex; align-items: center; justify-content: space-between; gap: 12px;
    margin-bottom: var(--gap); min-height: clamp(50px, 6.3vh, 68px); box-sizing: border-box; box-shadow: {SHADOW}; cursor: default; }}
.kpi:last-child {{ margin-bottom: 0; }}
.kpi-val {{ font-size: 21px; font-weight: 800; line-height: 25.2px; white-space: nowrap; color: {INK}; }}
.kpi-lbl {{ font-size: 12px; line-height: 15.6px; color: {INK2}; overflow-wrap: anywhere; }}
.kpi-unit {{ font-size: 14px; font-weight: 700; color: {INK2}; }}
.kpi.danger .kpi-val, .kpi.danger .kpi-unit {{ color: #B00D2F; }}
.kpi svg {{ flex: 0 0 auto; }}
.kpi-txt {{ flex: 1 1 auto; min-width: 0; overflow: hidden; }}
.kpi[data-tip]:hover::after {{ content: attr(data-tip); position: absolute; left: calc(100% + 10px); top: 50%; transform: translateY(-50%);
    background: #FFFFFF; color: {INK}; border: 1px solid #E2E8F0; padding: 8px 11px; border-radius: 8px; font-size: 12px; line-height: 1.4; width: 260px;
    z-index: 9999; box-shadow: 0 4px 14px rgba(0,0,0,.15); }}
.st-key-panel_kpi, .st-key-panel_kpi * {{ overflow: visible !important; }}
.st-key-panel_kpi {{ z-index: 70; position: relative; background: transparent !important; box-shadow: none !important; padding: 0 !important; }}

/* Listes déroulantes */
[data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"] {{ background: #fff; border: .8px solid #CBD5E1; border-radius: 4px; }}
.st-key-f_etat, .st-key-f_etat [data-testid="stSelectbox"] {{ width: 158px !important; }}
.st-key-f_etat .react-aria-ComboBox > [role="group"] {{ min-height: 28px; height: 28px; }}
.st-key-f_etat input {{ font-size: 12px !important; padding-top: 0; padding-bottom: 0; }}

/* Titres de carte (16 px gras) et icône d'information */
.ptitle {{ font-size: 16px; font-weight: 700; color: #212529; line-height: 20.8px; display: flex; align-items: center; gap: 8px; }}
.info {{ position: relative; flex: 0 0 auto; width: 16px; height: 16px; border-radius: 50%; border: .8px solid #CBD5E1; color: {INK3};
    font-size: 10.5px; font-weight: 700; line-height: 13px; text-align: center; font-style: normal; cursor: help; box-sizing: border-box; }}
.info:hover::after {{ content: attr(data-tip); position: absolute; left: 0; top: calc(100% + 6px); background: #fff; color: {INK};
    border: 1px solid #E2E8F0; border-radius: 8px; padding: 8px 11px; font-size: 12px; font-weight: 400; line-height: 1.4; width: 260px;
    text-align: left; white-space: normal; z-index: 9999; box-shadow: 0 4px 14px rgba(0,0,0,.15); }}
[class*="st-key-panel"] [data-testid="stElementContainer"]:has(.ptitle),
[class*="st-key-panel"] [data-testid="stElementContainer"]:has(.ptitle) * {{ overflow: visible !important; }}
[class*="st-key-panel"] [data-testid="stElementContainer"]:has(.ptitle) {{ z-index: 60; position: relative; }}

/* Tableau : hauteur de ligne selon l'écran (--reste = tout ce qui n'est pas une ligne), dernière colonne colorée de 56 px */
.top {{ width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 2px; }}
.top th {{ text-align: right; font-size: 11.5px; font-weight: 700; color: {INK}; background: #E7F1FB; padding: 3px 8px; line-height: 1.15; height: 34px; box-sizing: border-box; }}
.top th:first-child {{ text-align: left; }}
.top th:last-child {{ text-align: center; }}
.top td {{ height: clamp(20px, calc((100vh - var(--reste)) / var(--lignes)), 50px); padding: 0 8px; box-sizing: border-box; border-bottom: .8px solid #E2E8F0; text-align: right; color: {INK2}; }}
.top td:first-child {{ text-align: left; font-weight: 600; color: {INK}; }}
.top td.score {{ color: #fff; font-weight: 700; text-align: center; width: 56px; }}

/* Le tableau remplit exactement son cadre : même marge en bas que sur les côtés, lignes de hauteur égale */
.st-key-panel_top {{ padding-bottom: 18px; }}
.st-key-panel_top [data-testid="stElementContainer"]:has(.top) {{ flex: 1 1 0 !important; min-height: 0; position: relative; }}
.st-key-panel_top [data-testid="stElementContainer"]:has(.top) * {{ position: static; }}
.st-key-panel_top .top {{ position: absolute !important; inset: 0; height: 100%; margin: 0; }}
.st-key-panel_top .top td {{ height: auto; padding: 0 3px 0 4px; line-height: 1.1; }}
@media (min-width: 1366px) {{ .st-key-panel_top .top td:first-child {{ white-space: nowrap; }} }}

/* Ligne de titre d'une carte : titre à gauche, petites commandes à droite */
[class*="st-key-head"] {{ min-height: 23px; flex-wrap: nowrap !important; gap: 10px !important; }}
[class*="st-key-head"] > :first-child {{ flex: 1 1 0 !important; min-width: 0; width: auto !important; }}
[class*="st-key-head"] > :not(:first-child) {{ flex: 0 0 auto !important; width: auto !important; }}
[class*="st-key-head"] [data-testid="stButtonGroup"] button {{ border-radius: 6px !important; padding: 2px 8px !important; min-height: 23px; height: 23px;
    border: 0 !important; background: transparent; color: {INK2}; }}
[class*="st-key-head"] [data-testid="stButtonGroup"] button p {{ font-size: 12px !important; }}
[class*="st-key-head"] [data-testid="stButtonGroup"] button[aria-checked="true"], [class*="st-key-head"] [data-testid="stButtonGroup"] button[kind*="Active"] {{
    background: #E7F1FB !important; color: {TEAL} !important; font-weight: 700; }}
[class*="st-key-head"] [data-testid="stCheckbox"] label {{ gap: 5px; min-height: 0; align-items: center; }}
[class*="st-key-head"] [data-testid="stCheckbox"] label p {{ font-size: 12px !important; color: {INK}; white-space: nowrap; }}

/* Pied de page */
.pfoot {{ position: fixed; left: 0; right: 0; bottom: 0; height: var(--pied); background: #fff; color: #869099; font-size: 12px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 24px; z-index: 100; box-shadow: 0 -1px 3px rgba(0,0,0,.04); }}

/* Fenêtre étroite (téléphone) : les colonnes s'empilent, la page défile normalement */
@media (max-width: 640px) {{
  .block-container, .block-container > [data-testid="stVerticalBlock"], [data-testid="stHorizontalBlock"]:has([class*="st-key-panel"]),
  [data-testid="stColumn"]:has([class*="st-key-panel"]), [data-testid="stColumn"]:has([class*="st-key-panel"]) > [data-testid="stVerticalBlock"],
  .st-key-panel_top {{ height: auto !important; }}
  .block-container > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> [data-testid="stHorizontalBlock"]), [data-testid="stLayoutWrapper"]:has(> [class*="st-key-panel"]) {{ flex: 0 0 auto !important; }}
  .st-key-panel_top [data-testid="stElementContainer"]:has(.top) {{ flex: 0 0 auto !important; }}
  .st-key-panel_top .top {{ position: static !important; height: auto; }}
  .st-key-panel_top .top td {{ height: 36px; }}
  .st-key-panel_dyn, .st-key-panel_reg {{ flex: 0 0 400px !important; height: 400px; }}
  .st-key-panel_map {{ flex: 0 0 640px !important; height: 640px; }}
  .st-key-panel_header [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; }}
  .st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {{ flex: 1 0 100% !important; }}
  .st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2),
  .st-key-panel_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {{ flex: 1 1 40% !important; }}
  [class*="st-key-head"] {{ flex-wrap: wrap !important; }}
  [class*="st-key-head"] > :first-child {{ flex: 1 1 100% !important; }}
}}

/* Chargement de la page : écran d'accueil, retiré dès que la carte et le pied de page sont là (au plus tard après 12 s) */
[data-testid="stElementContainer"]:has(.splash), [data-testid="stElementContainer"]:has(.splash-off) {{ position: absolute; }}
.splash {{ position: fixed; inset: 0; z-index: 100000; background: {BG}; display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 18px; padding: 0 24px; text-align: center; transition: opacity .45s ease .35s, visibility 0s linear .8s; animation: splash-fin .4s ease 12s forwards; }}
.stApp:has(.pfoot):has(.st-key-panel_map .main-svg) .splash {{ opacity: 0; visibility: hidden; pointer-events: none; }}
.splash img {{ height: 84px; width: auto; }}
.splash-titre {{ font-size: 22px; font-weight: 800; color: {INK}; line-height: 1.3; }}
.splash-barres {{ display: flex; align-items: flex-end; gap: 7px; height: 54px; }}
.splash-barres i {{ width: 13px; height: 100%; border-radius: 4px 4px 0 0; transform-origin: bottom; animation: splash-barre 1.1s ease-in-out infinite alternate; }}
.splash-barres i:nth-child(1) {{ background: {INDIGO[3]}; }}
.splash-barres i:nth-child(2) {{ background: {INDIGO[4]}; animation-delay: -.8s; }}
.splash-barres i:nth-child(3) {{ background: {INDIGO[6]}; animation-delay: -.35s; }}
.splash-barres i:nth-child(4) {{ background: {INDIGO[7]}; animation-delay: -1.4s; }}
.splash-barres i:nth-child(5) {{ background: {TEAL}; animation-delay: -.6s; }}
.splash-txt {{ font-size: 13px; color: {INK2}; }}
@keyframes splash-barre {{ from {{ transform: scaleY(.22); }} to {{ transform: scaleY(1); }} }}
@keyframes splash-fin {{ to {{ opacity: 0; visibility: hidden; }} }}

/* Chargement d'un graphique : anneau au centre du cadre tant que rien n'est dessiné, ou si son recalcul dépasse 0,4 s */
[data-testid="stPlotlyChart"] {{ position: relative; }}
[data-testid="stPlotlyChart"]:not(:has(.main-svg))::after, [data-testid="stElementContainer"][data-stale="true"] [data-testid="stPlotlyChart"]::after {{ content: ""; position: absolute; left: 50%; top: 50%; width: 34px; height: 34px; margin: -17px 0 0 -17px;
    box-sizing: border-box; border-radius: 50%; border: 4px solid {INDIGO[1]}; border-top-color: {INDIGO[6]}; animation: tourne .8s linear infinite; }}
[data-testid="stElementContainer"][data-stale="true"] [data-testid="stPlotlyChart"]:has(.main-svg)::after {{ animation: tourne .8s linear infinite, fondu .2s ease .4s backwards; }}
[data-testid="stElementContainer"][data-stale="true"] .js-plotly-plot {{ opacity: .35; transition: opacity .2s ease .4s; }}
@keyframes tourne {{ to {{ transform: rotate(360deg); }} }}
/* Apparition : les barres montent, les cercles s'ouvrent, les textes et la carte suivent en fondu */
.js-plotly-plot .barlayer {{ animation: monte .7s cubic-bezier(.22, .8, .3, 1) backwards; }}
.js-plotly-plot .pielayer .trace {{ transform-box: fill-box; transform-origin: center; animation: ouvre .55s cubic-bezier(.22, .8, .3, 1) backwards; }}
.js-plotly-plot .scatterlayer, .js-plotly-plot .infolayer .annotation {{ animation: fondu .4s ease .35s backwards; }}
.st-key-panel_map .js-plotly-plot {{ animation: fondu .6s ease backwards; }}
@keyframes monte {{ from {{ clip-path: inset(100% -20px 0 -20px); }} to {{ clip-path: inset(-20px -20px 0 -20px); }} }}
@keyframes ouvre {{ from {{ opacity: 0; transform: scale(.7); }} to {{ opacity: 1; transform: scale(1); }} }}
@keyframes fondu {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}

/* Mise à jour après un filtre : fin trait animé en haut de l'écran, seulement si le calcul dépasse 0,25 s */
.stApp[data-test-script-state="running"]::before {{ content: ""; position: fixed; left: 0; top: 0; width: 30%; height: 3px; z-index: 99999; border-radius: 3px;
    background: linear-gradient(90deg, {INDIGO[4]}, {TEAL}); animation: glisse 1s ease-in-out .25s infinite backwards; }}
@keyframes glisse {{ from {{ transform: translateX(-100%); }} to {{ transform: translateX(340%); }} }}
@media (prefers-reduced-motion: reduce) {{ .js-plotly-plot, .js-plotly-plot *, .splash-barres i {{ animation: none !important; }} }}

/* Fenêtre Détails */
div[role="dialog"] {{ width: min(980px, 92vw) !important; }}
.kf {{ font-size: 14px; line-height: 1.45; }}
.kf b {{ color: {TEAL}; }}
</style>
"""

ICONS = {
    "school": '<path d="M12 3 1 9l11 6 9-4.9V17h2V9L12 3zm-6.8 9.4V16c0 1.9 3 3.9 6.8 3.9s6.8-2 6.8-3.9v-3.6L12 16.1l-6.8-3.7z"/>',
    "alert": '<path d="M12 2 1 21h22L12 2zm1 16h-2v-2h2v2zm0-4h-2V9h2v5z"/>',
    "pin": '<path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/>',
    "cert": '<path d="M4 3h16v12H13l-1 1-1-1H4V3zm3 3v2h10V6H7zm0 4v2h7v-2H7zm5 7 2.5 2.5V23L12 21l-2.5 2v-3.5L12 17z"/>',
    "build": '<path d="M3 21V9l9-6 9 6v12h-6v-6H9v6H3zm8-11h2V8h-2v2z"/>',
    "users": '<path d="M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm8 0a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM1 20c0-3.3 3.6-6 8-6s8 2.7 8 6v1H1v-1zm17 1v-1c0-1.7-.6-3.2-1.7-4.4 3.2.2 6.7 1.8 6.7 4.4v1h-5z"/>',
    "flask": '<path d="M9 2h6v2h-1v5.3l5.6 9.4A2 2 0 0 1 17.9 22H6.1a2 2 0 0 1-1.7-3.3L10 9.3V4H9V2zm-1.6 15h9.2l-2.4-4H9.8l-2.4 4z"/>',
    "teacher": '<path d="M20 3H8v2h12v10h-7v2h7a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2zM7 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm2 2H5a3 3 0 0 0-3 3v9h3v-6h1v6h3v-7.5l5.6-3.6-1-1.7L9 10z"/>',
    "coins": '<path d="M12 3C7 3 3 4.6 3 6.5S7 10 12 10s9-1.6 9-3.5S17 3 12 3zM3 9.5v3C3 14.4 7 16 12 16s9-1.6 9-3.5v-3c0 1.9-4 3.5-9 3.5S3 11.4 3 9.5zm0 6v3C3 20.4 7 22 12 22s9-1.6 9-3.5v-3c0 1.9-4 3.5-9 3.5s-9-1.6-9-3.5z"/>',
    "briefcase": '<path d="M9 3h6a2 2 0 0 1 2 2v2h4a1 1 0 0 1 1 1v5H2V8a1 1 0 0 1 1-1h4V5a2 2 0 0 1 2-2zm0 4h6V5H9v2zM2 15h8v2h4v-2h8v5a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1v-5z"/>',
}


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def icon(name, color, size=22):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{color}">{ICONS[name]}</svg>'


def kpi_card(value, label, tip, ico, danger=None, intro=""):
    """danger : raison de l'alerte (texte) ; la valeur passe en rouge avec un triangle, la raison s'ajoute à l'infobulle.
    intro : texte placé en tout début d'infobulle, avant l'alerte."""
    fg = TEAL
    if danger:
        ico, fg, tip = "alert", "#B00D2F", f"Alerte : {danger} {tip or ''}".strip()
    tip = f"{intro} {tip or ''}".strip()
    tip_attr = f' data-tip="{tip}"' if tip else ""
    value = re.sub(r"\s%$", ' <span class="kpi-unit">%</span>', str(value))  # unité plus petite que la valeur
    return (f'<div class="kpi{" danger" if danger else ""}"{tip_attr}><div class="kpi-txt"><div class="kpi-val">{value}</div>'
            f'<div class="kpi-lbl">{label}</div></div>{icon(ico, fg)}</div>')


def header_bar(details_fn):
    """Bandeau unique : titre, deux filtres, réinitialisation, défilement et « Détails ». Renvoie les emplacements à remplir."""
    with st.container(key="panel_header"):
        slots = st.columns([6, 1, 1, 1, 1, 1], vertical_alignment="center")
        with slots[4]:
            auto_toggle()
        with slots[5].container(key="details"):
            if st.button("Détails", icon=":material/info:", width="stretch"):
                st.session_state["_auto_from"] = time.time() + PAUSE_DETAILS  # laisse le temps de lire la fenêtre
                details_fn()
    return slots[:4]


@st.cache_data
def embleme():
    return base64.b64encode((Path(__file__).parent / "assets" / "embleme_togo.png").read_bytes()).decode()


def splash(title):
    """Écran de chargement, au premier affichage seulement ; ensuite un repère vide garde la même place dans la page."""
    if st.session_state.setdefault("_splash", True):
        st.session_state["_splash"] = False
        st.markdown(f'<div class="splash"><img alt="" src="data:image/png;base64,{embleme()}"><div class="splash-titre">{title}</div>'
                    '<div class="splash-barres"><i></i><i></i><i></i><i></i><i></i></div><div class="splash-txt">Chargement des données…</div></div>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<span class="splash-off"></span>', unsafe_allow_html=True)


def header_text(slot, title):
    slot.markdown(f'<div class="hdr"><img class="hdr-logo" alt="" src="data:image/png;base64,{embleme()}"><div>'
                  f'<div class="hdr-title">{title}</div></div></div>',
                  unsafe_allow_html=True)


def reset_button(slot, callback, active):
    slot.button("", icon=":material/restart_alt:", key="reset", on_click=callback, disabled=not active,
                help="Réinitialiser les filtres" if active else None)


# ------------------------------------------------------------------ Défilement automatique des thèmes (écran permanent)
PERIOD = 20          # secondes entre deux thèmes
PAUSE = 60           # secondes de pause après une action de l'utilisateur
PAUSE_DETAILS = 180  # secondes de pause après l'ouverture de « Détails »


def auto_advance(key, options):
    """À appeler en haut de page : passe au thème suivant si le défilement l'a demandé ; sinon, toute relance vient de l'utilisateur."""
    ss = st.session_state
    ss.setdefault(key, options[0])
    ss.setdefault("auto_scroll", True)
    now = time.time()
    if ss.pop("_auto_next", False):
        cur = ss[key] if ss[key] in options else options[-1]
        ss[key] = options[(options.index(cur) + 1) % len(options)]
        ss["_auto_from"] = now + PERIOD
    elif ss.pop("_auto_start", "_auto_from" not in ss):  # premier affichage ou défilement réactivé
        ss["_auto_from"] = now + PERIOD
    else:
        ss["_auto_from"] = now + PAUSE


def auto_toggle():
    st.toggle("Défilement", key="auto_scroll", on_change=lambda: st.session_state.update(_auto_start=True))


@st.fragment(run_every=2)
def auto_timer():
    """À appeler en bas de page : surveille l'échéance sans recalculer la page."""
    ss = st.session_state
    if ss.get("auto_scroll") and time.time() >= ss.get("_auto_from", float("inf")):
        ss["_auto_next"] = True
        st.rerun(scope="app")


def ptitle(text, tip=None):
    """Titre de carte 16 px ; les explications passent dans l'infobulle « i », rien sous le graphique."""
    i = f'<i class="info" data-tip="{tip}">i</i>' if tip else ""
    st.markdown(f'<div class="ptitle"><span>{text}</span>{i}</div>', unsafe_allow_html=True)


def footer(left, right):
    st.markdown(f'<div class="pfoot"><span>{left}</span><span>{right}</span></div>', unsafe_allow_html=True)


def head(key):
    """Ligne de titre d'une carte : premier élément à gauche, commandes à droite."""
    return st.container(key=f"head_{key}", horizontal=True, vertical_alignment="center")


def new_click(keys):
    """Barre nouvellement cliquée (nom sur l'axe) parmi les graphiques donnés, sinon None."""
    last, hit = st.session_state.setdefault("_clicks", {}), None
    for k in keys:
        pts = (st.session_state.get(k) or {}).get("selection", {}).get("points", [])
        x = pts[0].get("x") if pts else None
        if x is not None and x != last.get(k):
            hit = x
        last[k] = x
    return hit


def style_fig(fig, legend=False, yaxis=False, margin=None):
    """Mise en forme commune : barres arrondies, axe horizontal fin, grille seulement si l'axe des valeurs est affiché."""
    f = dict(family=FONT, size=12)
    fig.update_layout(template="plotly_white", font=dict(**f, color=INK2), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=margin or dict(l=8, r=8, t=30 if legend else 24, b=8), barcornerradius=4, clickmode="event+select", separators=", ", showlegend=legend,
                      hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#E2E8F0", align="left", font=dict(**f, color=INK)),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=12, color=INK2), traceorder="normal"))
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#CBD5E1", linewidth=1, tickfont=dict(size=12, color=INK3), tickangle=0, automargin=True)
    fig.update_yaxes(showgrid=yaxis, showticklabels=yaxis, gridcolor="#EDF2F7", zeroline=False, tickfont=dict(size=12, color=INK3), automargin=True)
    return fig


def bargap(n, width=44, total=590):
    """Écart donnant des barres d'environ `width` px, quel que soit leur nombre."""
    return min(max(1 - width * n / total, .28), .85)


def cat_axis(fig, names, bold=None):
    """Noms sous les barres : coupés aux traits d'union pour rester horizontaux, sélection en gras."""
    lab = [str(x).replace("-", "-<br>", 1) for x in names]
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=list(names), tickvals=list(names),
                     ticktext=[f"<b>{t}</b>" if x == bold else t for x, t in zip(names, lab)], tickfont=dict(size=12 if len(names) <= 7 else 11))


def columns(labels, vals, colors, suffix=" %", fmt="{:.0f}", ymax=None, width=44):
    """Colonnes simples avec la valeur au-dessus, sans axe vertical."""
    labels, vals = list(labels), list(vals)
    fig = go.Figure(go.Bar(x=labels, y=vals, marker=dict(color=colors), cliponaxis=False, constraintext="none", textposition="outside",
                           text=["" if v != v else (fmt.format(v) + suffix).replace(".", ",") for v in vals], textfont=dict(size=11, color=INK2),
                           selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
                           hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>"))
    style_fig(fig)
    good = [v for v in vals if v == v]
    fig.update_layout(bargap=bargap(len(labels), width))
    fig.update_yaxes(range=[0, ymax or max(good + [1]) * 1.06])
    return fig


# Couleurs des parts d'un cercle : teintes distinctes, y compris pour les daltoniens (ordre fixe)
PARTS = ["#818CF8", "#F28C28", "#1F9E97", "#B0457B", "#4338CA"]


def donuts(rings, focus=None, labels=True):
    """Un ou plusieurs cercles côte à côte. rings : liste de (titre au centre, [(nom, valeur, couleur), ...]).
    labels : nom et part autour du cercle ; sinon la part seule, et une légende commune. focus : seule part non estompée."""
    fig, n = go.Figure(), len(rings)
    for i, (center, parts) in enumerate(rings):
        tot = sum(v for _, v, _ in parts)
        parts = [p for p in parts if p[1] > 0]
        x0, x1 = i / n + (.02 if n > 1 else 0), (i + 1) / n - (.02 if n > 1 else 0)
        pct = [f"{v / tot * 100:.0f} %" for _, v, _ in parts]
        fig.add_pie(labels=[p[0] for p in parts], values=[p[1] for p in parts], hole=.6, sort=False, direction="clockwise",
                    domain=dict(x=[x0, x1], y=[0, 1]), automargin=False, textposition="outside", textinfo="text",
                    text=[f"{p[0]} <b>{t}</b>" if labels else f"<b>{t}</b>" for p, t in zip(parts, pct)], textfont=dict(size=12, color=INK2),
                    marker=dict(colors=[p[2] if focus in (None, p[0]) else MUTED for p in parts], line=dict(color="#fff", width=2)),
                    customdata=pct, hovertemplate="<b>%{label}</b><br>%{value} (%{customdata})<extra></extra>")
        fig.add_annotation(x=(x0 + x1) / 2, y=.5, xref="paper", yref="paper", text=center, xanchor="center", yanchor="middle", showarrow=False, font=dict(size=12, color=INK2))
    style_fig(fig, legend=not labels, margin=dict(l=8, r=8, t=30 if labels else 54, b=30))
    fig.update_layout(legend=dict(y=1.16, itemclick=False, itemdoubleclick=False))
    return fig


def _centre(fig, x, y, total, unit="", size=20, yshift=0):
    """Chiffre total au centre d'un cercle, unité en petit dessous."""
    txt = f"<b>{total}</b>" + (f"<br><span style='font-size:10px;color:{INK2}'>{unit}</span>" if unit else "")
    fig.add_annotation(x=x, y=y, xref="paper", yref="paper", text=txt, xanchor="center", yanchor="middle", yshift=yshift, showarrow=False,
                       font=dict(size=size, color=INK))


def duos(items, unit="", size=14):
    """Cercles à deux portions : total au centre, part écrite sur chaque portion (la première centrée en haut), noms des portions dessous.
    items : liste de (total affiché, nom de la part, pourcentage, nom du reste)."""
    fig, n = go.Figure(), len(items)
    main, rest = INDIGO[7], INDIGO[3]
    for i, (total, name, v, other) in enumerate(items):
        x0, x1 = i / n + .008, (i + 1) / n - .008
        txt = [f"{x:.1f} %".replace(".", ",") for x in (v, 100 - v)]
        fig.add_pie(labels=[name, other], values=[v, 100 - v], hole=.52, sort=False, direction="clockwise", rotation=-v * 1.8, domain=dict(x=[x0, x1], y=[0, .93]),
                    text=[f"<b>{t}</b>" for t in txt], textinfo="text", textposition=["inside" if v >= 10 else "outside", "inside"], insidetextorientation="horizontal",
                    insidetextfont=dict(size=11, color=["#fff", INK]), outsidetextfont=dict(size=11, color=INK), automargin=False, marker=dict(colors=[main, rest], line=dict(color="#fff", width=2)),
                    title=dict(text=f"<span style='color:{main}'>■</span> {name}<br><span style='color:{rest}'>■</span> {other}",
                               position="bottom center", font=dict(size=11, color=INK2)),
                    customdata=txt, hovertemplate="<b>%{label}</b> : %{customdata}<extra></extra>")
        _centre(fig, (x0 + x1) / 2, .465, total, unit, size, yshift=14)  # les deux lignes de noms remontent le cercle de 14 px
    return style_fig(fig, margin=dict(l=2, r=2, t=6, b=6))


# ------------------------------------------------------------------ Carte en aplats de couleur
@st.cache_data
def load_geo(name):
    return json.loads((Path(__file__).parent / "data" / f"{name}.geojson").read_text(encoding="utf-8"))


def geo_names(geo, prop, region=None):
    return [f["properties"][prop] for f in geo["features"] if region is None or f["properties"]["region"] == region]


def geo_center(geo, prop, name):
    """Centre du cadre d'une zone."""
    def pts(c):
        return [c] if isinstance(c[0], (int, float)) else [p for x in c for p in pts(x)]
    xy = pts(next(f for f in geo["features"] if f["properties"][prop] == name)["geometry"]["coordinates"])
    xs, ys = [p[0] for p in xy], [p[1] for p in xy]
    return dict(lon=(min(xs) + max(xs)) / 2, lat=(min(ys) + max(ys)) / 2)


def choropleth(geo, prop, values, hover, title, none_label, fond=False, focus=None, center=None, zoom=6.08, vmax=None, uni=False):
    """values : nom → effectif. Dégradé indigo (échelle logarithmique), rouge si 0, gris hors sélection ; contours des régions en gris foncé.
    uni : fond neutre, sans dégradé ni rouge, pour ne faire ressortir que les points.
    Le zoom 6.08 montre tout le pays dès 500 px de haut."""
    regions = load_geo("contours_regions")
    fid = f"properties.{prop}"
    pos = [k for k, v in values.items() if v > 0]
    nul = [k for k, v in values.items() if v == 0]
    out = [k for k in geo_names(geo, prop) if k not in values]
    fig = go.Figure()

    def flat(names, color, name, legend=False, opacity=.85, **kw):
        fig.add_trace(go.Choroplethmap(geojson=geo, featureidkey=fid, locations=names, z=[1] * len(names), colorscale=[[0, color], [1, color]],
                                       showscale=False, name=name, showlegend=legend, marker=dict(line=dict(color="#fff", width=1), opacity=opacity), **kw))

    if uni:
        pos, nul = [], []
        flat(list(values), INDIGO[1], "Préfectures", hovertext=[hover[k] for k in values], hovertemplate="%{hovertext}<extra></extra>")
    if out:
        flat(out, "#F1F5F9", "Hors sélection", hoverinfo="skip")
    if pos:
        top = max(vmax or max(values.values()), 2)
        t = [v for v in (1, 3, 10, 30, 100) if v <= top]
        fig.add_trace(go.Choroplethmap(
            geojson=geo, featureidkey=fid, locations=pos, z=[float(np.log10(values[k])) for k in pos], zmin=0, zmax=float(np.log10(top)),
            colorscale=[[i / 6, c] for i, c in enumerate(INDIGO[1:8])], hovertext=[hover[k] for k in pos], hovertemplate="%{hovertext}<extra></extra>",
            showlegend=False, marker=dict(line=dict(color="#fff", width=.8), opacity=.7 if fond else .95),
            colorbar=dict(orientation="h", x=.01, xanchor="left", y=.02, yanchor="bottom", len=.34, thickness=9, outlinewidth=0, xpad=8, ypad=6,
                          bgcolor="rgba(255,255,255,.88)", tickvals=[float(np.log10(v)) for v in t], ticktext=[str(v) for v in t],
                          tickfont=dict(size=10, color=INK2), title=dict(text=title, side="top", font=dict(size=11, color=INK2)))))
    if nul:
        flat(nul, ALERT, none_label, legend=True, hovertext=[hover[k] for k in nul], hovertemplate="%{hovertext}<extra></extra>")
    rn = geo_names(regions, "region")
    fig.add_trace(go.Choroplethmap(geojson=regions, featureidkey="properties.region", locations=rn, z=[0] * len(rn), showscale=False, hoverinfo="skip",
                                   colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], marker=dict(line=dict(color="#4A4040", width=1.6)), showlegend=False))
    if focus:
        fig.add_trace(go.Choroplethmap(geojson=geo, featureidkey=fid, locations=[focus], z=[0], showscale=False, hoverinfo="skip", showlegend=False,
                                       colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], marker=dict(line=dict(color=INK, width=3))))
    style_fig(fig, legend=True, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_layout(map=dict(style="carto-positron" if fond else "white-bg", center=center or dict(lat=8.62, lon=.95), zoom=zoom),
                      legend=dict(orientation="v", yanchor="top", y=.99, xanchor="right", x=.99, bgcolor="rgba(255,255,255,.92)", bordercolor="#E2E8F0",
                                  borderwidth=1, itemsizing="constant", font=dict(size=12, color=INK)))
    return fig


def scale_color(v, vmin=0, vmax=100, reverse=False):
    """Rouge (faible) → orange → jaune → vert (élevé) ; reverse inverse le sens."""
    stops = [(0, (208, 16, 58)), (.35, (242, 140, 40)), (.65, (230, 180, 0)), (1, (11, 107, 69))]
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return GREY
    t = min(max((v - vmin) / (vmax - vmin), 0), 1)
    if reverse:
        t = 1 - t
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return "#%02x%02x%02x" % tuple(int(a + (b - a) * f) for a, b in zip(c0, c1))
    return "#0b6b45"


def top_table(rows, headers, score_idx, colors):
    """rows : listes de cellules (HTML autorisé) ; la cellule score_idx est colorée avec colors[i]."""
    th = "".join(f"<th>{h}</th>" for h in headers)
    body = ""
    for r, col in zip(rows, colors):
        tds = "".join(f'<td class="score" style="background:{col}">{c}</td>' if i == score_idx else f"<td>{c}</td>"
                      for i, c in enumerate(r))
        body += f"<tr>{tds}</tr>"
    st.markdown(f'<table class="top"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>', unsafe_allow_html=True)


CONFIG = {"displayModeBar": False, "scrollZoom": True}
