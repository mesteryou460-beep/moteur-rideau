# Moteur rideau

Application Android qui dit quel moteur mettre sur un rideau de fenêtre (volet roulant) en PVC ou en aluminium.

**[Télécharger l'application (Moteur-rideau.apk)](https://github.com/mesteryou460-beep/moteur-rideau/releases/latest/download/Moteur-rideau.apk)**

<p>
<img src="images/calcul.png" width="240" alt="Le calcul du moteur">
<img src="images/accessoires.png" width="240" alt="Les accessoires d'un moteur de 25 Nm, avec leurs images">
<img src="images/photo.png" width="240" alt="Une image agrandie, avec le bouton pour changer la photo">
<img src="images/pieces.png" width="240" alt="Le caisson et ses pièces">
<img src="images/liste.png" width="240" alt="La liste des rideaux">
</p>

- Choisissez la lame (37, 39, 43, 45, 55… en PVC, alu injecté ou alu extrudé), tapez la largeur et la hauteur.
- Elle donne le couple en Nm et le moteur à prendre, de 10 à 120 Nm.
- Elle choisit le caisson tunnel (25, 30 ou 40) et donne toutes les pièces, les coupes et le nombre de barres de 6 m.
- Elle donne le bon modèle de chaque marque : AOK, GLB, Lamstor, Nice, Oasis, 2MP.
- Pour chaque moteur, elle montre les accessoires avec une image de chacun ; touchez une image pour mettre votre propre photo.
- Elle garde la liste de vos rideaux sur le téléphone et l'envoie par WhatsApp ou une autre application.

Elle est en français, en arabe et en anglais, marche sans internet et n'envoie rien à personne.

## Installer

1. Sur le téléphone, touchez le lien de téléchargement ci-dessus, puis ouvrez le fichier.
2. Si Android le demande, autorisez l'installation d'applications inconnues pour cette source.
3. Si Play Protect affiche un avertissement, c'est parce que l'application ne vient pas du Play Store. Touchez « Plus de détails », puis « Installer quand même ».

Il faut Android 6 ou plus récent. Elle ne s'installe pas sur iPhone.

<div dir="rtl">

## التثبيت

تطبيق أندرويد يحسب الموتور المناسب لريدو النافذة، PVC أو ألمنيوم. يعمل بدون أنترنت، بالعربية والفرنسية والإنجليزية.

1. من الهاتف، اضغط على رابط التحميل في الأعلى ثم افتح الملف.
2. إذا طلب أندرويد ذلك، اسمح بتثبيت التطبيقات من هذا المصدر.
3. إذا ظهر تحذير من Play Protect، فالسبب أن التطبيق ليس من متجر Play. اضغط على «مزيد من التفاصيل» ثم «التثبيت على أي حال».

</div>

## Avant d'acheter un moteur

Les poids et les dimensions viennent des catalogues de fabricants et de vendeurs, cités dans l'application. Ils changent d'une marque à l'autre : si votre barre pèse autre chose, tapez son vrai poids dans l'application.

## Pour modifier l'application

- `page/index.html` contient tout le calcul et tous les écrans.
- `page/img/` contient l'image de chaque pièce. Pour en changer une, remplacez le fichier par un autre du même nom (format WebP, 640 × 480).
- `construire.sh` fabrique `apk/Moteur-rideau.apk`. Pour une nouvelle version, augmentez-y `VERSION` et `CODE`. Il faut toujours la même clé de signature, sinon les téléphones refusent la mise à jour ; elle n'est pas dans ce dépôt.
- À chaque changement sur la branche `main`, GitHub installe l'application sur des téléphones virtuels et l'utilise (`essais/telephone.py`). Si tout marche et que la version est nouvelle, il la publie.

Les images des pièces sont des images 3D faites pour cette application. Ce ne sont pas des photos des marques citées.

Police Cairo : licence SIL Open Font License 1.1 (`polices/LICENCE-Cairo-OFL.txt`).
