"""Conservative conversion of syllabus class times to weekly meeting rules."""
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DAYS = [('mon',0),('tue',1),('wed',2),('thu',3),('fri',4),('sat',5),('sun',6)]


def class_schedule(text,timezone,start=None,end=None):
    if not text or not timezone:return None
    try:ZoneInfo(timezone)
    except (ZoneInfoNotFoundError,ValueError):return None
    days=[]
    for name,day in DAYS:
        if re.search(r'\b'+name+r'[a-z]*\b',text,re.I):days.append(day)
    if not days:
        shorthand=re.search(r'(?<!\w)([MTWRFSU](?:\s*[/,&]\s*[MTWRFSU])+|MWF|TR|WF|MW)(?!\w)',text)
        if shorthand:
            days=sorted({{'M':0,'T':1,'W':2,'R':3,'F':4,'S':5,'U':6}[letter] for letter in re.findall('[MTWRFSU]',shorthand.group(1))})
    # A lone clock or bare 5:30pm is not enough to invent a weekday.
    if not days:return None
    clock=re.search(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*[-–—]\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?',text,re.I)
    if not clock:return None
    hour,minute,meridiem,end_hour,end_minute,end_meridiem=clock.groups()
    hour=int(hour);minute=int(minute or 0);last=int(end_hour)
    if minute>59 or int(end_minute or 0)>59:return None
    meridiem=(meridiem or '').lower();end_meridiem=(end_meridiem or '').lower()
    if not meridiem:
        if not end_meridiem:return None  # 12-hour times without AM/PM are ambiguous.
        meridiem=end_meridiem
        if hour!=12 and hour>last and end_meridiem=='pm':meridiem='am'
    if not 1<=hour<=12 or not 1<=last<=12:return None
    hour=hour%12+(12 if meridiem=='pm' else 0)
    return {'days':days,'start_time':f'{hour:02}:{minute:02}','time_zone':timezone,
            'valid_from':start,'valid_until':end,'source':'syllabus'}
