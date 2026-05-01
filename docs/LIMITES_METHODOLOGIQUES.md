# Limites méthodologiques — ClassroomAI

Le présent document accompagne tous les rapports générés par ClassroomAI. Il est essentiel
de le lire avant d'interpréter les indicateurs produits par la plateforme.

## 1. Les expressions faciales ne sont pas les émotions

ClassroomAI estime des expressions faciales à partir de modèles de vision par ordinateur
(DeepFace, MediaPipe). Une expression faciale est une *performance* observable, pas le ressenti
émotionnel réel d'une personne. Un étudiant peut afficher un sourire poli sans éprouver de joie,
ou rester neutre tout en étant intensément concentré. Les indicateurs émotionnels doivent donc
être lus comme des signaux de surface, et non comme des mesures fiables de l'état affectif.

## 2. L'attention visuelle n'équivaut pas à la compréhension cognitive

Le score d'attention combine la pose de la tête (yaw/pitch), l'ouverture des yeux et l'orientation
du regard vers le tableau. Un étudiant qui regarde fixement le tableau peut très bien ne pas suivre
la leçon, et inversement, un étudiant qui regarde son cahier peut être en pleine prise de notes
attentives. L'attention visuelle est une condition souvent nécessaire mais jamais suffisante de
la compréhension.

## 3. Variabilité culturelle des expressions faciales

Les modèles de reconnaissance d'émotions sont majoritairement entraînés sur des bases de données
occidentales. Les codes expressifs varient considérablement selon les cultures : certaines
populations expriment moins ouvertement la joie, d'autres modulent différemment l'expression de
la confusion ou de la frustration. Les indicateurs doivent donc être interprétés en tenant compte
du contexte culturel des étudiants observés.

## 4. Biais des modèles pré-entraînés

FaceNet, DeepFace et MediaPipe ont des performances inégales selon le sexe, l'âge, la couleur de
peau et le port de lunettes ou de barbe. Des études ont documenté des taux d'erreur sensiblement
plus élevés sur certains sous-groupes démographiques. Aucun indicateur produit par ClassroomAI ne
doit servir à comparer des élèves entre eux d'une manière qui ignorerait ces biais.

## 5. Indicateurs probabilistes, pas des diagnostics

Les scores d'engagement, de fatigue, de distraction et d'intérêt par matière sont des
*indicateurs probabilistes* dérivés de signaux indirects. Ils ne constituent en aucun cas des
diagnostics médicaux, psychologiques ou pédagogiques. Une faible valeur d'engagement n'est pas la
preuve d'un désintérêt réel, et une fatigue élevée n'est pas un diagnostic de trouble du sommeil.

## 6. Usage exclusivement pédagogique interne

ClassroomAI est destiné à un usage pédagogique interne, à titre d'aide à la décision pour les
équipes éducatives. Les données ne doivent en aucun cas être :
- utilisées dans un cadre médical, juridique ou administratif contraignant ;
- transmises à des tiers sans l'accord explicite des étudiants concernés ou de leurs représentants
  légaux ;
- conservées au-delà de la durée nécessaire à leur exploitation pédagogique.

## 7. Décisions concernant un étudiant : observation humaine prioritaire

Toute décision affectant la scolarité, l'orientation ou l'accompagnement d'un étudiant doit être
prise par un être humain qualifié, sur la base d'observations directes, d'entretiens et de
performances scolaires. Les indicateurs ClassroomAI peuvent éclairer une réflexion, mais ne
peuvent ni la remplacer ni la justifier seuls.
