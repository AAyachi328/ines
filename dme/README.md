# DME – Boîtier de gestion moteur pour la course

Projet personnel : comprendre les stratégies de gestion moteur d'un calculateur BMW **Siemens MS43** (moteur **M54B30**), pour s'en inspirer et construire un boîtier de course.

> ⚠️ Usage sur circuit uniquement. Un calculateur sans dépollution n'est pas homologable pour la route.

## Le calculateur de référence

| Élément | Valeur |
|---|---|
| Calculateur | Siemens MS43 |
| Version logicielle | 430056 |
| Moteur | BMW M54B30 (6 cylindres en ligne, 2 979 cm³) |
| Processeur | Infineon C167CR-LM (16 bits, famille C166) |
| Flash | 29F400, dump complet de 512 Ko |
| Zone de calibration | dernier bloc de 64 Ko (décalage 0x70000 dans le full flash) |

Fonctions gérées par le MS43 : papillon motorisé (EML/EDK), débitmètre à film chaud, double VANOS, injection séquentielle, allumage, régulation de cliquetis cylindre par cylindre, lambda, ralenti.

## Contenu du dossier

| Fichier | Rôle |
|---|---|
| `README.md` | Ce fichier |
| `index.html` | Simulateur interactif (banc moteur virtuel), à ouvrir dans un navigateur |

## Le simulateur

Page web autonome (aucune dépendance) qui recalcule 20 fois par seconde la chaîne de calcul d'un DME :

1. Pédale → ouverture du papillon motorisé
2. Pression collecteur → taux de remplissage (avec effet VANOS)
3. Masse d'air par cylindre → **charge relative rl**
4. Lambda de consigne (enrichissement pleine charge) et enrichissement à froid
5. Masse de carburant → **temps d'injection ti** (avec temps mort selon la tension batterie)
6. **Avance** : cartographie de base + corrections air, eau et réglage
7. **Régulation de cliquetis** par cylindre : retrait de 3° par cliquetis (12° maxi), récupération de 1,2°/s
8. **VANOS** admission et échappement : consigne cartographiée, position réelle avec retard (plus lent à froid)

Réglages : régime (imposé, comme sur un banc), pédale, température d'air, température d'eau, tension batterie, indice d'octane, avance ajoutée. Interrupteurs pour couper la régulation de cliquetis et le VANOS.

> Les cartographies du simulateur sont des formules plausibles pour un M54, **pas les vraies tables du 430056**.

## Sur quoi repose le simulateur

**Rien dans le simulateur ne vient du dump ni du XDF 430056.** C'est un modèle pédagogique : la structure et la physique sont justes, les chiffres sont des estimations.

### 1. Sources vérifiées
- **Liste des fonctions** : documentation de formation BMW (ST055, ST034). Elle énumère ce que gère le MS43 (papillon motorisé, débitmètre à film chaud, double VANOS, allumage, cliquetis, lambda). Elle donne la structure du simulateur, pas les valeurs.
- **Le moteur** : M54B30, 3 litres, 6 cylindres.

### 2. Physique et principes généraux de gestion moteur
- Masse d'air par cylindre : loi des gaz parfaits (pression collecteur, température de l'air, cylindrée unitaire, taux de remplissage).
- **Charge relative rl** (notion Bosch / Siemens) : air réellement aspiré, rapporté à un cylindre rempli d'air dans les conditions de référence (0 °C, 1013 hPa).
- Carburant = air / (14,7 × lambda de consigne).
- Temps d'injection = masse de carburant / débit injecteur + temps mort (qui augmente quand la tension batterie baisse).
- Régulation de cliquetis : retrait d'avance sur le seul cylindre qui cogne, puis récupération progressive.
- VANOS : consigne cartographiée selon régime et charge, came qui la suit avec un retard (plus lent quand l'huile est froide).

### 3. Valeurs inventées pour être plausibles (à remplacer)
- **Cartographies d'avance et de VANOS** : formules avec des ordres de grandeur réalistes (≈ 13° au ralenti, ≈ 18° à pleine charge à 4000 tr/min).
- **Pédale → papillon → pression collecteur**, et courbe de remplissage selon le régime.
- **Limite de cliquetis** et effet de l'octane et des températures.
- **Réglages de la régulation de cliquetis** : 3° par cliquetis, 12° maxi, 1,2°/s de récupération (valeurs typiques, pas celles du MS43).
- **Débit des injecteurs** (≈ 220 cm³/min) et temps mort : supposés, non vérifiés pour le M54.
- **Enrichissements** : pleine charge vers lambda 0,88, moteur froid.
- **Calcul du couple** (point d'avance optimal, frottements) : calé pour ≈ 300 Nm, valeur d'usine du M54B30.

**Prochaine étape** : remplacer les éléments de la partie 3 par les tables lues dans le dump avec TunerPro, en commençant par les cartographies d'avance et de VANOS.

## Feuille de route

- [x] Simulateur des stratégies de base
- [ ] Relever les vraies cartographies du 430056 (TunerPro + XDF) et les injecter dans le simulateur
- [ ] Désassembler les routines clés (calcul de charge, cliquetis, VANOS) – IDA avec `c166.cfg` MS43, ou Ghidra + module C166
- [ ] Choisir la plateforme matérielle (rusEFI recommandé : papillon motorisé + VVT)
- [ ] Porter / adapter les stratégies dans le firmware rusEFI
- [ ] Sécurité papillon motorisé : 2 capteurs pédale, 2 capteurs papillon, contrôle de cohérence, coupure

## Outils

- **TunerPro** + XDF 430056 : lecture des cartographies
- **IDA Home / Pro** (C166 supporté) ou **Ghidra** (module C166 communautaire) : lecture du code
- **rusEFI** : base open source du boîtier (C/C++, GPL)
- **REA** (github.com/morluto/rea) : faire interroger IDA/Ghidra par un agent IA – utile surtout pour les calculateurs TriCore

## Ressources

- Wiki MS4X : https://www.ms4x.net
- Définitions MS43 : https://github.com/ba114/Siemens-MS43
- Forum RomRaider, fil « MS43 – Finding maps in IDA Pro? » (carte mémoire et cfg IDA)
- Documentation de formation BMW ST055 / ST034 (archive.org) : description des fonctions MS42/MS43
- Bosch, *Gasoline Engine Management* : théorie (modèle de couple, lambda, cliquetis)
- rusEFI : https://rusefi.com

## Rappels

- Recalculer les checksums avant tout flash d'un MS43 modifié.
- Le C167 n'a pas de décompilateur : le code se lit en assembleur.
