import serial
import numpy as np
import time
from scipy.stats import pearsonr

PORT = "COM3"
BAUDRATE = 115200
N = 500
FICHIER_REFS = "refs.npy"




def pearson_correlation_directe(sig_test, sig_ref):
    rho, _ = pearsonr(sig_test, sig_ref)
    return np.abs(rho)


def ajouter_exemple(refs_brutes, couleur, signal_brut):
    refs_brutes[couleur].append(signal_brut.tolist())
    moyenne = np.mean(refs_brutes[couleur], axis=0)
    return moyenne


def sauvegarder(refs_brutes):
    np.save(FICHIER_REFS, refs_brutes)
    print(" Références sauvegardées dans le fichier npy\n")


def read_signal_from_arduino(ser):
    signal = []
    recording = False
    while True:
        try:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
        except Exception:
            continue

        if line == "START":
            signal = []
            recording = True
        elif line == "END":
            return np.array(signal)
        elif recording:
            try:
                signal.append(float(line))
            except ValueError:
                pass


couleurs_valides = ["violet", "bleu", "rose", "orange", "vert"]

refs_brutes = {
    "violet": [],
    "bleu": [],
    "rose": [],
    "orange": [],
    "vert": [],
}
print(" Initialisation de listes totalement vides. Prêt pour l'apprentissage de zéro.")

refs = {} 

ser = serial.Serial(PORT, BAUDRATE, timeout=2)

print(" Initialisation de la connexion avec l'Arduino...")
time.sleep(2)  
ser.reset_input_buffer()  
print(" Système prêt. En attente d'un appui sur l'Arduino...\n")

apprentissage_termine = False
print(" Phase d'apprentissage active : Enregistrez au moins 1 signal par couleur.")


# BOUCLE PRINCIPALE

while True:
    signal_brut = read_signal_from_arduino(ser)

    if len(signal_brut) != N:
        print("Signal incorrect ou incomplet :", len(signal_brut), f"points reçus au lieu de {N}")
        continue

    scores_affichage = {}
    scores_calcul = {}

    for c in couleurs_valides:
        if c in refs: 
            score = pearson_correlation_directe(signal_brut, refs[c])
            scores_calcul[c] = score
            scores_affichage[c] = f"{score:.3f}"
        else:
            scores_affichage[c] = "[Non apprise]"

    touche = None
    score_max = 0.0
    if scores_calcul:
        touche = max(scores_calcul, key=scores_calcul.get)
        score_max = scores_calcul[touche]

    if apprentissage_termine:
        print("\n--- NOUVEL IMPACT DÉTECTÉ ---")
        print("Scores (Pearson) :", scores_affichage)
        if touche:
            print(f" COULEUR DÉTECTÉE : {touche.upper()}  (Confiance : {score_max:.3f})")
        else:
            print(" Impact non reconnu (Aucune couleur de référence disponible)")
        print(" En attente de l'impact suivant...")
        continue  

    print("\nScores actuels (Pearson) :", scores_affichage)

    if touche:
        print(f" Je pense que c'est : {touche.upper()}  (score = {score_max:.3f})")
    else:
        print(" Appui non reconnu ou couleur non encore enregistrée pour comparer")

    manquants = [c for c in couleurs_valides if len(refs_brutes[c]) == 0]
    print(f"Couleurs restant à apprendre : {manquants}")
    print(f"Quelle couleur était-ce vraiment ? {couleurs_valides}")

    if touche:
        print("(Appuie sur Entrée pour valider ma proposition, ou écris directement la bonne couleur)")
    else:
        print("( Pour un TOUR DE CHAUFFE ou un essai raté, écris n'importe quoi d'autre pour l'ignorer)")
        print("(Écris directement le nom de la couleur pour l'enregistrer)")

    reponse = input(">>> ").strip().lower()

    if reponse == "" and touche:
        bonne_couleur = touche
        print(f"Confirmé : {bonne_couleur.upper()}")
    elif reponse in couleurs_valides:
        bonne_couleur = reponse
        if touche and bonne_couleur != touche:
            print(f"Correction : c'était {bonne_couleur.upper()}")
        else:
            print(f"Enregistré : {bonne_couleur.upper()}")
    else:
        print("Signal de test / Entrée invalide. Cet appui a été ignoré.")
        print(" En attente du prochain appui...\n")
        continue

    refs[bonne_couleur] = ajouter_exemple(refs_brutes, bonne_couleur, signal_brut)
    sauvegarder(refs_brutes)

    if all(len(refs_brutes[c]) >= 1 for c in couleurs_valides):
        apprentissage_termine = True
        print("\n Félicitations ! L'apprentissage des 5 signaux de référence est complet.")
        print("Le programme bascule définitivement en Mode Prédiction Pure (Sans sauvegarde ni interruption).\n")
    else:
        print(" En attente du prochain appui d'apprentissage...\n")