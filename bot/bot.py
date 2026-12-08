"""Bot de candidatures : petite icône flottante « Bot actif » sur l'écran.
Clic : menu. Le bot cherche, note, rédige. Toi, tu valides et tu envoies."""
import math, sys, threading, tkinter as tk, webbrowser
import engine, suivi

DEMO = "--demo" in sys.argv
VERT, GRIS, ORANGE, FOND = "#22c55e", "#9aa0aa", "#f59e0b", "#14171c"


class Widget:
    def __init__(self):
        self.root = tk.Tk()
        r = self.root
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.configure(bg=FOND)
        r.geometry("+%d+%d" % (r.winfo_screenwidth() - 190, r.winfo_screenheight() - 130))
        self.cv = tk.Canvas(r, width=170, height=58, bg=FOND, highlightthickness=0)
        self.cv.pack()
        self.actif, self.occupe, self.nouvelles, self.phase = True, False, 0, 0
        self._dessiner_robot()
        self.dot = self.cv.create_oval(60, 14, 70, 24, fill=VERT, outline="")
        self.txt = self.cv.create_text(76, 20, text="Bot actif", anchor="w", fill="white", font=("Segoe UI", 11, "bold"))
        self.sub = self.cv.create_text(76, 40, text="", anchor="w", fill="#aab0bb", font=("Segoe UI", 9))
        self.menu = tk.Menu(r, tearoff=0)
        self.menu.add_command(label="Ouvrir le suivi", command=self.ouvrir)
        self.menu.add_command(label="Chercher maintenant", command=self.chercher)
        self.menu.add_command(label="Pause / Reprendre", command=self.basculer)
        self.menu.add_separator()
        self.menu.add_command(label="Quitter", command=r.destroy)
        for ev in ("<Button-1>", "<ButtonRelease-1>"):
            self.cv.bind(ev, self._clic)
        self.cv.bind("<B1-Motion>", self._glisser)
        self.cv.bind("<Button-3>", lambda e: self.menu.tk_popup(e.x_root, e.y_root))
        self._ox = self._oy = 0
        self._bouge = False
        self.maj_texte()
        self.pulse()
        self.planifier()

    def _dessiner_robot(self):
        c = self.cv
        c.create_line(30, 6, 30, 14, fill="#cbd5e1", width=2)
        c.create_oval(27, 2, 33, 8, fill=VERT, outline="")
        c.create_rectangle(12, 14, 48, 46, fill="#e2e8f0", outline="#94a3b8", width=2)
        c.create_oval(19, 24, 27, 32, fill=FOND, outline="")
        c.create_oval(33, 24, 41, 32, fill=FOND, outline="")
        c.create_line(22, 39, 38, 39, fill="#64748b", width=2)

    def maj_texte(self):
        if self.occupe:
            t, s, col = "Bot en recherche", "je regarde les offres", ORANGE
        elif self.actif:
            t, s, col = "Bot actif", (f"{self.nouvelles} offre(s) à relire" if self.nouvelles else "tout est calme"), VERT
        else:
            t, s, col = "Bot en pause", "clic pour le menu", GRIS
        self.cv.itemconfig(self.txt, text=t)
        self.cv.itemconfig(self.sub, text=s)
        self.col = col

    def pulse(self):
        self.phase += 0.25
        k = 0.65 + 0.35 * math.sin(self.phase) if self.actif else 1
        r = 5 * (0.8 + 0.4 * k)
        self.cv.coords(self.dot, 65 - r, 19 - r, 65 + r, 19 + r)
        self.cv.itemconfig(self.dot, fill=self.col)
        self.root.after(120, self.pulse)

    # glisser pour déplacer, clic simple pour le menu
    def _clic(self, e):
        if e.type == tk.EventType.ButtonPress:
            self._ox, self._oy, self._bouge = e.x, e.y, False
        elif not self._bouge:
            self.menu.tk_popup(e.x_root, e.y_root)

    def _glisser(self, e):
        self._bouge = True
        self.root.geometry("+%d+%d" % (self.root.winfo_x() + e.x - self._ox, self.root.winfo_y() + e.y - self._oy))

    def ouvrir(self):
        self.nouvelles = 0
        self.maj_texte()
        webbrowser.open(f"http://127.0.0.1:{suivi.PORT}/")

    def basculer(self):
        self.actif = not self.actif
        self.maj_texte()

    def chercher(self):
        if self.occupe:
            return
        self.occupe = True
        self.maj_texte()
        threading.Thread(target=self._travail, daemon=True).start()

    def _travail(self):
        try:
            n = engine.cycle(["demo"] if DEMO else None)
        except Exception as e:
            print("erreur :", e); n = 0
        self.root.after(0, self._fini, n)

    def _fini(self, n):
        self.occupe = False
        self.nouvelles += n
        self.maj_texte()
        if n:
            self.root.bell()

    def planifier(self):
        if self.actif and not self.occupe:
            self.chercher()
        minutes = engine.config()["recherche"]["intervalle_minutes"]
        self.root.after(minutes * 60 * 1000, self.planifier)


if __name__ == "__main__":
    suivi.demarrer()
    Widget().root.mainloop()
