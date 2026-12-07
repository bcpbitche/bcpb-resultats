# Widget résultats BCPB

Affiche sur le site Kalisport du BCPB les **derniers résultats**, les **matchs à venir** et les **classements**
de toutes les équipes. Les données viennent directement de l'API de la FFBB (celle de l'application FFBB),
avec une mise à jour **toutes les 15 minutes les soirs de match**, au lieu d'une fois par jour à 15 h avec Kalisport.

> ⚠️ L'API utilisée n'est pas une API publique documentée par la FFBB. Elle peut changer sans prévenir.
> La synchro Kalisport reste active pour tout le reste (convocations, appli, fiches d'équipes).
> Aucune donnée personnelle n'est récupérée ni publiée.

## Contenu

| Fichier | Rôle |
|---|---|
| `generate.py` | Interroge l'API FFBB et produit `site/index.html` + `site/data.json` |
| `template.html` | Mise en page du widget (couleurs du thème Predators) |
| `.github/workflows/update.yml` | Tâche planifiée qui régénère et publie le widget |

Les réglages sont en haut de `generate.py` : identifiant du club (`CLUB_ID = 8138`), nombre de jours
affichés, et `LABEL_OVERRIDES` pour renommer une équipe si besoin.

## Tester sur un PC

```powershell
python -m pip install -r requirements.txt truststore
python generate.py
start site\index.html
```

(`truststore` sert seulement derrière un proxy d'entreprise qui inspecte le HTTPS.)

## Mettre en ligne (gratuit, GitHub Pages)

1. Créer un compte GitHub pour le club (ex. `bcpbitche`) et un dépôt **public** `bcpb-resultats`.
2. Y déposer le contenu de ce dossier.
3. Dans le dépôt : **Settings > Pages > Build and deployment > Source : GitHub Actions**.
4. Onglet **Actions** > « Mise à jour des résultats BCPB » > **Run workflow** pour la première publication.
5. Le widget est alors en ligne à l'adresse `https://bcpbitche.github.io/bcpb-resultats/`.

Remarques :
- GitHub peut décaler les tâches planifiées de quelques minutes aux heures chargées.
- Les tâches planifiées sont suspendues après 60 jours sans activité sur le dépôt : il suffit d'un commit
  (ou de les réactiver dans l'onglet Actions) pour les relancer.
- Les horaires du fichier `update.yml` sont en UTC : penser à décaler d'une heure à l'heure d'été.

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
à l'adresse. Par exemple, un bloc « Classements » sur la page Équipes.
