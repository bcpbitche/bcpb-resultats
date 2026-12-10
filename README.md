# Widget résultats BCPB

Affiche sur le site Kalisport du BCPB les **derniers résultats**, les **matchs à venir**, les **classements** et le **calendrier**
de toutes les équipes, **en direct** : la page interroge l'API de la FFBB (celle de l'application FFBB)
depuis le navigateur du visiteur, à chaque ouverture (avec un cache de 5 minutes).

Il n'y a ni serveur ni tâche planifiée : GitHub Pages sert simplement le fichier `index.html`.

> ⚠️ L'API utilisée n'est pas une API publique documentée par la FFBB. Elle peut changer sans prévenir ;
> dans ce cas le widget affiche un lien vers la page « Matchs » du site Kalisport.
> La synchro Kalisport reste active pour tout le reste (convocations, appli, fiches d'équipes).
> Les seules données personnelles demandées à l'API sont le prénom et le nom des officiels désignés.

## Réglages

En haut du `<script>` de `index.html`, bloc `CONFIG` : identifiant du club (`clubId: 8138`),
nombre de jours affichés, durée du cache, et `labelOverrides` pour renommer une équipe si besoin.

## Mise en ligne (GitHub Pages)

Dépôt `bcpbitche/bcpb-resultats`, contenant `index.html` et ce `README.md`.
**Settings > Pages > Source : Deploy from a branch**, branche `main`, dossier `/ (root)`.
Adresse : `https://bcpbitche.github.io/bcpb-resultats/`

## Intégrer dans Kalisport

Dans un article, une page ou un bloc **Texte** : bouton **Source** de l'éditeur, puis coller :

```html
<iframe id="bcpb-resultats" src="https://bcpbitche.github.io/bcpb-resultats/"
        title="Résultats et classements du BCPB" loading="lazy"
        style="width:100%;border:0;height:900px"></iframe>
<script>
  window.addEventListener("message", function (e) {
    if (e.origin === "https://bcpbitche.github.io" && e.data && e.data.bcpbWidgetHeight) {
      document.getElementById("bcpb-resultats").style.height = e.data.bcpbWidgetHeight + "px";
    }
  });
</script>
```

Le petit script ajuste la hauteur de l'iframe à son contenu. Si Kalisport le retire à l'enregistrement,
garder seulement l'`<iframe>` : la hauteur fixe (`900px`) s'applique alors.

Pour ouvrir directement un onglet : ajouter `?onglet=resultats`, `?onglet=avenir`, `?onglet=classements`
ou `?onglet=calendrier` à l'adresse.

## Onglet Calendrier

Toute la saison d'une équipe, choisie avec les boutons (SF1, SM1, U13M…). Le dernier choix est retenu
sur le téléphone du visiteur. Les matchs joués sont repliés : on arrive sur le **prochain match**, encadré en rouge.
Pour les matchs à venir : adresse de la salle, cliquable (appli GPS par défaut sur Android,
Plans sur iPhone, Google Maps sur ordinateur). Le bouton « Ajouter à mon agenda » télécharge
un fichier `.ics` (copie des matchs à venir à ce moment-là, à réimporter si le calendrier change).
Quand la FFBB a désigné les officiels (arbitres, et parfois marqueur, chronométreur, délégué),
un lien **Officiels** les affiche (fonction, prénom et nom, comme sur le site de la FFBB), dans le calendrier
et dans « Matchs à venir ». Seuls ces champs sont demandés à l'API : ni licence, ni indemnité, ni distance.

## Pages Équipe

`?equipe=SM1` (ou `SF1`, `U13M`, `U18M2`…) limite tout le widget à une équipe : résultats, à venir,
classement et calendrier, sans les boutons d'équipe. Exemple pour la page de l'équipe SM1 :
`https://bcpbitche.github.io/bcpb-resultats/?equipe=SM1&onglet=calendrier&v=6`.
Les codes sont ceux affichés sur les boutons de l'onglet Calendrier.

Pour n'afficher que le dernier week-end de matchs : ajouter `?resultats=weekend`
(c'est le réglage du bloc de la page d'accueil). Le bouton « Voir tous les résultats » déplie alors,
sur place, tous les résultats de la saison (depuis le 1er septembre, réglable avec `seasonStartMonth`).
Après une mise à jour sur GitHub, changer le `v=` de l'adresse (ex. `&v=4`) pour forcer le rafraîchissement.

## Tester sur un PC

Ouvrir un terminal dans ce dossier, lancer `python -m http.server 8765`, puis aller sur `http://localhost:8765`.
(Ouvrir le fichier en double-cliquant ne suffit pas : le navigateur bloque alors les appels à l'API.)
