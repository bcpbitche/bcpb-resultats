# Widget résultats BCPB

Affiche sur le site Kalisport du BCPB les **derniers résultats**, les **matchs à venir** et les **classements**
de toutes les équipes, **en direct** : la page interroge l'API de la FFBB (celle de l'application FFBB)
depuis le navigateur du visiteur, à chaque ouverture (avec un cache de 5 minutes).

Il n'y a ni serveur ni tâche planifiée : GitHub Pages sert simplement le fichier `index.html`.

> ⚠️ L'API utilisée n'est pas une API publique documentée par la FFBB. Elle peut changer sans prévenir ;
> dans ce cas le widget affiche un lien vers la page « Matchs » du site Kalisport.
> La synchro Kalisport reste active pour tout le reste (convocations, appli, fiches d'équipes).
> Aucune donnée personnelle n'est demandée à l'API.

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

Pour ouvrir directement un onglet : ajouter `?onglet=resultats`, `?onglet=avenir` ou `?onglet=classements`
à l'adresse (ex. un bloc « Classements » sur la page Équipes).

Pour n'afficher que le dernier week-end de matchs : ajouter `?resultats=weekend`
(c'est le réglage du bloc de la page d'accueil). Le bouton « Voir tous les résultats » déplie alors,
sur place, tous les résultats de la saison (depuis le 1er septembre, réglable avec `seasonStartMonth`).
Après une mise à jour sur GitHub, changer le `v=` de l'adresse (ex. `&v=4`) pour forcer le rafraîchissement.

## Tester sur un PC

Ouvrir un terminal dans ce dossier, lancer `python -m http.server 8765`, puis aller sur `http://localhost:8765`.
(Ouvrir le fichier en double-cliquant ne suffit pas : le navigateur bloque alors les appels à l'API.)
