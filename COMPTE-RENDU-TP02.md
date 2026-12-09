# TP 02 — Réponses aux questions

## 0. Références `uses:` et `FROM`

| Référence | Classement |
|---|---|
| `actions/checkout@v6` | mutable |
| `actions/setup-java@v6` | mutable |
| `actions/setup-python@v7` | mutable |
| `actions/upload-artifact@v7` | mutable |
| `docker/setup-buildx-action@v4` | mutable |
| `docker/login-action@v4` | mutable |
| `docker/metadata-action@v6` | mutable |
| `docker/build-push-action@v7` | mutable |
| `github/codeql-action/upload-sarif@v4` | mutable |
| `gitleaks/gitleaks-action@v3` | mutable |
| `aquasecurity/trivy-action@master` | mutable |
| `FROM gradle:8.14-jdk17` | mutable |
| `FROM eclipse-temurin:17-jre-jammy` | mutable |
| `FROM python:3.12-slim` | mutable |

## 1. Risques

| Élément | Scénario de substitution | Impact | Contrôle |
|---|---|---|---|
| Action GitHub | le tag `v6` est déplacé vers un commit malveillant | du code inconnu s'exécute dans la CI | épinglage par SHA complet |
| Image de base | le contenu derrière `python:3.12-slim` est remplacé | l'image produite change sans aucun commit | digest `@sha256:` dans le `FROM` |
| Image produite | `latest` est déplacé après le scan Trivy | on déploie une image non vérifiée | `image@digest`, signature Cosign, attestations |

## 4. Dependency review et Trivy

- **Dependency review** compare les dépendances déclarées avant et après la PR
  (`requirements.txt`, actions GitHub…). Il bloque l'**ajout** d'une dépendance
  vulnérable, avant la fusion.
- **Trivy** analyse l'**image finale** : tout ce qu'elle contient, y compris les
  paquets système hérités de l'image de base, qui ne sont déclarés nulle part
  dans le dépôt.

Les deux sont complémentaires : l'un contrôle le changement, l'autre le résultat.
