from app.canvas.timetable import class_schedule


def test_canvas_time_formats():
    assert class_schedule('T/F: 2:30pm - 3:45pm','America/New_York')['start_time']=='14:30'
    rule=class_schedule('Tuesdays & Fridays 12:55 - 2:10 PM','America/New_York')
    assert rule['days']==[1,4] and rule['start_time']=='12:55'
    assert class_schedule('Tue/Fri 11:20am-12:35pm','America/New_York')['start_time']=='11:20'


def test_ambiguous_or_incomplete_timetables_are_not_guessed():
    assert class_schedule('5:30pm – 8pm','America/New_York') is None
    assert class_schedule('Tuesday 12:55 - 2:10','America/New_York') is None
    assert class_schedule('T/F: 2:30pm - 3:45pm','invalid') is None
