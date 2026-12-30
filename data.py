"""Chargement et préparation des données – mêmes règles que le notebook
`Adequation_Formation_Emploi_Togo.ipynb` (aucune valeur inventée ; dérivés signalés).
Les fichiers sont dans le dossier `data/` du projet (voir README pour leur nom d'origine)."""
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
from lxml import etree

DATA = Path(__file__).resolve().parent / "data"  # données embarquées dans le projet
REGION_ORDER = ["Savanes", "Kara", "Centrale", "Plateaux", "Maritime"]  # nord → sud
NR = {"Nsp", "N/a", "Ne sait pas", "nsp", "n/a"}


def _nr(v):
    return "Non renseigné" if (pd.isna(v) or str(v).strip() in NR) else str(v).strip()


def _as_set(v):
    if pd.isna(v) or str(v).strip() in NR:
        return None
    return {s.strip().strip('"').lower() for s in str(v).strip("{}").split(",") if s.strip()}


def _foncier(v):
    v = _nr(v)
    if v == "Non renseigné":
        return v
    l = v.lower()
    if l.startswith("domaine public") or l.startswith("domaine prive") or l.startswith("foncier national"):
        return "Public"
    if l.startswith("prive"):
        return "Privé"
    return "Autre"


ETATS = ["En service", "Pas en service", "Non précisé"]


def _etat(s, en_service):
    """État du bâti : « construit et utilisé » = en service ; en construction, inachevé ou fermé = pas en service."""
    if en_service:
        return ETATS[0]
    return ETATS[1] if s and s & {"en construction", "inacheve", "ferme"} else ETATS[2]


# ---------------------------------------------------------------- Formation technique
@st.cache_data
def load_formation_technique() -> pd.DataFrame:
    ft = pd.read_csv(DATA / "formation_technique_etablissements.csv")
    xy = ft["geometry"].str.extract(r"POINT \(([-\d\.]+) ([-\d\.]+)\)").astype(float)
    ft["lon"], ft["lat"] = xy[0], xy[1]
    cat = ft["etablissement_categorie"].map(_nr).replace({
        "Formation profesionnelle autre": "Formation professionnelle (autre)",
        "Formation Professionnelle autre": "Formation professionnelle (autre)"})
    ft["categorie"] = cat
    ft["foncier"] = ft["terrain"].map(_foncier)
    st_ = ft["activite_statut"].map(_as_set)
    ft["statut_renseigne"] = st_.notna()
    ft["en_service"] = st_.map(lambda s: bool(s) and "construit et utilise" in s)
    ft["etat"] = [_etat(s, e) for s, e in zip(st_, ft["en_service"])]
    ft["localite"] = ft["nom_localite"].map(_nr)
    to = ft["toilette_type"].map(_as_set)
    ft["sanit_renseigne"] = to.notna()
    ft["wc"] = to.map(lambda s: bool(s) and "wcs" in s)
    ft["sport_renseigne"] = ft["terrain_sport"].isin(["Oui", "Non"])
    ft["sport"] = ft["terrain_sport"].eq("Oui")
    ft["annee_creation"] = pd.to_numeric(ft["etab_creation_date"], errors="coerce")
    ft["grand_lome"] = ft["prefecture_nom_bdd"].isin(["Golfe", "Agoè-Nyivé"])
    ft["diplome_identifie"] = ft["categorie"].isin(["CAP", "BTS", "Licence"])
    return ft


def taux(df, flag, mask):
    d = df[df[mask]]
    return d[flag].mean() * 100 if len(d) else np.nan


def qualite_par_region(ft: pd.DataFrame) -> pd.DataFrame:
    g = ft.groupby("region_nom_bdd")
    q = pd.DataFrame({
        "En service (%)": g.apply(lambda d: taux(d, "en_service", "statut_renseigne")),
        "WC (%)": g.apply(lambda d: taux(d, "wc", "sanit_renseigne")),
        "Terrain de sport (%)": g.apply(lambda d: taux(d, "sport", "sport_renseigne")),
        "Foncier public (%)": g.apply(lambda d: (d[d.foncier.isin(["Public", "Privé", "Autre"])].foncier == "Public").mean() * 100),
        "Diplôme identifié (%)": g["diplome_identifie"].mean() * 100,
    })
    return q.reindex(REGION_ORDER)


# ---------------------------------------------------------------- Enseignement supérieur
_SHORT = [("Dépenses annuelles", "dep_etud_fcfa"), ("Part du Budget alloué", "part_budget_ens"),
          ("Evolution des effectifs", "effectifs"), ("Proportion de femmes", "prop_femmes"),
          ("Proportion du Budget", "budget_es_pib"), ("universités publiques pour 100000", "etud_pub_100k"),
          ("pour 100000", "etud_100k"), ("ratio étudiant", "ratio_ee"), ("inscription immédiat", "tx_insc_bac"),
          ("Rapport de féminité", "rapport_fem"), ("filles dans les filières", "pct_filles_st"),
          ("étudiants dans les filières", "pct_st")]


def _short(lbl):
    for k, v in _SHORT:
        if k in lbl:
            return v
    raise KeyError(lbl)


@st.cache_data
def load_es() -> pd.DataFrame:
    es = pd.read_csv(DATA / "es_indicateurs_2014_2019.csv")
    es["code"] = es["indicateur"].map(_short)
    d = es.pivot_table(index="Date", columns="code", values="Value", aggfunc="first").sort_index()
    # Dérivés (identités exactes à partir des indicateurs publiés)
    d["part_public"] = d.etud_pub_100k / d.etud_100k
    d["effectifs_pub"] = d.effectifs * d.part_public
    d["effectifs_hors_pub"] = d.effectifs - d.effectifs_pub
    d["enseignants_pub"] = d.effectifs_pub / d.ratio_ee
    d["femmes_pct"] = d.prop_femmes.combine_first(d.rapport_fem)  # valeurs identiques sur 2015-2017
    return d


_BMAP = {"BUDGET DE L'ENSEIGNEMENT SUPÉRIEUR VOTÉ": "ES_vote", "BUDGET DE L'ENSEIGNEMENT SUPÉRIEUR EXÉCUTÉ": "ES_exec",
         "SUBVENTION DE L'ETAT ALLOUÉE AUX ÉTABLISSEMENTS PRIVÉS D'ENSEIGNEMENT SUPÉRIEUR": "subv_prive",
         "BUDGET DU SECTEUR DE L'ÉDUCATION VOTÉ": "EDU_vote", "BUDGET DU SECTEUR DE L'ÉDUCATION EXÉCUTÉ": "EDU_exec",
         "BUDGET NATIONAL VOTÉ": "NAT_vote", "BUDGET NATIONAL EXÉCUTÉ": "NAT_exec", "PRODUIT INTÉRIEUR BRUT (PIB)": "PIB"}


@st.cache_data
def load_budget() -> pd.DataFrame:
    b = pd.read_csv(DATA / "budgets_education_2013_2018.csv")
    b["code"] = b["libellés"].map(_BMAP)
    b = b.pivot_table(index="Date", columns="code", values="Value", aggfunc="first")
    b["tx_exec_ES"] = b.ES_exec / b.ES_vote * 100
    b["ES_dans_EDU"] = b.ES_exec / b.EDU_exec * 100
    return b


# Ville → (région, préfecture)
VILLES = {"DAPAONG": ("Savanes", "Tône"), "KARA": ("Kara", "Kozah"), "SOKODÉ": ("Centrale", "Tchaoudjo"), "ATAKPAMÉ": ("Plateaux", "Ogou"),
          "KPALIMÉ": ("Plateaux", "Kloto"), "LOMÉ": ("Maritime", "Golfe"), "TSÉVIÉ": ("Maritime", "Zio"), "AFANGNAN": ("Maritime", "Bas-Mono")}


@st.cache_data
def load_universites() -> pd.DataFrame:
    """Par ville : universités publiques, et autres établissements d'enseignement supérieur (universités privées, écoles et instituts publics ou privés).
    Seules les lignes de détail sont lues : les lignes et colonnes « Total » du fichier sont incohérentes."""
    rep = pd.read_csv(DATA / "es_etablissements_2018.csv")
    rep["villes"] = rep["villes"].str.strip()
    det = rep[(rep.villes != "TOTAL") & rep.type.isin(["Université", "Etablissement"])]
    pub = (det.type == "Université") & (det.statut == "Public")
    u = pd.DataFrame({"villes": det.villes, "Public": det.Value.where(pub, 0), "Superieur": det.Value.where(~pub, 0)}).groupby("villes").sum().astype(int).reset_index()
    u["annee"] = int(det.Date.max())
    u["region"] = u.villes.map(lambda v: VILLES[v][0])
    u["prefecture"] = u.villes.map(lambda v: VILLES[v][1])
    return u


def _wb_xml(path):
    ns = {"wb": "http://www.worldbank.org"}
    root = etree.parse(str(path)).getroot()
    return pd.Series({int(d.findtext("wb:date", namespaces=ns)): pd.to_numeric(d.findtext("wb:value", namespaces=ns))
                      for d in root.findall("wb:data", ns)}, dtype=float).sort_index()


def _wb_csv(path):
    d = pd.read_csv(path)
    return d.set_index("date")["value"].astype(float).sort_index()


@st.cache_data
def load_wb() -> pd.DataFrame:
    ch = _wb_xml(DATA / "bm_chomage_diplomes.xml").combine_first(_wb_csv(
        DATA / "bm_chomage_diplomes.csv"))
    tb = _wb_xml(DATA / "bm_tbs_superieur.xml")
    return pd.DataFrame({"chomage": ch, "tbs": tb}).dropna(how="all")


def fr(x, d=0, suffix=""):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n.d."
    return f"{x:,.{d}f}".replace(",", "\u202f").replace(".", ",") + suffix
