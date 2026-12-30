"""Tableau de bord fusionné – Universités publiques de l'État et formation technique (objectifs O1 à O5)."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import ETATS, REGION_ORDER, fr, load_budget, load_es, load_formation_technique, load_universites, load_wb, taux
from ui import (CONFIG, GREEN, GREY, INDIGO, INK, MUTED, ORANGE, PARTS, YELLOW, auto_advance, auto_timer, bargap, cat_axis, choropleth, columns,
                donuts, duos, footer, geo_center, geo_names, head, header_bar, header_text, inject_css, kpi_card, load_geo, new_click, ptitle,
                reset_button, splash, style_fig, top_table)

TITRE = "Enseignement supérieur et formation technique au Togo"
st.set_page_config(page_title=TITRE, page_icon=str(Path(__file__).parent / "assets" / "embleme_togo.png"), layout="wide",
                   initial_sidebar_state="collapsed")
inject_css()
splash(TITRE)
THEMES_FT = ["Offre", "Bâti"]                       # formation technique : suivent les filtres
THEMES = THEMES_FT + ["Étudiants", "Budget"]   # données nationales
auto_advance("theme", THEMES)
ft = load_formation_technique()
N_NAT = len(ft)
es, b, univ, wb = load_es(), load_budget(), load_universites(), load_wb()

# Seuil d'alerte du ratio étudiants par enseignant : maximum de la norme UNESCO
SEUIL_RATIO = 30     # étudiants par enseignant (universités publiques) : alerte au-dessus
# Norme UNESCO pour l'Afrique, telle que citée par le Conseil présidentiel sur l'avenir de l'enseignement supérieur au Togo (edusup.gouv.tg)
NORME_UNESCO = f"Norme UNESCO pour l'Afrique : 15 à 18 étudiants par enseignant (optimal), {SEUIL_RATIO} au maximum (citée par le Conseil présidentiel sur l'enseignement supérieur, Togo)."

# Universités publiques : repère de la carte au centre de la ville (la source donne la ville, pas l'adresse)
VILLES_XY = {"LOMÉ": (6.1375, 1.2123), "KARA": (9.5511, 1.1861)}
ETATS_CONNUS = ETATS[:2]     # « Non précisé » n'apparaît ni sur la carte (filtre, légende, points) ni dans le graphique des états
ETAT_COL = dict(zip(ETATS, (GREEN, ORANGE, GREY)))


# ------------------------------------------------------------------ Filtre par clic sur le graphique des régions
def click_key(i):  # clé propre à chaque graphique et à chaque état : la sélection repart à zéro quand le graphique change
    ss = st.session_state
    return f"bar{i}_{ss.get('theme')}_{ss.get('f_reg', 'Toutes')}_{ss.setdefault('_reset_n', 0)}"


clicked = new_click([click_key(1), click_key(2)])
if clicked in REGION_ORDER:
    st.session_state["f_reg"], st.session_state["f_pref"] = clicked, "Toutes"
elif clicked in set(ft.prefecture_nom_bdd):
    st.session_state["f_pref"] = clicked

# ------------------------------------------------------------------ Indicateurs nationaux (bandeau + Détails)
reg_nat = ft.region_nom_bdd.value_counts().reindex(REGION_ORDER)


def last(x):
    x = x.dropna()
    return x.iloc[-1] if len(x) else np.nan


def annees(*series):
    """Année de la dernière valeur connue de chaque série (celle qui est affichée)."""
    return " et ".join(str(a) for a in sorted({int(s.last_valid_index()) for s in series}))


E, E_pub = last(es.effectifs), last(es.effectifs_pub)      # E_pub : [dérivé] étudiants × part des universités publiques
part_pub = E_pub / E * 100
ratio, insc = last(es.ratio_ee), last(es.tx_insc_bac)
fem, pct_st, filles_st, tbs = last(es.femmes_pct), last(es.pct_st), last(es.pct_filles_st), last(wb.tbs)
bb = b.dropna(subset=["ES_exec", "EDU_exec", "NAT_exec"]).iloc[-1]
es_in_edu, edu_in_nat, es_in_nat = bb.ES_exec / bb.EDU_exec * 100, bb.EDU_exec / bb.NAT_exec * 100, bb.ES_exec / bb.NAT_exec * 100
tx_exec = {"Supérieur": (b.ES_exec / b.ES_vote).mean() * 100, "Éducation": (b.EDU_exec / b.EDU_vote).mean() * 100,
           "Budget national": (b.NAT_exec / b.NAT_vote).mean() * 100}
# Années des données, affichées dans les infobulles
AN_SUP = int(univ.annee.max())
AN_EXEC = f"{int(b.index.min())} à {int(b.index.max())}"
AN_FT = (f"Données : recensement national, année de collecte non publiée par la source "
         f"(établissements créés jusqu'en {int(ft.annee_creation.max())}).")
n_etat = ft.etat.value_counts().reindex(ETATS).fillna(0).astype(int)


@st.dialog("Détails", width="large")
def details():
    """Uniquement des informations visibles sur la page (KPI, tableau, graphiques, carte)."""
    wc = ft[ft.sanit_renseigne].groupby("region_nom_bdd").wc.mean().mul(100)
    sp = ft[ft.sport_renseigne].groupby("region_nom_bdd").sport.mean().mul(100)
    ecart = lambda s: f"de **{fr(s.min(), 0, ' %')}** ({s.idxmin()}) à **{fr(s.max(), 0, ' %')}** ({s.idxmax()})"
    st.markdown(f"""<div class="kf">

**Enseignement supérieur** (tout le Togo)
- **{fr(E)}** étudiants, public et privé, dont **{fr(E_pub)}** dans les universités publiques, soit **{fr(part_pub, 1, ' %')}**.
- **{int(univ.Public.sum())}** universités publiques, à Lomé et à Kara, et **{int(univ.Superieur.sum())}** autres établissements d'enseignement supérieur.
- **{fr(ratio)}** étudiants par enseignant dans les universités publiques.
- **{fr(fem, 1, ' %')}** de femmes parmi les étudiants ; **{fr(pct_st, 1, ' %')}** des étudiants en sciences et technologies (S&T), dont **{fr(filles_st, 1, ' %')}** de filles.
- **{fr(insc, 1, ' %')}** des bacheliers inscrits aussitôt dans une université publique ; taux brut de scolarisation dans le supérieur : **{fr(tbs, 1, ' %')}**.

**Formation technique** (tout le Togo)
- **{fr(N_NAT)}** établissements recensés, dont **{int(reg_nat.max())}** dans la région {reg_nat.idxmax()} (**{fr(reg_nat.max() / N_NAT * 100, 0, ' %')}**) et **{int(reg_nat.min())}** dans la région {reg_nat.idxmin()} (**{fr(reg_nat.min() / N_NAT * 100, 0, ' %')}**).
- **{n_etat.iloc[0]}** en service, **{n_etat.iloc[1]}** pas en service, **{n_etat.iloc[2]}** à l'état non précisé.
- Équipements selon la région : WC {ecart(wc)}, terrain de sport {ecart(sp)}.

**Budget** (tout le Togo)
- L'éducation représente **{fr(edu_in_nat, 1, ' %')}** du budget national ; le supérieur, **{fr(es_in_edu, 1, ' %')}** du budget de l'éducation et **{fr(es_in_nat, 1, ' %')}** du budget national.
- Part du budget voté réellement dépensée : **{fr(tx_exec['Supérieur'], 0, ' %')}** pour le supérieur, **{fr(tx_exec['Éducation'], 0, ' %')}** pour l'éducation, **{fr(tx_exec['Budget national'], 0, ' %')}** pour le budget national.
</div>""", unsafe_allow_html=True)
    st.markdown("**Les indicateurs de la page**")
    st.markdown("""
| Où | Indicateur | Calcul | Portée |
|---|---|---|---|
| KPI | Étudiants au Togo | Nombre total d'étudiants du supérieur, public et privé | National |
| KPI | Étudiants dans les universités publiques | Étudiants du supérieur × part des universités publiques (nombres d'étudiants pour 100 000 habitants) | National |
| KPI | Étudiants par enseignant | Étudiants ÷ enseignants, universités publiques | National |
| KPI, tableau | Universités publiques | Nombre d'universités publiques de l'État | Suit les filtres |
| Tableau | Établissements d'enseignement supérieur | Universités privées, écoles et instituts, publics ou privés (hors universités publiques) | Suit la région |
| KPI, tableau, Offre | Établissements techniques | Nombre d'établissements recensés | Suit les filtres |
| Bâti | Équipements | Établissements avec WC, ou avec terrain de sport ÷ établissements dont l'information est connue | Suit la région |
| Bâti, carte | État des établissements | En service : construit et utilisé. Pas en service : en construction, inachevé ou fermé. Graphique : ÷ établissements dont l'état est connu | Suit la région |
| Étudiants | Profil des étudiants | Part de chaque groupe ÷ ensemble des étudiants concernés | National |
| Étudiants | Accès à l'université | Bacheliers inscrits aussitôt dans une université publique ; taux brut de scolarisation dans le supérieur (Banque mondiale) | National |
| Budget | Part dans les budgets | Budget exécuté du supérieur (ou de l'éducation) ÷ budget exécuté de l'ensemble × 100 | National |
| Budget | Budget réellement dépensé | Budget exécuté ÷ budget voté × 100 (moyenne) | National |
""")
    st.markdown("**KPI en rouge**")
    st.caption(f"La valeur et l'icône d'une carte passent en rouge si : il y a plus de {SEUIL_RATIO} étudiants par enseignant (maximum de la norme UNESCO pour l'Afrique) ; le territoire choisi n'a pas d'université publique.")
    st.markdown("**Bien lire la page**")
    st.caption("Chaque indicateur affiche sa valeur la plus récente. Le filtre « état » de la carte n'agit que sur la carte, qui ne montre alors que les établissements dans cet état. "
               "Les ronds jaunes situent les universités publiques au centre de leur ville. Dans le thème « Étudiants », les parts de femmes et de filières "
               "S&T portent sur tous les étudiants du pays : la source ne les donne pas pour les seules universités publiques.")


def reset():
    st.session_state.update(f_reg="Toutes", f_pref="Toutes", f_etat="Tous", _reset_n=st.session_state["_reset_n"] + 1)


c_titre, c1, c2, c3 = header_bar(details)

# ------------------------------------------------------------------ Filtres (dans le bandeau)
st.session_state.setdefault("f_reg", "Toutes")
st.session_state.setdefault("f_pref", "Toutes")
c1.selectbox("Région", ["Toutes"] + REGION_ORDER, key="f_reg", label_visibility="collapsed",
             format_func=lambda x: "Toutes les régions" if x == "Toutes" else x)
prefs = sorted(ft[ft.region_nom_bdd == st.session_state.f_reg].prefecture_nom_bdd.unique()) if st.session_state.f_reg != "Toutes" \
    else sorted(ft.prefecture_nom_bdd.unique())
if st.session_state.f_pref not in prefs:
    st.session_state.f_pref = "Toutes"
c2.selectbox("Préfecture", ["Toutes"] + prefs, key="f_pref", label_visibility="collapsed",
             format_func=lambda x: "Toutes préfectures" if x == "Toutes" else x)
st.session_state.setdefault("f_etat", "Tous")
reset_button(c3, reset, st.session_state.f_etat != "Tous" or st.session_state.f_reg != "Toutes" or st.session_state.f_pref != "Toutes")

R, P = st.session_state.f_reg, st.session_state.f_pref
d = ft.copy()
if R != "Toutes":
    d = d[d.region_nom_bdd == R]
if P != "Toutes":
    d = d[d.prefecture_nom_bdd == P]
zone = P if P != "Toutes" else (R if R != "Toutes" else "Togo")
N = len(d)

header_text(c_titre, TITRE)

# Unité d'analyse des graphiques : régions du pays, ou préfectures de la région choisie (préfecture choisie mise en avant)
if R == "Toutes":
    UNIT, BASE, U_LBL, U_PL, ZB = "region_nom_bdd", ft, "région", "régions", "Togo"
    ORDER = REGION_ORDER                                   # du nord au sud
else:
    UNIT, BASE, U_LBL, U_PL, ZB = "prefecture_nom_bdd", ft[ft.region_nom_bdd == R], "préfecture", "préfectures", R
    ORDER = list(BASE[UNIT].value_counts().index)          # la plus dotée à gauche
HL = P if P != "Toutes" else None


def hl(colors, index):
    """Grise les barres non sélectionnées quand une préfecture est choisie."""
    colors = colors if isinstance(colors, list) else [colors] * len(index)
    return colors if HL is None else [c if u == HL else MUTED for c, u in zip(colors, index)]


def by_value(vals):
    """Dégradé indigo : plus la valeur est élevée, plus la barre est foncée."""
    v = pd.Series(list(vals), dtype=float)
    m = v.max() if v.notna().any() and v.max() > 0 else 1
    return [MUTED if pd.isna(x) else INDIGO[2 + min(int(x / m * 5), 4)] for x in v]


def qualite_par(df):
    g = df.groupby(UNIT)
    return pd.DataFrame({
        "WC": g.apply(lambda x: taux(x, "wc", "sanit_renseigne")),
        "Terrain de sport": g.apply(lambda x: taux(x, "sport", "sport_renseigne")),
    }).reindex(ORDER)


left, mid, right = st.columns([426.3, 651.3, 554.4])

# ================================================================== Colonne gauche
with left:
    us = univ if R == "Toutes" else univ[univ.region == R]                    # villes de la région
    up = us if P == "Toutes" else us[us.prefecture == P]
    n_up = int(up.Public.sum())
    nat = "" if zone == "Togo" else " (Togo)"                                # ces données n'existent qu'au niveau national
    de_zb = "du Togo" if ZB == "Togo" else f"de la région {ZB}"
    with st.container(key="panel_kpi"):
        st.markdown(
            kpi_card(fr(E), "étudiants au Togo (public et privé)",
                     "Ensemble des étudiants de l'enseignement supérieur, public et privé. Donnée nationale. Année : " + annees(es.effectifs) + ".", "users")
            + kpi_card(fr(E_pub), "étudiants dans les universités publiques" + nat,
                       f"Étudiants des universités publiques de l'État, soit {fr(part_pub, 0, ' %')} des étudiants du pays. Donnée nationale. Année : {annees(es.effectifs_pub)}.", "users")
            + kpi_card(fr(ratio), "étudiants par enseignant (public" + (")" if zone == "Togo" else ", Togo)"), "Nombre d'étudiants pour un enseignant dans les universités publiques. Donnée nationale. Année : " + annees(es.ratio_ee) + ".",
                       "teacher", danger=f"le maximum de {SEUIL_RATIO} étudiants par enseignant est dépassé." if ratio > SEUIL_RATIO else None, intro=NORME_UNESCO)
            + kpi_card(fr(n_up), "universités publiques" if n_up > 1 else "université publique",
                       f"Universités publiques de l'État ({zone}). Année : {AN_SUP}.", "school", danger=None if n_up else "aucune université publique dans ce territoire.")
            + kpi_card(fr(N), "établissements techniques recensés" if N > 1 else "établissement technique recensé",
                       "Établissements de formation technique et professionnelle géolocalisés lors du recensement. " + AN_FT, "build"),
            unsafe_allow_html=True)
    with st.container(key="panel_top"):
        # En-tête complet sur grand écran, abrégé sinon
        ES_COL = ('<span class="long">Établissement<br>d\'enseignement supérieur</span><span class="court">Étab. du<br>supérieur</span>')
        # Une ligne par région, ou par préfecture de la région choisie : universités publiques, autres établissements du supérieur, formation technique
        cle = "region" if R == "Toutes" else "prefecture"
        tb = us.groupby(cle)[["Public", "Superieur"]].sum().join(BASE[UNIT].value_counts().rename("Tech"), how="outer").fillna(0).astype(int)
        tb["Total"] = tb.sum(axis=1)
        tb = tb[tb.Total > 0].sort_values("Total", ascending=False, kind="stable")
        total = tb.sum()
        if len(tb) > 8:  # au plus 7 préfectures (dont celle choisie), les autres sont regroupées
            garde = list(tb.index[:7])
            if HL and HL not in garde:
                garde[-1] = HL
            reste = tb.drop(garde)
            tb = pd.concat([tb.loc[garde], reste.sum().to_frame(f"{len(reste)} autres").T])
        rows = [[("▶ " if n == HL else "") + n, *map(int, v)] for n, v in zip(tb.index, tb.values)] + [[f"<b>{x}</b>" for x in ("Total", *total)]]
        st.markdown("<style>.st-key-panel_top .top th{padding:3px 3px 3px 4px;font-size:11px} "
                    ".st-key-panel_top .top td.score{width:40px} .top .court{display:none} @media (max-width:1700px){.top .long{display:none} .top .court{display:inline}}</style>", unsafe_allow_html=True)
        ptitle(f"Établissements par {U_LBL}", "Établissement d'enseignement supérieur : universités privées, écoles et instituts, publics ou privés. "
               "Les universités publiques sont comptées à part. Choisissez une région pour voir le détail par préfecture. "
               f"Universités et enseignement supérieur : année {AN_SUP}. Formation technique : {AN_FT[10:]}")
        mx = np.log10(max(tb.Total.max(), 2))
        top_table(rows, ["Région" if R == "Toutes" else "Préfecture", "Université<br>publique", ES_COL, "Formation<br>technique", "Total"], 4,
                  [INDIGO[5 + min(int(np.log10(v) / mx * 4), 3)] for v in tb.Total] + [INK])

# ================================================================== Colonne centrale
with mid:
    th = st.session_state.get("theme") or THEMES[0]
    if th == "Offre":
        # Établissements par territoire
        rn = BASE[UNIT].value_counts().reindex(ORDER).fillna(0)
        t1, i1 = f"Étab. techniques par {U_LBL}", f"{ZB} : {len(BASE)} établissements. Cliquez une barre pour filtrer. {AN_FT}"
        f1 = columns(ORDER, rn.values, hl(by_value(rn.values), ORDER), suffix="")
        f1.update_traces(text=[f"{int(v)}" for v in rn.values])
        cat_axis(f1, ORDER, HL)
        # Part de chaque territoire dans l'offre
        pc = BASE.prefecture_nom_bdd.value_counts()
        top5 = pc.iloc[:5]
        t2 = f"Part de chaque {U_LBL} dans l'offre (%)"
        i2 = f"Les {len(top5)} préfectures les mieux dotées réunissent {top5.sum() / len(BASE) * 100:.0f} % de l'offre {de_zb}." if len(pc) > 5 else \
            f"Répartition des établissements {de_zb}."
        i2 += " " + AN_FT
        if R == "Toutes":
            parts = [(r, int(rn[r]), col) for r, col in zip(ORDER, PARTS)]
        else:  # 5 parts au plus, dont la préfecture choisie ; les autres sont regroupées
            keep = list(rn.index) if len(rn) <= 5 else list(rn.index[:5])
            if HL and HL not in keep:
                keep[-1] = HL
            parts = [(u, int(rn[u]), col) for u, col in zip(keep, reversed(PARTS))]
            if len(rn) > len(keep):
                parts.append((f"{len(rn) - len(keep)} autre{'s' if len(rn) - len(keep) > 1 else ''}", int(rn.sum() - rn[keep].sum()), "#94A3B8"))
        f2 = donuts([(f"<b>{len(BASE)}</b><br>établissements", parts)], focus=HL)
    elif th == "Bâti":
        # Équipements par territoire
        q = qualite_par(BASE)
        t1 = f"Équipements par {U_LBL} (%)"
        i1 = "Part des établissements dont l'information est connue. Cliquez une barre pour filtrer. " + AN_FT
        f1 = go.Figure()
        for c, col in zip(q.columns, (INDIGO[7], INDIGO[3])):
            f1.add_bar(x=ORDER, y=q[c], name=c, marker=dict(color=col, opacity=[1 if HL in (None, u) else .3 for u in ORDER]), cliponaxis=False,
                       constraintext="none", text=["" if pd.isna(v) or len(ORDER) > 7 else f"{v:.0f}" for v in q[c]], textposition="outside",
                       textfont=dict(size=11), selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
                       hovertemplate="<b>%{x}</b><br>" + c + " : %{y:.0f} %<extra></extra>")
        style_fig(f1, legend=True, yaxis=True)
        f1.update_layout(barmode="group", bargap=bargap(len(ORDER), 84), bargroupgap=.06)
        f1.update_yaxes(range=[0, 108], dtick=25, ticksuffix=" %")
        cat_axis(f1, ORDER, HL)
        # État des établissements par territoire (mêmes états et couleurs que la carte), en part des établissements dont l'état est connu
        ct = pd.crosstab(BASE[UNIT], BASE.etat).reindex(index=ORDER, columns=ETATS_CONNUS).fillna(0).astype(int)
        pct = ct.div(ct.sum(axis=1).replace(0, np.nan), axis=0) * 100       # aucun état connu : pas de barre
        t2 = f"État des établissements par {U_LBL} (%)"
        i2 = "Part des établissements dont l'état est connu. En service : construit et utilisé. Pas en service : en construction, inachevé ou fermé. Survolez une barre pour voir les nombres. " + AN_FT
        f2 = go.Figure()
        for e in ETATS_CONNUS:
            f2.add_bar(x=ORDER, y=pct[e], name=e, customdata=ct[e], marker=dict(color=ETAT_COL[e], line=dict(color="#fff", width=1), opacity=[1 if HL in (None, u) else .3 for u in ORDER]),
                       text=[f"{v:.0f}" if v >= 8 else "" for v in pct[e]], textposition="inside", insidetextanchor="middle", textangle=0,
                       textfont=dict(size=11, color=INK if e == ETATS[1] else "#fff"), constraintext="none",
                       selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
                       hovertemplate="<b>%{x}</b><br>" + e + " : %{customdata} (%{y:.0f} %)<extra></extra>")
        style_fig(f2, legend=True, yaxis=True)
        f2.update_layout(barmode="stack", bargap=bargap(len(ORDER), 56))
        f2.update_yaxes(range=[0, 100], dtick=25, ticksuffix=" %")
        cat_axis(f2, ORDER, HL)
    elif th == "Étudiants":
        t1 = "Profil des étudiants (%)"
        i1 = ("Tous les étudiants du pays. Au centre : le nombre d'étudiants concernés. Pour filles et garçons, le total est celui des étudiants en sciences "
              "et technologies (S&T), obtenu en appliquant la part des S&T au nombre d'étudiants. Données nationales. "
              f"Année : {annees(es.effectifs_pub, es.femmes_pct, es.pct_st, es.pct_filles_st)}.")
        f1 = duos([(fr(E), "Univ. publiques", part_pub, "Hors univ. publiques"), (fr(E), "Femmes", fem, "Hommes"),
                   (fr(E), "Filières S&T", pct_st, "Autres filières"), (fr(E * pct_st / 100), "Filles en S&T", filles_st, "Garçons en S&T")])
        t2, i2 = "Accès à l'université (%)", (
            f"Bacheliers inscrits aussitôt dans une université publique : année {annees(es.tx_insc_bac)}. "
            f"Taux brut de scolarisation dans le supérieur, public et privé (Banque mondiale) : année {annees(wb.tbs)}. Données nationales.")
        f2 = columns(["Bacheliers inscrits aussitôt<br>dans une université publique", "Taux brut de scolarisation<br>dans le supérieur"], [insc, tbs],
                     [INDIGO[6], INDIGO[3]], fmt="{:.1f}")
    else:
        t1, i1 = "Part dans les budgets (%)", f"Au centre : le budget total exécuté, en milliards de FCFA. Données nationales. Année : {int(bb.name)}."
        bn, be = fr(bb.NAT_exec / 1000, 1), fr(bb.EDU_exec / 1000, 1)   # publié en millions
        f1 = duos([(bn, "Éducation", edu_in_nat, "Reste du budget national"), (be, "Supérieur", es_in_edu, "Reste du budget éducation"),
                   (bn, "Supérieur", es_in_nat, "Reste du budget national")], "Mds FCFA", 17)
        t2, i2 = "Budget réellement dépensé (%)", f"Taux d'exécution moyen : budget exécuté ÷ budget voté. Données nationales. Années : {AN_EXEC}."
        f2 = columns(list(tx_exec), list(tx_exec.values()), [INDIGO[6], INDIGO[4], INDIGO[2]])
    with st.container(key="panel_dyn"):
        with head("dyn"):
            ptitle(t1, i1)
            st.segmented_control("Thème", THEMES, label_visibility="collapsed", key="theme", width="content", required=True)
        if th in THEMES_FT:
            st.plotly_chart(f1, height="stretch", config=CONFIG, key=click_key(1), on_select="rerun", selection_mode="points")
        else:
            st.plotly_chart(f1, height="stretch", config=CONFIG, key=f"f1_{th}")
    with st.container(key="panel_reg"):
        with head("reg"):
            ptitle(t2, i2)
        if th != "Bâti":
            st.plotly_chart(f2, height="stretch", config=CONFIG, key=f"ft_cercle_{th}")
        else:
            st.plotly_chart(f2, height="stretch", config=CONFIG, key=click_key(2), on_select="rerun", selection_mode="points")

# ================================================================== Colonne droite : carte
with right:
    n_np = int((d.etat == ETATS[2]).sum())
    with st.container(key="panel_map"):
        with head("map"):
            ptitle("Carte", "Choisissez un état dans la liste, ou cliquez-le dans la légende (un second clic réaffiche tout) : la carte ne montre plus que ces établissements. "
                   "Tous les états : plus la préfecture est foncée, plus elle compte d'établissements techniques ; en rouge, aucun. "
                   "Points : établissements techniques, à leur position GPS. Ronds jaunes : universités publiques, placées au centre de leur ville. "
                   + (f"{n_np} établissement{'s' if n_np > 1 else ''} à l'état inconnu : compté{'s' if n_np > 1 else ''} dans la couleur, sans point. " if n_np else "")
                   + f"Universités : année {AN_SUP}. Établissements techniques : {AN_FT[10:]}")
            etat = st.selectbox("État des établissements", ["Tous"] + ETATS_CONNUS, key="f_etat", label_visibility="collapsed", width=150,
                                format_func=lambda x: "Tous les états" if x == "Tous" else x)
            st.session_state.setdefault("points", True)
            points = st.checkbox("Points", key="points")
            fond = st.checkbox("Fond de plan", key="fond")
        geo = load_geo("contours_prefectures")
        reg_of = {f["properties"]["prefecture"]: f["properties"]["region"] for f in geo["features"]}
        seul = etat != "Tous"                                                  # un état choisi : la carte ne montre que ces établissements
        fe = ft if etat == "Tous" else ft[ft.etat == etat]                    # le filtre d'état n'agit que sur la carte
        cnt = fe.prefecture_nom_bdd.value_counts()
        vals = {p: int(cnt.get(p, 0)) for p in geo_names(geo, "prefecture", None if R == "Toutes" else R)}
        serv = ft[ft.etat == ETATS[0]].prefecture_nom_bdd.value_counts()
        tot = ft.prefecture_nom_bdd.value_counts()
        hov = {p: f"<b>{p}</b> ({reg_of[p]})<br>" + (f"{int(tot[p])} établissement{'s' if tot[p] > 1 else ''} technique{'s' if tot[p] > 1 else ''}, dont {int(serv.get(p, 0))} en service"
                                                     if p in tot else "Aucun établissement technique recensé") for p in vals}
        if seul:
            hov = {p: f"<b>{p}</b> ({reg_of[p]})<br>{etat} : {v} sur {int(tot.get(p, 0))}" for p, v in vals.items()}
        if R == "Toutes":
            center, zoom = None, 6.08
        else:
            center, zoom = geo_center(load_geo("contours_regions"), "region", R), 7.2
        fig = choropleth(geo, "prefecture", vals, hov, "Étab. techniques", "Aucun établissement", fond=fond, focus=HL, center=center, zoom=zoom, vmax=int(tot.max()), uni=seul)
        if points or seul:
            for e in ETATS_CONNUS if etat == "Tous" else [etat]:
                de = d[d.etat == e]
                if len(de):
                    fig.add_trace(go.Scattermap(lat=de.lat, lon=de.lon, mode="markers", name=f"{e} : <b>{len(de)}</b>", marker=dict(size=9 if seul else 7, color=ETAT_COL[e], opacity=.95),
                                                customdata=de[["etab_nom", "prefecture_nom_bdd", "commune_nom_bdd", "localite", "etat"]],
                                                hovertemplate="<b>%{customdata[0]}</b><br>Préfecture : %{customdata[1]}<br>Commune : %{customdata[2]}<br>"
                                                              "Localité : %{customdata[3]}<br>État : %{customdata[4]}<extra></extra>"))
        # Universités publiques : contour foncé puis rond jaune, une seule entrée de légende pour toutes les villes
        pubs = up[up.Public > 0]
        if len(pubs) and not seul:
            lat, lon = zip(*(VILLES_XY[v] for v in pubs.villes))
            for size, col, leg in ((20, INK, False), (15, YELLOW, True)):
                fig.add_trace(go.Scattermap(lat=lat, lon=lon, mode="markers", marker=dict(size=size, color=col, opacity=1), showlegend=leg, legendgroup="univ",
                                            name="Université publique", customdata=pubs.villes.str.title(),
                                            hovertemplate="<b>Université publique</b><br>%{customdata}<extra></extra>"))
        fig.update_layout(legend=dict(itemclick="toggleothers", itemdoubleclick=False))   # un clic isole, un second réaffiche tout
        st.plotly_chart(fig, height="stretch", config=CONFIG, key="map_ft")

footer(TITRE, "Décembre 2026")
auto_timer()
