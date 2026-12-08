# TP 01 — Réponses aux questions

## 0. Les workflows de départ

| Job | Risque couvert | Entrées | Sortie | Coût |
|---|---|---|---|---|
| Java `test` | bug dans le code Java | code, JDK 17 | vert/rouge + rapport JUnit | ~2 min |
| Java `code-quality` | code qui ne compile pas, secret commité | code + historique Git | vert/rouge | ~2 min |
| Java `build-and-push` | image Docker cassée, failles | code + Dockerfile | image (publiée sur `main`) | 2–4 min |
| Java `pipeline-status` | aucun (résumé) | résultat des autres jobs | vert/rouge | quelques s |
| Python `test` | bug dans le code Python | code + dépendances | vert/rouge + `pytest.xml` | ~1 min |
| Python `build-and-push` | image Docker cassée | code + Dockerfile | image (publiée sur `main`) | 1–2 min |

## 1. Observer un échec

1. **Quel job échoue en premier ?** `Python tests`.
2. **Quelle ligne donne la cause ?** `E AssertionError: assert 180.0 == 999.0`
   dans `tests/test_pricing.py:10`.
3. **Un rapport structuré reste-t-il disponible ?** Non, il faut lire les logs.
   La partie 4 ajoute des rapports téléchargeables, même en cas d'échec.
4. **Combien de temps pour avoir le retour ?** Environ 25 secondes.

## 2. Exceptions locales

Aucune règle n'a été désactivée. Ruff a signalé 3 erreurs `I001` (une ligne vide
en trop après les imports) : elles ont été corrigées dans le code.

## 3. Pourquoi un filtre `paths` sur `pull_request` pose problème

Les contrôles sont obligatoires pour fusionner une PR. Si une PR ne touche que le
Java, le filtre empêche le workflow Python de démarrer : le contrôle
`Python tests` n'est jamais produit, GitHub l'attend indéfiniment et la PR reste
bloquée. Le filtre est donc retiré des PR et gardé uniquement sur `push`.

## 5. Secret exposé : trois actions différentes

- **Supprimer la ligne fautive :** le secret disparaît du code actuel, mais il
  reste visible dans l'historique Git. Ça ne suffit pas.
- **Révoquer le secret :** on l'invalide chez le fournisseur (nouvelle clé, nouveau
  mot de passe). C'est la seule action qui le rend inutilisable. À faire en premier.
- **Réécrire l'historique Git :** on retire le secret de tous les anciens commits
  (`git filter-repo`, puis `push --force`). Le dépôt est propre, mais les copies
  déjà faites le gardent : ça ne remplace pas la révocation.
