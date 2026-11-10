# 📡 FruityTag FindMy — DIY SuperMini nRF52840 AirTag & Apple Find My Bridge

> Alternative économique (~5€ à 14€) à l'Apple AirTag basée sur le microcontrôleur Nordic nRF52840, le firmware Zephyr FruityTag et la passerelle cartographique FindMyWeb.

---

## 🛠️ Matériel Requis
1. **Carte Pro Micro nRF52840** (vendue sous le nom de *SuperMini nRF52840*, 5€ à 14€ sur AliExpress / Amazon).
2. **Câble USB-C** + petite batterie LiPo 3.7V (100 à 250 mAh) ou pile CR2032 pour l'autonomie nomade.
3. Un ordinateur avec un terminal.

---

## 🚀 Guide Rapide de Mise en Service

### 1. Compilation & Flashage du Firmware
- **Option 1 (UF2 DFU - Recommandé)** :
  1. Double-cliquez rapidement sur le bouton `RST` du SuperMini nRF52840.
  2. Un lecteur USB amovible nommé `NICENANO` apparaît.
  3. Glissez-déposez le fichier UF2 FruityTag sur ce lecteur.
- **Option 2 (Zephyr SDK)** :
  ```bash
  west init -m fruitytag
  west update
  west build -b nice_nano app
  ```

### 2. Définition de la Clé Publique en Série
Ouvrez le port série USB (115200 bauds) et entrez :
```bash
findmy key set <votre_clé_publique_base64>
```

### 3. Démarrage du Tableau de Bord & Carte
Lancez le serveur local :
```bash
Lancer_Projet.bat
```
Ou en ligne de commande :
```bash
python server.py
```
Accédez au dashboard sur **http://localhost:8097**.

---

## ⚠️ Avertissements Importants & Éthique
- **Compte Apple Secondaire ("Burner") Requis** : Les membres de Hacker News signalent des suspensions possibles de comptes Apple ID en cas d'interrogations intensives non officielles du réseau Find My. Ne liez jamais votre compte Apple personnel principal.
- **Respect de la Vie Privée** : Tracez exclusivement vos propres objets personnels. Le traçage d'une personne sans son consentement explicite est illégal dans la majorité des juridictions.
