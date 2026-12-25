"""Extract one topic from the question only. No corpus lookups or target labels."""
import re
from tools import semantic_policy as previous

STOP = previous.STOP | frozenset("""
exclude excludes excluding without except rather than but not other only restricted
restriction limit limited focus specifically instead ignore ignoring primary main
due diagnosis diagnosed diagnoses admitted admission admissions discharged following
post related condition conditions illness disease diseases undergoing cases those
episode episodes treatment procedures procedure operation operations receiving
received involving suffered treated acute chronic severe incidence risk experienced
returning readmit hospitalization hospitalizations outcomes outcome combined across
any type types single figure separate broken down group groups population all
people person participants persons younger least above below older aged between
infants teens teenagers adolescent adolescents pediatric seniors senior elderly
paediatric individuals adult years old year sixty five fifty fifteen eighteen
fourteen twenty within next first last calendar rolling months weeks hours hour
three six twelve forty ninety later earlier more less longer fewer window period
together time visit revisits revisit excess index facilities facility site sites
center centre centres clinical clinic clinics department departments specialist
specialized regional community communitywide statewide overall average per
amongst versus compare compared both neither either whether where when taken
place include including included count counts counted consisting having
percentages expressed based specifically applies obtain tell need want looking
""".split())
# An explicit exclusion ends at punctuation or a new qualifying phrase.
EXCLUSION = re.compile(
    r"\b(?:excluding|except(?: for)?|without|ignoring|other than|rather than|"
    r"instead of|but not|do not count|not including)\b[^,;().?!]*?"
    r"(?=[,;().?!]|\b(?:after|following|among|for|due to|with)\b|$)"
)


def candidates(question):
    text = EXCLUSION.sub(" ",question.lower())
    text = re.sub(r"\b[a-z]+(?: cases?| patients?| visits?)? (?:are |is )?(?:excluded|omitted)\b"," ",text)
    text = re.sub(r"\b(?:on|each )?(?:mon|tues|wednes|thurs|fri|satur|sun)days?\b"," ",text)
    return list(dict.fromkeys(word for word in re.findall(r"\b[a-z]{3,24}\b",text)
                              if word not in STOP))


def subject(question):
    words = candidates(question)
    return words[0] if len(words)==1 else None


def fallback(question, first, usual, method="revised"):
    if method == "model":
        return usual
    if method not in ("previous","revised"):
        raise ValueError("Unknown extraction method")
    word = previous.subject(question) if method=="previous" else subject(question)
    if not word or word in ((first or "").lower(), (usual or "").lower()):
        return usual
    return word


def missing_subject(question, card):
    word = subject(question)
    if not word:
        return False
    return not re.search(r"\b"+re.escape(word)+r"\b",
                         card["title"]+" "+card["description"], re.I)
