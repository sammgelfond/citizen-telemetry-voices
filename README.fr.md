<img src="assets/logo.svg" width="88" alt="Logo de Citizen Telemetry Voices : un hexagone laiton avec une onde sonore">

# Citizen Telemetry Voices

**Créez vos propres alertes parlées pour [Citizen Telemetry](https://github.com/sammgelfond/citizen-telemetry), avec les mêmes voix que celles fournies avec l'app.**

[English](README.md) · [Français](README.fr.md) · [Citizen Telemetry](https://github.com/sammgelfond/citizen-telemetry) · [![Checks](https://github.com/sammgelfond/citizen-telemetry-voices/actions/workflows/checks.yml/badge.svg)](https://github.com/sammgelfond/citizen-telemetry-voices/actions/workflows/checks.yml) [![Licence : GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-d3b77f)](LICENSE) [![Me soutenir sur Ko-fi](https://img.shields.io/badge/Ko--fi-Me%20soutenir-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/sammgelfond)

Citizen Telemetry est fourni avec 49 phrases parlées (« Shields down », « Fuel low », « Quantum drive ready »…). Ce petit outil Windows vous permet d'en faire n'importe quelle autre : tapez-la, choisissez une voix, écoutez, et envoyez-la à Citizen Telemetry en un clic.

L'interface de l'outil est en anglais, comme celle de Citizen Telemetry, et les voix parlent anglais.

[![Voir la vidéo : Citizen Telemetry Voices en une minute](screenshots/video.png)](https://youtu.be/LDnVC2HhPJU)

**[▶ Voir la vidéo (1 minute, avec le son, en anglais)](https://youtu.be/LDnVC2HhPJU)**

![Citizen Telemetry Voices : une phrase tapée, la voix Emma choisie, et la phrase ajoutée à Citizen Telemetry](screenshots/maker.png)

## Ce que vous obtenez

- **Les mêmes voix :** Heart, Bella et Emma, les voix des phrases de Citizen Telemetry, plus 25 autres voix anglaises (américaines et britanniques).
- **Le même rendu :** chaque phrase est coupée net et mise au même volume que celles de l'app, pour qu'elle ne détonne pas.
- **Un clic vers l'app :** **+ ADD TO CITIZEN TELEMETRY** met la phrase dans la liste **MY LINES** de l'app. Le carillon cockpit, la radio et SAY TWICE marchent comme pour les phrases fournies.
- **Vos phrases dans une liste :** réécoutez ou supprimez celles que vous avez ajoutées à Citizen Telemetry, sans chercher leurs fichiers.
- **Tout se fait sur votre PC :** le modèle de voix se télécharge une seule fois (environ 206 Mo) ; ensuite vos phrases sont créées sans internet et ne quittent jamais votre PC.
- **Les nouvelles versions en un clic :** l'outil vous prévient quand il y en a une (à partir de la 1.1.0).
- **Gratuit et open source** (GPL-3.0). Les phrases que vous créez sont à vous.

| Premier lancement | Votre phrase dans Citizen Telemetry |
| --- | --- |
| ![Premier lancement : le modèle de voix se télécharge une fois](screenshots/first-start.png) | ![ALERTS & SOUNDS dans Citizen Telemetry : l'alerte Gear down dit « Gear down. Ready to land. » avec la voix d'Emma et le carillon cockpit](screenshots/my-lines.png) |

## Utilisation

1. Lancez l'outil. La première fois, cliquez sur **DOWNLOAD THE VOICES** et attendez la fin du téléchargement.
2. **Tapez une phrase** (200 caractères au plus), **choisissez une voix**, réglez la **vitesse** et cliquez sur **▶ SPEAK** (ou Ctrl + Entrée). Pas tout à fait ça ? Changez un mot ou la vitesse et recommencez.
3. Ça vous plaît ? Cliquez sur **+ ADD TO CITIZEN TELEMETRY**.
4. Dans Citizen Telemetry : **ALERTS & SOUNDS** → votre alerte → **VOICE** → choisissez votre phrase sous **MY LINES**. Choisissez son **SOUND** (plain, cockpit chime ou radio) et cochez **SAY TWICE** pour qu'elle soit répétée.

MY LINES demande [Citizen Telemetry 1.0.0](https://github.com/sammgelfond/citizen-telemetry/releases/latest) ou plus récent. Avec une version plus ancienne, utilisez **SAVE AS OGG** (léger) ou **SAVE AS WAV** (lisible partout), puis dans Citizen Telemetry laissez **VOICE** sur **OFF** et cliquez sur **CHOOSE AUDIO FILE**.

### Astuces

- Écrivez les nombres et les sigles comme ils se prononcent : « two seven zero », « Vee-tol ».
- Les phrases courtes font les meilleures alertes : deux à cinq mots.
- Pour retirer une phrase de MY LINES, cliquez sur **DELETE** à côté d'elle dans la liste **MY LINES** de l'outil. Une alerte qui l'utilisait affiche **FILE MISSING**.

## Installation

**Windows 10 ou 11**, rien d'autre à installer :

1. Téléchargez **`CitizenTelemetryVoices-VERSION-windows.zip`** depuis la [dernière version](https://github.com/sammgelfond/citizen-telemetry-voices/releases).
2. Décompressez-le où vous voulez (par exemple dans `Documents`), ouvrez le dossier `CitizenTelemetryVoices` et double-cliquez sur **`CitizenTelemetryVoices.exe`**.
3. Windows peut prévenir que l'éditeur est inconnu (l'exe n'est pas signé) : cliquez sur **Informations complémentaires → Exécuter quand même**.

**Mise à jour :** quand une nouvelle version est sortie, l'outil le dit en haut de sa fenêtre : cliquez sur **INSTALL & RESTART**. La version 1.0.0 ne sait pas le faire : téléchargez le nouveau zip à la main une fois.

Pour le désinstaller, supprimez ce dossier, ainsi que `%LOCALAPPDATA%\CitizenTelemetryVoices` pour le modèle de voix.

### Depuis les sources

Avec **[Python 3.14](https://www.python.org/downloads/)** : **Code → Download ZIP** en haut de cette page, décompressez et double-cliquez sur **`run.bat`** (la première fois il installe les paquets Python, quelques minutes). Ou depuis un terminal :

```bat
git clone https://github.com/sammgelfond/citizen-telemetry-voices.git
cd citizen-telemetry-voices
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe voices_app.py
```

## Vie privée

L'outil utilise internet pour deux choses. La première est le téléchargement du modèle de voix, une seule fois, depuis les [releases de kokoro-onnx sur GitHub](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) (avec le User-Agent « CitizenTelemetryVoices »). La taille et le SHA-256 de chaque fichier sont vérifiés avant de le garder. La seconde est la recherche d'une nouvelle version sur la page GitHub de ce projet, au démarrage de l'outil : rien sur vous ni sur vos phrases n'est envoyé, et **LOOK FOR A NEW VERSION AT START** (en bas de la fenêtre) la désactive. Une nouvelle version n'est téléchargée que si vous cliquez sur **INSTALL & RESTART**, et elle est vérifiée de la même façon. Vos phrases sont créées sur votre PC et enregistrées seulement dans le dossier de réglages de Citizen Telemetry ou là où vous le choisissez.

Où sont les fichiers :

| Quoi | Où |
| --- | --- |
| Le modèle de voix (206 Mo) | `%LOCALAPPDATA%\CitizenTelemetryVoices\models` : supprimez-le pour libérer la place |
| Les choix de l'outil | `%LOCALAPPDATA%\CitizenTelemetryVoices\settings.json` |
| Les phrases ajoutées à Citizen Telemetry | `%LOCALAPPDATA%\CitizenTelemetry\voices` |

## Signaler un problème ou proposer une idée

- **Quelque chose ne marche pas :** [ouvrez un rapport de bug](https://github.com/sammgelfond/citizen-telemetry-voices/issues/new?template=bug_report.yml).
- **Un mot est mal prononcé :** [dites-nous lequel](https://github.com/sammgelfond/citizen-telemetry-voices/issues/new?template=pronunciation.yml) ; une autre orthographe suffit souvent.
- **Une idée :** [proposez-la](https://github.com/sammgelfond/citizen-telemetry-voices/issues/new?template=feature_request.yml).
- **Un problème dans Citizen Telemetry lui-même :** signalez-le sur [la page de Citizen Telemetry](https://github.com/sammgelfond/citizen-telemetry/issues).

Les rapports peuvent être écrits en français ou en anglais.

## Licence

Citizen Telemetry Voices est un logiciel libre sous [licence publique générale GNU v3.0](LICENSE) : vous pouvez l'utiliser, le modifier et le partager, y compris commercialement, tant que ce que vous partagez reste sous la même licence. Il utilise espeak-ng (GPL-3.0) pour lire le texte, d'où la GPL. Les voix viennent du modèle [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0). Voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Les phrases que vous créez sont à vous.

Citizen Telemetry Voices est un projet communautaire indépendant, sans lien avec Cloud Imperium Games. Star Citizen est une marque de Cloud Imperium Rights LLC.
