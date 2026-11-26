# WP7 – Guide du mini-pilote (à adapter avec votre superviseur)

**Important :** demandez à votre superviseur si une autorisation éthique ou une lettre d'autorisation est nécessaire avant de recruter des participants. Ne remplissez jamais les fichiers CSV avec des valeurs inventées : seuls de vrais participants produisent des résultats valides.

## 1. Déroulement (4 à 6 jours possibles)
1. **Recrutement** : 8 à 20 apprenants francophones de niveau A1–B1 (camarades, étudiants, collègues), répartis en deux groupes : **intervention** (utilise LinguaBot AI) et **comparaison** (continue son apprentissage habituel). Le groupe de comparaison peut utiliser LinguaBot AI après l'étude.
2. **Identifiants anonymes** : P01, P02… (aucun nom dans les fichiers).
3. **Pré-test** (tous) : test de niveau court + questionnaire affectif (avant).
4. **Intervention** (groupe intervention) : 2 à 3 jours, au moins 3 leçons guidées de 10 minutes chacune.
5. **Post-test** (tous) : même test (ou version parallèle) + questionnaire affectif (après).
6. **Questionnaire TAM** et **3 questions ouvertes** (groupe intervention seulement).
7. Remplissez `pilot_scores.csv`, `tam.csv`, `affective.csv`, puis lancez : `python pilot/analyze_pilot.py`.

## 2. Texte de consentement (à lire ou imprimer)
> Je participe volontairement à une étude pilote sur un chatbot d'apprentissage de l'anglais (projet de Master, Ahmadu Bello University). Mes réponses sont anonymes et utilisées uniquement pour ce projet. Je peux me retirer à tout moment sans conséquence. LinguaBot AI est un outil d'apprentissage basé sur l'IA, qui ne remplace pas un enseignant. Je n'écrirai pas d'informations personnelles dans le chat : les textes envoyés peuvent être traités par le fournisseur du modèle de langage.

## 3. Questionnaire TAM (groupe intervention) – échelle 1 (pas du tout d'accord) à 5 (tout à fait d'accord)
| Colonne | Énoncé |
|---|---|
| pu1 | Je trouve LinguaBot AI utile pour améliorer mon anglais. |
| pu2 | Utiliser LinguaBot AI améliore ma capacité à communiquer en anglais. |
| peou1 | Apprendre à utiliser LinguaBot AI a été facile pour moi. |
| peou2 | Mon interaction avec LinguaBot AI est claire et compréhensible. |
| bi1 | J'ai l'intention de continuer à utiliser LinguaBot AI pour pratiquer l'anglais. |

## 4. Questionnaire affectif (avant et après, tous) – échelle 1 à 5
| Colonnes | Énoncé |
|---|---|
| anx_pre / anx_post | Je me sens anxieux(se) quand je dois parler anglais devant d'autres personnes. |
| wtc_pre / wtc_post | Je suis prêt(e) à engager une conversation en anglais avec un(e) inconnu(e). |
| conf_pre / conf_post | Je me sens confiant(e) dans ma capacité à me faire comprendre en anglais. |

## 5. Questions ouvertes (groupe intervention)
1. Qu'avez-vous le plus apprécié dans LinguaBot AI ?
2. Qu'est-ce qui était difficile ou frustrant ?
3. Quels mots, thèmes ou fonctions voudriez-vous voir ajoutés ?

Classez les réponses en thèmes (comme le Tableau 4.10) et comptez combien de participants mentionnent chaque thème.

## 6. Test de niveau (pré/post)
Il faut un test court aligné sur A1–B1 (vocabulaire, grammaire, compréhension orale). Demandez à votre superviseur s'il existe un test validé que vous pouvez utiliser ; sinon, construisez un test de 20 questions à choix multiples et dites clairement dans le rapport qu'il n'est pas un instrument validé (c'est une limite à déclarer).
