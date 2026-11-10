# Architecture Technique & Spécifications — FruityTag FindMy

## 1. Vue d'Ensemble & Objectifs
**FruityTag FindMy** est un écosystème matériel et logiciel permettant de transformer un microcontrôleur **Pro Micro / SuperMini nRF52840** (vendu entre 5€ et 14€) en une balise de géolocalisation autonome compatible avec le réseau mondial **Apple Find My** (des centaines de millions d'iPhone/iPad servant de relais passifs chiffrés).

## 2. Spécifications Matérielles (Hardware)
- **SoC** : Nordic Semiconductor nRF52840 (ARM Cortex-M4F @ 64 MHz, 1 Mo Flash, 256 Ko RAM).
- **Format** : Pro Micro / SuperMini (empreinte compatible Nice!Nano, connecteur USB-C, pads batterie `BAT+` / `GND` avec circuit de charge LiPo).
- **Radio** : Bluetooth 5.0 Low Energy (2.4 GHz), puissance d'émission configurable de -20 dBm à +8 dBm (par défaut +4 dBm pour un équilibre portée/consommation).
- **Consommation d'Énergie** :
  - Veille profonde (System OFF avec réveil RTC / intervalle BLE) : **14.5 µA**.
  - Émission paquet BLE (28 octets @ +4 dBm pendant ~3 ms) : ~7.5 mA.
  - Autonomie calculée sur batterie LiPo 120 mAh (intervalle d'émission 2 secondes) : **~340 jours**.

## 3. Architecture Firmware (Zephyr RTOS)
- **OS embarqué** : Zephyr RTOS v3.7.
- **Gestionnaire BLE** : Diffusion continue de balises non connectables (`BT_LE_ADV_NCONN_IDENTITY`).
- **Structure de la trame Apple Find My (28 octets)** :
  - `0x02 0x01 0x06` : Flags BLE standards (LE General Discoverable).
  - `0x1E 0xFF 0x4C 0x00` : En-tête constructeur Apple Inc. (Company ID `0x004C`).
  - `0x12 0x19` : Type Apple Offline Finding (25 octets de données utiles).
  - `0x10` : Octet de statut de batterie (0x10 = batterie normale, 0x00 = batterie faible).
  - `22 octets` : Troncature de la clé publique ECDSA P-256 générée par FindMyWeb.
  - `2 octets` : Hint cryptographique et padding.
- **Stockage NVS (Non-Volatile Storage)** : La clé publique est stockée de manière persistante en flash interne via la commande série `findmy key set <base64>`.

## 4. Passerelle FindMyWeb & Sécurité
- **Interface Série USB CDC-ACM** : Communication directe 115200 bauds pour la configuration sans recompilation.
- **Interrogation Réseau Apple Find My** :
  - Utilisation d'une passerelle d'authentification Anisette (`libanisette`) pour simuler un client Apple officiel.
  - **Recommandation critique Hacker News** : Utilisation d'un **compte Apple secondaire ("burner")** dédié pour isoler l'activité de recherche et prévenir tout blocage de compte principal.
- **Chiffrement de bout en bout** : Les relais Apple chiffrent les coordonnées GPS avec la clé publique diffusée. Seule la clé privée locale peut déchiffrer les rapports de position.
