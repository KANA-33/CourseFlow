"""Student-visible grades; the authoritative course total comes from Canvas."""
from datetime import datetime, timezone
from math import isfinite


def number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (ValueError, TypeError):
        return None


def read_grades(client, course_id, user_id, assignment_ids):
    path = client.course_path(course_id, '')
    course = client.get(path.rstrip('/'))
    enrollments = list(client.pages(path + f'enrollments?user_id={user_id}&type[]=StudentEnrollment'))
    enrollment = next((e for e in enrollments if str(e.get('user_id')) == str(user_id)
                       and e.get('type') == 'StudentEnrollment'), {})
    total = enrollment.get('grades') or {}
    hidden = bool(course.get('hide_final_grades'))
    groups = list(client.pages(path + 'assignment_groups'))
    assignments = []
    for raw in client.pages(path + 'assignments?include[]=submission'):
        if raw.get('published') is False:
            continue
        submission = raw.get('submission') or {}
        # Do not return another user's submission, unposted scores or grader-only fields.
        own = str(submission.get('user_id')) == str(user_id)
        excused = bool(submission.get('excused')) if own else False
        posted = own and bool(submission.get('posted_at')) and not excused
        state = submission.get('workflow_state') if own else None
        assignments.append({
            'assignment_id': assignment_ids.get(str(raw['id'])),
            'group_id': raw.get('assignment_group_id'),
            'score': number(submission.get('score')) if posted else None,
            'grade': submission.get('grade') if posted else None,
            'possible': number(raw.get('points_possible')),
            'status': 'excused' if excused else state or 'unknown',
            'missing': bool(submission.get('missing')) if own else False,
            'late': bool(submission.get('late')) if own else False,
            'submitted_at': submission.get('submitted_at') if own else None,
            'counts_toward_total': not raw.get('omit_from_final_grade', False),
        })
    return {
        'current_score': None if hidden else number(total.get('current_score')),
        'current_grade': None if hidden else total.get('current_grade'),
        'hidden': hidden,
        'weighted': bool(course.get('apply_assignment_group_weights')),
        'groups': [{'id': g['id'], 'name': g['name'], 'weight': number(g.get('group_weight')),
                    'rules': g.get('rules') or {}} for g in groups],
        'assignments': assignments,
        'fetched_at': datetime.now(timezone.utc).isoformat(),
    }
