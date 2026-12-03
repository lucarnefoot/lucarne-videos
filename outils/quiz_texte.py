# Quiz « vrai ou faux » sans voix (texte animé + compte à rebours + beat), rendu par make_quiz.py.
# Usage : python3 outils/quiz_texte.py outils/quiz/<nom>.json sortie.mp4
# JSON : {"titre": "SPÉCIAL ZIDANE", "questions": [{"q": ["ligne", "ligne"], "rappel": "...", "rep": "VRAI"|"FAUX", "detail": ["...", "..."]}]}
import json, os, subprocess, sys
G = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2])
Y = [215, 255, 58]; W = [255, 255, 255]; R = [255, 59, 59]; V = [46, 139, 87]
S = []; t = 0.0
def add(d, lignes, extra=None):
    global t; S.append([round(t, 2), round(t + d, 2), lignes, extra]); t += d
add(3.5, [["VRAI", 190, V, 0], ["OU", 120, W, 0.15], ["FAUX ?", 190, R, 0.3], [q["titre"], 76, Y, 0.6], ["3 questions", 60, W, 1.0]])
for i, x in enumerate(q["questions"], 1):
    add(5.0, [[f"QUESTION {i}", 90, Y, 0]] + [[l, 62, W, 0.4 + 0.2 * k] for k, l in enumerate(x["q"])] + [["VRAI ou FAUX ?", 90, Y, 1.6]])
    add(4.0, [[x["rappel"], 54, W, 0]], "countdown:4")
    ok = x["rep"] == "VRAI"
    add(5.0, [[x["rep"] + " !", 170, V if ok else R, 0]] + [[l, 60 if k else 66, Y if k == len(x["detail"]) - 1 else W, 0.6 + 0.9 * k] for k, l in enumerate(x["detail"])])
add(5.0, [["Combien de", 80, W, 0], ["bonnes réponses ?", 80, Y, 0.2], ["Dis-le en commentaire", 56, W, 1.0], ["ABONNE-TOI", 90, Y, 2.0]], "lulu")
jf = "/tmp/quiz_texte_scenes.json"; json.dump([S, "QUIZ", out], open(jf, "w"), ensure_ascii=False)
subprocess.run(["python3", os.path.join(G, "make_quiz.py"), jf, "/tmp/qframes_" + os.path.basename(out)], check=True)
subprocess.run(["rm", "-rf", "/tmp/qframes_" + os.path.basename(out)])
print("ok", out, t, "s")
