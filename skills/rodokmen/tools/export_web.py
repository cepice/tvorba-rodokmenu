#!/usr/bin/env python3
"""Export dat rodokmenu (data/*) do webu ve složce web/.

Čte data/osoby.py, data/zaznamy.json, data/svazky.json, data/prepisy.json, data/zvyrazneni.json,
data/mista.json, data/web.json, data/dokumenty.json, volitelná data/bio.json a data/statistiky.json.
Zapisuje web/src/data/site.json, web/src/generated/*, web/public/{img,zdroje,fans,stroms},
web/public/prihlaseni.html, web/nginx.conf, web/apache.htaccess a web/netlify/edge-functions/brana.js.

Spouští se z web/ příkazem `npm run data` (nebo přímo `python3 -I tools/export_web.py`, na Windows `python -I -X utf8 …`).
"""
import hashlib, html, json, os, re, shutil, subprocess, sys, unicodedata
from datetime import date
from statistics import mean, median
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
WEB = os.path.join(ROOT, "web")
VYREZY = os.path.join(ROOT, "vyrezy")      # výřezy zápisů a dokumentů (asi 1800 px) – zobrazují se na webu
ZDROJE = os.path.join(ROOT, "zdroje")      # tytéž výřezy v plném rozlišení (proklik)

LINE_COLORS = {8: "#EFB45F", 9: "#F09A78", 10: "#E58AA6", 11: "#B99AE0",
               12: "#86B8E8", 13: "#6FCBB9", 14: "#9CD17A", 15: "#D3D46A"}
STATUS = {"doc": "doloženo matrikou", "prob": "pravděpodobné", "fam": "údaj od rodiny",
          "mh": "jen z cizího rodokmenu", "unk": "neznámé"}
LIVING = set()   # naplní se z data/osoby.py: living=True nebo poznámka obsahuje „žijící“
KINDS = {"N": "křest / narození", "O": "sňatek", "Z": "úmrtí", "I": "rejstřík", "S": "sčítání lidu", "J": "jiný pramen"}
WEEKDAYS = ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]
HOLIDAYS = {(1, 1): "Nový rok", (1, 6): "Tři krále", (5, 1): "Svátek práce", (5, 8): "Den vítězství",
            (7, 5): "Den slovanských věrozvěstů", (9, 28): "Den české státnosti",
            (10, 28): "vzniku Československa", (11, 17): "Den boje za svobodu a demokracie",
            (12, 24): "Štědrý den", (12, 25): "první svátek vánoční", (12, 26): "druhý svátek vánoční"}


def jload(name, default):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_people():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    for name, default in (("P", {}), ("SIDE", []), ("LINES", {}), ("ISSUES", []), ("HYPOTEZY", []), ("SAME", {})):
        ns.setdefault(name, default)
    return ns


def record_rows():
    svazky = jload("svazky.json", {})
    rows = []
    for z in jload("zaznamy.json", []):
        sv = svazky.get(z.get("svazek", ""), {})
        key = z["klic"]
        rows.append(dict(
            key=key, kind=z.get("druh", "J"), date=z.get("datum", ""), title=z.get("nazev", key),
            summary=public_note(z.get("shrnuti", "")), scan=z.get("snimek", ""),
            archive=sv.get("archiv", ""), volume=sv.get("svazek", ""), vdesc=sv.get("popis", ""),
            portal=sv.get("portal", "archivu"), url=z.get("odkaz") or sv.get("url", ""),
            img=os.path.exists(os.path.join(VYREZY, key + ".jpg")),
            full=os.path.exists(os.path.join(ZDROJE, key + ".jpg")),
        ))
    return rows


def strip_comments(md):
    """Poznámky <!-- … --> v markdownu jsou pro Clauda, ne pro web."""
    return re.sub(r"<!--.*?-->\n?", "", md, flags=re.S)


def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def norm_answer(text):
    """Stejná normalizace jako v prihlaseni.html: bez diakritiky, malá písmena, jen a-z0-9."""
    t = unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", t)


def years(y):
    y = (y or "").strip()
    ys = re.findall(r"\d{4}", y)
    if not ys:
        return ""
    if y.startswith("*"):
        # „* 1826“, „* asi 1700“, „* asi 1652–1657“ (rozmezí narození) → jen narození, odhad se značkou ≈;
        # „* asi 1633 – † 1716“ (za pomlčkou úmrtí) → celý život jako „≈1633–1716“
        body = y[1:].strip()
        h, d, t = body.partition("–")
        if not (d and "†" in t and re.search(r"\d{4}", t)):   # „† ?“ bez roku úmrtí = jen narození
            return "* " + ("≈" if re.match(r"^(asi|≈)", body) else "") + ys[0]
        y = (h + "–" + t.replace("†", "")).strip()
    approx = "≈" if re.match(r"^(asi|≈)", y) else ""
    head, dash, tail = y.partition("–")
    if y.startswith(("?", "†")) or (dash and not re.search(r"\d", head)) or re.match(r"po\b", y):
        # neznámé narození: ukázat jen úmrtí („? – před 1743“ → „† před 1743“, „– po 1921“ → „žil 1921“)
        if re.search(r"\bpo\b", tail or y):
            return "žil " + ys[-1]
        return "† " + ("před " if "před" in y else "") + ys[-1]
    if len(ys) == 1:
        return approx + ys[0]
    # „1889 – před 1936“ → „1889–před 1936“ (ne „1889–?“, horní odhad úmrtí se neztratí), „1849 (?)“ → „1849?“
    second = ("před " if "před" in tail else ("po " if re.search(r"\bpo\b", tail) else "") +
              ("≈" if re.search(r"(asi|≈)", tail) else "")) + ys[-1] + ("?" if "(?)" in tail else "")
    return f"{approx}{ys[0]}–{second}"


# Na mapu jen obce, kde osoba sama žila. Údaje zmiňují i cizí obce: faru („fara Prčice“), okres, přívlastek
# („Chlum u Hořic“), rodnou obec matky („roz. Nováková z Bašnic“, „a Juliany z Hovězí“, „a Rosiny, dcery sedláka
# z Hovězí“) a u muže obec nevěsty („× 1758 Hořice Kateřina z Bašnic“). U ženy obec muže zůstává – po svatbě
# obvykle žila u něj. Nejisté jméno „(?)“ vzor nepřeruší („a Marie Josífkové (?) z Humpolce“).
MISTO_CIZI = re.compile(r"(?:\bu|\bfara|\bokres|\boddíl|\bsňatků|\brodu z)\s+$")
FARA = re.compile(r"\bfara\s+$")
_Q = r"(?:\s*\(\?\))?"
_JMENO = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+"
# Rodná obec matky jen ve větě o rodičích („syn Jana a Marie roz. Nováková z Bašnic“, „matka Marie z Bašnic“); vlastní
# původ osoby („roz. Nováková z Bašnic“ u ženy, „rodem z Hořic“, „rozený v Hořicích“) na mapě zůstává.
RODINA = re.compile(rf"\b(?:a|matka)\s+{_JMENO}(?:\s+{_JMENO}){{0,3}}{_Q}(?:\s+roz\.\s+\w+{_Q})?\s+ze?\s+[^,;()]+"
                    rf"|\ba\s+{_JMENO}{_Q},\s+dcery\b[^;]*?\bze?\s+[^,;()]+")


NEVESTA = re.compile(rf"(^×[^,;()]*\(ze?\s+[^()]+\)(?=\s+{_JMENO}))|(?<!ženich )\bze?\s+[^,;()]+")


def vlastni_text(fakty, muz):
    """Údaje osoby bez rodných obcí matky (a u muže bez obce nevěsty ve sňatku) – z toho se hledají obce na mapu."""
    out = []
    for f in fakty:
        f = RODINA.sub("", f)
        if muz:   # jen sňatek až do středníku; „ženich ze …“ je muž sám
            # a „× 1653 Rakovník (ze Šanova) Justýna“ – závorka před jménem nevěsty – je také původ ženicha
            f = re.sub(r"×[^;]*", lambda m: NEVESTA.sub(lambda n: n.group(1) or "", m.group()), f)
        out.append(f)
    return " ".join(out)


def zil_v(text, rx, fary=False):
    """Obec `rx` je ve vlastním textu osoby jinde než za „fara“, „okres“, „u“ (Chlum u Hořic)…
    S `fary` (web.json: mapa_fary) se počítá i obec za „fara“ – místo křtu nebo sňatku."""
    return any(fary and FARA.search(text[:m.start()]) or not MISTO_CIZI.search(text[:m.start()]) for m in rx.finditer(text))


def life_facts(facts):
    """Rozdělí fakta na veřejné životní sekce; nic nemění v datech."""
    out = {"birth": [], "marriage": [], "death": [], "other": []}
    for f in facts or []:
        s = str(f).strip()
        if s.startswith("*"):
            out["birth"].append(s[1:].strip())
        elif s.startswith("×"):
            out["marriage"].append(s[1:].strip())
        elif s.startswith("†"):
            out["death"].append(s[1:].strip())
        elif s:
            out["other"].append(s)
    return out


def exact_date(text):
    """Přesné datum na začátku textu; nejisté a alternativní čtení vrací None."""
    if not text:
        return None
    s = str(text).strip().lstrip("*×† ").strip()
    m = re.match(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})", s)
    if not m:
        return None
    if re.search(r"\?|\basi\b|\bcca\b|nebo|před|po\b|/|čten|den narození", s, flags=re.I):
        return None
    d, mo, y = map(int, m.groups())
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def fact_date(facts, marker):
    for f in facts or []:
        if isinstance(f, str) and f.startswith(marker):
            d = exact_date(f)
            if d:
                return d
    return None


def iso_date(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def completed_years(start, end):
    return end.year - start.year - ((end.month, end.day) < (start.month, start.day))


def decimal_age(start, end):
    return (end - start).days / 365.2425


def czech_plural(n, one, few, many):
    return one if n == 1 else few if 2 <= n <= 4 else many


def weekday_name(d):
    return WEEKDAYS[d.weekday()]


def date_label(d):
    return f"{d.day}. {d.month}. {d.year}"


def side_sibling_count(k, side):
    count, approx, half = 0, False, False
    for s in side:
        if s.get("k") != k:
            continue
        t = str(s.get("t", "")).strip().lower()
        if t.startswith("nevl"):
            # česká zkratka „nevlastní“ může začínat i „nevlastní“
            if "bratr" in t or "sestr" in t:
                count += 1
                half = True
            continue
        if not t.startswith(("bratr", "sestra", "sestry", "sourozenci")):
            continue
        if "dvojčat" in t:
            count += 2
        elif re.search(r"pět sester a bratra", t):
            count += 6
        elif re.search(r"(?:dvě|2) sestry", t):
            count += 2
            approx = True
        else:
            count += 1
    return count, approx, half


def children_count(k, person, cfg):
    if "children" in cfg:
        return int(cfg["children"])
    return len(person.get("children", []))


def person_interesting(k, person, P, dates, stat_cfg, SIDE, by_slug):
    if k in LIVING:
        return ["Žijící – přesné údaje jsou neveřejné."]
    cfg = stat_cfg.get(str(k), {})
    di = dates.get(k, {})
    birth, marriage, death = di.get("birth"), di.get("marriage"), di.get("death")
    male = person["sex"] == "M"
    out = []
    if birth:
        out.append(f"{'Narozen' if male else 'Narozena'} {date_label(birth)} – {weekday_name(birth)}.")
    if marriage:
        out.append(f"Sňatek {date_label(marriage)} – {weekday_name(marriage)}.")
    if death:
        out.append(f"Úmrtí {date_label(death)} – {weekday_name(death)}.")
    if birth and death:
        out.append(f"{'Dožil se' if male else 'Dožila se'} {completed_years(birth, death)} let.")
    if birth:
        parents = []
        for role, pk in (("otec", 2 * k), ("matka", 2 * k + 1)):
            pd = dates.get(pk, {}).get("birth")
            if pd:
                parents.append(f"{role} {completed_years(pd, birth)} let")
        if parents:
            out.append("Rodiče při narození: " + ", ".join(parents) + ".")
    sib, approx, half = side_sibling_count(k, SIDE)
    if "siblings" in cfg:
        sib, approx, half = int(cfg["siblings"]), bool(cfg.get("siblings_approx")), bool(cfg.get("siblings_half"))
    only = bool(cfg.get("only_child")) or any("jedináček" in str(f).lower() for f in P[k].get("f", [])) \
        or "bez sourozenců" in str(P[k].get("note", "")).lower()
    if only:
        out.append("Sourozenci: žádní – jedináček.")
    elif sib:
        prefix = "nevlastní " if half else ("asi " if approx else "")
        out.append(f"Sourozenci: {prefix}{sib} {czech_plural(sib, 'sourozenec', 'sourozenci', 'sourozenců')}.")
    else:
        out.append("Sourozenci: počet neznámý.")
    kids = children_count(k, person, cfg)
    if kids is not None:
        suffix = " (pouze známé)" if cfg.get("children_approx") else ""
        out.append(f"Známé děti: {kids} {czech_plural(kids, 'dítě', 'děti', 'dětí')}{suffix}.")
    out.extend(str(x) for x in cfg.get("notes", []))
    if birth and (birth.month, birth.day) in HOLIDAYS:
        out.append(f"Narození připadlo na {HOLIDAYS[(birth.month, birth.day)]}.")
    if birth and death:
        if birth.weekday() == death.weekday():
            out.append("Narození i úmrtí připadly na stejný den týdne.")
        if (birth.month, birth.day) == (death.month, death.day):
            out.append("Narození i úmrtí měly stejné číslo a měsíc.")
    if birth and marriage and (birth.month, birth.day) == (marriage.month, marriage.day):
        out.append("Sňatek připadl na narozeniny.")
    spouse = by_slug.get(person.get("spouse"))
    if birth and spouse:
        sd = dates.get(spouse["k"], {}).get("birth")
        if sd and (birth.month, birth.day) == (sd.month, sd.day):
            out.append("Manželé mají stejné narozeniny.")
    if birth:
        for child_slug in person.get("children", []):
            child = by_slug.get(child_slug)
            if not child:
                continue
            cd = dates.get(child["k"], {}).get("birth")
            if cd and (birth.month, birth.day) == (cd.month, cd.day):
                out.append("Dítě má stejné narozeniny.")
                break
    return list(dict.fromkeys(out))


def lifespan_stats(life_rows):
    """Souhrn dožití: průměr, medián, krajní hodnoty a rozdělení podle pohlaví.
    life_rows = [(k, jméno, datum narození, věk v dokončených letech), …]
    Pohlaví se bere z Kekulého čísla: sudá jsou otcové, lichá matky.
    """
    if not life_rows:
        return dict(average=None, median=None, sample=0, youngest=None, oldest=None, bySex=[])
    def souhrn(radky):
        veky = sorted(r[3] for r in radky)
        return dict(average=round(mean(veky), 1), median=round(median(veky), 1),
                    sample=len(veky), min=veky[0], max=veky[-1])
    vse = souhrn(life_rows)
    podle_pohlavi = []
    for znak, popis in (("M", "Muži"), ("F", "Ženy")):
        vyber = [r for r in life_rows if ("F" if r[0] % 2 else "M") == znak]
        if vyber:
            s = souhrn(vyber)
            s["label"] = popis
            s["sex"] = znak
            podle_pohlavi.append(s)
    nejstarsi = max(life_rows, key=lambda r: (r[3], r[2]))
    nejmladsi = min(life_rows, key=lambda r: (r[3], r[2]))
    return dict(
        average=vse["average"], median=vse["median"], sample=vse["sample"],
        youngest=dict(name=nejmladsi[1], age=nejmladsi[3]),
        oldest=dict(name=nejstarsi[1], age=nejstarsi[3]),
        bySex=podle_pohlavi,
    )


def interesting_stats(people, P, dates, stat_cfg, SIDE):
    life, life_rows, kids, mothers, fathers = [], [], [], [], []
    only_known = only_yes = 0
    weekdays = {w: 0 for w in WEEKDAYS}
    same_weekday = holiday_births = 0
    for p in people.values():
        k = p["k"]
        if k in LIVING:
            continue
        cfg = stat_cfg.get(str(k), {})
        di = dates.get(k, {})
        b, d = di.get("birth"), di.get("death")
        if b and d:
            vek = completed_years(b, d)
            if 0 <= vek <= 110:
                life.append(vek)
                life_rows.append((k, p["name"], b, vek))
            if b.weekday() == d.weekday():
                same_weekday += 1
        if b:
            weekdays[weekday_name(b)] += 1
            if (b.month, b.day) in HOLIDAYS:
                holiday_births += 1
        kc = children_count(k, p, cfg)
        if kc is not None:
            kids.append(kc)
        sib, approx, half = side_sibling_count(k, SIDE)
        if "siblings" in cfg:
            sib = int(cfg["siblings"])
        only = bool(cfg.get("only_child")) or any("jedináček" in str(f).lower() for f in P[k].get("f", [])) \
            or "bez sourozenců" in str(P[k].get("note", "")).lower()
        if only or sib or "siblings" in cfg:
            only_known += 1
            only_yes += int(only)
        if b:
            for role, pk in (("matka", 2 * k + 1), ("otec", 2 * k)):
                pd = dates.get(pk, {}).get("birth")
                if not pd:
                    continue
                age = completed_years(pd, b)
                parent = P.get(pk, {}).get("n", role)
                item = dict(age=age, parent=parent, child=p["name"], role=role)
                (mothers if role == "matka" else fathers).append(item)
    youngest_mother = min(mothers, key=lambda x: x["age"]) if mothers else None
    youngest_father = min(fathers, key=lambda x: x["age"]) if fathers else None
    return dict(
        averageLifespan=round(mean(life), 1) if life else None, lifespanSample=len(life),
        lifespan=lifespan_stats(life_rows),
        averageChildren=round(mean(kids), 1) if kids else None, childrenSample=len(kids),
        youngestMother=youngest_mother, youngestFather=youngest_father,
        familyYoungestMother=(stat_cfg.get("_summary") or {}).get("family_youngest_mother"),
        onlyChildren=dict(yes=only_yes, known=only_known),
        birthWeekdays=[dict(name=w, count=weekdays[w]) for w in WEEKDAYS],
        birthWeekdaySample=sum(weekdays.values()), sameWeekdayBirthDeath=same_weekday,
        holidayBirths=holiday_births,
    )


def public_note(text):
    """Veřejná poznámka bez interních jmen čtenářů a pracovních instrukcí."""
    if not text:
        return ""
    s = str(text)
    # závorky s technickým původem, kontrolou nebo interním číslem osoby
    s = re.sub(r"\s*\([^)]*(?:čtení|přečetl|četl|pomocník|kontrol|doverifik|model|subagent|vision)[^)]*\)",
               "", s, flags=re.I)
    # běžné pracovní přívlastky a instrukce
    s = re.sub(r"\b(?:k doverifikaci|k kontrole|při čtení)\b", "", s, flags=re.I)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" -–—")
    return s


def gen(k):
    return k.bit_length() - 1


def relation(k):
    g, male = gen(k), (k % 2 == 0)
    if g == 0:
        return "výchozí osoba rodokmenu"
    if g == 1:
        return "otec" if male else "matka"
    base = "dědeček" if male else "babička"
    if g <= 5:
        return "pra" * (g - 2) + base
    return f"{'předek' if male else 'předkyně'} v {g}. generaci ({'pra' * (g - 2)}{base})"


def placeholder(p):
    return p["n"].startswith(("otec neuveden", "matka neuvedena")) or p["n"] in ("", "?")


def magick_bin():   # ImageMagick 7 (magick), jinak 6 (convert) – ten ale ne na Windows, tam je convert.exe jiný program
    return shutil.which("magick") or (os.name != "nt" and shutil.which("convert")) or None


def size(path):
    w, h = subprocess.run([magick_bin(), path + "[0]", "-format", "%w %h", "info:"],
                          capture_output=True, text=True, check=True).stdout.split()
    return int(w), int(h)


def draw_boxes(src, dst, boxes, small):
    """Kopie výřezu v plném rozlišení s nakreslenými rámečky (pokud má stejný poměr stran jako webový výřez,
    na kterém se rámečky měřily). Vrací False, pak se kopíruje bez rámečků."""
    if not os.path.exists(small) or not magick_bin():
        return False
    (W, H), (w, h) = size(src), size(small)
    if abs(W / H - w / h) > 0.015 * (w / h):
        return False
    sw = max(4, round(W / 450))
    cmd = [magick_bin(), src, "-fill", "none", "-stroke", "#d7302a", "-strokewidth", str(sw)]
    for x0, y0, x1, y1 in boxes:
        cmd += ["-draw", f"rectangle {x0 * W:.0f},{y0 * H:.0f},{x1 * W:.0f},{y1 * H:.0f}"]
    subprocess.run(cmd + ["-quality", "90", dst], check=True)
    return True


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def login_files(cfg):
    """Přihlašovací brána: otázka na webu, na serveru (nginx i Netlify) jen otisk odpovědi (SHA-256).
    Stejný otisk spočítá přihlašovací stránka a uloží ho do cookie – samotná odpověď se nikam neukládá."""
    login = cfg.get("prihlaseni") or {}
    answer = norm_answer(str(login.get("odpoved", "")))   # i číslo („1923“ bez uvozovek)
    tpl = open(os.path.join(WEB, "prihlaseni.sablona.html"), encoding="utf-8").read()
    if "rodokmen:" not in tpl:   # stará šablona (do 0.4.0) ukládá do cookie odpověď – s novou bránou by se nikdo nepřihlásil
        sys.exit("CHYBA: web/ má starou šablonu přihlášení. Aktualizujte projekt: python3 -I <skill>/tools/novy_projekt.py <složka projektu>")
    contact = cfg.get("kontakt") or {}
    hint = ""
    if contact.get("email"):
        hint = (f'Neznáte odpověď? Napište {html.escape(contact.get("jmeno", ""))} na '
                f'<a href="mailto:{html.escape(contact["email"])}">{html.escape(contact["email"])}</a>.')
    page = (tpl.replace("{{NAZEV}}", html.escape(cfg.get("nazev", "Rodokmen")))
               .replace("{{UVOD}}", html.escape(login.get("uvod", "Tenhle web je jen pro rodinu a příbuzné.")))
               .replace("{{OTAZKA}}", html.escape(login.get("otazka", "Odpověď na rodinnou otázku")))
               .replace("{{NAPOVEDA}}", hint))
    write(os.path.join(WEB, "public", "prihlaseni.html"), page)

    edge = os.path.join(WEB, "netlify", "edge-functions", "brana.js")
    if answer:
        digest = hashlib.sha256(("rodokmen:" + answer).encode()).hexdigest()
        nginx_map = f'  "{digest}" 1;'
        write(edge, open(os.path.join(WEB, "netlify", "brana.sablona.js"), encoding="utf-8").read().replace("{{HASH}}", digest))
    else:   # bez přihlášení – web je otevřený
        nginx_map = "  default 1;"
        if os.path.exists(edge):
            os.remove(edge)
    nginx = open(os.path.join(WEB, "nginx.sablona.conf"), encoding="utf-8").read()
    if not answer:   # otevřený web: default 0 v mapě přihlášení nahradí default 1 (dva default nginx odmítne)
        nginx = re.sub(r"(map \$cookie_rodokmen \$rodokmen_ok \{.*?)\n *default 0;", r"\1", nginx, count=1, flags=re.S)
    nginx = nginx.replace("{{ODPOVED}}", nginx_map)
    write(os.path.join(WEB, "nginx.conf"), nginx)
    apache_tpl = os.path.join(WEB, "apache.sablona.htaccess")
    if os.path.exists(apache_tpl):   # projekt ze starší šablony ho nemá – vznikne po aktualizaci projektu
        brana = ("# bez cookie s otiskem odpovědi → 401 a přihlašovací stránka\n"
                 f"RewriteCond %{{HTTP_COOKIE}} !(?:^|;\\s*)rodokmen={digest}(?:;|$)\n"
                 "RewriteRule ^ - [R=401,L]") if answer else "# otevřený web (prihlaseni.otevreny) – bez brány"
        write(os.path.join(WEB, "apache.htaccess"),
              open(apache_tpl, encoding="utf-8").read().replace("{{BRANA}}", brana))
    cloudflare_files(cfg, digest if answer else "")
    return bool(answer)


def cloudflare_files(cfg, digest):
    """Brána pro Cloudflare (web/cloudflare/worker.js) a web/wrangler.jsonc pro `npm run nasadit-cloudflare`."""
    tpl = os.path.join(WEB, "cloudflare", "worker.sablona.js")
    if not os.path.exists(tpl):
        return
    # Adresa https://<web>.<nazev>.workers.dev: cloudflare.nazev = subdoména účtu (jedna na účet, zakládá ji
    # nasadit_cloudflare.mjs), cloudflare.web = název webu na účtu (výchozí „rodokmen“; druhý projekt na stejném
    # účtu musí mít jiný, jinak by první web přepsal).
    cf = cfg.get("cloudflare") or {}
    for pole, priklad in (("nazev", "novakovi"), ("web", "rodokmen-dvorakovi")):
        hodnota = (cf.get(pole) or "").strip()
        if hodnota and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,48}[a-z0-9])?", hodnota):
            sys.exit(f"CHYBA: cloudflare.{pole} v data/web.json „{hodnota}“ nejde použít – jen malá písmena bez diakritiky, "
                     f"číslice a pomlčky (nejvýš 50 znaků), např. „{priklad}“.")
    web_nazev = (cf.get("web") or "").strip() or "rodokmen"
    worker = (open(tpl, encoding="utf-8").read().replace("{{HASH}}", digest)
              .replace("{{OTEVRENY}}", "false" if digest else "true"))
    write(os.path.join(WEB, "cloudflare", "worker.js"), worker)
    wrangler = {
        "name": web_nazev,
        "main": "cloudflare/worker.js",
        "compatibility_date": "2026-10-01",
        "workers_dev": True,      # adresa https://<web>.<subdoména>.workers.dev
        "preview_urls": False,    # bez zvláštních adres pro jednotlivé verze
        "assets": {"directory": "./dist", "binding": "ASSETS", "run_worker_first": True,
                   "not_found_handling": "404-page"},
    }
    write(os.path.join(WEB, "wrangler.jsonc"),
          "// Vyrábí tools/export_web.py – ručně neupravovat. Nasazení: npm run nasadit-cloudflare.\n"
          + json.dumps(wrangler, ensure_ascii=False, indent=2) + "\n")


def main():
    global LIVING
    ns = load_people()
    P, LINES, SIDE, ISSUES = ns["P"], ns["LINES"], ns["SIDE"], ns["ISSUES"]
    LIVING = {k for k, p in P.items()
              if p.get("living") is True or "žijící" in str(p.get("note", "")).lower()}
    if 1 not in P:
        sys.exit("V data/osoby.py chybí výchozí osoba (číslo 1).")
    SAME = ns["SAME"]                       # alias Kekulé → kanonické Kekulé (předek v rodokmenu vícekrát)
    cfg = jload("web.json", {})
    login = cfg.get("prihlaseni") or {}
    if "--nasazeni" in sys.argv and not norm_answer(str(login.get("odpoved", ""))) and not login.get("otevreny"):
        if str(login.get("odpoved", "")).strip():
            sys.exit("CHYBA: odpověď na přihlašovací otázku musí obsahovat písmena nebo číslice z latinky "
                     "(azbuka a samotné symboly nejdou, diakritika nevadí). Zvolte s uživatelem jinou odpověď.")
        sys.exit("CHYBA: v data/web.json není odpověď na přihlašovací otázku – web by byl otevřený komukoli.\n"
                 "Nastavte prihlaseni.odpoved, nebo (jen když to opravdu chcete) prihlaseni.otevreny: true.")
    docs_cfg = jload("dokumenty.json", [])
    bios = jload("bio.json", {})
    stat_cfg = jload("statistiky.json", {})
    recs = {r["key"]: r for r in record_rows()}
    dates = {}
    for k, p in P.items():
        scfg = stat_cfg.get(str(k), {})
        if scfg.get("exclude_dates"):
            continue
        marriage = fact_date(p.get("f", []), "×")
        if not marriage:
            for key in p.get("r", []):
                r = recs.get(key, {})
                if r.get("kind") == "O":
                    marriage = exact_date(r.get("date", ""))
                    if marriage:
                        break
        dates[k] = dict(birth=iso_date(scfg.get("birth")) or fact_date(p.get("f", []), "*"),
                        marriage=iso_date(scfg.get("marriage")) or marriage,
                        death=iso_date(scfg.get("death")) or fact_date(p.get("f", []), "†"))

    slugs, used = {}, set()
    for k in sorted(P):
        p = P[k]
        if placeholder(p) or k in SAME:
            continue
        yv = (p.get("y") or "").strip()
        ys = [] if yv.startswith(("?", "†")) else re.findall(r"\d{4}", yv)   # rok úmrtí do adresy nedávat
        s = slugify(p["n"] + (" " + ys[0] if ys else ""))
        if s in used or not s:
            s = f"{s}-{k}"
        used.add(s)
        slugs[k] = s
    for a, c in list(SAME.items()):
        if c not in slugs:   # hlavní osoba je zástupná (bez jména) nebo chybí – alias nemá kam ukazovat
            print(f"POZOR: SAME {a} -> {c} – osoba {c} je zástupná nebo chybí, alias vynechávám (oprav data/osoby.py)")
            del SAME[a]
            continue
        slugs[a] = slugs[c]
    aliases_of = {}
    for a, c in SAME.items():
        aliases_of.setdefault(c, []).append(a)

    def line_of(k):
        g = gen(k)
        return k >> (g - 3) if g >= 3 else None

    people = {}
    for k, p in sorted(P.items()):
        if k not in slugs or k in SAME:
            continue
        path, c = [], k
        while c >= 1:
            path.append(slugs.get(c))
            c //= 2
        people[slugs[k]] = dict(
            k=k, slug=slugs[k], name=p["n"], y=p.get("y", ""), years=years(p.get("y")), st=p.get("st", "unk"),
            status=STATUS.get(p.get("st"), ""), gen=gen(k), sex="M" if k == 1 and p.get("sex", "M") == "M" or k > 1 and k % 2 == 0 else "F",
            rel=relation(k), line=line_of(k), facts=p.get("f", []), note=bios.get(str(k)) or public_note(p.get("note", "")),
            life=life_facts(p.get("f", [])), records=[r for r in p.get("r", []) if r in recs],
            father=slugs.get(2 * k), mother=slugs.get(2 * k + 1),
            fatherUnknown=(2 * k in P and placeholder(P[2 * k])), motherUnknown=(2 * k + 1 in P and placeholder(P[2 * k + 1])),
            child=slugs.get(k // 2) if k > 1 else None, spouse=slugs.get(k ^ 1) if k > 1 else None,
            family=None, ownFamily=None, path=path,
            side=[dict(name=s["n"], text=public_note(s.get("t", "")), records=[r for r in s.get("r", []) if r in recs]) for s in SIDE if s["k"] == k],
            docs=[dict(img=d["img"], caption=d.get("popis", "")) for d in docs_cfg if k in d.get("osoby", [])],
            children=[slugs[c] for c in [k // 2] + [a // 2 for a in aliases_of.get(k, [])] if k > 1 and c in slugs],
            also=[dict(k=a, rel=relation(a), line=line_of(a), child=slugs.get(a // 2)) for a in aliases_of.get(k, [])],
        )
        if k in LIVING:
            # Soukromí žijících: na webu jen jméno a rok; přesné datum a rodinné historky zůstávají v datech.
            people[slugs[k]]["facts"] = []
            people[slugs[k]]["life"] = {"birth": [], "marriage": [], "death": [], "other": []}
            people[slugs[k]]["note"] = "Žijící – na webu uvádíme jen jméno a rok narození."
        if aliases_of.get(k):
            for a in aliases_of[k]:
                people[slugs[k]]["records"] = list(dict.fromkeys(people[slugs[k]]["records"] + [r for r in P.get(a, {}).get("r", []) if r in recs]))
            people[slugs[k]]["facts"] = [f for f in people[slugs[k]]["facts"] if not f.startswith("TÁŽ OSOBA")]

    families = {}
    for k in sorted(P):
        f, m = 2 * k, 2 * k + 1
        if k not in slugs or k in SAME or (f not in slugs and m not in slugs):
            continue
        fs, ms = slugs.get(f), slugs.get(m)
        fid = "-a-".join(x for x in (fs, ms) if x) if fs and ms else (fs or ms) + "-rodina"
        surname = ((P[m]["n"].split() or [""])[-1] if m in P else "").strip("()?")   # i zástupná matka bez jména
        mfacts = [x for x in P.get(f, {}).get("f", []) + P.get(m, {}).get("f", []) if x.startswith("×")]
        marriage = [x for x in mfacts if surname and surname[:5] in x] or mfacts
        frec = P.get(f, {}).get("r", []) + P.get(m, {}).get("r", [])
        child_rec = [r for r in P[k].get("r", []) if r in recs and recs[r]["kind"] == "N"]
        rlist = [r for r in dict.fromkeys(frec) if r in recs and recs[r]["kind"] == "O"] + child_rec
        if fid in families:   # stejný pár potkán dvakrát (předek v rodokmenu vícekrát) – jedna rodina, víc dětí
            fam = families[fid]
            fam["children"].append(slugs[k])
            fam["records"] = list(dict.fromkeys(fam["records"] + rlist))
            fam["side"] += people[slugs[k]]["side"]
        else:
            families[fid] = dict(id=fid, father=fs, mother=ms, fatherUnknown=f in P and placeholder(P[f]),
                                 child=slugs[k], children=[slugs[k]], marriage=marriage, records=rlist,
                                 line=line_of(f) if f in P else line_of(m), gen=gen(f), side=list(people[slugs[k]]["side"]))
        people[slugs[k]]["family"] = fid
        for x in (fs, ms):
            if x:
                people[x]["ownFamily"] = fid

    by_slug = {p["slug"]: p for p in people.values()}
    for p in people.values():
        p["interesting"] = person_interesting(p["k"], p, P, dates, stat_cfg, SIDE, by_slug)
    extra_stats = interesting_stats(people, P, dates, stat_cfg, SIDE)

    refs = {}
    for s, p in people.items():
        for r in p["records"] + [r for e in p["side"] for r in e["records"]]:
            refs.setdefault(r, []).append(s)
    hl = jload("zvyrazneni.json", {})
    prep = jload("prepisy.json", {})
    records = []
    for key, r in recs.items():
        r = dict(r)
        r["boxes"] = hl.get(key, {}).get("boxes", [])
        tr = prep.get(key, {})
        r["orig"], r["cs"] = tr.get("orig", ""), tr.get("cs", "")
        r["kindName"] = KINDS.get(r["kind"], r["kind"])
        r["people"] = list(dict.fromkeys(refs.get(key, [])))
        records.append(r)

    lines = {}
    for k, (name, desc) in sorted(LINES.items()):
        if k not in LINE_COLORS:
            continue
        members = [(p["k"], p) for p in people.values() if p["line"] == k]
        members += [(a["k"], p) for p in people.values() for a in p["also"] if a["line"] == k]
        members.sort(key=lambda x: x[0])
        ls = slugify(name)
        if ls in lines:   # dva rody stejného jména (např. Novákové z obou stran) – jinak by jeden tiše zmizel
            print(f"POZOR: rody {lines[ls]['k']} a {k} mají stejný název „{name}“ – rozliš je v LINES (data/osoby.py)")
            ls = f"{ls}-{k}"
        lines[ls] = dict(k=k, slug=ls, name=name, desc=desc, color=LINE_COLORS[k],
                                    root=slugs.get(k), people=[p["slug"] for _, p in members],
                                    gens={p["slug"]: gen(kk) for kk, p in members})
    lines = {s: l for s, l in lines.items() if l["root"]}
    for p in people.values():
        p["lineSlug"] = next((l["slug"] for l in lines.values() if l["k"] == p["line"]), None)

    places = []
    for name, e in jload("mista.json", {}).items():
        if "lat" not in e:
            continue
        rx = re.compile(e.get("re") or re.escape(name))
        hits = [p for p in people.values() if zil_v(vlastni_text(p["facts"], p["sex"] == "M"), rx, cfg.get("mapa_fary") is True)]
        byline = {}
        for p in sorted(hits, key=lambda p: p["k"]):
            byline.setdefault(p["line"] or 0, []).append(p["slug"])
        if e.get("hypoteza"):
            byline = {e.get("rod", 0): []}
        if not byline:
            continue
        yrs = [int(y) for p in hits for y in re.findall(r"\b1[4-9]\d\d\b", p["y"] or "")]
        places.append(dict(name=name, lat=e["lat"], lon=e["lon"], lines=[dict(k=k, people=v) for k, v in sorted(byline.items())],
                           years=[min(yrs), max(yrs)] if yrs else None, hypothesis=bool(e.get("hypoteza"))))

    known = [p for p in people.values() if p["k"] > 1]
    stats = dict(ancestors=len(known), documented=sum(p["st"] == "doc" for p in known), records=len(records),
                 generations=max(p["gen"] for p in people.values()) + 1, **extra_stats)
    hypotheses = [dict(line=h.get("rod"), title=h.get("nadpis", "Hypotéza"), text=h.get("text", ""),
                       items=[dict(name=x[0], text=x[1]) for x in h.get("polozky", [])
                              if isinstance(x, (tuple, list)) and len(x) == 2],
                       records=[r for r in h.get("zaznamy", []) if r in recs])
                  for h in ns["HYPOTEZY"] if isinstance(h, dict)]   # jiný zápis hlásí kontrola.py

    has_story = os.path.exists(os.path.join(DATA, "pribeh.md"))
    public_cfg = {k: v for k, v in cfg.items() if k != "prihlaseni"}
    public_cfg["maPribeh"] = has_story
    site = dict(config=public_cfg, places=places, root=slugs[1], aliases={a: slugs[a] for a in SAME}, people=people,
                families=families, records=records, lines=lines,
                issues=[dict(title=i, text="") if isinstance(i, str) else dict(title=i[0], text=i[1]) for i in ISSUES
                        if isinstance(i, str) or (isinstance(i, (tuple, list)) and len(i) == 2)],   # jiné hlásí kontrola.py
                stats=stats, hypotheses=hypotheses,
                docs=[dict(img=d["img"], caption=d.get("popis", ""), people=[slugs[k] for k in d.get("osoby", []) if k in slugs])
                      for d in docs_cfg if os.path.exists(os.path.join(VYREZY, d["img"] + ".jpg"))])

    write(os.path.join(WEB, "src", "data", "site.json"), json.dumps(site, ensure_ascii=False, indent=1))
    gen_dir = os.path.join(WEB, "src", "generated")
    for src, dst in (("archivni_dotazy.md", "dotazy.md"), ("research_log.md", "denik.md"), ("zajimavosti.md", "zajimavosti.md")):
        path = os.path.join(DATA, src)
        text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
        write(os.path.join(gen_dir, dst), strip_comments(re.sub(r"^# .*\n", "", text, count=1)))
    story = os.path.join(DATA, "pribeh.md")
    write(os.path.join(gen_dir, "pribeh.md"), strip_comments(open(story, encoding="utf-8-sig").read()) if has_story else "---\ntitle: Příběh\nlead: ''\n---\n")

    hrefs = os.path.join(gen_dir, "fan_hrefs.json")
    json.dump({k: f"/osoba/{s}/" for k, s in slugs.items()}, open(hrefs, "w", encoding="utf-8", newline="\n"))
    subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "fan_chart.py"),
                    os.path.join(gen_dir, "fan.svg"), "--web", hrefs], check=True, capture_output=True)

    # Vějíře pro jednotlivé osoby (volič na stránce /vejir): web/public/fans/fan_<k>.svg
    fans_dir = os.path.join(WEB, "public", "fans")
    os.makedirs(fans_dir, exist_ok=True)
    for k in P:
        try:
            subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "fan_chart.py"),
                            os.path.join(fans_dir, f"fan_{k}.svg"), "--web", hrefs, "--root", str(k)],
                           check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            print(f"upozornění: vějíř pro osobu {k} se nepovedl: {e.stderr.decode('utf-8', 'replace')[:200]}")

    # Rodinné stromy „motýlek“ (předci na východ, potomci na západ, sourozenci na sever): web/public/stroms/strom_<k>.svg
    stromy_dir = os.path.join(WEB, "public", "stroms")
    os.makedirs(stromy_dir, exist_ok=True)
    for k in P:
        try:
            subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "strom.py"),
                            os.path.join(stromy_dir, f"strom_{k}.svg"), "--web", hrefs, "--root", str(k)],
                           check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            print(f"upozornění: strom pro osobu {k} se nepovedl: {e.stderr.decode('utf-8', 'replace')[:200]}")

    gated = login_files(cfg)

    copied = 0
    # rámečky už nakreslené do public/zdroje (klíč → rámečky): překreslit jen snímky, jejichž rámečky se změnily.
    # Dřív se po každé změně data/zvyrazneni.json (každý ramecek.py) překreslovaly všechny plné snímky s rámečky
    # (stovky velkých skenů přes ImageMagick, export trval minuty). Evidence je mimo public/, na web nejde.
    nakresleno_json = os.path.join(WEB, ".ramecky_zdroju.json")
    try:
        nakresleno = json.load(open(nakresleno_json, encoding="utf-8"))
    except (OSError, ValueError):
        nakresleno = None
    if not isinstance(nakresleno, dict):
        nakresleno = None   # evidence chybí, je poškozená nebo cizí: první běh, rozhoduje čas změny zvyrazneni.json
    prvni_evidence = nakresleno is None
    nakresleno = nakresleno or {}
    zv = os.path.join(DATA, "zvyrazneni.json")
    hl_mtime = os.path.getmtime(zv) if os.path.exists(zv) else 0
    try:
        for sub, src_dir in (("img", VYREZY), ("zdroje", ZDROJE)):
            dst_dir = os.path.join(WEB, "public", sub)
            os.makedirs(dst_dir, exist_ok=True)
            for key in list(recs) + [d["img"] for d in docs_cfg] + ([cfg["uvod"]["foto"]] if cfg.get("uvod", {}).get("foto") else []):
                src = os.path.join(src_dir, key + ".jpg")
                dst = os.path.join(dst_dir, key + ".jpg")
                if not os.path.exists(src):
                    continue
                boxes = hl.get(key, {}).get("boxes", []) if sub == "zdroje" else []
                stale = not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)
                if sub == "zdroje" and not stale:
                    # bez evidence nevíme, co je nakresleno: jako dřív rozhoduje, zda se zvyrazneni.json změnilo po snímku
                    stale = (bool(boxes) and hl_mtime > os.path.getmtime(dst)) if prvni_evidence \
                        else nakresleno.get(key, []) != boxes
                if stale:
                    if not (sub == "zdroje" and boxes and draw_boxes(src, dst, boxes, os.path.join(VYREZY, key + ".jpg"))):
                        shutil.copy2(src, dst)
                    copied += 1
                if sub == "zdroje":
                    nakresleno[key] = boxes   # až po úspěšném nakreslení nebo zkopírování
    finally:   # i po pádu uložit, co už je hotové; zápis přes dočasný soubor, aby nezůstala půlka
        tmp = nakresleno_json + ".tmp"
        write(tmp, json.dumps(nakresleno, ensure_ascii=False, sort_keys=True))
        os.replace(tmp, nakresleno_json)
    print(f"{len(people)} osob, {len(families)} rodin, {len(records)} zápisů, {len(lines)} rodů, {len(places)} míst; "
          f"zkopírováno {copied} obrázků; přihlášení {'zapnuté' if gated else 'VYPNUTÉ (web je otevřený)'}")

    # odkazy v textech, které nikam nevedou (adresa osoby se změní třeba doplněním roku narození: jan-novak → jan-novak-1798)
    targets = dict(osoba=people, zdroj=recs, rod=lines, rodina=families)
    texts = {f: open(os.path.join(gen_dir, f), encoding="utf-8").read() for f in ("pribeh.md", "zajimavosti.md")}
    texts["web.json"] = json.dumps(cfg, ensure_ascii=False)
    texts["osoby.py (hypotézy)"] = json.dumps(hypotheses, ensure_ascii=False)
    broken = [(f, m.group(0)) for f, t in texts.items()
              for m in re.finditer(r"/(osoba|zdroj|rod|rodina)/([^/\s)\"'#?<>\]]+)", t) if m.group(2) not in targets[m.group(1)]]
    for f, link in dict.fromkeys(broken):
        print(f"POZOR: nefunkční odkaz {link}/ v {f} – oprav ho (adresy stránek jsou ve web/src/data/site.json)")


if __name__ == "__main__":
    main()
