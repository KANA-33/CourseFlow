from app.canvas.syllabus import syllabus_summary


def test_extracts_only_course_contact_facts():
    result = syllabus_summary('''<p>Instructor: Dr. Smith</p>
    <p>Email: smith@example.edu</p><p>Class time: Monday 10–11</p>
    <p>Office hours: Tuesday 2–3</p><p>Attendance policy: Required</p>''',
    'https://canvas.example.edu', 'Physics')
    assert result == dict(course_name='Physics', professor='Dr. Smith',
        email='smith@example.edu', class_time='Monday 10–11', office_hours='Tuesday 2–3')


def test_table_cells_and_missing_values():
    result = syllabus_summary('<table><tr><td>Instructor</td><td>Dr. Lee</td></tr></table>'
        '<a href="mailto:lee@example.edu">Contact</a>', 'https://canvas.example.edu', 'Math')
    assert result['professor'] == 'Dr. Lee'
    assert result['email'] == 'lee@example.edu'
    assert result['class_time'] is None
    assert result['office_hours'] is None


def test_prose_is_not_mistaken_for_a_label():
    result = syllabus_summary('<p>Contact your instructor for office hours.</p>',
        'https://canvas.example.edu', 'Math')
    assert result['professor'] is None
    assert result['office_hours'] is None


def test_name_and_inline_time_in_their_sections():
    body='''<h2>Instructor Information</h2><p>Name: <a>Prof. Bei Xiao</a></p>
    <p>Office: DMTI 204</p><p>Email: bxiao@example.edu</p>
    <p>Office Hours: Wednesday 3-4pm or Schedule for Zoom</p><p>Teaching Assistant: TBA</p>
    <h2>Class Information</h2><p>Dates: August 31– December 11 Time: 5:30pm – 8pm Classroom: DMTI 121</p>'''
    result=syllabus_summary(body,'https://canvas.example.edu','Capstone')
    assert result['professor']=='Prof. Bei Xiao'
    assert result['class_time']=='5:30pm – 8pm'
    assert result['office_hours']=='Wednesday 3-4pm or Schedule for Zoom'


def test_generic_name_and_time_outside_sections_are_not_course_facts():
    result=syllabus_summary('<h2>Student submission</h2><p>Name: Student Example</p><p>Time: 3pm</p>',
        'https://canvas.example.edu','Capstone')
    assert result['professor'] is None
    assert result['class_time'] is None
