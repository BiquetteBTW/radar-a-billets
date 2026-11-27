#!/usr/bin/env python3
"""
Génère des DONNÉES SIMULÉES pour voir le site sans clé API.
Fait tourner le vrai collecteur sur 45 jours fictifs, avec une fausse API.
Les fichiers produits sont marqués "demo": true et le site affiche un bandeau.

Usage :  python outils/faire_demo.py [dossier_de_sortie]
"""
import json
import math
import random
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "collecteur"))
import collect  # noqa: E402

# ville: (nom, pays, lat, lon, facteur prix, compagnies)
VILLES = {
    "PAR": ("Paris", "FR", 49.01, 2.55, 1.0, []), "BCN": ("Barcelone", "ES", 41.30, 2.08, 1.0, []),
    "FRA": ("Francfort", "DE", 50.03, 8.57, 1.0, []), "GVA": ("Genève", "CH", 46.24, 6.11, 1.0, []),
    "STR": ("Stuttgart", "DE", 48.69, 9.22, 1.0, []), "LUX": ("Luxembourg", "LU", 49.63, 6.21, 1.0, []),
    "LYS": ("Lyon", "FR", 45.73, 5.08, 1.0, []), "SXB": ("Strasbourg", "FR", 48.54, 7.63, 1.0, []),
    "BSL": ("Bâle-Mulhouse", "CH", 47.59, 7.53, 1.0, []), "LON": ("Londres", "GB", 51.47, -0.45, 1.0, []),
    "LIS": ("Lisbonne", "PT", 38.77, -9.13, 1.0, ["TP", "U2", "TO", "FR"]),
    "OPO": ("Porto", "PT", 41.24, -8.68, 0.95, ["TP", "FR", "TO"]),
    "MAD": ("Madrid", "ES", 40.47, -3.56, 1.0, ["IB", "UX", "VY", "FR"]),
    "AGP": ("Malaga", "ES", 36.67, -4.50, 1.0, ["VY", "FR", "U2"]),
    "PMI": ("Palma de Majorque", "ES", 39.55, 2.74, 1.0, ["VY", "FR", "EW"]),
    "TCI": ("Tenerife", "ES", 28.47, -16.25, 1.05, ["VY", "FR", "TO"]),
    "ROM": ("Rome", "IT", 41.80, 12.25, 1.0, ["AZ", "FR", "U2"]),
    "MIL": ("Milan", "IT", 45.63, 8.72, 1.0, ["AZ", "U2", "FR"]),
    "NAP": ("Naples", "IT", 40.88, 14.29, 1.0, ["U2", "FR", "VY"]),
    "VCE": ("Venise", "IT", 45.51, 12.35, 1.05, ["U2", "FR", "VY"]),
    "ATH": ("Athènes", "GR", 37.94, 23.94, 1.0, ["A3", "FR", "U2"]),
    "IST": ("Istanbul", "TR", 41.27, 28.75, 0.95, ["TK", "PC"]),
    "PRG": ("Prague", "CZ", 50.10, 14.26, 1.0, ["OK", "FR", "U2"]),
    "BUD": ("Budapest", "HU", 47.44, 19.26, 0.9, ["W6", "FR"]),
    "VIE": ("Vienne", "AT", 48.11, 16.57, 1.0, ["OS", "W6"]),
    "KRK": ("Cracovie", "PL", 50.08, 19.78, 0.85, ["FR", "W6", "LO"]),
    "BER": ("Berlin", "DE", 52.37, 13.50, 1.0, ["EW", "U2", "LH"]),
    "AMS": ("Amsterdam", "NL", 52.31, 4.76, 1.05, ["KL", "U2", "HV"]),
    "CPH": ("Copenhague", "DK", 55.62, 12.65, 1.05, ["SK", "DY"]),
    "STO": ("Stockholm", "SE", 59.65, 17.92, 1.05, ["SK", "DY"]),
    "REK": ("Reykjavik", "IS", 63.99, -22.62, 1.2, ["FI", "OG"]),
    "DUB": ("Dublin", "IE", 53.43, -6.27, 1.0, ["EI", "FR"]),
    "EDI": ("Édimbourg", "GB", 55.95, -3.37, 1.0, ["U2", "FR", "BA"]),
    "RAK": ("Marrakech", "MA", 31.61, -8.04, 0.95, ["AT", "FR", "TO", "U2"]),
    "TUN": ("Tunis", "TN", 36.85, 10.23, 1.0, ["TU", "TO"]),
    "CAI": ("Le Caire", "EG", 30.12, 31.41, 1.0, ["MS", "TK"]),
    "TLV": ("Tel Aviv", "IL", 32.01, 34.89, 1.1, ["LY", "U2"]),
    "DXB": ("Dubaï", "AE", 25.25, 55.36, 1.05, ["EK", "FZ"]),
    "DOH": ("Doha", "QA", 25.27, 51.61, 1.05, ["QR"]),
    "BKK": ("Bangkok", "TH", 13.69, 100.75, 1.0, ["TG", "QR", "EK", "EY"]),
    "HKT": ("Phuket", "TH", 8.11, 98.31, 1.08, ["QR", "EK", "TK"]),
    "KUL": ("Kuala Lumpur", "MY", 2.75, 101.71, 0.95, ["MH", "QR", "TK", "EK"]),
    "SIN": ("Singapour", "SG", 1.36, 103.99, 1.05, ["SQ", "QR", "EK"]),
    "DPS": ("Bali", "ID", -8.75, 115.17, 1.15, ["QR", "EK", "TK", "SQ"]),
    "SGN": ("Hô Chi Minh-Ville", "VN", 10.82, 106.66, 1.0, ["VN", "QR", "TK"]),
    "HAN": ("Hanoï", "VN", 21.22, 105.81, 1.0, ["VN", "QR", "EK"]),
    "TYO": ("Tokyo", "JP", 35.55, 139.78, 1.35, ["AF", "NH", "JL", "LH"]),
    "SEL": ("Séoul", "KR", 37.46, 126.44, 1.15, ["KE", "OZ", "AF"]),
    "HKG": ("Hong Kong", "HK", 22.31, 113.91, 1.1, ["CX", "LX"]),
    "DEL": ("Delhi", "IN", 28.56, 77.10, 0.95, ["AI", "QR", "EY"]),
    "NYC": ("New York", "US", 40.64, -73.78, 1.05, ["AF", "DL", "UA", "BA"]),
    "MIA": ("Miami", "US", 25.79, -80.29, 1.1, ["AA", "AF", "IB"]),
    "YMQ": ("Montréal", "CA", 45.47, -73.74, 1.05, ["AC", "AF", "TS"]),
    "MEX": ("Mexico", "MX", 19.44, -99.07, 1.05, ["AM", "IB", "AF"]),
    "CUN": ("Cancún", "MX", 21.04, -86.87, 1.1, ["IB", "TS", "BA"]),
    "PUJ": ("Punta Cana", "DO", 18.57, -68.36, 1.15, ["AF", "IB", "TX"]),
    "HAV": ("La Havane", "CU", 22.99, -82.41, 1.15, ["AF", "UX"]),
    "RIO": ("Rio de Janeiro", "BR", -22.81, -43.25, 1.1, ["AF", "LA", "TP"]),
    "BUE": ("Buenos Aires", "AR", -34.82, -58.54, 1.15, ["AF", "AR", "IB"]),
    "CPT": ("Le Cap", "ZA", -33.97, 18.60, 1.1, ["AF", "BA", "QR"]),
    "NBO": ("Nairobi", "KE", -1.32, 36.93, 1.05, ["KQ", "AF", "QR"]),
    "ZNZ": ("Zanzibar", "TZ", -6.22, 39.22, 1.15, ["QR", "TK", "EK"]),
    "MRU": ("Maurice", "MU", -20.43, 57.68, 1.25, ["MK", "AF", "EK"]),
    "RUN": ("La Réunion", "FR", -20.89, 55.51, 1.3, ["UU", "AF", "SS"]),
    "AKL": ("Auckland", "NZ", -37.01, 174.79, 1.25, ["QR", "EK", "SQ", "NZ"]),
    "CHC": ("Christchurch", "NZ", -43.49, 172.53, 1.3, ["EK", "SQ", "NZ"]),
    "ZQN": ("Queenstown", "NZ", -45.02, 168.74, 1.4, ["NZ", "QF", "SQ"]),
    "SYD": ("Sydney", "AU", -33.95, 151.18, 1.12, ["QR", "EK", "SQ", "CX", "QF"]),
    "MEL": ("Melbourne", "AU", -37.67, 144.84, 1.12, ["QR", "EK", "SQ", "MH"]),
    "BNE": ("Brisbane", "AU", -27.38, 153.12, 1.2, ["QR", "EK", "SQ"]),
    "PER": ("Perth", "AU", -31.94, 115.97, 1.15, ["QF", "QR", "EK", "SQ"]),
    "MCT": ("Mascate", "OM", 23.59, 58.28, 1.2, ["WY", "QR", "EK", "TK"]),
    "WDH": ("Windhoek", "NA", -22.48, 17.47, 1.35, ["4Y", "QR", "ET"]),
}
SUIVIES = {"AKL", "CHC", "ZQN", "SYD", "MEL", "BNE", "PER", "MCT", "WDH"}
PAYS = {"FR": "France", "ES": "Espagne", "DE": "Allemagne", "CH": "Suisse", "LU": "Luxembourg", "GB": "Royaume-Uni",
        "PT": "Portugal", "IT": "Italie", "GR": "Grèce", "TR": "Turquie", "CZ": "Tchéquie", "HU": "Hongrie",
        "AT": "Autriche", "PL": "Pologne", "NL": "Pays-Bas", "DK": "Danemark", "SE": "Suède", "IS": "Islande",
        "IE": "Irlande", "MA": "Maroc", "TN": "Tunisie", "EG": "Égypte", "IL": "Israël", "AE": "Émirats arabes unis",
        "QA": "Qatar", "TH": "Thaïlande", "MY": "Malaisie", "SG": "Singapour", "ID": "Indonésie", "VN": "Viêt Nam",
        "JP": "Japon", "KR": "Corée du Sud", "HK": "Hong Kong", "IN": "Inde", "US": "États-Unis", "CA": "Canada",
        "MX": "Mexique", "DO": "Rép. dominicaine", "CU": "Cuba", "BR": "Brésil", "AR": "Argentine",
        "ZA": "Afrique du Sud", "KE": "Kenya", "TZ": "Tanzanie", "MU": "Maurice", "NZ": "Nouvelle-Zélande", "AU": "Australie", "OM": "Oman", "NA": "Namibie"}
COMPAGNIES = {"TP": "TAP Air Portugal", "U2": "easyJet", "TO": "Transavia France", "FR": "Ryanair", "IB": "Iberia",
              "UX": "Air Europa", "VY": "Vueling", "EW": "Eurowings", "AZ": "ITA Airways", "A3": "Aegean",
              "TK": "Turkish Airlines", "PC": "Pegasus", "OK": "Czech Airlines", "W6": "Wizz Air",
              "OS": "Austrian", "LO": "LOT", "LH": "Lufthansa", "KL": "KLM", "HV": "Transavia", "SK": "SAS",
              "DY": "Norwegian", "FI": "Icelandair", "OG": "Play", "EI": "Aer Lingus", "BA": "British Airways",
              "AT": "Royal Air Maroc", "TU": "Tunisair", "MS": "EgyptAir", "LY": "El Al", "EK": "Emirates",
              "FZ": "flydubai", "QR": "Qatar Airways", "TG": "Thai Airways", "EY": "Etihad",
              "MH": "Malaysia Airlines", "SQ": "Singapore Airlines", "VN": "Vietnam Airlines", "AF": "Air France",
              "NH": "ANA", "JL": "Japan Airlines", "KE": "Korean Air", "OZ": "Asiana", "CX": "Cathay Pacific",
              "LX": "Swiss", "AI": "Air India", "DL": "Delta", "UA": "United", "AA": "American Airlines",
              "AC": "Air Canada", "TS": "Air Transat", "AM": "Aeroméxico", "TX": "Air Caraïbes", "LA": "LATAM",
              "AR": "Aerolíneas Argentinas", "KQ": "Kenya Airways", "MK": "Air Mauritius", "UU": "Air Austral",
              "SS": "Corsair", "LG": "Luxair", "NZ": "Air New Zealand", "QF": "Qantas", "WY": "Oman Air",
              "ET": "Ethiopian Airlines", "4Y": "Discover Airlines"}
# ville de départ: (aéroports, facteur prix, part des destinations couvertes, compagnies locales)
DEPARTS = {"PAR": (["CDG", "ORY"], 1.00, 1.00, ["AF", "TO"]), "BCN": (["BCN"], 0.90, 0.95, ["VY"]),
           "FRA": (["FRA"], 1.00, 0.95, ["LH"]), "LON": (["LHR", "LGW", "STN"], 0.95, 1.00, ["BA", "U2"]),
           "GVA": (["GVA"], 1.15, 0.75, ["LX", "U2"]), "LYS": (["LYS"], 1.10, 0.70, ["AF", "U2"]),
           "STR": (["STR"], 1.10, 0.60, ["EW"]), "LUX": (["LUX"], 1.20, 0.55, ["LG"]),
           "SXB": (["SXB"], 1.25, 0.45, ["AF"]), "BSL": (["BSL"], 1.05, 0.65, ["U2"])}
NOMS_AEROPORTS = {"CDG": "Paris-Charles de Gaulle", "ORY": "Paris-Orly", "LHR": "Londres Heathrow",
                  "LGW": "Londres Gatwick", "STN": "Londres Stansted", "BCN": "Barcelone-El Prat",
                  "FRA": "Francfort", "GVA": "Genève", "LYS": "Lyon-Saint-Exupéry", "STR": "Stuttgart",
                  "LUX": "Luxembourg-Findel", "SXB": "Strasbourg-Entzheim", "BSL": "EuroAirport Bâle-Mulhouse"}
SAISON = {1: 0.88, 2: 0.92, 3: 0.95, 4: 1.05, 5: 1.0, 6: 1.12, 7: 1.25, 8: 1.22, 9: 1.0, 10: 0.98, 11: 0.9, 12: 1.22}
# Bonnes affaires forcées en fin de période (pour la démo) : (départ, arrivée, prix visé)
AFFAIRES = [("BCN", "KUL", 236), ("PAR", "TYO", 589), ("GVA", "LIS", 89), ("LON", "NYC", 289), ("LYS", "RAK", 92), ("FRA", "WDH", 489)]


def ref_demo():
    ref = {"villes": {}, "aeroports": {}, "pays": PAYS, "compagnies": COMPAGNIES}
    for code, (nom, pays, lat, lon, *_ ) in VILLES.items():
        ref["villes"][code] = {"nom": nom, "pays": pays, "lat": lat, "lon": lon}
        ref["aeroports"][code] = {"nom": nom, "ville": code, "lat": lat, "lon": lon}
    for ville, (aeros, *_ ) in DEPARTS.items():
        for a in aeros:
            ref["aeroports"][a] = {"nom": NOMS_AEROPORTS[a], "ville": ville, "lat": VILLES[ville][2],
                                   "lon": VILLES[ville][3]}
    return ref


def prix_base(km):
    km_ar = km
    p = 35 + 0.07 * km_ar if km_ar < 3000 else 245 + 0.045 * (km_ar - 3000)
    return p


class FausseAPI:
    def __init__(self, debut: date, fin: date):
        self.rng = random.Random(42)
        self.jour = debut
        self.fin = fin
        self.ref = ref_demo()
        self.etat = {}        # (o, d) -> [bruit AR(1), jours de promo restants, facteur promo]
        self.couvert = {}
        for o, (_, _, part, _) in DEPARTS.items():
            for d in VILLES:
                if d in DEPARTS:
                    if d == o or self.rng.random() > 0.5:
                        continue
                if d not in DEPARTS and self.rng.random() > part:
                    continue
                self.couvert[(o, d)] = True
        for o, d, _ in AFFAIRES:
            self.couvert[(o, d)] = True
        for o in DEPARTS:
            for d in SUIVIES:
                self.couvert[(o, d)] = True

    def avancer(self, jour):
        self.jour = jour
        for cle in self.couvert:
            e = self.etat.setdefault(cle, [0.0, 0, 1.0])
            e[0] = 0.85 * e[0] + self.rng.gauss(0, 0.045)
            if e[1] > 0:
                e[1] -= 1
                if e[1] == 0:
                    e[2] = 1.0
            elif self.rng.random() < 0.012:
                e[1], e[2] = self.rng.randint(2, 6), self.rng.uniform(0.6, 0.78)

    def prix_route(self, o, d):
        km = collect.distance_km(self.ref["villes"][o], self.ref["villes"][d])
        bruit, _, promo = self.etat[(o, d)]
        p = prix_base(km) * DEPARTS[o][1] * VILLES[d][4] * (1 + bruit) * promo
        for ao, ad, cible in AFFAIRES:
            if (ao, ad) == (o, d):
                reste = (self.fin - self.jour).days
                if reste <= 1:
                    p = cible * (1 + 0.02 * reste)
        return p, km

    def __call__(self, url, params=None, token=None):
        o, mois = params["origin"], params["departure_at"]
        if params.get("page", 1) > 1:
            return {"success": True, "data": []}
        a, m = map(int, mois.split("-"))
        data = []
        dest_demandee = params.get("destination")
        for (oo, d) in self.couvert:
            if oo != o or (dest_demandee and d != dest_demandee):
                continue
            if not dest_demandee and d in SUIVIES and random.Random(f"r{o}{d}{mois}{self.jour}").random() < 0.75:
                continue          # destination rare : souvent absente de la recherche générale
            base, km = self.prix_route(o, d)
            r = random.Random(f"{o}{d}{mois}{self.jour.toordinal()}")
            if r.random() < 0.12:     # pas de prix en cache ce mois-ci
                continue
            premier = date(a, m, 1)
            debut = max(premier, self.jour + timedelta(days=1))
            fin_mois = (date(a + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
            if debut > fin_mois:
                continue
            dep = debut + timedelta(days=r.randint(0, (fin_mois - debut).days))
            sejour = r.choice([3, 4, 5, 7, 7, 10, 14]) if km < 3000 else r.choice([7, 10, 12, 14, 16, 21])
            ret = dep + timedelta(days=sejour)
            proche = (dep - self.jour).days
            fact = SAISON[m] * (1 + r.uniform(-0.06, 0.1)) * (1.15 if proche < 14 else 1.0)
            prix = base * fact
            if any((ao, ad) == (o, d) for ao, ad, _ in AFFAIRES) and (self.fin - self.jour).days <= 1:
                prix = base if mois == f"{2027:04d}-{2:02d}" else base * 1.25 * fact
            compagnies = VILLES[d][5] or ["AF"]
            if km < 3000 and r.random() < 0.4:
                compagnies = DEPARTS[o][3] + compagnies
            escales = 0 if (km < 3500 and o in ("PAR", "BCN", "FRA", "LON", "GVA", "LYS")) else (1 if km < 12000 else 2)
            if o in ("SXB", "LUX", "STR", "BSL") and km > 2500:
                escales = max(escales, 1)
            aero_dep = r.choice(DEPARTS[o][0])
            vit = 780
            duree = int(km / vit * 60 + 40 + escales * r.randint(90, 240))
            data.append({
                "origin": o, "destination": d, "origin_airport": aero_dep, "destination_airport": d,
                "price": round(prix), "airline": r.choice(compagnies), "flight_number": str(r.randint(100, 9999)),
                "departure_at": f"{dep.isoformat()}T{r.randint(6, 21):02d}:{r.choice(['05', '20', '35', '50'])}:00+01:00",
                "return_at": f"{ret.isoformat()}T{r.randint(6, 21):02d}:{r.choice(['10', '25', '40', '55'])}:00+01:00",
                "transfers": escales, "return_transfers": escales,
                "duration_to": duree, "duration_back": duree + r.randint(-30, 60),
                "link": f"/search/{o}{dep.strftime('%d%m')}{d}{ret.strftime('%d%m')}1",
            })
        return {"success": True, "data": data, "currency": "eur"}


def main():
    sortie = Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "demo" / "data"
    if sortie.exists():
        shutil.rmtree(sortie)
    cfg = json.loads((RACINE / "config.json").read_text("utf-8"))
    fin = date(2026, 11, 27)
    debut = fin - timedelta(days=44)
    api = FausseAPI(debut, fin)
    jour = debut
    while jour <= fin:
        api.avancer(jour)
        collect.executer(cfg, "demo", jour, api.ref, fetch=api, dossier=sortie, demo=True, verbeux=(jour == fin))
        jour += timedelta(days=1)


if __name__ == "__main__":
    main()
