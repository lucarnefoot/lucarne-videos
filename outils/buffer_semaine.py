# Programme une semaine Lucarne sur Buffer : textes différents YouTube / TikTok, sans doublon de créneau.
# Usage : BUFFER_API_KEY=... python3 outils/buffer_semaine.py textes/semaine3/planning.json [--essai]
# planning.json : [{"cle", "dueAt" (UTC ISO), "url", "reseaux": ["youtube","tiktok"], "titre", "yt", "tt", "type": "short"|"long"}]
import json, os, sys, urllib.request

API = "https://api.buffer.com"; ORG = "6ae877f418a45197780f4921"
CANAUX = {"youtube": "6ae8785ce29c69a171371c85", "tiktok": "6ae8783be29c69a171371bac"}

def gql(q, v=None):
    req = urllib.request.Request(API, json.dumps({"query": q, "variables": v or {}}).encode(),
                                 {"Authorization": "Bearer " + os.environ["BUFFER_API_KEY"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=120))
    if d.get("errors"): raise SystemExit(json.dumps(d["errors"], ensure_ascii=False))
    return d["data"]

def programmes():
    out, apres = [], None
    while True:
        d = gql("""query($o: OrganizationId!, $a: String){ posts(first:100, after:$a, input:{organizationId:$o, filter:{status:[scheduled]}}){
          edges{ node{ id dueAt channelService text } } pageInfo{ hasNextPage endCursor } } }""", {"o": ORG, "a": apres})["posts"]
        out += [e["node"] for e in d["edges"]]
        if not d["pageInfo"]["hasNextPage"]: break
        apres = d["pageInfo"]["endCursor"]
    return out

MUT = """mutation($i: CreatePostInput!){ createPost(input:$i){ __typename ... on PostActionSuccess{ post{ id dueAt } }
  ... on InvalidInputError{ message } ... on UnexpectedError{ message } ... on RestProxyError{ message }
  ... on NotFoundError{ message } ... on UnauthorizedError{ message } ... on LimitReachedError{ message } } }"""

plan = json.load(open(sys.argv[1])); essai = "--essai" in sys.argv
deja = {(n["channelService"], (n["dueAt"] or "")[:16]) for n in programmes()}
for p in plan:
    for svc in p["reseaux"]:
        if (svc, p["dueAt"][:16]) in deja: print(p["cle"], svc, "déjà programmé : rien fait"); continue
        video = {"url": p["url"], "metadata": {"title": p["titre"]}}
        if svc == "tiktok":
            titre_tt = p["titre"].replace(" #shorts", "").replace("#shorts", "").strip()
            video["metadata"] = {"title": titre_tt, "thumbnailOffset": 0}
            meta = {"tiktok": {"title": titre_tt, "isAiGenerated": True}}; texte = p["tt"]
        else:
            meta = {"youtube": {"title": p["titre"], "categoryId": "17", "privacy": "public", "madeForKids": False, "isAiGenerated": True,
                                "notifySubscribers": True, "embeddable": True, "license": "youtube"}}; texte = p["yt"]
            if p.get("type") == "long": meta["youtube"]["type"] = "regularVideo"
        inp = {"channelId": CANAUX[svc], "text": texte, "assets": [{"video": video}], "metadata": meta, "dueAt": p["dueAt"],
               "mode": "customScheduled", "schedulingType": "automatic", "needsApproval": False, "aiAssisted": True}
        if essai: print("ESSAI", p["cle"], svc, p["dueAt"], len(texte), "car."); continue
        r = gql(MUT, {"i": inp})["createPost"]; print(p["cle"], svc, json.dumps(r, ensure_ascii=False)); sys.stdout.flush()
