Guide de contribution

Ce document décrit les règles de travail du projet : branches, commits, qualité du code, tests et fusion. Il s'applique à tout changement du dépôt, même quand une seule personne y travaille.

1. Organisation des branches

BrancheRôlemainVersion stable et livrable. Elle ne reçoit des changements que par Pull Request depuis dev. Chaque version est marquée par un tag.devBranche d'intégration. Elle regroupe les fonctionnalités terminées et validées par la CI.feature/..., fix/..., etc.Branches de travail, créées à partir de dev, une par tâche.

Convention de nommage

Format : type/description-courte-en-minuscules-avec-tirets

PréfixeUsageExemplefeature/nouvelle fonctionnalitéfeature/tests-erreurs-apifix/correction d'un bugfix/validation-agedocs/documentationdocs/readmetest/ajout ou amélioration de teststest/cas-limites-mlchore/outillage, dépendances, configurationchore/maj-dependances

Cycle de travail

Se placer sur dev et récupérer la dernière version.

Créer une branche de travail à partir de dev.

Faire des commits réguliers sur cette branche.

Publier la branche sur GitHub.

Ouvrir une Pull Request vers dev.

Attendre que la CI soit verte, puis fusionner (Merge).

Supprimer la branche de travail.

Quand dev est stable, ouvrir une Pull Request dev vers main, puis poser un tag de version.

Règle : aucun push direct sur main.

2. Messages de commit

Format : type: description courte à l'impératif ou au présent

TypeUsagefeatnouvelle fonctionnalitéfixcorrection de bugtestajout ou modification de testsdocsdocumentationchoremaintenance, dépendances, configurationrefactorréécriture sans changement de comportement

Exemples :

feat: ajoute la validation des bornes de l'age

test: ajoute les cas d'erreur 422 sur /predict

docs: complète la section installation du README

Bonnes pratiques : un commit = un changement cohérent, et un message qui explique ce qui change et non « modifs » ou « test ».

3. Versions et tags

Les versions suivent le format vMAJEUR.MINEUR.CORRECTIF.

v0.1.0, v0.2.0 : étapes intermédiaires.

v1.0.0 : première version livrable.

Un tag se pose sur main, après la fusion de dev.

4. Standards de code

Respecter PEP 8.

Ordre des imports : bibliothèques standard, puis bibliothèques tierces, puis modules locaux, avec une ligne vide entre chaque bloc.

Le linter Ruff doit passer sans erreur (règles E, F, I, longueur de ligne 88).

Ajouter des commentaires et des docstrings qui expliquent le pourquoi du code.

Ne jamais écrire de mot de passe, de clé API ou d'URL avec identifiants dans le code ou dans l'historique Git.

5. Tests

Les tests se trouvent dans tests_pytest/ et utilisent Pytest.

Chaque nouvelle fonctionnalité ou correction doit avoir au moins un test.

Tester le cas normal, mais aussi les cas d'erreur et les cas limites.

Les tests tournent avec ENVIRONMENT=test : base SQLite en mémoire, sans serveur PostgreSQL.

Les résultats doivent être reproductibles : pas de dépendance à l'ordre des tests ni à des données laissées par un test précédent.

Objectif de couverture : conserver un taux élevé, et justifier les lignes volontairement non couvertes.

Commandes de vérification (à lancer dans le terminal du projet, avec ENVIRONMENT=test pour Pytest) :

uv run ruff check .uv run pytest tests_pytest --cov=app --cov-report=term-missing

6. Intégration continue (CI)

Le workflow .github/workflows/ci.yml se lance à chaque push sur main et dev, et à chaque Pull Request vers main et dev. Il :

installe uv, Python 3.13 et les dépendances figées (uv.lock) ;

vérifie le code avec Ruff ;

exécute les tests avec Pytest et mesure la couverture.

Règle : une Pull Request n'est fusionnée que si la CI est verte.

7. Environnements

EnvironnementOùBase de donnéestestCI GitHub et tests locauxSQLite en mémoiredevposte du développeurPostgreSQL localprodserveur de déploiementPostgreSQL de production

Le nom de la branche dev et l'environnement dev sont deux notions différentes.

8. Secrets

Les secrets locaux sont dans un fichier .env, qui est ignoré par Git.

Les secrets de la CI sont dans Settings → Secrets and variables → Actions sur GitHub.

Si un secret est publié par erreur, le changer immédiatement : le supprimer du dépôt ne suffit pas, car il reste dans l'historique.

9. Résolution de conflits

En cas de conflit lors d'une fusion, utiliser l'éditeur de fusion intégré de VS Code (Accept Current Change, Accept Incoming Change, Accept Both Changes), puis relancer les tests avant de valider la fusion.