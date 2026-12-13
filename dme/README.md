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
| `tools/xdf.py` | Lecteur d'XDF TunerPro : lit tables et constantes directement dans un binaire |
| `data/tables_430056.json` | Toutes les tables utilisées par le simulateur, extraites du binaire 430056 |
| `data/MS430056_Logger_EWSSignatur_CHK5off_Partial.bin` | Bloc de calibration de 64 Ko (0x70000–0x7FFFF) du MS43 étudié — fichier **déjà modifié** (patch de logging, signature EWS, contrôle des checksums désactivé), ne pas flasher tel quel |
| `data/MS430056_64kb_Final_Eng.xdf` | Définition TunerPro pour le 430056 (auteur : Daniel_F., communauté MS4X, ms4x.net) |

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

> Toutes les tables du simulateur sont **lues directement dans le binaire 430056** (avance, cliquetis, VANOS, papillon, débitmètre, injection). Seule la physique du moteur est estimée (voir ci-dessous).

## Lire les tables soi-même

Le simulateur ne dépend plus de captures d'écran : `tools/xdf.py` lit l'XDF TunerPro (`MS430056_64kb_Final_Eng.xdf`) et le bloc de calibration de 64 Ko (`..._Partial.bin`), applique les équations de conversion (évaluation sûre, sans `eval`) et suit les axes liés.

```bash
cd dme
# lister les noms contenant un texte
python3 tools/xdf.py data/MS430056_64kb_Final_Eng.xdf data/MS430056_Logger_EWSSignatur_CHK5off_Partial.bin --find cam_sp
# afficher une table ou une constante
python3 tools/xdf.py data/MS430056_64kb_Final_Eng.xdf data/MS430056_Logger_EWSSignatur_CHK5off_Partial.bin ip_ti_fl__n
```

Depuis Python : `XDF(xdf, bin).table(nom)` renvoie `{x, y, z, unit, addr, desc}`, `XDF(...).const(nom)` la valeur d'une constante.

## Sur quoi repose le simulateur

Modèle pédagogique : la structure et la physique sont justes ; les valeurs sont remplacées une à une par celles du calculateur, relevées avec TunerPro.

### 1. Valeurs réelles du 430056

Lues directement dans le binaire avec l'XDF (auteur Daniel_F., 2015) : valeurs exactes, pleine résolution.

| Table | Rôle | Format | Valeurs |
|---|---|---|---|
| `ip_iga_tco_1_pl_ivvt__n__maf` | Avance de base, moteur chaud | 20 régimes × 16 charges | −4,1° à 40,1° |
| `ip_iga_optm_tco_1/2__n__maf` | Avance optimale (couple maximal) | 16 régimes × 12 charges | jusqu'à 58,1° (chaud) / 53,6° (froid) |
| `ip_iga_tco_is__tco` | Avance ajoutée au ralenti à froid | Courbe T eau | +3° à −30 °C, 0 au-dessus de 10 °C |
| `ip_iga_ron_98_pl_ivvt__n__maf` | Limite d'avance octane, carburant 98 | 20 régimes × 16 charges (mg) | −9,75° à 35,625° |
| `ip_iga_ron_91_pl_ivvt__n__maf` | Limite d'avance octane, carburant 91 | Mêmes axes | −16,875° à 35,625° |
| `id_iga_dec_knk_1__n` / `id_iga_inc_knk__n` / `id_iga_cycnr_tra_knk__n` | Retrait, récupération, attente après cliquetis | Courbes selon le régime | 3,0–3,375° ; 0,122–0,009° par combustion ; 10–16 combustions |
| `c_iga_knk_ad_max` / `c_iga_mv_knk_ron` | Retrait maximum / seuil de bascule 98→91 (interprété) | Constantes | −12° / −6° |
| `ip_tps_sp_pvs__pvs__n` | Consigne du papillon motorisé | 12 pédales × 12 régimes | 0 à 81 °TPS |
| `id_maf_tab` | Calibration du débitmètre | 256 valeurs | 0 à 1024 kg/h |
| `ip_ti_tco_1/2_pl_ivvt_1__n__maf` + `ip_ti_fac_tco__tco` | Temps d'injection de base chaud / froid et leur mélange | 16 régimes × 12 charges (35–700 mg) | 0,59 à 16,87 ms |
| `ip_ti_tco_wup__tco__tco_st` × `ip_ti_wup__n__maf` | Enrichissement de mise en température | 8 T eau × 3 T démarrage ; 8 × 8 | 0,88 à −30 °C → 0 à 85 °C ; pondération 0,14–0,96 |
| `ip_ti_fl__n` | Enrichissement pleine charge | Courbe selon le régime | +7,8 % à +22,3 % |
| `ip_ti_add_dly__vb` | Temps mort des injecteurs | 8 tensions | 0,77 ms à 12 V, 0,51 ms à 14 V, 0,34 ms à 16 V |
| `id_pvs_fl__n` / `id_pvs_fl_ivvt__n` / `c_tco_min_fl` | Seuils de pleine charge (injection / VANOS), température minimale | Courbes, constante | 45 → 66,5 °PVS ; 50 → 70 °PVS ; 72 °C |
| `ip_cam_sp_tco_1/2_in/ex_pl__n__maf_iv` | VANOS charge partielle, chaud / froid | 16 régimes × 12 charges | Admission 126° → 96° (chaud) / 89,6° (froid) ; échappement −105° → −84° |
| `ip_cam_sp_tco_1/2_in/ex_fl__n` | VANOS pleine charge | Courbes selon le régime | Admission jusqu'à 91,5° (chaud) / 85,5° (froid) vers 2500 tr/min ; échappement −103,5° à −85,9° |
| `ip_cam_sp_tco_1/2_in/ex_is__n__maf_iv` | VANOS ralenti | 6 régimes × 6 charges | Admission 126° → 104,25° ; échappement −105° → −92,6° |
| `ip_fac_cam_sp_in/ex_pl/is__tco__tco_st` | Mélange chaud / froid du VANOS | 8 × 8 températures | 1 (froid) sous ≈ 30 °C → 0 (chaud) à 84,75 °C |

### L'avance à l'allumage

Le MS43 a trois familles de cartographies d'avance :
- **la carto de base** `ip_iga_tco_1_pl_ivvt__n__maf` (moteur chaud, jusqu'à 40°) ;
- **deux cartos limites selon l'octane**, `ip_iga_ron_98` et `ip_iga_ron_91`, mélangées par l'adaptation octane ;
- **l'avance optimale** `ip_iga_optm_tco_1/2` (jusqu'à 58°), qui sert au modèle de couple.

Dans le simulateur, **avance appliquée = minimum (carto de base ; limite octane)** : la base presque partout, la limite octane à charge moyenne / forte vers 2000–4000 tr/min (jusqu'à 5,6° de moins à 3000 tr/min). Cette règle du minimum est une interprétation, à confirmer au désassemblage.

Aucune table de correction d'avance en régime établi selon la température d'air ou d'eau n'a été trouvée (la régulation de cliquetis s'en charge) ; seule `ip_iga_tco_is__tco` ajoute de l'avance au ralenti à froid.

### L'injection

Le MS43 ne calcule pas le carburant à partir d'un lambda de consigne : il **lit directement un temps d'injection** selon le régime et la masse d'air, dans deux tables moteur chaud / froid (`ip_ti_tco_1/2_pl_ivvt_1__n__maf`) mélangées par `ip_ti_fac_tco__tco` (0 % « chaud » à 30 °C, 100 % à 85 °C), l'enrichissement progressif à forte charge étant déjà inclus (≈ 0,019 ms/mg à faible charge, 0,023 à forte charge).
- **Pleine charge** (pédale ≥ `id_pvs_fl__n`, eau ≥ 72 °C) : × (1 + `ip_ti_fl__n`), soit +8 à +22 %.
- **Mise en température** : × (1 + `ip_ti_tco_wup`(T eau, T démarrage) × `ip_ti_wup`(régime, charge)) (multiplication interprétée).
- **Temps mort** ajouté selon la tension batterie (`ip_ti_add_dly__vb`).
- Dans le simulateur, λ est **déduit** du carburant injecté : ≈ 0,99 au ralenti, ≈ 0,86 à pleine charge (débit injecteur calé pour λ = 1 à 3000 tr/min / 250 mg, hypothèse).

### Le VANOS complet

Trois jeux de consignes : **charge partielle** (carte régime × charge), **pleine charge** (courbe selon le régime, au-delà de `id_pvs_fl_ivvt__n`), **ralenti** (petite carte). Chacun existe en version **moteur chaud** (`tco_1`) et **froid** (`tco_2`), mélangées par `ip_fac_cam_sp_…` (100 % froid sous ≈ 30 °C, 0 % à 85 °C) : `consigne = tco_1 + fac × (tco_2 − tco_1)`.
- Admission : repos 126°, jusqu'à 30° d'avance en charge partielle, 34,5° à pleine charge vers 2500 tr/min, retour au repos à 6500.
- Échappement : repos −105°, jusqu'à ≈ 21° de décalage à charge partielle moyenne (EGR interne).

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

| Élément | Valeur actuelle | Pourquoi |
|---|---|---|
| Pression collecteur, remplissage, effet du VANOS sur le remplissage | modèle physique simplifié | Propriétés du moteur (le MS43 mesure l'air au débitmètre) |
| Débit des injecteurs (pour calculer λ) | calé pour λ = 1 à 3000 tr/min, 250 mg | Absent de la calibration |
| Règle « avance = minimum (base ; limite octane) », T démarrage = T eau | interprétations | À confirmer au désassemblage |
| Vitesse de l'adaptation octane | −25 %/s, +2 %/s | À trouver au désassemblage |
| Vitesse de la came VANOS | 0,15 s (0,7 s à froid) | Hydraulique |
| Échelle pédale (0–100 % → 0–78 °PVS), air de ralenti 2,5 % | hypothèses | À confirmer |
| Limite de cliquetis, couple, frottements | modèle simplifié | Propriétés du moteur |

### 5. Méthode et pièges
- **Bon XDF pour le bon logiciel** : un XDF MS42 sur un fichier MS43 affiche les noms, mais les valeurs sont fausses.
- **Bonne taille de fichier** : un XDF « 64 Ko » attend le seul bloc de calibration. Sur un dump de 512 Ko, extraire `0x70000–0x7FFFF` (fichier `_Partial.bin`), sinon TunerPro lit du code (axes à 8160 partout).
- **Contrôle visuel** : axes croissants et valeurs qui varient en douceur = lecture correcte.
- **Noms Siemens** : `c_` constante, `id_` courbe, `ip_` cartographie ; après `__`, les axes (`n` régime, `maf` charge, `tco` eau). `iga` allumage, `knk` cliquetis, `dec`/`inc` retirer/rendre.
- Le fichier étudié (`Logger_EWSSignatur_CHKSoff`) est déjà modifié ; un dump d'origine reste la référence.

## Feuille de route

- [x] Simulateur des stratégies de base
- [x] Lecteur d'XDF : toutes les tables lues directement dans le binaire
- [x] Avance 98 / 91, régulation de cliquetis complète, papillon, débitmètre
- [x] Injection (ti de base, pleine charge, temps mort) et VANOS complet (pl / fl / is, chaud / froid)
- [x] Avance de base, avance optimale, mise en température et injection chaud / froid réels
- [ ] Identifier le rôle de `ip_iga_aj_ron_91/98` et des constantes `c_iga_max/min/inc_ad`
- [ ] Désassembler les routines clés (charge, cliquetis, VANOS) – IDA avec `c166.cfg` MS43, ou Ghidra + module C166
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
