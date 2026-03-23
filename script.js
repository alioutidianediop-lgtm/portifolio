"use strict";

// On attend que toute la structure de la page soit chargée
window.addEventListener("DOMContentLoaded", () => {
    
    // 1. Cible l'élément HTML (vérifie bien l'ID "animated-thanks")
    const thanksElement = document.getElementById("animated-thanks");
    const textToType = "Merci de votre visite ! Au plaisir d'échanger sur vos projets.";
    
    // Sécurité : Si l'élément n'existe pas, on arrête tout
    if (!thanksElement) {
        console.error("ERREUR : Impossible de trouver l'élément avec l'ID 'animated-thanks'. Vérifie ton HTML !");
        return;
    }

    let i = 0;
    // On s'assure que le champ est vide au départ
    thanksElement.textContent = ""; 

    // La fonction qui tape les lettres une par une
    function typeWriter() {
        if (i < textToType.length) {
            // Utiliser textContent est 100% sûr pour la sécurité (anti-injection)
            thanksElement.textContent += textToType.charAt(i);
            i++;
            // Vitesse de frappe (50 millisecondes)
            setTimeout(typeWriter, 50); 
        }
    }

    // 2. On lance l'animation DIRECTEMENT au chargement (pas d'Intersection Observer pour le moment)
    console.log("Le script de remerciement démarre...");
    typeWriter();

});// ✅ SÉCURISÉ : Le navigateur ne pourra jamais exécuter de code caché ici
thanksElement.textContent += text.charAt(i); 

// ❌ DANGEREUX : À bannir absolument
// thanksElement.innerHTML += text.charAt(i);
"use strict"; // Force le navigateur à être strict sur les erreurs

(function() {
    // Tout ton code est enfermé dans cette "bulle" de sécurité.
    // Aucune variable (i, message, element) n'est accessible depuis l'extérieur.
    
    document.addEventListener("DOMContentLoaded", () => {
        // Tes fonctions de machine à écrire ici...
    });

})();
