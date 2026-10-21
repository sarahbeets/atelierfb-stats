#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Préparation mensuelle à partir des exports Metricool (marque Atelier FB).

  requetes AAAA-MM
      Affiche la période et, pour chaque fichier attendu, la liste exacte des métriques
      à demander (dans cet ordre).

  preparer AAAA-MM --brut DOSSIER --sortie FICHIER.json
      Lit dans DOSSIER les réponses Metricool enregistrées telles quelles
      (un fichier par requête : instagram.json, facebook.json, ...), calcule les
      indicateurs du mois et écrit un mois prêt à compléter : chiffres, classements
      de publications, audience, hashtags et textes marqués « À RÉDIGER ».
      Si AFB_MOT_DE_PASSE est défini, affiche aussi la comparaison avec le mois précédent.
"""
import argparse
import calendar
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import VARIABLE, config  # noqa: E402

A_REDIGER = "À RÉDIGER"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre"]
ACCROCHES = {
    "instagram": "atelier.fb · le réseau principal",
    "facebook": "Atelier FB · le réseau de relais",
    "linkedin": "Atelier FB · la page entreprise",
    "pinterest": "atelierFBparis · le relais d'Instagram",
}


def periode(mois: str, fuseau: str):
    an, m = (int(x) for x in mois.split("-"))
    dernier = calendar.monthrange(an, m)[1]
    tz = ZoneInfo(fuseau)
    debut = datetime(an, m, 1, 0, 0, 0, tzinfo=tz)
    fin = datetime(an, m, dernier, 23, 59, 59, tzinfo=tz)
    return debut.isoformat(), fin.isoformat()


def mois_suivant(mois: str):
    an, m = (int(x) for x in mois.split("-"))
    return MOIS[m % 12]


def num(x):
    if x is None or x == "":
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def charger(dossier: Path, nom: str, metriques):
    f = dossier / (nom + ".json")
    if not f.exists():
        return None
    brut = json.loads(f.read_text(encoding="utf-8"))
    lignes = brut.get("rows", brut) if isinstance(brut, dict) else brut
    for ligne in lignes:
        if len(ligne) > len(metriques) + 1:
            sys.exit("%s : une ligne compte %d valeurs pour %d métriques demandées." % (f.name, len(ligne), len(metriques)))
    return lignes


def evolution(lignes, metriques):
    """Lignes quotidiennes [m1, m2, ..., AAAAMMJJ]. Renvoie les accès somme et dernière valeur."""
    lignes = sorted(lignes, key=lambda l: str(l[-1]))
    col = {m: i for i, m in enumerate(metriques)}

    def somme(m):
        vals = [num(l[col[m]]) for l in lignes]
        vals = [v for v in vals if v is not None]
        return sum(vals) if vals else None

    def derniere(m):
        for l in reversed(lignes):
            v = num(l[col[m]])
            if v is not None:
                return v
        return None
    return somme, derniere


def entier(v):
    return None if v is None else int(round(v))


def arrondi(v, d=2):
    return None if v is None else round(v, d)


def propre(d):
    return {a: b for a, b in d.items() if b is not None}


def titre_par_defaut(texte, limite=70):
    premiere = ""
    for ligne in (texte or "").strip().split("\n"):
        ligne = ligne.strip()
        if ligne:
            premiere = ligne
            break
    return premiere if len(premiere) <= limite else premiere[:limite - 1].rstrip() + "…"


def date_iso(v):
    v = str(v)
    return "%s-%s-%s" % (v[0:4], v[4:6], v[6:8]) if len(v) >= 8 and v[:8].isdigit() else v


# ---------------------------------------------------------------- indicateurs

def kpis_instagram(lignes, met):
    s, d = evolution(lignes, met)
    k = {
        "followers": entier(d("IGEV01")), "followersGained": entier(s("IGEV43")), "followersLost": entier(s("IGEV44")),
        "accountsEngaged": entier(s("IGEV42")),
        "posts": entier(s("IGEV04")), "reels": entier(s("IGEV22")), "stories": entier(s("IGEV16")),
        "views": entier(s("IGEV05")), "reachTotal": entier(s("IGEV06")),
        "storyImpressions": entier(s("IGEV17")), "avgReachPerStory": arrondi(d("IGEV20"), 1),
        "avgReachPerPost": arrondi(d("IGEV19"), 0), "reelsViews": entier(s("IGEV23")),
        "engagement": arrondi(d("IGEV21"), 2), "interactions": entier(s("IGEV09")),
        "likes": entier(s("IGEV13")), "comments": entier(s("IGEV14")), "saves": entier(s("IGEV15")),
        "shares": entier(s("IGEV40")),
    }
    if k.get("reels"):
        k["reelsAvgReach"] = arrondi(d("IGEV30"), 0)
        k["reelsEngagement"] = arrondi(d("IGEV31"), 2)
        k["reelsInteractions"] = entier(s("IGEV25"))
    else:
        k.pop("reelsViews", None)
    return propre(k)


def kpis_facebook(lignes, met):
    s, d = evolution(lignes, met)
    k = {
        "followers": entier(d("FBEV17")), "followersGained": entier(s("FBEV47")), "followersLost": entier(s("FBEV48")),
        "posts": entier(s("FBEV04")), "reels": entier(s("FBEV21")), "stories": entier(s("FBEV35")),
        "views": entier(s("FBEV49")), "pageVisits": entier(s("FBEV03")),
        "avgReachPerPost": arrondi(d("FBEV18"), 2), "engagement": arrondi(d("FBEV19"), 2),
        "interactions": entier(s("FBEV34")), "clicks": entier(s("FBEV16")), "reactions": entier(s("FBEV13")),
        "comments": entier(s("FBEV14")), "shares": entier(s("FBEV15")),
    }
    if k.get("reels"):
        k["reelsViews"] = entier(s("FBEV22"))
        k["reelsInteractions"] = entier(s("FBEV26"))
    return propre(k)


def kpis_linkedin(lignes, met, jours):
    s, d = evolution(lignes, met)
    k = {
        "followers": entier(d("LIEV01")), "posts": entier(s("LIEV04")), "impressions": entier(s("LIEV22")),
        "reactions": entier(s("LIEV21")), "clicks": entier(s("LIEV24")), "comments": entier(s("LIEV23")),
        "shares": entier(s("LIEV20")), "interactions": entier(s("LIEV28")), "pageViews": entier(s("LIEV31")),
    }
    uniques = s("LIEV30")
    if uniques is not None and jours:
        k["uniqueVisitors"] = round(uniques / jours, 2)
    if k.get("impressions") and k.get("interactions") is not None:
        k["engagement"] = round(k["interactions"] / k["impressions"] * 100, 2)
    k = propre(k)
    payes = s("LIEV02")
    if payes:
        k["paidFollowers"] = entier(payes)
    else:
        k["paidFollowers"] = {"v": 0, "sub": "100 % organique", "subTone": "good"}
    return k


def kpis_pinterest(lignes, met):
    s, d = evolution(lignes, met)
    k = {
        "impressions": entier(s("PIEV01")), "pins": entier(s("PIEV02")), "interactions": entier(s("PIEV04")),
        "pinClicks": entier(s("PIEV05")), "outboundClicks": entier(s("PIEV06")), "saves": entier(s("PIEV07")),
    }
    if k.get("impressions") and k.get("interactions") is not None:
        k["engagement"] = round(k["interactions"] / k["impressions"] * 100, 2)
    abonnes = entier(d("PIEV09"))
    if abonnes:
        k["followers"] = abonnes
    return propre(k)


# ---------------------------------------------------------------- tableaux

def table(lignes, champs, tri, colonnes, transformer, limite=5, note=True):
    rows = []
    for l in lignes or []:
        r = dict(zip(champs, l))
        r = {k: (num(v) if k not in ("date", "texte", "url", "type", "titre") else v) for k, v in r.items()}
        r = transformer(r)
        if r is not None:
            rows.append(r)
    rows.sort(key=lambda r: (r.get(tri) or 0), reverse=True)
    t = {"columns": colonnes, "rows": rows[:limite]}
    if note and rows:
        t["note"] = A_REDIGER
    return t


def tous(lignes, champs, cle):
    total = 0
    for l in lignes or []:
        v = num(dict(zip(champs, l)).get(cle))
        total += v or 0
    return int(round(total))


# ---------------------------------------------------------------- audience

PAYS = {
    "FR": "France", "DZ": "Algérie", "MA": "Maroc", "TN": "Tunisie", "BE": "Belgique", "CH": "Suisse",
    "LU": "Luxembourg", "ES": "Espagne", "PT": "Portugal", "IT": "Italie", "DE": "Allemagne", "NL": "Pays-Bas",
    "GB": "Royaume-Uni", "IE": "Irlande", "GR": "Grèce", "PL": "Pologne", "RO": "Roumanie", "HU": "Hongrie",
    "SE": "Suède", "DK": "Danemark", "NO": "Norvège", "FI": "Finlande", "AT": "Autriche", "CZ": "Tchéquie",
    "UA": "Ukraine", "RU": "Russie", "TR": "Turquie", "US": "États-Unis", "CA": "Canada", "MX": "Mexique",
    "BR": "Brésil", "AR": "Argentine", "CO": "Colombie", "CL": "Chili", "CI": "Côte d'Ivoire", "SN": "Sénégal",
    "CM": "Cameroun", "BJ": "Bénin", "TG": "Togo", "ML": "Mali", "BF": "Burkina Faso", "GN": "Guinée",
    "GA": "Gabon", "CG": "Congo-Brazzaville", "CD": "Congo-Kinshasa", "MG": "Madagascar", "MU": "Maurice",
    "NG": "Nigeria", "ZA": "Afrique du Sud", "EG": "Égypte", "LB": "Liban", "SA": "Arabie saoudite",
    "AE": "Émirats arabes unis", "QA": "Qatar", "IL": "Israël", "IN": "Inde", "PK": "Pakistan", "CN": "Chine",
    "HK": "Hong Kong", "JP": "Japon", "KR": "Corée du Sud", "VN": "Viêt Nam", "TH": "Thaïlande",
    "ID": "Indonésie", "PH": "Philippines", "SG": "Singapour", "AU": "Australie", "NZ": "Nouvelle-Zélande",
    "RE": "La Réunion", "GP": "Guadeloupe", "MQ": "Martinique", "GF": "Guyane", "NC": "Nouvelle-Calédonie",
    "PF": "Polynésie française", "MC": "Monaco", "AD": "Andorre",
}
SECTEURS = {
    "Technologie, médias et télécommunications": "Tech, médias, télécoms",
    "Services d'hébergement et de restauration": "Hébergement & restauration",
    "Services immobiliers et de location de biens matériels": "Immobilier et location",
    "Arts, spectacles et activités récréatives": "Arts & spectacles",
    "Hôpitaux et services de santé": "Santé",
    "Services administratifs et de soutien": "Services administratifs",
}
FONCTIONS = {
    "Management de projets et de programmes": "Gestion de projets",
}
NIVEAUX = {"PDG": "PDG · VP", "VP": "PDG · VP"}


def pourcentages(lignes, renommer=None, exclure=("Autres",)):
    """Lignes [libellé, part entre 0 et 1] -> [(libellé, %)] triées, libellés renommés et regroupés."""
    total, ordre = {}, []
    for l in lignes or []:
        if len(l) < 2:
            continue
        nom = str(l[0] or "").strip().replace("’", "'")
        v = num(l[1])
        if v is None or not nom or nom in exclure:
            continue
        nom = renommer(nom) if renommer else nom
        if nom not in total:
            ordre.append(nom)
            total[nom] = 0.0
        total[nom] += v
    items = [(n, round(total[n] * 100, 2)) for n in ordre]
    items.sort(key=lambda x: -x[1])
    return items


def top_lignes(items, lignes_max=7, noms_max=4, autres="autres"):
    """Regroupe les ex aequo sur une ligne (« Maroc · Italie ») comme dans les rapports."""
    rows, i = [], 0
    while i < len(items) and len(rows) < lignes_max:
        j = i
        while j + 1 < len(items) and items[j + 1][1] == items[i][1]:
            j += 1
        noms = [n for n, _ in items[i:j + 1]]
        if len(noms) > noms_max and len(rows) >= 5:
            break
        lib = " · ".join(noms) if len(noms) <= noms_max else "%s et %d %s" % (" · ".join(noms[:3]), len(noms) - 3, autres)
        rows.append([lib, items[i][1]])
        i = j + 1
    return rows


def nom_pays(code):
    return PAYS.get(code.upper(), code) if len(code) == 2 else code


def nom_lieu(texte):
    return texte.split(",")[0].strip()


def audience_reseau(dossier: Path, conf, reseau):
    groupes = []
    pays = charger(dossier, "audience_%s_pays" % reseau, conf.get("audience_%s_pays" % reseau, {}).get("metrics", []))
    if pays:
        groupes.append({"title": "Top des pays", "items": top_lignes(pourcentages(pays, nom_pays), 7, 4, "autres pays")})
    villes = charger(dossier, "audience_%s_villes" % reseau, conf.get("audience_%s_villes" % reseau, {}).get("metrics", []))
    if villes:
        groupes.append({"title": "Top des villes", "items": top_lignes(pourcentages(villes, nom_lieu), 7, 4, "autres villes")})
    groupes = [g for g in groupes if g["items"]]
    return [{"title": "Démographie : pays et villes", "groups": groupes}] if groupes else None


def audience_linkedin(dossier: Path, conf):
    def lire(nom):
        return charger(dossier, nom, conf.get(nom, {}).get("metrics", []))
    blocs = []
    emplacement = []
    if lire("audience_linkedin_pays"):
        emplacement.append({"title": "Top pays", "items": top_lignes(pourcentages(lire("audience_linkedin_pays")), 6)})
    if lire("audience_linkedin_zones"):
        emplacement.append({"title": "Principaux emplacements",
                            "items": top_lignes(pourcentages(lire("audience_linkedin_zones"), nom_lieu), 6)})
    if emplacement:
        blocs.append({"title": "Emplacement des abonnés", "groups": emplacement})
    profil = []
    if lire("audience_linkedin_secteurs"):
        profil.append({"title": "Secteurs d'activité", "items": top_lignes(pourcentages(lire("audience_linkedin_secteurs"),
                                                                                         lambda n: SECTEURS.get(n, n)), 6)})
    if lire("audience_linkedin_fonctions"):
        profil.append({"title": "Fonctions", "items": top_lignes(pourcentages(lire("audience_linkedin_fonctions"),
                                                                              lambda n: FONCTIONS.get(n, n)), 6)})
    if lire("audience_linkedin_niveaux"):
        profil.append({"title": "Niveaux de responsabilité",
                       "items": top_lignes(pourcentages(lire("audience_linkedin_niveaux"), lambda n: NIVEAUX.get(n, n)), 6)})
    if profil:
        blocs.append({"title": "Profil des abonnés", "groups": profil})
    return blocs or None


def concurrents(lignes, champs, colonnes, soi, ordre_prefere):
    rows = []
    for l in lignes or []:
        r = dict(zip(champs, l))
        nom = str(r.get("display") or r.get("name") or r.get("screen") or "").split("|")[0].strip()
        if not nom:
            continue
        row = {"name": nom}
        for c in colonnes:
            v = num(r.get(c))
            row[c] = None if v is None else (entier(v) if c in ("followers", "posts", "reels") else round(v, 2))
        rows.append(row)
    if not rows:
        return None
    rang = {n: i for i, n in enumerate(ordre_prefere)}
    rows.sort(key=lambda r: (rang.get(r["name"], len(rang)), -(r.get("followers") or 0)))
    moi = {"name": "Atelier FB", "self": True}
    moi.update({c: soi.get(c) for c in colonnes})
    return {"columns": colonnes, "rows": [moi] + rows, "note": A_REDIGER}


def hashtags(lignes, limite=5):
    rows = []
    for l in lignes or []:
        if len(l) < 4 or not l[0]:
            continue
        rows.append({"tag": str(l[0]).strip(), "posts": entier(num(l[1])), "views": entier(num(l[2])),
                     "likes": entier(num(l[3]))})
    rows.sort(key=lambda r: (-(r["views"] or 0), -(r["posts"] or 0), r["tag"]))
    return {"rows": rows[:limite]} if rows else None


# ---------------------------------------------------------------- mois

def analyse_vide(suivant):
    return [{"title": "Ce qui va bien", "items": [["+", A_REDIGER]]},
            {"title": "Ce qui va moins bien", "items": [["-", A_REDIGER]]},
            {"title": "Pour " + suivant, "items": [[">", A_REDIGER]]}]


def mois_precedent_enregistre(mois):
    if not os.environ.get(VARIABLE):
        return None
    from commun import lire_donnees
    try:
        donnees = lire_donnees()
    except SystemExit:
        return None
    precedents = [m for m in donnees.get("months", []) if m["id"] < mois]
    return precedents[-1] if precedents else None


def preparer(mois, dossier: Path):
    conf_all = config()["metricool"]
    conf = conf_all["requetes"]
    an, m = (int(x) for x in mois.split("-"))
    jours = calendar.monthrange(an, m)[1]
    suivant = mois_suivant(mois)
    prec = mois_precedent_enregistre(mois) or {}

    sortie = {"id": mois, "status": "draft", "autoPills": True,
              "cover": {"subtitle": A_REDIGER, "highlights": [[A_REDIGER, A_REDIGER]] * 3},
              "context": {"title": "Le contexte du mois",
                          "items": [{"title": A_REDIGER, "text": A_REDIGER} for _ in range(3)]},
              "overview": {}}

    ig = charger(dossier, "instagram", conf["instagram"]["metrics"])
    if ig:
        sec = {"kpi": kpis_instagram(ig, conf["instagram"]["metrics"])}
        posts = charger(dossier, "posts_instagram", conf["posts_instagram"]["metrics"])
        if posts:
            def ti(r):
                return {"date": date_iso(r["date"]), "title": titre_par_defaut(r["texte"]), "texte": r["texte"],
                        "url": r["url"], "views": entier(r["views"]), "reach": entier(r["reach"]),
                        "likes": entier(r["likes"]), "saves": entier(r["saves"]), "engagement": arrondi(r["engagement"])}
            sec["posts"] = table(posts, ["date", "texte", "url", "type", "views", "reach", "engagement", "interactions",
                                         "likes", "comments", "shares", "saves"],
                                 "engagement", ["views", "reach", "likes", "saves", "engagement"], ti)
        reels = charger(dossier, "reels_instagram", conf["reels_instagram"]["metrics"])
        if reels:
            def tr(r):
                return {"date": date_iso(r["date"]), "title": titre_par_defaut(r["texte"]), "texte": r["texte"],
                        "url": r["url"], "views": entier(r["views"]), "reach": entier(r["reach"]),
                        "likes": entier(r["likes"]), "saves": entier(r["saves"]), "shares": entier(r["shares"]),
                        "engagement": arrondi(r["engagement"])}
            t = table(reels, ["date", "texte", "url", "views", "reach", "engagement", "interactions", "likes", "saves",
                              "shares"], "engagement", ["views", "reach", "likes", "saves", "shares", "engagement"], tr)
            if t["rows"]:
                sec["reels"] = t
        sortie["instagram"] = sec

    fb = charger(dossier, "facebook", conf["facebook"]["metrics"])
    if fb:
        sec = {"kpi": kpis_facebook(fb, conf["facebook"]["metrics"])}
        posts = charger(dossier, "posts_facebook", conf["posts_facebook"]["metrics"])
        if posts:
            def tf(r):
                return {"date": date_iso(r["date"]), "title": titre_par_defaut(r["texte"]), "texte": r["texte"],
                        "url": r["url"], "reactions": entier(r["reactions"]), "clicks": entier(r["clicks"]),
                        "views": entier(r["views"]), "reach": entier(r["reach"]), "engagement": arrondi(r["engagement"])}
            sec["posts"] = table(posts, ["date", "texte", "url", "type", "views", "reach", "reactions", "comments",
                                         "shares", "clicks", "engagement"],
                                 "views", ["reactions", "clicks", "views", "reach", "engagement"], tf)
        reels = charger(dossier, "reels_facebook", conf["reels_facebook"]["metrics"])
        if reels:
            champs = ["date", "texte", "url", "videoViews", "likes", "actions", "watchTime", "avgWatch"]

            def trf(r):
                return {"date": date_iso(r["date"]), "title": titre_par_defaut(r["texte"]), "texte": r["texte"],
                        "url": r["url"], "videoViews": entier(r["videoViews"]), "likes": entier(r["likes"]),
                        "actions": entier(r["actions"]), "watchTime": entier(r["watchTime"]),
                        "avgWatch": entier(r["avgWatch"])}
            t = table(reels, champs, "videoViews", ["videoViews", "likes", "actions", "watchTime", "avgWatch"], trf,
                      note=False)
            if t["rows"]:
                sec["reels"] = t
                sec["kpi"]["reelsLikes"] = tous(reels, champs, "likes")
                sec["kpi"]["reelsActions"] = tous(reels, champs, "actions")
        sortie["facebook"] = sec

    li = charger(dossier, "linkedin", conf["linkedin"]["metrics"])
    if li:
        sec = {"kpi": kpis_linkedin(li, conf["linkedin"]["metrics"], jours)}
        posts = charger(dossier, "posts_linkedin", conf["posts_linkedin"]["metrics"])
        if posts:
            def tl(r):
                return {"date": date_iso(r["date"]), "title": titre_par_defaut(r["texte"]), "texte": r["texte"],
                        "url": r["url"], "impressions": entier(r["impressions"]), "reactions": entier(r["reactions"]),
                        "clicks": entier(r["clicks"]), "engagement": arrondi(r["engagement"])}
            sec["posts"] = table(posts, ["date", "texte", "url", "impressions", "reactions", "clicks", "comments",
                                         "shares", "engagement"],
                                 "impressions", ["impressions", "reactions", "clicks", "engagement"], tl)
        sortie["linkedin"] = sec

    pi = charger(dossier, "pinterest", conf["pinterest"]["metrics"])
    if pi:
        sec = {"kpi": kpis_pinterest(pi, conf["pinterest"]["metrics"])}
        pins = charger(dossier, "pins_pinterest", conf["pins_pinterest"]["metrics"])
        if pins:
            def tp(r):
                return {"date": date_iso(r["date"]), "title": (r.get("titre") or "").strip() or A_REDIGER,
                        "url": r["url"], "impressions": entier(r["impressions"]), "saves": entier(r["saves"]),
                        "pinClicks": entier(r["pinClicks"]), "outboundClicks": entier(r["outboundClicks"])}
            t = table(pins, ["date", "titre", "url", "impressions", "saves", "pinClicks", "outboundClicks"],
                      "impressions", ["impressions", "saves", "pinClicks", "outboundClicks"], tp)
            if t["rows"]:
                sec["pins"] = t
        sortie["pinterest"] = sec

    # Accroches des bandeaux : reprises du mois précédent pour garder la continuité
    for res in ("instagram", "facebook", "linkedin", "pinterest"):
        if res in sortie:
            sortie[res]["tagline"] = (prec.get(res) or {}).get("tagline") or ACCROCHES[res]
            sortie[res]["analysis"] = analyse_vide(suivant)
            sortie["overview"][res] = {"note": A_REDIGER, "strong": A_REDIGER}

    blocs_complementaires(dossier, sortie)
    sortie["takeaways"] = {"winsTitle": A_REDIGER, "wins": [A_REDIGER], "priorities": [A_REDIGER]}
    return sortie


def blocs_complementaires(dossier: Path, mois_obj):
    conf_all = config()["metricool"]
    conf = conf_all["requetes"]
    ordre = conf_all.get("concurrents", {})

    def kv(res, k):
        v = ((mois_obj.get(res) or {}).get("kpi") or {}).get(k)
        return v.get("v") if isinstance(v, dict) else v
    if "facebook" in mois_obj:
        aud = audience_reseau(dossier, conf, "facebook")
        if aud:
            mois_obj["facebook"]["audience"] = aud
        lignes = charger(dossier, "concurrents_facebook", conf.get("concurrents_facebook", {}).get("metrics", []))
        if lignes:
            soi = {k: kv("facebook", k) for k in ("followers", "posts", "reactions", "engagement")}
            t = concurrents(lignes, ["name", "followers", "posts", "reactions", "engagement"],
                            ["followers", "posts", "reactions", "engagement"], soi, ordre.get("facebook", []))
            if t:
                mois_obj["facebook"]["competitors"] = t
    if "instagram" in mois_obj:
        aud = audience_reseau(dossier, conf, "instagram")
        if aud:
            mois_obj["instagram"]["audience"] = aud
        t = hashtags(charger(dossier, "hashtags_instagram", conf.get("hashtags_instagram", {}).get("metrics", [])))
        if t:
            mois_obj["instagram"]["hashtags"] = t
        lignes = charger(dossier, "concurrents_instagram", conf.get("concurrents_instagram", {}).get("metrics", []))
        if lignes:
            soi = {k: kv("instagram", k) for k in ("followers", "posts", "reels", "engagement")}
            t = concurrents(lignes, ["screen", "display", "followers", "posts", "reels", "engagement"],
                            ["followers", "posts", "reels", "engagement"], soi, ordre.get("instagram", []))
            if t:
                mois_obj["instagram"]["competitors"] = t
    if "linkedin" in mois_obj:
        aud = audience_linkedin(dossier, conf)
        if aud:
            mois_obj["linkedin"]["audience"] = aud
    return mois_obj


def comparer(mois_obj):
    """Affiche les chiffres du mois face au mois précédent enregistré (si le mot de passe est disponible)."""
    prec = mois_precedent_enregistre(mois_obj["id"])
    if not prec:
        return
    print("\nComparaison avec %s (%s) :" % (prec["id"], prec.get("label") or "mois complet"))

    def val(x):
        return x.get("v") if isinstance(x, dict) else x
    for res in ("instagram", "facebook", "linkedin", "pinterest"):
        for k, v in (mois_obj.get(res, {}).get("kpi") or {}).items():
            pv = val((prec.get(res, {}).get("kpi") or {}).get(k))
            print("  %-10s %-18s %10s   (avant : %s)" % (res, k, val(v), pv))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("requetes")
    r.add_argument("mois")
    p = sp.add_parser("preparer")
    p.add_argument("mois")
    p.add_argument("--brut", required=True)
    p.add_argument("--sortie", required=True)
    a = ap.parse_args()
    conf = config()["metricool"]
    if a.cmd == "requetes":
        debut, fin = periode(a.mois, conf["fuseau"])
        print(json.dumps({"brandId": conf["brandId"], "from": debut, "to": fin,
                          "fichiers": {nom: q["metrics"] for nom, q in conf["requetes"].items()}},
                         ensure_ascii=False, indent=1))
        return 0
    mois = preparer(a.mois, Path(a.brut))
    Path(a.sortie).write_text(json.dumps(mois, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Mois %s préparé dans %s" % (a.mois, a.sortie))
    comparer(mois)
    return 0


if __name__ == "__main__":
    sys.exit(main())
