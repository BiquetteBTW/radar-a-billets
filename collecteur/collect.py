#!/usr/bin/env python3
"""
Radar à billets — relevé quotidien des prix.

Interroge l'API de données Aviasales (Travelpayouts) pour chaque aéroport de
config.json, garde le meilleur aller-retour par destination, ajoute le prix du
jour à l'historique et écrit les fichiers lus par le site :

    docs/data/routes.json            ← la liste du jour (prix, indicateurs, mini-courbes)
    docs/data/history/<VILLE>.json   ← l'historique complet par ville de départ

Aucune dépendance : Python 3.9+ suffit.
Usage :  TRAVELPAYOUTS_TOKEN=xxxx python collecteur/collect.py
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DATA = RACINE / "docs" / "data"
API = "https://api.travelpayouts.com"

# Seuils de l'indicateur (prix du jour / prix de référence)
SEUILS_HISTORIQUE = [(0.80, "excellent"), (0.92, "bon"), (1.08, "normal")]
SEUILS_DISTANCE = [(0.65, "excellent"), (0.85, "bon"), (1.15, "normal")]
JOURS_MIN_HISTORIQUE = 7       # en dessous, on compare à la distance
FENETRE_MEDIANE = 60           # jours d'historique utilisés pour le prix habituel
POINTS_MINI_COURBE = 30
TRANCHES_KM = [1000, 2500, 5000, 9000]


# --------------------------------------------------------------------------- #
# Accès réseau
# --------------------------------------------------------------------------- #
def http_get_json(url: str, params: dict | None = None, token: str | None = None, essais: int = 3):
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    headers = {"Accept-Encoding": "identity", "User-Agent": "radar-a-billets/1.0"}
    if token:
        headers["X-Access-Token"] = token
    for essai in range(1, essais + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit("Clé API refusée : vérifie TRAVELPAYOUTS_TOKEN.") from e
            if essai == essais:
                raise
            time.sleep(2 * essai if e.code != 429 else 10 * essai)
        except (urllib.error.URLError, TimeoutError):
            if essai == essais:
                raise
            time.sleep(2 * essai)


# --------------------------------------------------------------------------- #
# Données de référence (villes, aéroports, pays, compagnies)
# --------------------------------------------------------------------------- #
def _nom_fr(item: dict) -> str:
    tr = item.get("name_translations") or {}
    return tr.get("fr") or item.get("name") or tr.get("en") or item.get("code", "")


def charger_reference(fetch=http_get_json) -> dict:
    def telecharger(nom):
        for langue in ("fr", "en"):
            try:
                return fetch(f"{API}/data/{langue}/{nom}.json")
            except Exception:
                continue
        raise SystemExit(f"Impossible de télécharger {nom}.json")

    villes, aeroports, pays, compagnies = (telecharger(n) for n in ("cities", "airports", "countries", "airlines"))
    ref = {"villes": {}, "aeroports": {}, "pays": {}, "compagnies": {}}
    for p in pays:
        ref["pays"][p["code"]] = _nom_fr(p)
    for v in villes:
        c = v.get("coordinates") or {}
        ref["villes"][v["code"]] = {"nom": _nom_fr(v), "pays": v.get("country_code"),
                                    "lat": c.get("lat"), "lon": c.get("lon")}
    for a in aeroports:
        c = a.get("coordinates") or {}
        ref["aeroports"][a["code"]] = {"nom": _nom_fr(a), "ville": a.get("city_code") or a["code"],
                                       "lat": c.get("lat"), "lon": c.get("lon")}
    for c in compagnies:
        if c.get("code"):
            ref["compagnies"][c["code"]] = _nom_fr(c)
    return ref


# --------------------------------------------------------------------------- #
# Relevé des prix
# --------------------------------------------------------------------------- #
def mois_a_venir(aujourdhui: date, n: int) -> list[str]:
    out, a, m = [], aujourdhui.year, aujourdhui.month
    for _ in range(n):
        out.append(f"{a:04d}-{m:02d}")
        m += 1
        if m == 13:
            a, m = a + 1, 1
    return out


def relever_offres(ville: str, mois: str, cfg: dict, token: str, fetch=http_get_json) -> list[dict]:
    """Meilleurs allers-retours depuis `ville` pour un mois de départ (une offre par destination)."""
    offres = []
    for page in (1, 2):
        rep = fetch(f"{API}/aviasales/v3/prices_for_dates", {
            "origin": ville, "departure_at": mois, "one_way": "false", "unique": "true",
            "sorting": "price", "direct": "false", "currency": cfg["devise"],
            "limit": 1000, "page": page,
        }, token=token)
        if not rep or not rep.get("success", True):
            print(f"  ! {ville} {mois} : {rep.get('error') if rep else 'réponse vide'}", file=sys.stderr)
            break
        data = rep.get("data") or []
        offres += data
        if len(data) < 1000:
            break
        time.sleep(0.3)
    return offres


def relever_trajet(ville: str, dest: str, mois: str, cfg: dict, token: str, fetch=http_get_json) -> list[dict]:
    """Demande dédiée pour une destination suivie (garantit un prix même si elle est peu recherchée)."""
    rep = fetch(f"{API}/aviasales/v3/prices_for_dates", {
        "origin": ville, "destination": dest, "departure_at": mois, "one_way": "false",
        "sorting": "price", "direct": "false", "currency": cfg["devise"], "limit": 100, "page": 1,
    }, token=token)
    if not rep or not rep.get("success", True):
        return []
    return rep.get("data") or []


def _sans_planter(fonction, *args, **kwargs) -> list[dict]:
    """Une demande qui échoue ne doit pas faire échouer tout le relevé."""
    try:
        return fonction(*args, **kwargs)
    except SystemExit:
        raise
    except Exception as e:  # réseau, quota, réponse illisible…
        print(f"  ! {fonction.__name__}{args[:3]} : {e}", file=sys.stderr)
        return []


def _date_iso(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def lien_offre(link: str | None) -> str | None:
    if not link:
        return None
    if link.startswith("http"):
        return link
    if link.startswith("/"):
        return "https://www.aviasales.com" + link
    return "https://www.aviasales.com/search/" + link


def garder_meilleures(offres_par_mois: dict[str, list[dict]], aeroports_ok: set[str] | None,
                      cfg: dict, aujourdhui: date) -> dict[str, dict]:
    """Par destination : la moins chère sur tous les mois + la moins chère de chaque mois."""
    meilleures: dict[str, dict] = {}
    for mois, offres in offres_par_mois.items():
        for o in offres:
            prix, dest = o.get("price"), o.get("destination")
            dep, ret = _date_iso(o.get("departure_at")), _date_iso(o.get("return_at"))
            if not prix or not dest or not dep or not ret or dep < aujourdhui:
                continue
            sejour = (ret - dep).days
            if not (cfg["duree_sejour_min_jours"] <= sejour <= cfg["duree_sejour_max_jours"]):
                continue
            if aeroports_ok and o.get("origin_airport") and o["origin_airport"] not in aeroports_ok:
                continue
            m = meilleures.setdefault(dest, {"mois": {}})
            if mois not in m["mois"] or prix < m["mois"][mois]:
                m["mois"][mois] = round(prix)
            if "prix" not in m or prix < m["prix"]:
                m.update({
                    "prix": round(prix), "dep": dep.isoformat(), "ret": ret.isoformat(),
                    "aeroport_dep": o.get("origin_airport"), "aeroport_arr": o.get("destination_airport"),
                    "compagnie": o.get("airline"), "vol": o.get("flight_number"),
                    "escales": o.get("transfers"), "escales_retour": o.get("return_transfers"),
                    "duree_aller": o.get("duration_to"), "duree_retour": o.get("duration_back"),
                    "lien": lien_offre(o.get("link")),
                })
    return meilleures


# --------------------------------------------------------------------------- #
# Historique et indicateurs
# --------------------------------------------------------------------------- #
def mettre_a_jour_historique(chemin: Path, aujourdhui: date, prix_du_jour: dict[str, int], jours_max: int) -> dict:
    """Format : {"jours": ["2026-11-01", ...], "routes": {"KUL": [230, null, ...]}} (alignés sur "jours")."""
    h = json.loads(chemin.read_text("utf-8")) if chemin.exists() else {"jours": [], "routes": {}}
    jour = aujourdhui.isoformat()
    if h["jours"] and h["jours"][-1] == jour:          # relancé le même jour : on remplace
        idx = len(h["jours"]) - 1
    else:
        h["jours"].append(jour)
        idx = len(h["jours"]) - 1
        for serie in h["routes"].values():
            serie.append(None)
    for dest, prix in prix_du_jour.items():
        serie = h["routes"].setdefault(dest, [None] * len(h["jours"]))
        serie[idx] = prix
    for dest, serie in h["routes"].items():            # destinations absentes aujourd'hui
        if dest not in prix_du_jour:
            serie[idx] = None
    if len(h["jours"]) > jours_max:                    # fenêtre glissante
        coupe = len(h["jours"]) - jours_max
        h["jours"] = h["jours"][coupe:]
        h["routes"] = {d: s[coupe:] for d, s in h["routes"].items()}
    h["routes"] = {d: s for d, s in h["routes"].items() if any(v is not None for v in s)}
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(h, separators=(",", ":")), "utf-8")
    return h


def distance_km(a: dict | None, b: dict | None) -> int | None:
    if not a or not b or None in (a.get("lat"), a.get("lon"), b.get("lat"), b.get("lon")):
        return None
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(h)))


def tranche(km: int) -> int:
    return sum(km > t for t in TRANCHES_KM)


def etiquette(ratio: float, seuils) -> str:
    for limite, nom in seuils:
        if ratio <= limite:
            return nom
    return "cher"


def calculer_indicateurs(routes: list[dict]) -> None:
    # Référence « distance » : médiane du prix au km par tranche de distance, tous départs confondus
    par_tranche: dict[int, list[float]] = {}
    for r in routes:
        if r.get("km"):
            par_tranche.setdefault(tranche(r["km"]), []).append(r["prix"] / r["km"])
    med_tranche = {t: statistics.median(v) for t, v in par_tranche.items() if len(v) >= 5}

    for r in routes:
        hist = [v for v in r.pop("_serie")[-FENETRE_MEDIANE - 1:-1] if v is not None]  # sans aujourd'hui
        r["jours_suivis"] = len(hist) + 1
        if hist:
            r["habituel"] = round(statistics.median(hist))
            r["min_vu"] = min(min(hist), r["prix"])
            r["max_vu"] = max(max(hist), r["prix"])
            r["veille"] = hist[-1]
        if len(hist) >= JOURS_MIN_HISTORIQUE:
            r["ratio"] = round(r["prix"] / r["habituel"], 3)
            r["base"] = "historique"
            r["indicateur"] = etiquette(r["ratio"], SEUILS_HISTORIQUE)
        elif r.get("km") and tranche(r["km"]) in med_tranche:
            r["ratio"] = round((r["prix"] / r["km"]) / med_tranche[tranche(r["km"])], 3)
            r["base"] = "distance"
            r["indicateur"] = etiquette(r["ratio"], SEUILS_DISTANCE)
        else:
            r["ratio"], r["base"], r["indicateur"] = None, None, None
        if r.get("km"):
            r["eur_1000km"] = round(r["prix"] / (2 * r["km"]) * 1000)


# --------------------------------------------------------------------------- #
# Programme principal
# --------------------------------------------------------------------------- #
def executer(cfg: dict, token: str, aujourdhui: date, ref: dict, fetch=http_get_json,
             dossier: Path = DOSSIER_DATA, demo: bool = False, verbeux: bool = True) -> dict:
    aeroports_cfg = [a.upper() for a in cfg["aeroports"]]
    villes_dep: dict[str, list[str]] = {}
    for a in aeroports_cfg:
        ville = ref["aeroports"].get(a, {}).get("ville", a)
        villes_dep.setdefault(ville, []).append(a)

    tous_mois = mois_a_venir(aujourdhui, cfg["mois_a_l_avance"])
    suivies = [d.upper() for d in cfg.get("destinations_suivies", [])]
    routes, villes_vues = [], set()
    for ville, aeroports in villes_dep.items():
        offres_par_mois = {}
        for mois in tous_mois:
            offres = _sans_planter(relever_offres, ville, mois, cfg, token, fetch)
            for dest in suivies:
                if dest != ville:
                    offres += _sans_planter(relever_trajet, ville, dest, mois, cfg, token, fetch)
                    if not demo:
                        time.sleep(0.15)
            offres_par_mois[mois] = offres
            if not demo:
                time.sleep(0.25)
        # On garde tous les aéroports de la ville (ex. Londres : LHR, LGW, STN…) : le site affiche lequel.
        meilleures = garder_meilleures(offres_par_mois, None, cfg, aujourdhui)
        h = mettre_a_jour_historique(dossier / "history" / f"{ville}.json", aujourdhui,
                                     {d: m["prix"] for d, m in meilleures.items()}, cfg["jours_historique"])
        for dest, m in meilleures.items():
            if dest == ville:
                continue
            serie = h["routes"].get(dest, [])
            r = {"o": ville, "d": dest, **m,
                 "km": distance_km(ref["villes"].get(ville) or ref["aeroports"].get(aeroports[0]),
                                   ref["villes"].get(dest)),
                 "courbe": serie[-POINTS_MINI_COURBE:], "_serie": serie, "suivi": dest in suivies}
            routes.append(r)
            villes_vues.update({ville, dest})
        if verbeux:
            print(f"{ville} ({', '.join(aeroports)}) : {len(meilleures)} destinations")

    calculer_indicateurs(routes)

    lieux = {}
    for v in villes_vues:
        info = ref["villes"].get(v) or {}
        lieux[v] = {"nom": info.get("nom", v), "pays": ref["pays"].get(info.get("pays"), info.get("pays") or ""),
                    "cc": (info.get("pays") or "").lower()}
    aeroports_utiles = {r[k] for r in routes for k in ("aeroport_dep", "aeroport_arr") if r.get(k)}
    sortie = {
        "genere_le": datetime.now().astimezone().isoformat(timespec="minutes"),
        "jour": aujourdhui.isoformat(),
        "devise": cfg["devise"].upper(),
        "demo": demo,
        "departs": [{"ville": v, "aeroports": a} for v, a in villes_dep.items()],
        "mois": tous_mois,
        "lieux": lieux,
        "aeroports": {a: ref["aeroports"][a]["nom"] for a in aeroports_utiles if a in ref["aeroports"]},
        "compagnies": {c: ref["compagnies"][c] for c in {r.get("compagnie") for r in routes}
                       if c and c in ref["compagnies"]},
        "suivies": suivies,
        "routes": routes,
    }
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "routes.json").write_text(json.dumps(sortie, ensure_ascii=False, separators=(",", ":")), "utf-8")
    if verbeux:
        print(f"OK : {len(routes)} routes écrites dans {dossier / 'routes.json'}")
    return sortie


def main():
    token = os.environ.get("TRAVELPAYOUTS_TOKEN", "").strip()
    if not token:
        raise SystemExit("Il manque la clé : définis la variable TRAVELPAYOUTS_TOKEN.")
    cfg = json.loads((RACINE / "config.json").read_text("utf-8"))
    ref = charger_reference()
    executer(cfg, token, date.today(), ref)


if __name__ == "__main__":
    main()
