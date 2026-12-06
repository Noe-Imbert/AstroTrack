# Générateur du fichier astrotrack/sql/02_data.sql

from datetime import datetime, timedelta
from pathlib import Path
import random


def esc(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def generate() -> str:
    rng = random.Random(42)
    lines: list[str] = [
        "-- ============================================================================",
        "-- AstroTrack — 02_data.sql",
        "-- Jeu de données réaliste (> 320 observations) généré de façon déterministe.",
        "-- Inclut les 3 profils (AMATEUR, CHERCHEUR, ADMIN) et les cas de test métier.",
        "-- ============================================================================",
        "",
        "-- 1. Catégories (5 domaines astronomiques)",
        "INSERT INTO public.categorie (nom_categorie, code_type, description) VALUES",
        "    ('Nébuleuse',        'NEBULEUSE', 'Nuages de gaz ionisé et poussières interstellaires.'),",
        "    ('Galaxie',          'GALAXIE',   'Systèmes d''étoiles, gaz, poussières et matière noire.'),",
        "    ('Planète',          'PLANETE',   'Corps célestes orbitant autour du Soleil.'),",
        "    ('Amas d''étoiles',  'AMAS',      'Groupements d''étoiles liées par la gravitation.'),",
        "    ('Lune / Satellite', 'AUTRE',     'Satellites naturels et corps du système solaire.');",
        "",
        "-- 2. Utilisateurs (6 comptes couvrant les 3 rôles : AMATEUR, CHERCHEUR, ADMIN)",
        "INSERT INTO public.utilisateur (nom, email, mot_de_passe, pseudo, role, affiliation, specialite, domaine_categorie_id, score_reputation, avatar_initiales) VALUES",
        "    ('Lucas Moreau',       'lucas.moreau@astro-haute-provence.fr', '$2b$12$demo_hash_user_1',  'Lucas_Moreau',   'AMATEUR',   'Observatoire Amateur de Haute-Provence', 'Ciel profond — Galaxies & Grand Champ',    2, 420, 'LM'),",
        "    ('Camille Laurent',    'camille.laurent@astro-lyon.org',       '$2b$12$demo_hash_user_2',  'Camille_Astro',  'AMATEUR',   'Société Astronomique de Lyon',           'Nébuleuses en émission H-alpha / SHO',     1, 315, 'CL'),",
        "    ('Dr. Éléna Vance',    'elena.vance@obspm.fr',                 '$2b$12$demo_hash_user_3',  'Elena_Vance',    'CHERCHEUR', 'CNRS — Observatoire de Paris-Meudon',    'Photométrie extragalactique & Galaxies',   2, 690, 'EV'),",
        "    ('Pr. Marc Delacroix', 'marc.delacroix@iap.fr',                '$2b$12$demo_hash_user_4',  'Marc_Delacroix', 'CHERCHEUR', 'Institut d''Astrophysique de Paris',     'Régions HII & Spectroscopie nébulaire',    1, 640, 'MD'),",
        "    ('Dr. Sophie Kergoat', 'sophie.kergoat@oca.eu',                '$2b$12$demo_hash_user_5',  'Sophie_Kergoat', 'CHERCHEUR', 'Observatoire de la Côte d''Azur',        'Amas stellaires & Imagerie planétaire',    4, 510, 'SK'),",
        "    ('Admin AstroTrack',   'admin@astrotrack.science',             '$2b$12$demo_hash_admin_6', 'Admin_Cosmos',   'ADMIN',     'Direction Technique AstroTrack',         'Administration & Supervision BDD',         NULL, 800, 'AD');",
        "",
        "-- 3. Équipements optiques (10 modèles)",
        "INSERT INTO public.equipement (nom_modele, type_equipement) VALUES",
        "    ('Askar FRA400 f/5.6',               'Lunette apochromatique'),",
        "    ('ZWO ASI2600MC Pro',                'Caméra CMOS refroidie'),",
        "    ('Newton Sky-Watcher 200/800 f/4',   'Télescope Newton'),",
        "    ('ZWO ASI294MM Pro (HaRGB)',         'Caméra CMOS monochrome'),",
        "    ('Lunette Esprit 100ED',             'Lunette apochromatique'),",
        "    ('Filtre Optolong L-Ultimate 3nm',   'Filtre bi-bande'),",
        "    ('Celestron EdgeHD 8\"',             'Télescope Schmidt-Cassegrain'),",
        "    ('ZWO ASI533MC Pro',                 'Caméra CMOS couleur'),",
        "    ('Monture EQ6-R Pro',                'Monture équatoriale'),",
        "    ('Ritchey-Chrétien 250mm + CCD',     'Télescope photométrique');",
        "",
        "-- 4. Corps célestes (11 objets : les 10 du catalogue initial + NGC 2237)",
        "INSERT INTO public.corps_celeste (code_catalogue, nom_commun, constellation, ascension_droite, declinaison, magnitude_apparente, id_categorie) VALUES",
        "    ('M31',      'Galaxie d''Andromède',      'Andromède',        '00h 42m 44s', '+41° 16'' 09\"',   3.44, 2),",
        "    ('M42',      'Grande Nébuleuse d''Orion', 'Orion',            '05h 35m 17s', '-05° 23'' 28\"',   4.00, 1),",
        "    ('NGC 2237', 'Nébuleuse de la Rosette',   'Licorne',          '06h 31m 55s', '+04° 56'' 34\"',   9.00, 1),",
        "    ('M51',      'Galaxie du Tourbillon',     'Chiens de Chasse', '13h 29m 52s', '+47° 11'' 43\"',   8.40, 2),",
        "    ('M45',      'Amas des Pléiades',         'Taureau',          '03h 47m 24s', '+24° 07'' 00\"',   1.60, 4),",
        "    ('M57',      'Nébuleuse de la Lyre',      'Lyre',             '18h 53m 35s', '+33° 01'' 45\"',   8.80, 1),",
        "    ('JUP',      'Jupiter',                   'Taureau',          '02h 13m 00s', '+12° 45'' 00\"',  -2.70, 3),",
        "    ('M13',      'Amas d''Hercule',           'Hercule',          '16h 41m 41s', '+36° 27'' 36\"',   5.80, 4),",
        "    ('M8',       'Nébuleuse de la Lagune',    'Sagittaire',       '18h 03m 37s', '-24° 23'' 12\"',   6.00, 1),",
        "    ('SAT',      'Saturne',                   'Verseau',          '22h 10m 00s', '-14° 30'' 00\"',   0.20, 3),",
        "    ('LUNE',     'La Lune',                   'Écliptique',       '00h 00m 00s', '+00° 00'' 00\"', -12.74, 5);",
        "",
        "-- 5. Observations de référence (IDs 1 à 9 : scénarios clés RLS, 403, 400)",
        "INSERT INTO public.observation (titre, date_obs, date_creation, statut_validation, chemin_photo, ra, declinaison, temps_exposition_sec, indice_bortle, notes_techniques, id_utilisateur, id_corps) VALUES",
        "    ('Bandes de poussière et noyau galactique',       '2026-10-18 22:15:00', '2026-10-19', 'VALIDEE',   '/photos/obs_2_corps_2.jpg',  '00h 42m 44s', '+41° 16'' 12\"', 15600, 3, '52 x 300s, autoguidage PHD2 RMS 0.48\", calibration Darks/Flats/Bias.', 1, 1),",
        "    ('Cœur du Trapèze en composition HDR',            '2026-11-02 23:40:00', '2026-11-03', 'VALIDEE',   '/photos/obs_1_corps_1.jpg',  '05h 35m 17s', '-05° 23'' 30\"', 10800, 4, 'Fusion HDR 15s + 180s pour préserver les étoiles du Trapèze.', 2, 2),",
        "    ('Filaments H-alpha périphériques',               '2026-11-12 21:30:00', '2026-11-13', 'SOUMISE',   '/photos/obs_5_corps_6.jpg',  '06h 31m 56s', '+04° 56'' 40\"', 14400, 4, '48 x 300s sous ciel stable, FWHM moyen 2.1\", prête pour certification.', 1, 3),",
        "    ('Pont de marée vers NGC 5195',                   '2026-11-15 23:10:00', '2026-11-16', 'SOUMISE',   '/photos/obs_3_corps_7.jpg',  '13h 29m 53s', '+47° 11'' 40\"',  9000, 5, '30 x 300s, 1 seule évaluation enregistrée pour l''instant.', 2, 4),",
        "    ('Grand champ sous ciel périurbain',              '2026-11-18 21:05:00', '2026-11-19', 'SOUMISE',   '/photos/obs_15_corps_1.jpg', '05h 35m 20s', '-05° 24'' 00\"',  1800, 8, 'Session rapide en zone urbaine, fort bruit thermique et cœur saturé.', 1, 2),",
        "    ('Calibration photométrique bande V',             '2026-11-20 22:50:00', '2026-11-21', 'SOUMISE',   '/photos/obs_9_corps_7.jpg',  '13h 29m 52s', '+47° 11'' 43\"',  7200, 2, 'Acquisition de référence Dr. Vance — déclenche 403 en cas d''auto-évaluation.', 3, 4),",
        "    ('Empilement H-alpha complémentaire en cours',    '2026-11-24 20:45:00', '2026-11-24', 'BROUILLON', '/photos/obs_11_corps_2.jpg', '00h 42m 44s', '+41° 16'' 09\"',  5400, 3, 'Brouillon privé Lucas (RLS) : calibration des flats à finaliser.', 1, 1),",
        "    ('Palette Hubble SHO préliminaire',               '2026-11-25 22:20:00', '2026-11-25', 'BROUILLON', '/photos/obs_33_corps_6.jpg', '06h 31m 55s', '+04° 56'' 34\"',  6000, 4, 'Brouillon privé Camille (RLS) : manque 2h sur la couche OIII.', 2, 3),",
        "    ('Pose courte affectée par passage nuageux',      '2026-10-05 21:00:00', '2026-10-06', 'REJETEE',   '/photos/obs_6_corps_9.jpg',  '03h 47m 24s', '+24° 07'' 00\"',   600, 7, 'Voile nuageux dense et défaut de suivi en ascension droite.', 2, 5);",
        "",
    ]

    # Indexe les vraies photos présentes dans Site/backend/media/photos selon l'ID d'objet d'origine
    photos_dir = Path(__file__).resolve().parent.parent / "Site" / "backend" / "media" / "photos"
    photos_by_orig_corps: dict[int, list[str]] = {}
    if photos_dir.exists():
        for p in sorted(photos_dir.iterdir()):
            if p.is_file() and "_corps_" in p.stem:
                try:
                    orig_id = int(p.stem.split("_corps_")[-1])
                    photos_by_orig_corps.setdefault(orig_id, []).append(f"/photos/{p.name}")
                except ValueError:
                    pass

    # Correspondance (id_corps_nouveau, code, nom, ra, dec, fallback_img, orig_corps_id_dans_photos)
    # Seuls les corps ayant des photos dédiées (orig_id exclusif) sont éligibles à VALIDEE.
    corps_meta_raw = [
        (1, "M31", "Galaxie d'Andromède", "00h 42m 44s", "+41° 16' 09\"", ["/photos/obs_2_corps_2.jpg"], 2),
        (2, "M42", "Grande Nébuleuse d'Orion", "05h 35m 17s", "-05° 23' 28\"", ["/photos/obs_1_corps_1.jpg"], 1),
        (3, "NGC 2237", "Nébuleuse de la Rosette", "06h 31m 55s", "+04° 56' 34\"", ["/photos/obs_5_corps_6.jpg"], None),
        (4, "M51", "Galaxie du Tourbillon", "13h 29m 52s", "+47° 11' 43\"", ["/photos/obs_3_corps_7.jpg"], 7),
        (5, "M45", "Amas des Pléiades", "03h 47m 24s", "+24° 07' 00\"", ["/photos/obs_6_corps_9.jpg"], 9),
        (6, "M57", "Nébuleuse de la Lyre", "18h 53m 35s", "+33° 01' 45\"", ["/photos/obs_10_corps_3.jpg"], 3),
        (7, "JUP", "Jupiter", "02h 13m 00s", "+12° 45' 00\"", ["/photos/obs_12_corps_4.jpg"], 4),
        (8, "M13", "Amas d'Hercule", "16h 41m 41s", "+36° 27' 36\"", ["/photos/obs_23_corps_9.jpg"], None),
        (9, "M8", "Nébuleuse de la Lagune", "18h 03m 37s", "-24° 23' 12\"", ["/photos/obs_5_corps_6.jpg"], 6),
        (10, "SAT", "Saturne", "22h 10m 00s", "-14° 30' 00\"", ["/photos/obs_17_corps_8.jpg"], 8),
        (11, "LUNE", "La Lune", "00h 00m 00s", "+00° 00' 00\"", ["/photos/obs_51_corps_10.jpg"], 10),
    ]
    corps_meta = [
        (cid, code, nom, ra, dec, photos_by_orig_corps.get(orig_id, fallback) if orig_id else fallback)
        for cid, code, nom, ra, dec, fallback, orig_id in corps_meta_raw
    ]

    techniques = [
        "Pose longue LRGB",
        "Intégration H-alpha bi-bande",
        "Composition HDR cœur détaillé",
        "Suivi autoguidé sous ciel sec",
        "Empilement haute dynamique",
        "Acquisition photométrique calibrée",
        "Session ciel profond grand champ",
        "Série multi-nuits filtrée",
    ]
    notes_pool = [
        "Calibration complète Darks/Flats/Bias, retrait de gradient linéaire.",
        "Seeing estimé à 1.8\", autoguidage stable RMS < 0.55\".",
        "Empilement par moyenne pondérée (PixInsight / Siril), bruit réduit.",
        "Légère humidité en fin de nuit, 10% des brutes écartées.",
        "Filtre étroit 3nm pour isoler les filaments H-alpha.",
    ]
    eval_comments_good = [
        "Excellente résolution des structures fines et astrométrie cohérente.",
        "Fond de ciel très propre, rapport signal/bruit remarquable.",
        "Calibration chromatique maîtrisée et étoiles rondes jusque dans les coins.",
        "Très bonne dynamique sur le cœur sans saturation.",
        "Acquisition exploitable scientifiquement, suivi précis.",
    ]
    eval_comments_low = [
        "Gradient de pollution lumineuse trop prononcé pour certification.",
        "Rapport signal/bruit insuffisant et léger défaut de mise au point.",
        "Temps d'exposition trop court, trame résiduelle visible.",
    ]

    # Générer 311 observations supplémentaires (total = 320 observations)
    # Garantie : chaque observation VALIDEE reçoit une photo UNIQUE (aucun doublon dans l'Explorateur)
    all_unique_photos = [
        f"/photos/{p.name}"
        for p in sorted(photos_dir.iterdir())
        if p.is_file()
    ]
    used_validee_photos = {"/photos/obs_2_corps_2.jpg", "/photos/obs_1_corps_1.jpg"}
    unused_by_orig: dict[int, list[str]] = {
        k: [u for u in v if u not in used_validee_photos]
        for k, v in photos_by_orig_corps.items()
    }
    remaining_global_photos = [u for u in all_unique_photos if u not in used_validee_photos]

    total_obs = 320
    start_dt = datetime(2025, 11, 1, 20, 0, 0)
    obs_values: list[str] = []
    obs_meta: dict[int, tuple[int, str]] = {
        1: (1, "VALIDEE"),
        2: (2, "VALIDEE"),
        3: (1, "SOUMISE"),
        4: (2, "SOUMISE"),
        5: (1, "SOUMISE"),
        6: (3, "SOUMISE"),
        7: (1, "BROUILLON"),
        8: (2, "BROUILLON"),
        9: (2, "REJETEE"),
    }

    for obs_id in range(10, total_obs + 1):
        corps_id, code, _nom, ra, dec, img_pool = rng.choice(corps_meta)
        orig_id = next((o for cid, _, _, _, _, _, o in corps_meta_raw if cid == corps_id), None)
        auteur_id = rng.choices([1, 2, 3, 4, 5], weights=[40, 35, 10, 8, 7])[0]

        # On ne passe en VALIDEE QUE si ce corps précis possède encore sa propre photo inutilisée
        own_pool = [u for u in unused_by_orig.get(orig_id or -1, []) if u in remaining_global_photos]
        if own_pool:
            statut = rng.choices(
                ["VALIDEE", "SOUMISE", "REJETEE", "BROUILLON"],
                weights=[45, 25, 18, 12],
            )[0]
        else:
            statut = rng.choices(
                ["SOUMISE", "REJETEE", "BROUILLON"],
                weights=[45, 30, 25],
            )[0]

        if statut == "VALIDEE":
            img = own_pool[0]
            unused_by_orig[orig_id].remove(img)
            remaining_global_photos.remove(img)
        else:
            img = rng.choice(img_pool)
        dt = start_dt + timedelta(days=rng.randint(0, 360), hours=rng.randint(0, 5), minutes=rng.randint(0, 59))
        expo = rng.choice([300, 600, 900, 1800, 3600, 5400, 7200, 10800, 14400])
        bortle = rng.randint(2, 7) if statut != "REJETEE" else rng.randint(5, 9)
        titre = f"{rng.choice(techniques)} #{obs_id}"
        notes = rng.choice(notes_pool)
        obs_meta[obs_id] = (auteur_id, statut)
        obs_values.append(
            f"    ({esc(titre)}, {esc(dt.strftime('%Y-%m-%d %H:%M:%S'))}, {esc(dt.strftime('%Y-%m-%d'))}, "
            f"{esc(statut)}, {esc(img)}, {esc(ra)}, {esc(dec)}, {expo}, {bortle}, {esc(notes)}, {auteur_id}, {corps_id})"
        )

    lines.append("-- 5b. Volume analytique (311 observations supplémentaires, total = 320)")
    lines.append(
        "INSERT INTO public.observation (titre, date_obs, date_creation, statut_validation, chemin_photo, ra, declinaison, temps_exposition_sec, indice_bortle, notes_techniques, id_utilisateur, id_corps) VALUES"
    )
    lines.append(",\n".join(obs_values) + ";")
    lines.append("")

    # 6. Liaisons N-N Observation_equipement
    oe_pairs: list[str] = [
        "    (1, 1)", "    (1, 2)",
        "    (2, 3)", "    (2, 4)",
        "    (3, 5)", "    (3, 6)",
        "    (4, 7)", "    (4, 8)",
        "    (5, 3)", "    (5, 9)",
        "    (6, 10)",
        "    (7, 1)", "    (7, 6)",
        "    (8, 3)", "    (8, 4)",
        "    (9, 5)", "    (9, 9)",
    ]
    for obs_id in range(10, total_obs + 1):
        chosen_eqs = rng.sample(range(1, 11), k=rng.choice([1, 2, 2, 3]))
        for eq_id in chosen_eqs:
            oe_pairs.append(f"    ({obs_id}, {eq_id})")

    lines.append("-- 6. Liaisons N-N Observation_equipement")
    lines.append("INSERT INTO public.observation_equipement (id_observation, id_equipement) VALUES")
    lines.append(",\n".join(oe_pairs) + ";")
    lines.append("")

    # 7. Évaluations scientifiques (IDs 1..9 scénarios précis + volume pour 10..320)
    eval_rows: list[str] = [
        "    (3, 1, 93, 'Excellente résolution des bandes de poussière et astrométrie irréprochable.', '2026-10-20 10:00:00')",
        "    (4, 1, 90, 'Fond de ciel très propre, rapport signal/bruit remarquable pour Bortle 3.', '2026-10-21 14:30:00')",
        "    (3, 2, 86, 'Fusion HDR maîtrisée sur le Trapèze, très bonne dynamique dans les zones HII.', '2026-11-04 09:15:00')",
        "    (4, 2, 90, 'Détails fins dans la barre d''Orion, calibration chromatique cohérente.', '2026-11-05 16:45:00')",
        "    (3, 3, 85, 'Globules de Bok bien définis, suivi précis. Prête pour certification.', '2026-11-14 11:00:00')",
        "    (4, 3, 84, 'Bon contraste H-alpha et étoiles rondes jusque dans les coins.', '2026-11-15 15:20:00')",
        "    (3, 4, 78, 'Bras spiraux nets, mais il manque une seconde évaluation indépendante.', '2026-11-17 10:10:00')",
        "    (3, 5, 54, 'Cœur fortement saturé et gradient de pollution lumineuse trop prononcé.', '2026-11-20 09:00:00')",
        "    (4, 5, 58, 'Temps d''intégration insuffisant en Bortle 8 pour exploitation scientifique.', '2026-11-21 11:30:00')",
        "    (4, 6, 92, 'Calibration photométrique de haute précision, profil PSF exemplaire.', '2026-11-22 13:00:00')",
        "    (3, 9, 38, 'Étoiles allongées et voile nuageux rendant la mesure inexploitable.', '2026-10-07 10:00:00')",
        "    (4, 9, 44, 'Rapport signal/bruit insuffisant, rejet justifié.', '2026-10-08 17:00:00')",
    ]

    chercheurs = [3, 4, 5]
    for obs_id in range(10, total_obs + 1):
        auteur_id, statut = obs_meta[obs_id]
        if statut == "BROUILLON":
            continue
        eligible = [c for c in chercheurs if c != auteur_id]
        if statut == "VALIDEE":
            k = min(len(eligible), rng.choice([2, 2, 3]))
            for ev_id in rng.sample(eligible, k=k):
                note = rng.randint(74, 98)
                comment = rng.choice(eval_comments_good)
                eval_rows.append(f"    ({ev_id}, {obs_id}, {note}, {esc(comment)}, '2026-10-15 12:00:00')")
        elif statut == "REJETEE":
            k = min(len(eligible), 2)
            for ev_id in rng.sample(eligible, k=k):
                note = rng.randint(28, 62)
                comment = rng.choice(eval_comments_low)
                eval_rows.append(f"    ({ev_id}, {obs_id}, {note}, {esc(comment)}, '2026-10-16 12:00:00')")
        elif statut == "SOUMISE":
            k = rng.choice([0, 1, 1, 2])
            if k > 0:
                for ev_id in rng.sample(eligible, k=min(k, len(eligible))):
                    note = rng.randint(60, 94)
                    comment = rng.choice(eval_comments_good if note >= 70 else eval_comments_low)
                    eval_rows.append(f"    ({ev_id}, {obs_id}, {note}, {esc(comment)}, '2026-11-10 12:00:00')")

    lines.append("-- 7. Évaluations scientifiques (notes 0..100, zéro auto-évaluation)")
    lines.append("INSERT INTO public.evalue (id_utilisateur, id_observation, note, commentaire, date_eval) VALUES")
    lines.append(",\n".join(eval_rows) + ";")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    out_path = Path(__file__).resolve().parent / "02_data.sql"
    sql_text = generate()
    out_path.write_text(sql_text, encoding="utf-8")
    print(f"Generated {out_path} ({len(sql_text.splitlines())} lines)")
