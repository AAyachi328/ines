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

1. Pédale → consigne du papillon motorisé (table réelle `ip_tps_sp_pvs__pvs__n`)
2. Pression collecteur → taux de remplissage (avec effet VANOS)
3. Masse d'air par cylindre → **charge relative rl**
4. Lambda de consigne (enrichissement pleine charge) et enrichissement à froid
5. Masse de carburant → **temps d'injection ti** (avec temps mort selon la tension batterie)
6. **Avance** : vraies cartographies 98 et 91 du 430056, mélangées selon l'**adaptation octane**, + corrections air, eau et réglage
7. **Régulation de cliquetis** par cylindre, réelle du 430056 : retrait de 3,0° (3,4° sous 1000 tr/min), puis récupération par petits pas après 10 à 16 combustions sans cliquetis ; seul le maximum de 12° est estimé
8. **VANOS** admission et échappement : consigne cartographiée, position réelle avec retard (plus lent à froid)

Réglages : régime (imposé, comme sur un banc), pédale, température d'air, température d'eau, tension batterie, indice d'octane, avance ajoutée. Interrupteurs pour couper la régulation de cliquetis et le VANOS.

> Les cartographies d'avance et le retrait par cliquetis sont les **vraies valeurs du 430056**. Le reste est encore estimé (voir ci-dessous).

## Sur quoi repose le simulateur

Modèle pédagogique : la structure et la physique sont justes ; les valeurs sont remplacées une à une par celles du calculateur, relevées avec TunerPro.

### 1. Valeurs réelles du 430056

| Table | Rôle | Format | Ce qu'on y voit |
|---|---|---|---|
| `ip_iga_ron_98_pl_ivvt__n__maf` | Avance de base, carburant 98 | 20 régimes (320–6500 tr/min) × 16 charges (50–700 mg d'air/cylindre) | De −9,8° (ralenti, pleine charge) à 35,6° (haut régime, faible charge) |
| `ip_iga_ron_91_pl_ivvt__n__maf` | Avance de base, carburant 91 | Mêmes axes | Jusqu'à ≈ 11° de moins à forte charge (3000 tr/min, 500 mg : 12,4° contre 23,6°) |
| `ip_tps_sp_pvs__pvs__n` | Consigne du papillon motorisé selon la pédale | 12 positions de pédale (1–78) × 12 régimes (96–6496 tr/min) | 0 à 81 (81 = grand ouvert, en fin de course). Nulle sous ≈ 15 % de pédale à bas régime ; à mi-course, moins d'ouverture au-dessus de 3500 tr/min |
| `ip_cam_sp_tco_1_in_pl__n__maf_iv` | Consigne VANOS admission (moteur chaud) | 16 régimes (600–6500 tr/min) × 12 charges (50–600 mg) | 126° au repos (ralenti, faible charge), jusqu'à 96° (30° d'avance) vers 2000–3500 tr/min à forte charge, retour vers 126° au-dessus de 5500 tr/min à pleine charge |
| `id_maf_tab` | Calibration du débitmètre : signal brut → débit d'air | 256 valeurs (code 0–255) | 0 à 1024 kg/h, courbe progressive ; ≈ 540 kg/h (code ≈ 213) à pleine charge 6000 tr/min |
| `id_iga_dec_knk_1__n` | Retrait d'avance par cliquetis | 6 régimes (992–4512 tr/min) | 3,4° sous 1000 tr/min, puis 3,0° |
| `id_iga_inc_knk__n` | Avance rendue par combustion après cliquetis | 16 régimes (480–6240 tr/min), °/seg | 0,122° à 480 tr/min, 0,047° à 3000, 0,009° au-dessus de 6000 |
| `id_iga_cycnr_tra_knk__n` | Combustions sans cliquetis avant de rendre l'avance | 4 régimes (704–4224 tr/min) | 10, 12, 14, 16 |

La table 98 a été vérifiée case par case contre un copier-coller TunerPro ; la 91 et la courbe de cliquetis ont été relevées sur capture d'écran.

**Ce que ces tables apprennent :**
- Valeurs multiples de 0,375° : tables codées sur 8 bits.
- L'axe de charge est la **masse d'air par cylindre (mg)**, issue du débitmètre.
- Très peu d'avance, voire du retard, sous 1000 tr/min à forte charge : protection contre le cliquetis.
- Le calculateur ne connaît pas l'octane : il glisse de la carto 98 vers la 91 selon le cliquetis détecté (adaptation).
- Cliquetis corrigé cylindre par cylindre, par pas fixes de 3°.

### 2. Tables relevées, rôle à confirmer

| Table | Adresse (bloc 64 Ko / dump 512 Ko) | Format | Valeurs |
|---|---|---|---|
| `ip_iga_aj_ron_91__n__maf` | 0x6B59 / 0x76B59 | 8 régimes (608–6208) × 6 charges (98–425 mg) | −7,5° à −24,4° |
| `ip_iga_aj_ron_98__n__maf` | 0x6B89 / 0x76B89 | Mêmes axes | −7,5° à −28,1° |

Même forme (maximum vers 2000–2500 tr/min à forte charge), la 98 plus négative que la 91. Ce n'est ni l'écart entre les cartos 98 et 91, ni une avance plancher commune. Hypothèse : limite de retrait de la régulation / adaptation du cliquetis, propre à chaque carburant. À confirmer en désassemblant le code qui lit ces adresses, ou auprès de la communauté MS4X.

### Le papillon motorisé (pédale → papillon)

Avec un papillon motorisé, la pédale n'ouvre pas directement le papillon : le calculateur lit une **consigne d'ouverture** dans `ip_tps_sp_pvs__pvs__n`, selon la position de la pédale et le régime.

- **Sous ≈ 15 % de pédale à bas régime, la consigne est nulle** : le papillon principal reste fermé, la régulation de ralenti fournit l'air.
- **La consigne monte progressivement jusqu'à 81**, atteint en fin de course (pédale 78), à tous les régimes : 81 correspond probablement au papillon grand ouvert.
- **À mi-course, moins d'ouverture à haut régime** : pédale 37,5 → 52,5 sous 2000 tr/min, 40 au-dessus de 3500 tr/min. La pédale exprime une demande de charge plutôt qu'un angle de papillon.
- **À très faible pédale et haut régime**, le papillon s'entrouvre légèrement (2 à 4).

| Pédale | Régime | Consigne |
|---|---|---|
| 35 % | 3000 tr/min | 40 |
| 35 % | 1500 tr/min | 45,8 |
| 10 % | 3000 tr/min | ≈ 0 |

Hypothèses du simulateur : la pédale (0–100 %) correspond directement à l'axe `pvs` ; 81 = 100 % d'ouverture ; air de ralenti fixé à 2,5 %.

Tables voisines :
- `ip_tps_sp_st_pvs__pvs_av` : consigne au démarrage (pédale 0 / 35 / 50 / 90 → 0 / 0 / 15 / 70).
- `ip_tps_sp_pvs_add_low_n__n_dif__` : ouverture ajoutée quand le régime tombe sous sa consigne, d'autant plus grande que l'écart est grand (écart −1216 tr/min → +1,25 à +6,5 ; écart +32 → 0). Second axe (−20 à 240) à identifier.

### La régulation de cliquetis

Le calculateur ne connaît pas la limite de cliquetis du moteur : il la découvre en la franchissant, et corrige **cylindre par cylindre**.

1. **Cliquetis détecté** sur un cylindre → retrait de **3,0°** (3,4° sous 1000 tr/min) sur ce cylindre seul (`id_iga_dec_knk_1__n`). En parallèle, l'adaptation octane glisse de la carto 98 vers la 91.
2. **Attente** de 10 à 16 combustions sans cliquetis sur ce cylindre, selon le régime (`id_iga_cycnr_tra_knk__n` : 10 à 700 tr/min, 12 à 1200, 14 à 2200, 16 au-dessus de 4200).
3. **Récupération** par petits pas à chaque combustion (`id_iga_inc_knk__n` : 0,122° à 480 tr/min, 0,047° vers 3000, 0,009° au-dessus de 6000).

| Régime | Récupération par cylindre |
|---|---|
| Ralenti | ≈ 0,5°/s |
| ≈ 3000 tr/min | ≈ 1,2°/s |
| ≈ 6000 tr/min | ≈ 0,5°/s |

Récupération la plus rapide en milieu de plage, prudente à très haut régime, où un cliquetis fait le plus de dégâts. Dans le simulateur, un cylindre retardé de 3,5° à 4000 tr/min revient à 0 en ≈ 3 s.

Hypothèse : « seg » = une combustion **du cylindre concerné**. Si c'était chaque allumage du moteur, la récupération serait 6 fois plus rapide ; le désassemblage permettrait de trancher. Le retrait maximum (12°) reste estimé.

### 3. Physique et principes généraux
- Masse d'air par cylindre : loi des gaz parfaits (pression collecteur, température d'air, cylindrée unitaire, remplissage).
- **Charge relative rl** (notion Bosch / Siemens) : air aspiré rapporté à un cylindre rempli dans les conditions de référence (0 °C, 1013 hPa).
- Carburant = air / (14,7 × lambda de consigne) ; temps d'injection = carburant / débit injecteur + temps mort.
- VANOS : consigne cartographiée, came qui la suit avec un retard (plus lent huile froide).
- Liste des fonctions : documentation de formation BMW (ST055, ST034).

### 4. Encore estimé

| Élément | Valeur actuelle | Table à relever |
|---|---|---|
| Retrait maximum | 12° | constante `c_iga_…knk…` |
| Vitesse de l'adaptation octane | −4 % par cliquetis, +2 %/s | `ip_iga_aj_ron_91/98__n__maf` et constantes associées |
| Consigne VANOS échappement ; variantes à froid (`tco_2`) et ralenti (`_is_`) | formule | `ip_cam_sp_tco_1_ex_pl__n__maf_iv`, `ip_cam_sp_tco_2_…`, `ip_cam_sp_…_is_…` |
| Injecteurs ; tension du débitmètre (code ÷ 255 × 5 V, supposé) | ≈ 220 cm³/min, 0,75 ms à 14 V | constantes injecteurs |
| Lambda de consigne, enrichissement à froid | λ 0,88 pleine charge, +45 % à 0 °C | tables `lam` |
| Papillon → pression collecteur, remplissage ; air de ralenti (2,5 %) ; échelle de la consigne papillon (supposée 81 = 100 %) | formules | pas de table directe (modèle physique) |
| Limite de cliquetis, couple, frottements | modèle simplifié | propriété du moteur, pas dans le calculateur |

### 5. Méthode et pièges
- **Bon XDF pour le bon logiciel** : un XDF MS42 sur un fichier MS43 affiche les noms, mais les valeurs sont fausses.
- **Bonne taille de fichier** : un XDF « 64 Ko » attend le seul bloc de calibration. Sur un dump de 512 Ko, extraire `0x70000–0x7FFFF` (fichier `_Partial.bin`), sinon TunerPro lit du code (axes à 8160 partout).
- **Contrôle visuel** : axes croissants et valeurs qui varient en douceur = lecture correcte.
- **Noms Siemens** : `c_` constante, `id_` courbe, `ip_` cartographie ; après `__`, les axes (`n` régime, `maf` charge, `tco` eau). `iga` allumage, `knk` cliquetis, `dec`/`inc` retirer/rendre.
- Le fichier étudié (`Logger_EWSSignatur_CHKSoff`) est déjà modifié ; un dump d'origine reste la référence.

## Feuille de route

- [x] Simulateur des stratégies de base
- [x] Cartographies d'avance 98 / 91, consigne papillon, consigne VANOS admission, régulation de cliquetis (retrait et récupération) et calibration du débitmètre réels intégrés
- [ ] Relever le reste (VANOS échappement, injecteurs, lambda, retrait maximum) et l'injecter dans le simulateur
- [ ] Identifier le rôle de `ip_iga_aj_ron_91/98`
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
