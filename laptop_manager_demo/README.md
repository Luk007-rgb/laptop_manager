# laptop_manager
Laptop manager repository

## Laptop Fleet Manager

Application locale en Python permettant de gerer un parc d'ordinateurs portables, d'enregistrer leurs mouvements et de generer des QR Codes d'identification a scanner lors de la reception.

## Fonctionnalites
- Ajout et suivi des equipements (Marque, Modele, Numero de serie, Utilisateur, Statut).
- Generation automatique d'un QR Code unique par machine.
- Recherche rapide par scan (lecteur douchette USB ou saisie de l'ID).

## Installation

1. Creer et activer l'environnement virtuel :
   python3 -m venv .venv
   source .venv/bin/activate

2. Installer les dependances :
   pip install -r requirements.txt

3. Lancer l'application :
   streamlit run app.py
   
   
4 git repo :
   https://github.com/Luk007-rgb/laptop_manager
   
