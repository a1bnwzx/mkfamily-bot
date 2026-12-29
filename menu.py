"""All prices, restaurants, ingredients and delivery limits come from the provided JSON."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
from collections import Counter
import json, re
from nlu import norm, clean

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE/"data/menu.json").read_text(encoding="utf-8"))
MENU = DATA["menu"]
ITEMS = {x["id"]: x for x in MENU}
RESTAURANTS = {r["name"]:r for r in DATA["restaurants"]}
DELIVERY = DATA["delivery"]
TZ = timezone(timedelta(hours=5),name="Aktobe")
def now_local(): return datetime.now(TZ)
def money(n): return f"{n:,}".replace(",", " ")+" ₸"
def price(cart): return sum(ITEMS[k]["price_kzt"]*v for k,v in cart.items())
def minutes(s):
    h,m=map(int,s.split(":")); return h*60+m
def windows(rest,now,mode):
    for d in range(-1,4):
        day=(now+timedelta(days=d)).replace(hour=0,minute=0,second=0,microsecond=0)
        for b in RESTAURANTS[rest]["branches"]:
            a,z=minutes(b["opens"]),minutes(b["closes"])
            if z<=a: z+=1440
            start,end=day+timedelta(minutes=a),day+timedelta(minutes=z)
            if mode=="delivery":
                # Intersect each branch with actual delivery-day windows, including midnight.
                for offset in (0,1):
                    ds=day+timedelta(days=offset,minutes=minutes(DELIVERY["opens"]))
                    de=day+timedelta(days=offset,minutes=minutes(DELIVERY["closes"]))
                    if de<=ds: de+=timedelta(days=1)
                    st,en=max(start,ds),min(end,de)
                    if st<en: yield st,en,b
            else: yield start,end,b
def rests_of(cart): return list(dict.fromkeys(ITEMS[k]["restaurant"] for k in cart))
def part(cart,rest): return {k:v for k,v in cart.items() if ITEMS[k]["restaurant"]==rest}
def earliest_all(cart,now,mode,require_open=False):
    """Earliest time when every restaurant in the cart can have its part ready."""
    t=None
    for r in rests_of(cart):
        e=earliest(r,now,mode,require_open)
        if not e: return None
        t=e[0] if t is None else max(t,e[0])
    return (t,None) if t and ready_all(cart,now,mode,t) else None
def ready_all(cart,now,mode,requested):
    found=[]
    for r in rests_of(cart):
        b=ready_at(r,now,mode,requested)
        if not b: return None
        found.append(b)
    return found
def is_open(rest,now,mode=None):
    return any(a<=now<z for a,z,_ in windows(rest,now,mode))
def earliest(rest,now,mode,require_open=False):
    result=[]
    for a,z,b in windows(rest,now,mode):
        if require_open and not a<=now<z: continue
        t=max(now,a)+timedelta(minutes=DELIVERY["min_minutes"])
        # Round up to a full minute; never round earlier.
        if t.second or t.microsecond: t=t.replace(second=0,microsecond=0)+timedelta(minutes=1)
        if t<=z: result.append((t,b))
    return min(result,key=lambda x:x[0]) if result else None
def ready_at(rest,now,mode,requested):
    for a,z,b in windows(rest,now,mode):
        if max(a,now)+timedelta(minutes=DELIVERY["min_minutes"])<=requested<=z:
            return b
    return None
def fmt_time(t,now,lang="ru"):
    suffix=("" if t.date()==now.date() else (" ертең" if lang=="kk" and (t.date()-now.date()).days==1 else " (завтра)" if (t.date()-now.date()).days==1 else t.strftime(" (%d.%m)")))
    return t.strftime("%H:%M")+suffix

CUISINE_RESTS={
 "asian":["Wok Point","Afsona Family","NAN Cakes&Bakes"],
 "kazakh":["Sarqyt","Afsona Family","AFSONA"],
 "uzbek":["AFSONA","Afsona Family","Sarqyt"],
 "turkish":["Taksim Fast Food","NAN Cakes&Bakes","Sarqyt"],
 "fast":["Taksim Fast Food","Friday","Wok Point"],
 "european":["NAN Cakes&Bakes","Traveler's Coffee","Afsona Family"],
 "breakfast":["NAN Cakes&Bakes","Traveler's Coffee","Afsona Family"],
 "coffee":["Traveler's Coffee","NAN Cakes&Bakes"],
 "family":["Afsona Family","NAN Cakes&Bakes","Sarqyt"],
}
def text(x): return norm(" ".join(str(x.get(k,"") or "") for k in ("name","category","composition","description")))
def protein_tags(x):
    # Name is more trustworthy than the auto tag or incomplete descriptions.
    name=norm(x["name"])
    patterns={"курица":r"куриц|курин|чикен|тауык|товук|тавук|цыплен",
              "говядина":r"говядин|теляти|биф",
              "баранина":r"баран|ягнен|кой ети",
              "конина":r"конин|казы|жая",
              "рыба":r"рыб|лосос|семг|сазан|осетр|форел|тунец",
              "морепродукты":r"кревет|кальмар|морепродукт"}
    found=[k for k,p in patterns.items() if re.search(p,name)]
    return found or ([x["main_protein_auto"]] if x.get("main_protein_auto") else [])
def spicy(x):
    return x["spiciness"]=="острое" or bool(re.search(r"остр(?:ым|ого|ое|ый|ой)\s*перц|пикант",norm(x.get("spiciness_note",""))))
def side(x):
    return "онигири" in norm(x["name"]) or bool(re.search(r"напит|лимонад|чай|соус|гарнир|хлеб|десерт|пахлава|сладости|закус|салат|снек|выпечк",norm(x["category"])))
def servings(x):
    s=norm(x["name"])
    m=re.search(r"на\s+(\d+)\s*(?:чел|персон)",s)
    if m: return max(1,min(int(m.group(1)),50))
    if "на двоих" in s or "два бургера" in s or "суповое свидание" in s or "дуэт с курицей" in s: return 2
    # No inferred number of portions for shared platters unless explicitly named.
    return 1
def matches(x,dish,modifier=None):
    n=norm(x["name"]); c=norm(x["category"])
    synonyms={"роллы":("ролл", "японская кухня"),"пицца":("пицц",),"плов":("плов","пилав","палау"),"бешбармак":("бешбармак","бесбармак"),"вок":("вок","воккер"),"кофе":("кофе","капучино","латте","американо","эспрессо"),"торт":("торт",),"суп":("суп","сорпа","шорпа","шурпа"),"десерт":("десерт","пахлава"),"том ям":("том ям","том-ям")}
    if dish=="вок": return bool(re.search(r"\bвок|воккер",n+" "+c))  # not "авокадо"
    return any(t in n or (dish not in ("пицца","донер") and t in c) or (dish=="пицца" and c=="пицца") for t in synonyms.get(dish,(dish,))) and (not modifier or modifier in text(x))
def eligible(x,p):
    if x["id"] in p.get("skip",()): return False
    if p.get("spicy") is False and spicy(x): return False
    if p.get("spicy") is True and x["spiciness"]!="острое": return False
    if p.get("kids") and x["category"]!="Детское меню": return False
    if p.get("exact") and x["id"]!=p["exact"]: return False
    if p.get("dish") and not matches(x,p["dish"],p.get("modifier")): return False
    if p.get("protein") and p["protein"] not in protein_tags(x): return False
    bad=p.get("exclude",())
    if bad and (set(bad)&set(protein_tags(x)) or ("курица" in bad and re.search(r"кур|чикен|тавук|товук|тауык|цыпл|крылыш",text(x)))): return False
    return True
def candidates(rest,p):
    xs=[x for x in MENU if x["restaurant"]==rest and eligible(x,p)]
    if p.get("meal")=="snack" and not (p.get("dish") or p.get("exact")):
        xs=[x for x in xs if re.search("закуск|выпечк|снек|круассан|сэндвич|дурум|тесто",norm(x["category"]))]
    elif not (p.get("dish") or p.get("exact")):
        if p.get("cuisine")=="breakfast": xs=[x for x in xs if "завтрак" in norm(x["category"])]
        elif p.get("cuisine")=="coffee": xs=[x for x in xs if re.search("десерт|напит|завтрак",norm(x["category"]))]
        else: xs=[x for x in xs if not side(x) and x["category"]!="Блюда на компанию"]
        if p.get("cuisine")=="asian":
            xs=[x for x in xs if x["category"] in ("Воккер","Супы","Роллы","Японская кухня","Азия","Паста и Азия","Комбо")]
        if p.get("cuisine")=="kazakh":
            national=[x for x in xs if re.search("бешбармак|бесбармак|куырдак",norm(x["name"])) and "киргиз" not in norm(x["name"])]
            xs=national or xs
    return sorted(xs,key=lambda x:(x["price_kzt"],x["id"]))
KNOWN_AFTER=("меню","баран","говя","кури","куриц","конин","рыб","семг","мяс","предел","бюджет","достав","собой","самовыв","город","пригор","друз","семь","сем","дет","реб","колой","кола","чаем","соус","напит","час","минут","вечер","обед","ужин","завтр","ресторан","двои","трои","одног","компан","афсон","сарк","вок","таксим","фрайд","нан","тревел","мейрам","девят","восем","деся","середи","течен","район","офис","гости","дом","школ","работ","тенге","тысяч","налич","карт","каспи","острым","острого")
def missing_variant(msg,dish):
    """'шашлык в кленовом сиропе' -> 'в кленовом сиропе' if no such dish of that kind exists."""
    m=re.search(r"\b(?:в|во|с|со|под|из)\s+([а-я]{3,})(?:\s+([а-я]{3,}))?",norm(msg))
    if not m or m.group(1).startswith(KNOWN_AFTER): return None
    pool=" ".join(text(x) for x in MENU if matches(x,dish))
    words=[w for w in m.groups() if w and not w.startswith(KNOWN_AFTER+("на","до","для","без","или","мне","нам","пожал"))]
    return m.group(0) if any(w[:4] not in pool for w in words) else None
def build_cart(xs,people,budget=None):
    """Exact minimum-cost DP over explicitly known portions. Then diversify main choices.
    dp[n] = cheapest cart covering n people with named portion sizes."""
    if not xs: return None
    dp=[None]*(people+1); dp[0]=(0,{})
    for i in range(people):
        if dp[i] is None: continue
        cost,cart=dp[i]
        for x in xs:
            j=min(people,i+servings(x)); nc=cost+x["price_kzt"]
            if dp[j] is None or nc<dp[j][0]:
                nxt=cart.copy(); nxt[x["id"]]=nxt.get(x["id"],0)+1
                dp[j]=(nc,nxt)
    if dp[people] is None: return None
    low,cart=dp[people]
    if budget is not None and low>budget: return {"cart":cart,"total":low,"fits":False}
    # Upgrade single-portion dishes for variety, while reserving the cost of remaining portions.
    if budget is not None and people<=20 and all(servings(ITEMS[k])==1 for k in cart):
        singles=[x for x in xs if servings(x)==1]
        floor=singles[0]["price_kzt"] if singles else 0
        if singles:
            diversified={}; remaining=budget
            for i in range(people):
                cap=remaining-floor*(people-i-1)
                available=[x for x in singles if x["price_kzt"]<=cap]
                preferred=[x for x in available if x["id"] not in diversified] or available
                if preferred:
                    # Prefer filling mains and a variety, avoid the very cheapest snack.
                    target=min(cap,int(budget*0.88)//people)
                    chosen=max(preferred,key=lambda x: (not side(x),x["price_kzt"]<=target,-abs(x["price_kzt"]-target),x["id"]))
                    diversified[chosen["id"]]=diversified.get(chosen["id"],0)+1; remaining-=chosen["price_kzt"]
            if sum(diversified.values())==people: cart=diversified
    return {"cart":cart,"total":price(cart),"fits":True}

def recommend(p,now):
    names=[p["restaurant"]] if p.get("restaurant") else CUISINE_RESTS.get(p.get("cuisine"),list(RESTAURANTS))
    # A precise dish can exist outside the cuisine's default restaurant list.
    if not p.get("restaurant") and (p.get("exact") or p.get("dish")):
        names=list(dict.fromkeys(names+list(RESTAURANTS)))
    plans=[]; closed=[]; available=0
    for rank,r in enumerate(names):
        xs=candidates(r,p); available+=len(xs)
        if not xs: continue
        mode=p.get("mode") or "pickup"
        if not earliest(r,now,mode,True):
            e=earliest(r,now,mode)
            if e: closed.append((e[0],r))
            continue
        plan=build_cart(xs,p.get("people",1),p.get("budget"))
        if plan: plans.append(dict(plan,restaurant=r,rank=rank))
    plans.sort(key=lambda x:(not x["fits"],x["rank"] if x["fits"] else x["total"],x["total"]))
    return plans, sorted(closed),available

def addon(cart,rest,p):
    total=price(cart)
    choices=[x for x in MENU if x["restaurant"]==rest and x["id"] not in cart and re.search(r"напит|десерт|салат|лимонад|чай",norm(x["category"])) and not spicy(x)]
    if p.get("budget") is not None:
        affordable=[x for x in choices if total+x["price_kzt"]<=p["budget"]]
        if affordable: choices=affordable
    if not choices: return None
    main=" ".join(norm(ITEMS[k]["name"]) for k in cart)
    def score(x):
        n=norm(x["name"]); f=0
        if ("плов" in main or "пилав" in main) and "чай" in n: f+=10
        if "донер" in main and ("айран" in n or "кола" in n): f+=10
        if re.search("чай|компот|морс|айран|сок|вода",n): f+=3
        if "кофе" in main and "десерт" in norm(x["category"]): f+=10
        return (-f,x["price_kzt"])
    return min(choices,key=score)
def fee(cart,zone):
    threshold=DELIVERY["free_from_suburb_kzt"] if zone=="suburb" else DELIVERY["free_from_city_kzt"]
    return (0 if price(cart)>=threshold else DELIVERY["courier_from_kzt"]),threshold

def fee_total(cart,zone):
    """Every restaurant delivers separately, so the free-delivery limit applies to each part."""
    return sum(fee(part(cart,r),zone)[0] for r in rests_of(cart))
