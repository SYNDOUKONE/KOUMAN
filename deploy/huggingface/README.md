---
title: Kouman AI
emoji: 🌍
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

# Kouman AI

Assistant de conversation et de traduction français–dioula, avec interface web adaptée aux téléphones.

Les identifiants des fournisseurs d’IA et le secret JWT sont définis dans les secrets du Space. Les modèles sont montés en lecture seule depuis le Hub.

Le Space lance l’API FastAPI sur le port 7860 et sert l’interface web à `/ui/`.
