"""
Génère le widget « Résultats / Matchs à venir / Classements » du BCPB
à partir de l'API de la FFBB (api.ffbb.app, utilisée par l'application FFBB).

Sortie : site/index.html (page autonome, à intégrer en iframe dans Kalisport)
         site/data.json  (les mêmes données, pour d'autres usages)

Aucune donnée personnelle n'est demandée à l'API : uniquement les matchs,
scores, salles et classements.

Usage :  python generate.py
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

try:  # Utile derrière un proxy d'entreprise (certificats Windows) ; facultatif ailleurs.
    import truststore

    truststore.inject_into_ssl()
except ImportError:
    pass

# --------------------------------------------------------------------------
# Paramètres
# --------------------------------------------------------------------------
CLUB_ID = 8138  # « BITCHE (PAYS DE) » dans l'API FFBB
CLUB_NAME = "BITCHE (PAYS DE)"
SITE_URL = "https://bcpbitche.fr"
CLUB_LOGO = f"{SITE_URL}/public/10475/upload/images/clubs/logo-basket-club-du-pays-de-bitche-carre.png"

RESULTS_DAYS = 10  # résultats affichés : les N derniers jours
UPCOMING_DAYS = 10  # matchs à venir : les N prochains jours
STANDINGS_LOOKBACK_DAYS = 45  # poules « actives » : un match du club dans cette fenêtre

# Pour renommer une équipe si le nom calculé ne convient pas.
# Clé = nom calculé, valeur = nom voulu. Ex. : {"U11M": "U11M1"}
LABEL_OVERRIDES: dict[str, str] = {}

API = "https://api.ffbb.app"
USER_AGENT = "okhttp/4.12.0"
TZ = ZoneInfo("Europe/Paris")
OUT_DIR = Path(__file__).parent / "site"
TEMPLATE = Path(__file__).parent / "template.html"


# --------------------------------------------------------------------------
# Accès API
# --------------------------------------------------------------------------
def get_token(session: requests.Session) -> str:
    """Le jeton « public » de l'appli FFBB est exposé par /items/configuration."""
    r = session.get(f"{API}/items/configuration", timeout=30)
    r.raise_for_status()
    return r.json()["data"]["key_dh"]


def get_items(session: requests.Session, collection: str, **params) -> list[dict]:
    for k, v in list(params.items()):
        if isinstance(v, (dict, list)):
            params[k] = json.dumps(v)
    r = session.get(f"{API}/items/{collection}", params=params, timeout=60)
    r.raise_for_status()
    return r.json()["data"]


def fetch_matches(session: requests.Session, start: datetime, end: datetime) -> list[dict]:
    flt = {
        "_and": [
            {"_or": [{"idOrganismeEquipe1": {"_eq": CLUB_ID}}, {"idOrganismeEquipe2": {"_eq": CLUB_ID}}]},
            {"date_rencontre": {"_gte": start.strftime("%Y-%m-%dT00:00:00")}},
            {"date_rencontre": {"_lte": end.strftime("%Y-%m-%dT23:59:59")}},
        ]
    }
    fields = ",".join(
        [
            "id", "date_rencontre", "numeroJournee", "nomEquipe1", "nomEquipe2",
            "resultatEquipe1", "resultatEquipe2", "joue", "remise",
            "forfaitEquipe1", "forfaitEquipe2", "defautEquipe1", "defautEquipe2",
            "idOrganismeEquipe1", "idOrganismeEquipe2",
            "idPoule.id", "idPoule.nom", "competitionId.nom", "competitionId.code",
            "salle.libelle", "salle.cartographie.ville",
        ]
    )
    return get_items(session, "ffbbserver_rencontres", filter=flt, fields=fields, sort="date_rencontre", limit=500)


def fetch_standings(session: requests.Session, poule_ids: list[str]) -> list[dict]:
    if not poule_ids:
        return []
    fields = ",".join(
        [
            "id", "nom",
            "classements.position", "classements.points", "classements.matchJoues",
            "classements.gagnes", "classements.perdus", "classements.difference",
            "classements.organisme_nom", "classements.horsClassement",
        ]
    )
    return get_items(
        session, "ffbbserver_poules", filter={"id": {"_in": poule_ids}}, fields=fields, limit=len(poule_ids)
    )


# --------------------------------------------------------------------------
# Mise en forme
# --------------------------------------------------------------------------
SUFFIX_RE = re.compile(r"\s+-\s+(\d+)\s*$")


def team_number(team_name: str) -> int | None:
    m = SUFFIX_RE.search(team_name or "")
    return int(m.group(1)) if m else None


def strip_suffix(team_name: str) -> str:
    return SUFFIX_RE.sub("", team_name or "").strip()


def category(competition_name: str) -> tuple[str, str]:
    """Renvoie (catégorie, sexe) depuis le nom de compétition FFBB.
    Ex. « Départementale masculine U13 - Division 2 » -> ("U13", "M")
        « COUPE DU CREDIT MUTUEL - U15M - 3ème TE »   -> ("U15", "M")
        « Départementale féminine seniors - Division 4 » -> ("SE", "F")"""
    n = (competition_name or "").upper()
    m = re.search(r"\bU(\d{1,2})\s*([MF])?\b", n)
    sex = "F" if ("FÉMININ" in n or "FEMININ" in n) else "M" if "MASCULIN" in n else None
    if m:
        return f"U{m.group(1)}", sex or m.group(2) or "M"
    return "SE", sex or ("F" if re.search(r"\bSF\b|\bDF\d", n) else "M")


def is_cup(competition_name: str) -> bool:
    return "COUPE" in (competition_name or "").upper() or "TROPHEE" in (competition_name or "").upper()


def build_labeler(matches: list[dict]):
    """Construit une fonction qui donne un nom « maison » à chaque équipe du club,
    proche des noms Kalisport (Seniors Masculins 1, U11M2, U15F…)."""
    numbered = defaultdict(set)  # (cat, sexe) -> numéros vus
    for m in matches:
        cat = category((m.get("competitionId") or {}).get("nom"))
        for side in (1, 2):
            if is_club(m, side):
                n = team_number(m.get(f"nomEquipe{side}"))
                numbered[cat].add(n)

    def label(team_name: str, competition_name: str) -> str:
        cat, sex = category(competition_name)
        n = team_number(team_name)
        several = len(numbered[(cat, sex)] - {None}) > 0 and len(numbered[(cat, sex)]) > 1
        if cat == "SE":
            txt = f"Seniors {'Féminines' if sex == 'F' else 'Masculins'} {n or 1}"
        else:
            txt = f"{cat}{sex}" + (str(n or 1) if (n or several) else "")
        return LABEL_OVERRIDES.get(txt, txt)

    return label


def is_club(m: dict, side: int) -> bool:
    # L'API renvoie les identifiants tantôt en texte, tantôt en nombre.
    return str(m.get(f"idOrganismeEquipe{side}")) == str(CLUB_ID)


def score_side(m: dict, side: int) -> str:
    if m.get(f"forfaitEquipe{side}"):
        return "F"
    if m.get(f"defautEquipe{side}"):
        return "D"
    v = m.get(f"resultatEquipe{side}")
    return "" if v is None else str(v)


def to_local(dt_str: str) -> datetime:
    # L'API renvoie l'heure locale sans fuseau.
    return datetime.fromisoformat(dt_str).replace(tzinfo=TZ)


def prepare(matches: list[dict], standings: list[dict], now: datetime) -> dict:
    label = build_labeler(matches)
    results, upcoming = [], []
    poule_titles: dict[str, dict] = {}

    for m in matches:
        comp = m.get("competitionId") or {}
        dt = to_local(m["date_rencontre"])
        home_is_club = is_club(m, 1)
        club_side = 1 if home_is_club else 2
        team1 = label(m["nomEquipe1"], comp.get("nom")) if home_is_club else m["nomEquipe1"]
        team2 = label(m["nomEquipe2"], comp.get("nom")) if not home_is_club else m["nomEquipe2"]
        s1, s2 = score_side(m, 1), score_side(m, 2)
        played = bool(s1 or s2)

        outcome = None
        if played:
            if s1 == "F" or s1 == "D":
                outcome = "D" if club_side == 1 else "V"
            elif s2 == "F" or s2 == "D":
                outcome = "V" if club_side == 1 else "D"
            elif s1.isdigit() and s2.isdigit() and s1 != s2:
                club_won = (int(s1) > int(s2)) == (club_side == 1)
                outcome = "V" if club_won else "D"

        salle = m.get("salle") or {}
        row = {
            "date": dt.isoformat(),
            "home": team1,
            "away": team2,
            "homeIsClub": home_is_club,
            "score1": s1,
            "score2": s2,
            "outcome": outcome,
            "type": "Coupe" if is_cup(comp.get("nom")) else "Champ.",
            "competition": comp.get("nom"),
            "journee": m.get("numeroJournee"),
            "salle": " – ".join(x for x in [salle.get("libelle"), (salle.get("cartographie") or {}).get("ville")] if x),
        }

        poule = m.get("idPoule") or {}
        if poule.get("id") and not is_cup(comp.get("nom")):
            club_team = m["nomEquipe1"] if home_is_club else m["nomEquipe2"]
            poule_titles[str(poule["id"])] = {
                "team": label(club_team, comp.get("nom")),
                "teamFfbb": club_team,
                "competition": comp.get("nom"),
                "poule": poule.get("nom"),
            }

        if m.get("remise"):
            continue  # match reporté : date à refixer, on ne l'affiche pas
        if dt <= now and played:
            if dt >= now - timedelta(days=RESULTS_DAYS):
                results.append(row)
        elif dt >= now - timedelta(hours=3) and dt <= now + timedelta(days=UPCOMING_DAYS):
            upcoming.append(row)
        elif dt < now and not played and (dt.hour, dt.minute) == (0, 0):
            continue  # pas d'horaire fixé et pas de score : match à reprogrammer
        elif dt < now and not played and dt >= now - timedelta(days=RESULTS_DAYS):
            row["pending"] = True  # joué mais score pas encore transmis
            results.append(row)

    tables = []
    for p in standings:
        meta = poule_titles.get(str(p["id"]))
        if not meta:
            continue
        rows = sorted(
            (
                {
                    "pos": int(c.get("position") or 0),
                    "team": c.get("organisme_nom") or "",
                    "pts": int(c.get("points") or 0),
                    "j": int(c.get("matchJoues") or 0),
                    "g": int(c.get("gagnes") or 0),
                    "p": int(c.get("perdus") or 0),
                    "diff": int(c.get("difference") or 0),
                    "isClub": strip_suffix(c.get("organisme_nom") or "") == CLUB_NAME
                    and (c.get("organisme_nom") or "") == meta["teamFfbb"],
                }
                for c in (p.get("classements") or [])
                if not c.get("horsClassement")
            ),
            key=lambda r: r["pos"],
        )
        if not rows:
            continue
        # Si le nom exact n'a pas matché (équipe sans numéro), on se rabat sur le nom du club.
        if not any(r["isClub"] for r in rows):
            for r in rows:
                r["isClub"] = strip_suffix(r["team"]) == CLUB_NAME
        if not any(r["j"] for r in rows):
            continue  # poule pas encore commencée
        tables.append({**{k: v for k, v in meta.items() if k != "teamFfbb"}, "rows": rows})

    def team_order(t):
        cat, sex = category(t["competition"])
        return (0 if cat == "SE" else 1, -int(cat[1:]) if cat != "SE" else 0, sex, t["team"])

    tables.sort(key=team_order)
    results.sort(key=lambda r: r["date"], reverse=True)
    upcoming.sort(key=lambda r: r["date"])
    return {
        "generatedAt": now.isoformat(),
        "club": {"name": "BCPB", "logo": CLUB_LOGO, "site": SITE_URL},
        "results": results,
        "upcoming": upcoming,
        "standings": tables,
    }


def render(data: dict) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return tpl.replace("/*__DATA__*/null", payload)


def main() -> int:
    now = datetime.now(TZ)
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    s.headers["Authorization"] = f"Bearer {get_token(s)}"

    start = now - timedelta(days=max(RESULTS_DAYS, STANDINGS_LOOKBACK_DAYS))
    end = now + timedelta(days=UPCOMING_DAYS)
    matches = fetch_matches(s, start, end)

    recent_poules = sorted(
        {
            str(m["idPoule"]["id"])
            for m in matches
            if m.get("idPoule") and to_local(m["date_rencontre"]) >= now - timedelta(days=STANDINGS_LOOKBACK_DAYS)
        }
    )
    standings = fetch_standings(s, recent_poules)
    data = prepare(matches, standings, now)

    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT_DIR / "index.html").write_text(render(data), encoding="utf-8")
    print(
        f"OK – {len(data['results'])} résultats, {len(data['upcoming'])} matchs à venir, "
        f"{len(data['standings'])} classements – {now:%d/%m/%Y %H:%M}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
