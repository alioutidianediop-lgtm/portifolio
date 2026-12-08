"use strict";

document.addEventListener("DOMContentLoaded", () => {

    // ----- Onglets de compétences -----
    const tabs = Array.from(document.querySelectorAll(".tab"));

    function activate(tab) {
        tabs.forEach((t) => {
            const selected = t === tab;
            t.classList.toggle("active", selected);
            t.setAttribute("aria-selected", String(selected));
            t.tabIndex = selected ? 0 : -1;
            const panel = document.getElementById(t.getAttribute("aria-controls"));
            panel.hidden = !selected;
            panel.classList.toggle("active", selected);
        });
    }

    tabs.forEach((tab, index) => {
        tab.addEventListener("click", () => activate(tab));
        // Navigation au clavier avec les flèches
        tab.addEventListener("keydown", (e) => {
            let next = null;
            if (e.key === "ArrowRight") next = tabs[(index + 1) % tabs.length];
            if (e.key === "ArrowLeft") next = tabs[(index - 1 + tabs.length) % tabs.length];
            if (next) {
                e.preventDefault();
                activate(next);
                next.focus();
            }
        });
    });

    // ----- Menu mobile -----
    const toggle = document.querySelector(".menu-toggle");
    const nav = document.getElementById("main-nav");
    if (toggle && nav) {
        toggle.addEventListener("click", () => {
            const open = nav.classList.toggle("open");
            toggle.setAttribute("aria-expanded", String(open));
        });
        nav.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                nav.classList.remove("open");
                toggle.setAttribute("aria-expanded", "false");
            });
        });
    }

    // ----- Apparition des expériences au scroll -----
    const revealed = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.15 });
        revealed.forEach((el) => observer.observe(el));
    } else {
        revealed.forEach((el) => el.classList.add("visible"));
    }

    // ----- Message de fin, tapé lettre par lettre quand le footer apparaît -----
    const thanks = document.getElementById("animated-thanks");
    const message = "Merci de votre visite. Au plaisir d'échanger sur vos projets.";

    if (thanks) {
        let i = 0;
        let started = false;

        // textContent et jamais innerHTML : aucun risque d'injection
        const type = () => {
            if (i < message.length) {
                thanks.textContent += message.charAt(i);
                i++;
                setTimeout(type, 45);
            }
        };

        const start = () => {
            if (started) return;
            started = true;
            type();
        };

        if ("IntersectionObserver" in window) {
            new IntersectionObserver((entries, obs) => {
                if (entries[0].isIntersecting) {
                    start();
                    obs.disconnect();
                }
            }).observe(thanks);
        } else {
            start();
        }
    }
});
