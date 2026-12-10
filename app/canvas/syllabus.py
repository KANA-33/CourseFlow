"""Extract explicitly labelled course facts without inventing missing information."""
import re
from html import unescape

from app.canvas.content import readable_html

LABELS = {
    'professor': r'(?:professor|instructor|lecturer|faculty|教师|教授|任课教师)(?:\s+name)?',
    'email': r'(?:e-?mail|电子邮箱|邮箱)',
    'class_time': r'(?:class\s*(?:meeting\s*)?(?:times?|schedule)|meeting\s*(?:times?|days?(?:\s*(?:and|&)\s*times?)?)|(?:lecture|course)\s*(?:times?|schedule)|schedule(?=\s*[:：])|上课时间)',
    'office_hours': r'(?:office\s*hours?|student\s+drop[ -]in\s+hours?|办公时间|答疑时间)',
}
PATTERN = re.compile(r'(?P<label>'+'|'.join(f'(?P<{key}>{value})' for key,value in LABELS.items())+r')(?=\s*[:：\-–]|\s*$)\s*[:：\-–]?\s*', re.I)


def syllabus_summary(body, origin, course_name):
    # Table cells and block boundaries must remain separate, including <td> labels.
    body = re.sub(r'</(?:td|th)>', '\n', body or '', flags=re.I)
    text = readable_html(body, origin)['text']
    lines = [line for line in text.splitlines() if not re.search(r'\.{4,}', line)]
    values = {key: [] for key in LABELS}
    for index, line in enumerate(lines):
        matches = list(PATTERN.finditer(line))
        if matches and line[:matches[0].start()].strip():
            continue
        for pos, match in enumerate(matches):
            # A label must begin a line (or follow a preceding labelled field).
            if pos == 0 and line[:match.start()].strip():
                continue
            key = next(key for key in LABELS if match.group(key) is not None)
            end = matches[pos+1].start() if pos+1 < len(matches) else len(line)
            value = line[match.end():end].strip(' \t|;,')
            if key=='professor':
                value=re.split(r'\s{2,}|Contact Information:',value,flags=re.I)[0].strip()
                value=re.sub(r'[\w.+\-]+@[\w.\-]+\.[A-Za-z]{2,}', '', value).strip()
                if value.lower() in ('information','information:'):continue
            if not value and index+1 < len(lines) and not PATTERN.match(lines[index+1]):
                value = lines[index+1].strip()
            if key=='professor':
                value=re.split(r'Contact Information:',value,flags=re.I)[0].strip()
                value=re.sub(r'[\w.+\-]+@[\w.\-]+\.[A-Za-z]{2,}', '', value).strip()
            if key in ('class_time', 'office_hours'):
                # Preserve consecutive time slots, but stop before policies or links.
                slots = []
                for following in lines[index+1:index+7]:
                    if PATTERN.match(following) or not re.search(r'\d', following) or not re.match(
                        r'^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun|M|T|W|R|F|S|\d)', following, re.I):
                        break
                    if following not in (value, *slots):
                        slots.append(following)
                value = '\n'.join(filter(None, [value, *slots]))
            if key=='class_time' and not re.search(r'\d{1,2}:\d{2}|\d{1,2}\s*(?:am|pm)\b|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\w*\s+\d|asynchronous|TBA|TBD',value,re.I):
                continue
            if value and not values[key]:
                values[key].append(value)
    # Standalone honorific names appear in many course Home banners.
    if not values['professor']:
        for line in lines[:35]:
            if re.fullmatch(r"(?:Prof\.|Professor|Dr\.)\s+[A-Z][\w’'\-]+(?:\s+[A-Z][\w’'\-]+){1,4}",line) and not re.search(r'office|hours',line,re.I):
                values['professor'].append(line);break
    if not values['office_hours']:
        for index,line in enumerate(lines):
            if re.fullmatch(r"(?:Prof\.|Professor|Dr\.)\s+.+[’']s\s+Office\s+Hours?\s*:?",line,re.I):
                if index+1<len(lines) and re.search(r'\d{1,2}:\d{2}',lines[index+1]):
                    value=lines[index+1]
                    if index and re.fullmatch(r'Monday|Tuesday|Wednesday|Thursday|Friday',lines[index-1],re.I):
                        value=lines[index-1]+' '+value
                    values['office_hours'].append(value);break
    # Generic "Name" and "Time" fields are meaningful only in their
    # respective sections; do not treat student names or office times as these.
    for index,line in enumerate(lines):
        if not values['professor'] and re.fullmatch(r'(?:instructor|professor|faculty)\s+(?:information|details|contact)(?:\s+information)?\s*:?',line,re.I):
            for candidate in lines[index+1:index+9]:
                if re.match(r'(?:Teaching Assistant|Class Information|Course Description)\b',candidate,re.I):break
                name=re.fullmatch(r'Name\s*[:：]\s*(.+)',candidate,re.I)
                if name:
                    values['professor'].append(name.group(1).strip());break
        if not values['class_time'] and re.fullmatch(r'(?:class|course|meeting)\s+(?:information|details)\s*:?',line,re.I):
            for candidate in lines[index+1:index+7]:
                if re.match(r'(?:Course Description|Course Objectives|Office Hours|Instructor Information)\b',candidate,re.I):break
                time=re.search(r'\bTime\s*[:：]\s*(.+?)(?=\s+(?:Classroom|Location|Room|Dates?)\s*:|$)',candidate,re.I)
                if time and re.search(r'\d{1,2}(?::\d{2})?\s*(?:am|pm)\b|asynchronous|TBA|TBD',time.group(1),re.I):
                    values['class_time'].append(time.group(1).strip());break
    # A mailto link is explicit contact information even if its visible text is a name.
    emails = re.findall(r'[\w.+\-]+@[\w.\-]+\.[A-Za-z]{2,}', ' '.join(values['email']))
    if not emails:
        emails = re.findall(r'[\w.+\-]+@[\w.\-]+\.[A-Za-z]{2,}', text)[:1]
    if not emails:
        emails = re.findall(r'mailto:([\w.+\-]+@[\w.\-]+\.[A-Za-z]{2,})', unescape(body), flags=re.I)
    if not values['class_time']:
        for line in lines:
            if re.search(r'\b(?:Mon|Tue|Wed|Thu|Fri|Monday|Tuesday|Wednesday|Thursday|Friday)',line,re.I) and re.search(r'\d{1,2}:\d{2}\s*(?:am|pm)',line,re.I):
                values['class_time'].append(next((part.strip() for part in line.split('|') if re.search(r'\d{1,2}:\d{2}',part)),line))
                break
    return {'course_name': course_name, 'professor': '\n'.join(values['professor']) or None,
            'email': '\n'.join(dict.fromkeys(emails)) or None,
            'class_time': '\n'.join(values['class_time']) or None,
            'office_hours': '\n'.join(values['office_hours']) or None}
