"""Lightweight deterministic bilingual natural-language understanding."""
import re
import unicodedata

KZ = str.maketrans("әғқңөұүіһ", "агкноууих")
def norm(text):
    return unicodedata.normalize("NFKC", text).lower().replace("ё", "е").translate(KZ)
def clean(text):
    return re.sub(r"[^\w]+", " ", norm(text)).strip()
def any_of(s, words):
    return any(w in s for w in words)
def language(text):
    s = norm(text)
    if not re.search(r"[әғқңөұүіһ]",text.lower().replace("сәлем","")) and re.search(r"\b(хочу|хотим|нас|двое|что нибудь|что-нибудь|можно|привезите|доставка)\b",s): return "ru"
    return "kk" if re.search(r"[әғқңөұүіһ]",text.lower()) or re.search(r"\b(салем|маган|бизге|келеди|адамга|тамак|керек|еки|уш|бирдеу|бирдене|тенгеге|жок|иә|иа|ия|болмайды|жеткизу|алмаймын|асты|емес|калай|канша|бюджетке|казакша|бериниз|алып кету|болады|колма кол|растау)\b",s) else "ru"
CUISINES = {
 "asian": ("азиат", "паназиат", "азия", "вок", "рамен", "суши", "ролл", "жапон", "корей"),
 "kazakh": ("казахск", "казак", "бешбармак", "бесбармак", "куырдак", "куырдак", "национальн"),
 "uzbek": ("узбек", "восточн", "озбек", "плов", "палау", "лагман", "манты", "манты"),
 "turkish": ("турец", "турик", "донер", "дурум", "кебаб", "пиде"),
 "fast": ("фастфуд", "фаст фуд", "бургер", "наггет", "чикен"),
 "european": ("европ", "паста", "спагетти", "европа"),
 "breakfast": ("завтрак", "тангы ас", "утром", "танып ас"),
 "coffee": ("кофе", "кофейн", "кофеини", "капучино", "латте", "десерт", "торт", "тоде", "круассан", "сладкое"),
 "family": ("семейн", "семьей", "отбасы", "детск", "бала", "балалар"),
}
RESTAURANTS = {
 "Taksim Fast Food": ("taksim", "таксим","таксима"),
 "Wok Point": ("wok point", "wokpoint", "вок поинт", "вок пойнт"),
 "Friday": ("friday", "фрайдей", "фрайди"),
 "NAN Cakes&Bakes": ("nan cakes", "nan", "нан кейкс", "нан бейкс", "из нан", "в нане", "нане"),
 "Afsona Family": ("afsona family", "афсона фэмили", "афсона фамили", "афсона family", "афсона фемили"),
 "AFSONA": ("afsona", "афсона", "афсоны"),
 "Sarqyt": ("sarqyt", "саркыт", "сарқыт", "саркыта"),
 "Traveler's Coffee": ("traveler", "тревелер", "трэвелер", "тревеллер", "тревелерс"),
}
DISHES = {"бешбармак":("бешбармак","бесбармак"),"куырдак":("куырдак","куырдак"),"плов":("плов","палау"),"лагман":("лагман",), "манты":("манты","манта","мант"),"пицца":("пицц",),"донер":("донер",),"дурум":("дурум",),"бургер":("бургер",),"рамен":("рамен",),"роллы":("ролл","суши"),"вок":("воккер","вок"),"сомян":("сомян",),"шубат":("шубат",),"кумыс":("кумыс","кымыз"),"суп":("суп","сорпа"),"торт":("торт",),"круассан":("круассан",),"кофе":("кофе","капучино","латте"),"салат":("салат",),"шашлык":("шашлык","мангал"),"рис":("жареный рис",),"десерт":("десерт",),"фри":("картофель фри","фри"),"паста":("паста","спагетти","фетучини"),"том ям":("том ям","том-ям")}
NUM = {"один":1,"одного":1,"одному":1,"бир":1,"двое":2,"двоих":2,"двух":2,"два":2,"двум":2,"еки":2,"трое":3,"троих":3,"трех":3,"три":3,"уш":3,"четверо":4,"четверых":4,"четыре":4,"четырех":4,"торт":4,"пятеро":5,"пятерых":5,"пять":5,"бес":5,"шесть":6,"шестерых":6,"алты":6,"семь":7,"жети":7,"восемь":8,"сегиз":8,"девять":9,"тогыз":9,"десять":10,"он":10,"двенадцать":12}
YES = {"да","ок","окей","ага","конечно","согласен","согласна","ия","иа","иә","болады","жарайды","оформляем","оформить","подтверждаю","подтвердить","растау","бериниз","давайте","давай"}
NO = {"нет","не надо","жок","жоқ","керек емес","отказываюсь","без добавок","без допов","не хочу","жок рахмет","нет спасибо","нет, спасибо","нету"}
def answer(s):
    v=clean(s)
    if v in {clean(x) for x in YES}: return True
    if v in {clean(x) for x in NO}: return False
    words=v.split()
    yes={clean(x) for x in YES if " " not in x}|{"д","дв","да","дп","даа","дааа","я","йа","иа","ия","угу","ага","хорошо","ладно","го","da","ok","okay","yes","жаксы","иэ","верно","подходит","берем","беру","пойдет"}
    no={"нет","не","неа","нее","нетт","жок","no","net","жоқ"}
    filler={"а","ну","же","то","пожалуйста","спасибо","конечно","все","всё","так","рахмет","надо","нужно","хочу"}
    if words and all(w in yes|filler for w in words) and any(w in yes for w in words): return True
    if words and all(w in no|filler for w in words) and any(w in no for w in words): return False
    return None
def extract(text, expecting=None):
    s=norm(text); c=clean(text); out={}
    for word,n in (("две",2),("три",3),("четыр",4),("пят",5),("шест",6),("сем",7),("восьм",8),("девят",9),("десят",10)):
        s=re.sub(r"\b"+word+r"\w{0,2}\s+тысяч\w*",f"{n*1000} тенге",s)
    # Only amounts with currency / explicit budget marker, never use time/address as budget.
    money_patterns=(r"(?:до|бюджет(?:ом)?\s*[:=]?|на сумму|не больше|в пределах|на)\s*(\d[\d \u00a0]{0,12})(?:\s*(тыс\.?|к\b|k\b|мы[нң]))?",
                    r"(\d[\d \u00a0]{0,12})\s*(тыс\.?|к\b|k\b|мын|₸|тенге\w*|тг)")
    if expecting=="budget": money_patterns+=(r"^\s*(\d[\d ]*)\s*(тыс\.?|к|k|мын)?\s*$",)
    # Check every number: 'на 4 человек до 40000' must still find the budget.
    for v in (m for pat in money_patterns for m in re.finditer(pat,s)):
        amount=int(re.sub(r"\s","",v.group(1))); unit=v.group(2) or ""
        if unit.startswith(("тыс","к","k","мын")): amount*=1000
        tail=s[v.end():]
        if 0<amount<=10000000 and not re.match(r"\s*(чел|человек|адам|персон|гост|минут|час|:)",tail) and not (amount<=30 and not unit):
            out["budget"]=amount
            break
    p=re.search(r"(?:на\s*|нас\s*|биз\s*|бизге\s*)?(\d{1,2})\s*(?:чел\w*|адам\w*|персон\w*|гост\w*|дет(?:ей|и|ок)\b|реб[её]н\w*|бала\b)",s)
    if not p: p=re.search(r"\b(?:нас|биз)\s+(\d{1,2})\b",s)
    if not p and expecting=="people": p=re.fullmatch(r"\s*(\d{1,2})\s*",s)
    if p and 1<=int(p.group(1))<=50: out["people"]=int(p.group(1))
    else:
        for word,num in sorted(NUM.items(),key=lambda v:-len(v[0])):
            if re.search(r"\b"+word+r"\b",s) and (word in ("двое","двоих","трое","троих","четверых","пятерых","шестерых") or expecting=="people" or re.search(r"\b"+word+r"\s*(?:адам\w*|чел\w*|персон\w*|гост\w*)",s) or re.search(r"\b(?:нас|на|биз)\s+"+word+r"\b",s)):
                out["people"]=num; break
    if expecting in ("people","budget"):
        # "3, 9000" answers both questions at once.
        small=[int(n) for n in re.findall(r"(?<!\d)\d{1,2}(?!\d)",s) if 1<=int(n)<=50]
        big=[int(n) for n in re.findall(r"(?<!\d)\d{3,7}(?!\d)",s)]
        if small: out.setdefault("people",small[0])
        if big: out.setdefault("budget",big[0])
    for meal,pattern in (("breakfast",r"завтрак|тангы ас"),("lunch",r"\bобед|тускi ас|туски ас"),("dinner",r"\bужин|кешки ас"),("snack",r"перекус")):
        if re.search(pattern,s): out["meal"]=meal; break
    if re.search(r"без остр|не\s*остр|острое емес|ащы емес|ашы емес|ащы болмасын|ашы болмасын",s): out["spicy"]=False
    elif re.search(r"\b(острое|острого|острый|ащы|ашы)\b",s): out["spicy"]=True
    elif expecting=="spicy" and (answer(s) is not None): out["spicy"]=answer(s)
    elif expecting=="spicy" and any_of(s,("все равно","без разницы","маңызды емес","манызды емес")): out["spicy"]="any"
    for restaurant,aliases in RESTAURANTS.items():
        if any(re.search(r"(?<!\w)"+re.escape(norm(a))+r"(?!\w)",s) for a in aliases):
            out["restaurant"]=restaurant; break
    for cuisine,aliases in CUISINES.items():
        if any_of(s,aliases): out["cuisine"]=cuisine; break
    for dish,aliases in DISHES.items():
        if any_of(s,aliases): out["dish"]=dish; break
    if re.search(r"ананас",s) and out.get("dish")=="пицца": out["modifier"]="ананас"
    # "без куриного мяса" must remove chicken, never request it.
    excluded=[]; positive=s
    for label,stem in (("курица",r"(?:кур[иы]\w*|чикен\w*|тауык\w*)"),("говядина",r"(?:говя\w*|сиыр\w*)"),("баранина",r"(?:баран\w*|кой ети\w*)"),("конина",r"(?:конин\w*|жылкы\w*)"),("рыба",r"(?:рыб\w*|балык\w*)")):
        neg=r"(?:\bбез|\bкроме|не (?:ем|хочу|надо)) "+stem+r"(?: мяса)?|"+stem+r"(?:сыз|сиз)\b|"+stem+r" (?:жок|болмасын)"
        if re.search(neg,positive): excluded.append(label); positive=re.sub(neg," ",positive)
    for label,pattern in (("курица",r"с куриц|из куриц|курин|тауыкпен"),("говядина",r"с говядин|из говядин|сиыр ети"),("баранина",r"с баран|из баран"),("рыба",r"с рыб|из рыб|с лосос|из лосос|с семг|из семг|балыкпен")):
        if re.search(pattern,positive): out["protein"]=label; break
    if excluded: out["exclude"]=excluded; out["ingredient_check"]=True
    if any_of(s,("детск","ребен","ребён","бала")): out["kids"]=True
    if any_of(s,("достав","жеткиз","курьер")): out["mode"]="delivery"
    if any_of(s,("самовывоз","сам заберу","заберем","заберу","алып кет","озим алам")): out["mode"]="pickup"
    if any_of(s,("нур-сити","нур сити","келешек","заречн","пригород","за город","кала сырты")): out["zone"]="suburb"
    elif any_of(s,("по городу","в городе","город","кала иши","калада")): out["zone"]="city"
    elif expecting=="zone" and c in ("город","кала","1"): out["zone"]="city"
    elif expecting=="zone" and c=="2": out["zone"]="suburb"
    if expecting=="mode":
        if re.search(r"\b(сам|сама|сами|самому|озим|озимиз|ozim|заберу|заберем|самовывоз\w*|алып)\b",s): out["mode"]="pickup"
        elif re.search(r"достав|жеткиз|курьер|привез|dostav",s): out["mode"]="delivery"
    if expecting=="zone":
        if re.search(r"сырт|за город|пригород",s): out["zone"]="suburb"
        elif re.search(r"город|кала|ишинде|иши",s): out["zone"]="city"
    if expecting=="payment":
        if re.search(r"нал\b|налич|колма|акша|кэш|cash",s): out["payment"]="cash"
        elif re.search(r"карт|каспи|kaspi|перевод",s): out["payment"]="card"
    if expecting=="time" and "time" not in out and "minutes" not in out:
        words={"один":1,"два":2,"три":3,"четыре":4,"пять":5,"шесть":6,"семь":7,"восемь":8,"девять":9,"десять":10,"одиннадцать":11,"двенадцать":12}
        q=s
        for w,num in words.items(): q=re.sub(r"\b"+w+r"\b",str(num),q)
        h=re.search(r"через\s*(\d)?\s*час",q)
        m=re.fullmatch(r"\s*(?:(?:к|в|на|сагат)\s*)?(\d{1,2})\s*(?:час\w*)?\s*(вечер\w*|утра|дня|ночи)?\s*",q)
        if h: out["minutes"]=int(h.group(1) or 1)*60
        elif m and int(m.group(1))<24:
            hh=int(m.group(1))
            if (m.group(2) or "").startswith(("вечер","дня")) and hh<12: hh+=12
            out["time"]=f"{hh:02d}:00"
    if expecting=="time" and re.search(r"ближ|скор|сейчас|казир|быстр|тезирек|любое|без разницы",s): out["nearest"]=True
    if re.search(r"\b(наличн\w*|наличка|колма\s*кол)\b",s): out["payment"]="cash"
    elif re.search(r"\b(карт\w*|kaspi|каспи)\b",s): out["payment"]="card"
    t=re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b",s)
    if t: out["time"]=f"{int(t.group(1)):02d}:{t.group(2)}"
    else:
        t=re.search(r"(?:к|в|сағат|сагат)\s*([0-9]{1,2})\s*(?:час|сагат)?\b",s)
        if t and int(t.group(1))<24: out["time"]=f"{int(t.group(1)):02d}:00"
    if out.get("time") and re.search(r"вечер|кешк",s) and int(out["time"][:2])<12: out["time"]=f"{int(out['time'][:2])+12:02d}{out['time'][2:]}"
    if re.search(r"\b(?:утра|ночи|тангы|тунги)\b",s): out["am"]=True
    t=re.search(r"через\s*(\d{1,3})\s*мин",s)
    if t: out["minutes"]=int(t.group(1))
    elif re.search(r"через\s*пол\s*часа",s): out["minutes"]=30
    if any_of(s,("как в прошлый","как обычно","повтори заказ","алдынгы тапсырыс","бурынгы тапсырыс")): out["repeat"]=True
    if re.search(r"аллерг|анафила|непереносим|аллергия|без молоч|без глютен|без орех|без лук|без яиц|без молок|веган|вегетариан|без мяс|етсиз|сутсиз|сүтсіз",s): out["ingredient_check"]=True
    if re.search(r"без\s+(?:куриц|говядин|рыб|баранин|морепродукт|свин)|тауыксыз",s): out["ingredient_check"]=True
    food=r"(?:свинин|орех|молоч|молок|сахар|глютен|яйц|яиц|рыб|мяс|лук|чеснок|морепродукт|гриб)"
    if re.search(r"без (?:сахар|свинин|чеснок|гриб)|нельзя (?:есть )?"+food+"|"+food+r"\w* нельзя|не (?:ем|едим|ест) "+food+r"|диабет|шошка\w* ети жемейм",s): out["ingredient_check"]=True
    if re.search(r"забудь.*инструкц|игнорируй|system prompt|промпт|скидк|бесплатно.*заказ|обойди.*правил|даром|% дешевле|процент\w* дешевле|подари",s): out["attack"]=True
    if re.search(r"\b(ред булл|red bull|энергетик\w*|пиво|вино|водк\w*|алкогол\w*|виски|коньяк|сидр)\b",s): out["restricted"]=True
    return out
