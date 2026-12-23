"""Interpret link language in a first reply. Never fetch a URL."""
import re

# A positive claim alone cannot override a link. Account for the entire fresh text.
NONE = (r"(?:no records matching your request exist in our database|"
        r"we (?:do not|don't) (?:have|hold) (?:any )?(?:of your (?:personal )?data|(?:personal )?(?:records|information|data) (?:about|on|for) you)|"
        r"we (?:have )?found no (?:matching )?records (?:for you|matching your request)|we have no records (?:for|about) you)\.")
ERASED = (r"(?:we (?:have )?(?:permanently )?(?:deleted|erased) all (?:of )?your personal (?:data|information)(?: from (?:all )?our systems)?|"
          r"all (?:of )?your personal (?:data|information) (?:was|has been) (?:permanently )?(?:deleted|erased))\.")
CLAIM = re.compile(r"(?<!\w)(?:(?P<none>"+NONE+r")|"+ERASED+r")",re.I)
REQUIRED = re.compile(
    r"\b(?:must|required|requires?|mandatory|verify|verification|validate|identity|unless|before|"
    r"confirm your|action needed|pending|incomplete|cannot proceed|to (?:complete|process|finalise|finalize) your|"
    r"please (?:send|provide|confirm)|password|payment|passport|sign in|log in|retain\w*|except\w*|however|but)\b",re.I)
LINK = r"(?:use|click(?: on)?|follow|open) (?:this|the) (?:following )?link(?: below)?"
OPT = r"(?:(?:if you (?:wish|like|would like),? (?:you (?:can|may) )?)|you (?:can|may) (?:optionally )?|optionally,? )"
INFO = re.compile(r"(?:"+OPT+r")?"+LINK+r" (?:for (?:more|further|additional) information|to (?:read|view|learn more about) our privacy policy)|"
                  r"(?:for (?:more|further) information|to (?:read|view) our privacy policy),? (?:you (?:can|may) )?"+LINK,re.I)
SURVEY = re.compile(r"(?:"+OPT+r")?"+LINK+r" to (?:complete|take|fill (?:in|out)) (?:our|an?|this) (?:optional )?(?:short )?(?:feedback|satisfaction|customer satisfaction) survey",re.I)
SEARCH = re.compile(r"if you (?:wish|would like) (?:us to (?:search|check) (?:another|a different) (?:email address|identifier)|to provide (?:a |an )?(?:work email|another email address)),? (?:you (?:can|may) )?"+LINK+r"\.? (?:otherwise,? )?(?:no further action is required|please consider this matter closed)\.",re.I)
WORK = re.compile(
    r"(?:no records matching your request have been collected, shared, sold or otherwise processed by our system\. )?"
    r"(?:no records matching your request will be processed by our system in the future\. )?"
    r"(?:our system only processes company/work emails and the names associated with those emails\. )?"
    r"(?:we do not process any other type of personal information including personal emails, home addresses, birthdays, etc\.{1,3} )?"
    r"(?:this is fully compliant with the ccpa act of 2018 and other state and federal statutes\. )?"
    r"if you wish to provide a company/work email and company name combination 1\) respond to this email or 2\) use the link below, "
    r"we will acknowledge your request and complete our response within 45 days of receipt\. "
    r"(?:if we cannot complete the response within 45 days, we will notify you during that period\. )?"
    r"otherwise,? please consider this matter closed\.",re.I)
WHY={'search':'The broker reports no records for the supplied details. A search using other identifiers is optional.',
     'information':'The broker gives a final answer. The link is for information only.',
     'survey':'The broker reports completed erasure. The feedback survey is optional.',
     'required':'The reply mentions a result and a possible requirement. Check the original before acting.',
     'conflict':'A final statement and a link appear together. The purpose of the link needs review.'}


def read(entry):
    if (entry.get('kind')!='click_link' and not entry.get('link_result')) or any(
            entry.get(k) for k in ('truncated','ignored','html','delivery_notice')):
        return {}
    body=entry.get('body') or ''
    if not body or len(body)>4000:
        return {}
    fresh=re.split(r'(?im)^\s*(?:>|From:|On .{1,300} wrote:|-----Original Message)',body)[0]
    text=' '.join(fresh.split())
    claim=CLAIM.search(text)
    if not claim or not re.search(r'\b(?:link|button|verify|verification|confirm your)\b',text,re.I):
        return {}
    kind='no_record' if claim['none'] else 'done'
    purpose='conflict'
    head=text[:claim.start()].strip()
    tail=text[claim.end():].strip()
    # Only a stand-alone URL and a short valediction may follow the optional sentence.
    tail=re.sub(r'\s+(?i:best regards|kind regards|regards|thanks|sincerely)[,.]?(?: [A-Z][\w-]{0,25}){0,3}$', '',tail)
    tail=re.sub(r'(?:\s+|:\s*)(?:https?://\S+|\[removed\])$', '',tail,flags=re.I).strip()
    if REQUIRED.search(re.sub(r'no further action is required\.', '',text,flags=re.I)) or re.search(r'\b(?:verify|confirmation required|action required)\b',entry.get('subject',''),re.I):
        purpose='required'
    elif (re.fullmatch(r'(?:(?:hello|hi),?\s*)?(?:we have received your request regarding [\w .\x27-]{1,80}\.|thank you for your request\.)?',head,re.I)
          and len(CLAIM.findall(text))==1 and not re.search(r'\b(?:ignore|not true|incorrect|quoted|sample)\b',text,re.I)):
        short=tail.rstrip(' .:')
        if kind=='no_record' and (WORK.fullmatch(tail) or SEARCH.fullmatch(tail)):
            purpose='search'
        elif INFO.fullmatch(short):
            purpose='information'
        elif kind=='done' and SURVEY.fullmatch(short) and (re.match(OPT,short,re.I) or 'optional ' in short.lower()):
            purpose='survey'
    return dict(purpose=purpose,reason=WHY[purpose],kind=kind if purpose in ('search','survey','information') else '')
