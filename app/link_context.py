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


# The models can quote different sentences. Independently establish both facts
# and require each quote to match a complete, relevant sentence in the reply.
OFFER = re.compile(
    r"(?:if you (?:wish|would like) (?:to (?:provide|supply) (?:an? )?(?:company/work email and company name combination|work email|another email address)|"
    r"us to (?:search|check) (?:another|a different) (?:email address|identifier)),? "
    r"(?:1\) respond to this email or 2\) |you (?:can|may) )?"+LINK+
    r"(?:, we will acknowledge your request and complete our response within 45 days of receipt)?|"
    r"(?:if you wish,? |optionally,? |you (?:may|can) (?:optionally )?)"+LINK+
    r" to (?:request (?:another|a separate) search|(?:complete|take) (?:our|a) (?:short )?(?:feedback )?survey))",re.I)
DETAIL = re.compile(
    r"(?:for (?:more|further) (?:details|information)(?: about our privacy policy)?,? (?:you (?:can|may) )?"+LINK+
    r"|(?:you (?:may|can) )?"+LINK+r" (?:for (?:more|further) (?:details|information)|to (?:read|view) our privacy policy))",re.I)
END = re.compile(r"(?:otherwise,? )?(?:please consider this matter closed|no further action is required|no further action is needed|this matter is closed)",re.I)


def evidence_problem(raw,excerpt,votes,kind):
    """An empty reason means the whole reply supports the proposed outcome."""
    claims=list(CLAIM.finditer(raw))
    if len(claims)!=1:
        return 'Expected one explicit final statement in the new reply'
    claim=claims[0]
    if ('no_record' if claim['none'] else 'done')!=kind:
        return 'The original final statement differs from the proposed outcome'
    quotes=[]
    for n,v in enumerate(votes,1):
        quote=' '.join(v.get('evidence','').split())
        if not v.get('matched') or not quote or quote not in raw or quote not in excerpt:
            return f'Quote {n} could not be matched to both the original and redacted reply'
        if raw.count(quote)!=1 or excerpt.count(quote)!=1:
            return f'Quote {n} appears more than once'
        quotes.append(quote)
    if REQUIRED.search(re.sub(r'no further action is required\.', '',raw,flags=re.I)):
        return 'The reply may contain a requirement or an exception'
    head=raw[:claim.start()].strip()
    if not re.fullmatch(r'(?:(?:hello|hi),?\s*)?(?:we have received your request regarding [\w .\x27-]{1,80}\.|thank you for your request\.)?',head,re.I):
        return 'Unrecognised wording before the final statement'
    tail=raw[claim.end():].strip()
    # Remove link destinations only for template matching. Both exact quotes
    # have already been checked against the original and the redacted message.
    tail=re.sub(r'(?i)(?:[<(\[]?https?://[^\s<>\])]+[>\])]?|\[removed\])',' ',tail)
    tail=' '.join(tail.split()).replace('…','...')
    tail=re.sub(r'\s+(?i:best regards|kind regards|regards|thanks|sincerely|thank you|best)[,.!]?(?: [A-Z][\w.-]{0,25}){0,4}$','',tail)
    tail=tail.rstrip(' :')
    if not tail:
        return 'No separate action sentence found'
    # Treat a short, standalone label and contact block after an explicit
    # closing sentence as a footer. Never discard arbitrary trailing prose.
    closing=re.search(r'otherwise,? please consider this matter closed\.',tail,re.I)
    if kind=='no_record' and closing and WORK.fullmatch(tail[:closing.end()]):
        footer=tail[closing.end():].strip(' :-|')
        if footer and not re.fullmatch(
                r'(?:(?:privacy (?:policy|request|portal)|submit (?:a )?(?:privacy )?request|link|click here|use this link)\s*[:|.-]?\s*)?'
                r'(?:(?:[\w.+-]+@[\w.-]+\.[a-z]{2,}|www\.[\w.-]+)\s*[|.,-]?\s*){0,3}',footer,re.I):
            return 'Additional text follows the broker’s closing sentence. Check the end of the original reply'
        action=tail[tail.lower().index('if you wish'):].split('. ',1)[0]+'.'
    else:
        parts=re.split(r'(?<=[.!]) ',tail)
        if len(parts)>2 or (len(parts)==2 and not END.fullmatch(parts[1].rstrip('.!'))):
            return 'The text around the link does not match a recognised optional step and closing statement'
        action=parts[0]
    purpose=votes[0]['action']
    phrase=action.rstrip('.!:')
    if purpose=='optional':
        if not OFFER.fullmatch(phrase) or ('survey' in phrase.lower())!=(kind=='done'):
            return 'The action sentence does not establish a separate optional search or survey'
    elif purpose!='informational' or not DETAIL.fullmatch(phrase):
        return 'The action sentence does not establish an information-only link'
    for n,quote in enumerate(quotes,1):
        if quote not in (claim[0],action):
            return f'Quote {n} matches the text but does not cover the complete outcome or action sentence'
    return ''
