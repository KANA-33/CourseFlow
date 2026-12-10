import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AppState, BackHandler, Image, KeyboardAvoidingView, Linking, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import Feather from '@expo/vector-icons/Feather';
import CourseDetail from './src/CourseDetail';
import CoursePicker from './src/CoursePicker';
import StudyWorkspace from './src/StudyWorkspace';
import { gradeQuiz, visibleTasks } from './src/model.mjs';
import { canvasSyncDisplay } from './src/profile.mjs';
import { accountAuthEnabled, api } from './src/api';
import { buildLiveData, calendarTasks, currentTermCourses, CURRENT_TERM, friendlyDateTime } from './src/liveData.mjs';
import { nextClassPreviews, classTimeLabel } from './src/nextClass.mjs';
import { createAutoSync } from './src/autoSync.mjs';
import { Animated, BottomSheet, Chevron, PressableScale, ScreenTransition, SegmentIndicator, SpinIcon, enter, haptic, leave, usePressScale, useRowWidth } from './src/motion';

const C = { bg: '#F6F7F2', ink: '#253C31', green: '#315F48', muted: '#7C8677', line: '#E5E9DF', soft: '#E9EFDF' };
const colors = { purple: ['#EFEAF8', '#8271A4'], blue: ['#E8EFF8', '#6284A9'], orange: ['#FAEDDC', '#A47E51'] };
const INITIAL = { done: [] };
const dateLabel = date => date ? new Date(date + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : 'No due date';
const shiftDate = (date, days) => {
  const value = new Date(date + 'T12:00:00'); value.setDate(value.getDate() + days);
  return `${value.getFullYear()}-${String(value.getMonth()+1).padStart(2,'0')}-${String(value.getDate()).padStart(2,'0')}`;
};
const weekStart = date => shiftDate(date, -((new Date(date + 'T12:00:00').getDay()+6)%7));
const taskColor = type => ({ Preview: '#527E60', Review: '#8B73AC', 'Exam prep': '#8B73AC', Assignment: '#5C83AC', Exam: '#C28A47', Presentation: '#C28A47' })[type] || C.green;
const TABS = [['courses', 'book-open', 'Courses'], ['todo', 'check-square', 'To-do'], ['study', 'feather', 'Study'], ['profile', 'user', 'Profile']];
const Icon = ({ name, color = C.green, size = 18 }) => <Feather name={name} size={size} color={color} />;

function Button({ title, onPress, primary, icon, disabled, style, spinning }) {
  return <PressableScale accessibilityRole="button" accessibilityLabel={title} disabled={disabled} onPress={onPress}
    style={({ pressed }) => [s.button, primary && s.primary, style, disabled ? { opacity: .55 } : pressed && { opacity: .85 }]}>
    <Text style={[s.buttonText, primary && { color: 'white' }]}>{title}</Text>
    {icon && (spinning !== undefined
      ? <SpinIcon name={icon} spinning={spinning} size={16} color={primary ? 'white' : C.green} />
      : <Icon name={icon} size={16} color={primary ? 'white' : C.green} />)}
  </PressableScale>;
}
function Chip({ title, active, onPress }) {
  return <PressableScale accessibilityRole="button" accessibilityLabel={title} accessibilityState={{ selected: active }}
    onPress={() => { if (!active) haptic.select(); onPress?.(); }} style={[s.chip, active && s.chipActive, s.colorTransition]}>
    <Text style={[s.chipText, active && { color: C.green, fontWeight: '600' }]}>{title}</Text>
  </PressableScale>;
}
// Task card that shrinks slightly while its text area is pressed.
function TaskCard({ color, children }) {
  const press = usePressScale(0.98);
  return <Animated.View style={[s.dayTask, { borderLeftColor: color }, press.style]}>{children(press)}</Animated.View>;
}
// Check box whose mark pops in when a task is completed.
function CheckMark({ checked }) {
  return <View style={[s.checkbox, checked && s.checked]}>
    {checked && <Animated.View entering={enter.pop_in}><Icon name="check" size={12} color="white" /></Animated.View>}
  </View>;
}
function Tag({ course }) {
  return <View style={[s.tag, { backgroundColor: colors[course.color][0] }]}>
    <Text numberOfLines={2} style={[s.tagText, { color: colors[course.color][1] }]}>{course.code}</Text>
  </View>;
}
function Title({ text, caption, action }) {
  return <View style={s.titleRow}><View style={{ flex: 1 }}><Text accessibilityRole="header" style={s.title}>{text}</Text>
    {caption && <Text style={s.caption}>{caption}</Text>}</View>{action}</View>;
}

function Workspace({ canvasConnection,canvasPending,onCheckCanvas,onSignOut,onSessionExpired,signingOut,signOutError,canvasStatusError }) {
  const canvasReady=!accountAuthEnabled || canvasConnection?.status==='connected';
  const [classSchedules,setClassSchedules]=useState({}),[scheduleLoading,setScheduleLoading]=useState(false),[scheduleError,setScheduleError]=useState('');
  const [previewSelection,setPreviewSelection]=useState(null);
  const [clockNow,setClockNow]=useState(()=>new Date());
  useEffect(()=>{const timer=setInterval(()=>setClockNow(new Date()),30000);return()=>clearInterval(timer);},[]);
  const [D, setData] = useState(() => buildLiveData({}));
  const [connectionError,setConnectionError] = useState('');
  const [refreshing,setRefreshing] = useState(true);
  const [pendingTask,setPendingTask] = useState(null);
  const [syncState,setSyncState]=useState(null),[syncing,setSyncing]=useState(false);
  const [requestingSync, setRequestingSync] = useState(false);
  const syncTimer=useRef(null),syncFinished=useRef(null),manualSync=useRef(false);
  const autoSync=useRef(null),syncRuntime=useRef(null);
  const [calendarItems,setCalendarItems]=useState([]),[calendarError,setCalendarError]=useState(''),[calendarLoading,setCalendarLoading]=useState(false);
  const calendarGeneration=useRef(0);
  const generation = useRef(0);
  const getCourse = id => D.courses.find(c => c.id === id);
  const getLesson = id => D.lessons.find(l => l.id === id);
  const lessonTiming = () => '';
  const insets = useSafeAreaInsets();
  const bottomSpacing = Math.max(insets.bottom - 20, 6);
  const [tab, setTab] = useState('todo');
  const [courseId, setCourseId] = useState(null);
  const [coursePickerOpen, setCoursePickerOpen] = useState(false);
  const [courseOpen, setCourseOpen] = useState(false);
  const [courseSection, setCourseSection] = useState('overview');
  const [lessonId, setLessonId] = useState(null);
  const [mode, setMode] = useState('preview');
  const [reviewId, setReviewId] = useState(null);
  const [quizOpen, setQuizOpen] = useState(false);
  const [quizResults, setQuizResults] = useState({});
  const [materialWeeks, setMaterialWeeks] = useState(null);
  const [studyMaterialOrigin, setStudyMaterialOrigin] = useState(false);
  const [filter, setFilter] = useState('all');
  const [selectedDate, setSelectedDate] = useState(D.today);
  const [calendarWeek, setCalendarWeek] = useState(weekStart(D.today));
  const [prefs, setPrefs] = useState(INITIAL);
  const [loaded, setLoaded] = useState(false);
  const [answers, setAnswers] = useState({});
  const [question, setQuestion] = useState(0);
  const [submitted, setSubmitted] = useState(false);
  const [expanded, setExpanded] = useState(null);
  const [sheet, setSheet] = useState(null);
  const [notice, setNotice] = useState('');
  const scroll = useRef(null), timer = useRef(null);
  const course = getCourse(courseId), lesson = getLesson(lessonId);
  const assessment = D.reviewAssessments.find(a => a.id === reviewId && a.course === courseId) || D.reviewAssessments.find(a => a.course === courseId);
  const qs = getLesson(assessment?.quizLesson)?.quiz || [];
  const notify = text => { setNotice(text); clearTimeout(timer.current); timer.current = setTimeout(() => setNotice(''), 2400); };
  const [weekDirection, setWeekDirection] = useState(0);
  const [tabRowWidth, onTabRowLayout] = useRowWidth();
  const [studyRowWidth, onStudyRowLayout] = useRowWidth();
  const [dayRowWidth, onDayRowLayout] = useRowWidth();
  // Depth of the current screen: tab root (0), course overview (1), course section (2).
  // Going deeper slides in like a push, going back like a pop, and peers crossfade.
  const depth = courseOpen ? (courseSection === 'overview' ? 1 : 2) : 0;
  const screen = useRef({ tab, depth, kind: 'fade' }), tabBarNavigation = useRef(false);
  if (screen.current.tab !== tab || screen.current.depth !== depth) {
    const kind = tabBarNavigation.current ? 'fade' : depth > screen.current.depth ? 'push' : depth < screen.current.depth ? 'pop' : 'fade';
    screen.current = { tab, depth, kind };
    tabBarNavigation.current = false;
  }
  // Only tab and course changes remount the page; course sections and study
  // modes animate inside their own components so their loaded state survives.
  const screenKey = `${tab}:${courseOpen ? courseId : 'root'}`;
  const top = () => scroll.current?.scrollTo({ y: 0, animated: false });
  syncRuntime.current={loaded,refreshing,syncing,canvasReady};

  async function reload() {
    const version=++generation.current;
    setRefreshing(true);setConnectionError('');
    try {
      if (!accountAuthEnabled) await api.connect();
      if(accountAuthEnabled && !canvasReady){
        const profile=await api.profile();
        if(version!==generation.current)return false;
        setData(buildLiveData({profile}));setSyncState(null);setSyncing(false);
        setCalendarItems([]);setCalendarError('');setCourseOpen(false);setCourseId(null);setSheet(null);setCoursePickerOpen(false);setPrefs(INITIAL);setLoaded(true);
        return true;
      }
      const [allCourses,tasks,profile,status]=await Promise.all([api.courses(),api.tasks(),api.profile(),api.syncStatus()]);
      const courses=currentTermCourses(allCourses);
      const [assignments,modules]=await Promise.all([
        Promise.all(courses.map(c=>c.assignments_available===false?[]:api.assignments(c.id))),Promise.all(courses.map(c=>c.modules_available===false?[]:api.modules(c.id)))]);
      if(version!==generation.current)return;
      setSyncState(status);setSyncing(status.status==='running');
      const next=buildLiveData({courses,tasks,profile,assignments:assignments.flat(),modules:modules.flatMap((items,i)=>items.map(m=>({...m,course:courses[i].id})))});
      next.semester=CURRENT_TERM;
      setData(next);setCourseId(id=>courses.some(c=>c.id===id)?id:courses[0]?.id ?? null);
      if(courseOpen&&!courses.some(c=>c.id===courseId))setCourseOpen(false);
      setFilter(current=>current==='all'||courses.some(c=>c.id===current)?current:'all');
      setPrefs({done:next.tasks.filter(t=>t.status==='done').map(t=>t.id)});
      setLoaded(true);
      return true;
    } catch(error){if(version===generation.current){setConnectionError(error.message);autoSync.current?.failed(error);}}
    finally{if(version===generation.current)setRefreshing(false);}
  }
  useEffect(()=>{reload();return()=>{generation.current++;clearTimeout(timer.current);};},[canvasReady]);
  useEffect(()=>{
    let active=true;
    setClassSchedules({});setScheduleError('');
    if(!canvasReady||!D.courses.length){setScheduleLoading(false);return()=>{active=false;};}
    setScheduleLoading(true);
    Promise.allSettled(D.courses.map(async course=>[course.id,(await api.syllabus(course.id)).class_schedule])).then(results=>{
      if(!active)return;
      setClassSchedules(Object.fromEntries(results.filter(r=>r.status==='fulfilled').map(r=>r.value)));
      if(results.some(r=>r.status==='rejected'))setScheduleError('Some course timetables could not be loaded.');
      setScheduleLoading(false);setClockNow(new Date());
    });
    return()=>{active=false;};
  },[D.courses,canvasReady]);

  useEffect(()=>{
    const active=()=>syncRuntime.current.canvasReady&&!syncRuntime.current.refreshing&&
      (Platform.OS==='web'?typeof document!=='undefined'&&document.visibilityState==='visible':AppState.currentState==='active');
    const controller=createAutoSync({
      getStatus: async () => {
        if (!accountAuthEnabled) await api.connect();
        return api.syncStatus();
      },
      startSync:()=>api.syncCanvas(),isActive:active,
      onStatus:state=>{
        setSyncState(state);if(state.status==='running')setSyncing(true);
        if(!syncRuntime.current.loaded&&!syncRuntime.current.refreshing)reload();
      },
      onError:error=>{
        if (error.status === 401 && onSessionExpired) onSessionExpired();
        else setConnectionError(error.message);
      },
    });
    autoSync.current=controller;
    const check=()=>controller.check();
    const interval=setInterval(check,30000);
    let subscription;
    if(Platform.OS==='web'){
      window.addEventListener('focus',check);document.addEventListener('visibilitychange',check);
    }else subscription=AppState.addEventListener('change',state=>{if(state==='active')check();});
    return()=>{
      controller.dispose();clearInterval(interval);subscription?.remove();
      if(Platform.OS==='web'){window.removeEventListener('focus',check);document.removeEventListener('visibilitychange',check);}
      if(autoSync.current===controller)autoSync.current=null;
    };
  },[]);
  useEffect(()=>{
    autoSync.current?.observe(syncState);
    if(loaded&&!refreshing)autoSync.current?.check();
  },[loaded,refreshing,syncState]);
  useEffect(()=>{
    if(!syncing || !canvasReady)return;
    let active=true;
    const poll=async()=>{
      try{
        const state=await api.syncStatus();if(!active)return;autoSync.current?.observe(state);setSyncState(state);
        if(state.status==='running'){syncTimer.current=setTimeout(poll,1500);return;}
        setSyncing(false);
        if (state.run_id === syncFinished.current) return;
        syncFinished.current = state.run_id;
        if (state.status === 'failed') {
          if (manualSync.current) haptic.error();
          manualSync.current = false;
          notify('Sync failed. See Profile for details.');
          return;
        }
        if (state.status !== 'succeeded' && state.status !== 'succeeded_with_warnings') return;

        setCourseOpen(false);
        setSheet(null);
        setCoursePickerOpen(false);
        const refreshed = await reload();
        if (refreshed) {
          if (manualSync.current) haptic.success();
          manualSync.current = false;
          notify(state.status === 'succeeded_with_warnings' ? 'Synced with access warnings. See Profile.' : 'Canvas data synced.');
        }
      }catch(error){if(active){autoSync.current?.failed(error);setSyncing(false);setConnectionError(error.message);}}
    };
    poll();return()=>{active=false;clearTimeout(syncTimer.current);};
  },[syncing,canvasReady]);
  async function syncCanvas(){
    if (!canvasReady || syncing || requestingSync) return;
    setConnectionError('');
    setRequestingSync(true);
    manualSync.current = true;
    try {
      await autoSync.current?.check({force:true});
    } finally {
      setRequestingSync(false);
    }
  }
  async function reloadCalendar(){
    const version=++calendarGeneration.current;
    setCalendarItems([]);setCalendarError('');
    if(!D.courses.length){setCalendarLoading(false);return;}
    setCalendarLoading(true);
    const start=new Date(calendarWeek+'T00:00:00');
    const end=new Date(shiftDate(calendarWeek,7)+'T00:00:00');end.setMilliseconds(-1);
    try{
      const rows=await api.calendar(D.courses.map(c=>c.id),start.toISOString(),end.toISOString());
      if(version===calendarGeneration.current)setCalendarItems(rows);
    }catch(error){if(version===calendarGeneration.current)setCalendarError(error.message);}
    finally{if(version===calendarGeneration.current)setCalendarLoading(false);}
  }
  useEffect(()=>{reloadCalendar();return()=>{calendarGeneration.current++;};},[calendarWeek,D.courses]);
  useEffect(() => {
    const handler = BackHandler.addEventListener('hardwareBackPress', () => {
      if (sheet) { setSheet(null); return true; }
      if (courseOpen && studyMaterialOrigin) { setCourseOpen(false); setStudyMaterialOrigin(false); setTab('study'); top(); return true; }
      if (quizOpen) { setQuizOpen(false); top(); return true; }
      if (courseOpen) {
        if (courseSection !== 'overview') setCourseSection('overview');
        else setCourseOpen(false);
        top(); return true;
      }
      if (mode === 'exam' && tab === 'study') { setMode('review'); return true; }
      if (tab !== 'todo') { setTab('todo'); return true; }
      return false;
    });
    return () => handler.remove();
  }, [sheet, courseOpen, courseSection, mode, tab, quizOpen, studyMaterialOrigin]);

  function resetQuiz() { setAnswers({}); setQuestion(0); setSubmitted(false); setExpanded(null); }
  function navigate(next) { tabBarNavigation.current = true; setQuizOpen(false); setStudyMaterialOrigin(false); setMaterialWeeks(null); setCoursePickerOpen(false); setTab(next); setCourseOpen(false); setCourseSection('overview'); top(); }
  function courseBack() {
    if (studyMaterialOrigin) { setCourseOpen(false); setStudyMaterialOrigin(false); setTab('study'); top(); return; }
    if (courseSection !== 'overview') setCourseSection('overview');
    else setCourseOpen(false);
    top();
  }
  function selectLesson(id) {
    if (id !== lessonId) resetQuiz();
    setLessonId(id); setCourseId(getLesson(id).course); setSheet(null); top();
  }
  function openStudy(id, nextMode = 'review') {
    selectLesson(id); navigate('study'); setMode(nextMode === 'preview' ? 'preview' : 'review');
    const target = D.reviewAssessments.find(a => a.course === getLesson(id).course && a.lessonIds.includes(id));
    if (target) setReviewId(target.id);
    setQuizOpen(nextMode === 'quiz');
  }
  function openCourse(id) { setStudyMaterialOrigin(false); setMaterialWeeks(null); setCourseId(id); setCourseSection('overview'); setCourseOpen(true); setTab('courses'); setSheet(null); top(); }
  async function toggle(id) {
    if(pendingTask!==null)return;
    const task=datedTasks.find(t=>t.id===id);if(!task || task.readOnly)return;
    setPendingTask(id);
    try {
      const saved=task.backendId ? task : await api.addTask({course_id:task.course,assignment_id:task.assignmentId,title:task.title,due_at:task.dueAt});
      if(!task.backendId)setData(current=>({...current,tasks:current.tasks.map(t=>t.id===id?{...t,backendId:saved.id}:t)}));
      const updated=await api.updateTask(task.backendId || saved.id,prefs.done.includes(id)?'todo':'done');
      setData(current=>({...current,tasks:current.tasks.map(t=>t.id===id?{...t,backendId:updated.id,status:updated.status}:t)}));
      setPrefs(p=>({...p,done:updated.status==='done'?[...p.done.filter(x=>x!==id),id]:p.done.filter(x=>x!==id)}));
      if (updated.status === 'done') haptic.light();
    }catch(error){notify(error.message);}finally{setPendingTask(null);}
  }
  const datedTasks=calendarTasks(calendarItems,D.tasks);
  const tasks = visibleTasks(datedTasks, { filter, status: 'active', done: prefs.done, sort: 'due', today: D.today, date: selectedDate });
  const calendarDays = Array.from({ length: 7 }, (_, i) => shiftDate(calendarWeek, i));

  function calendar() {
    return <View style={s.calendar}>
      <View style={s.calendarMonthRow}>
        <Text style={s.calendarMonth}>{new Date(calendarWeek+'T12:00:00').toLocaleDateString('en-US',{month:'long',year:'numeric'})}</Text>
        <PressableScale accessibilityRole="button" accessibilityLabel="Today" onPress={() => {
          const today = weekStart(D.today);
          if (today !== calendarWeek) setWeekDirection(today > calendarWeek ? 1 : -1);
          if (D.today !== selectedDate) haptic.select();
          setSelectedDate(D.today); setCalendarWeek(today);
        }} style={s.todayButton}><Text style={s.link}>Today</Text></PressableScale>
        <PressableScale accessibilityRole="button" accessibilityLabel="Refresh Canvas calendar" disabled={calendarLoading} onPress={reloadCalendar} style={s.calendarArrow}><SpinIcon spinning={calendarLoading} size={16} color={C.green}/></PressableScale>
        {[-1,1].map(direction => <PressableScale key={direction} scaleTo={0.9} accessibilityRole="button" accessibilityLabel={direction < 0 ? 'Previous week' : 'Next week'} style={s.calendarArrow} onPress={() => { const next=shiftDate(calendarWeek,direction*7); setWeekDirection(direction); setCalendarWeek(next); setSelectedDate(shiftDate(selectedDate,direction*7)); }}><Icon name={direction < 0 ? 'chevron-left' : 'chevron-right'} size={19} /></PressableScale>)}
      </View>
      <View onLayout={onDayRowLayout}>
        <SegmentIndicator index={calendarDays.indexOf(selectedDate)} count={7} rowWidth={dayRowWidth} gap={4} style={s.calendarSelection} />
        <Animated.View key={calendarWeek} entering={weekDirection > 0 ? enter.next : weekDirection < 0 ? enter.previous : undefined} style={s.calendarDays}>{calendarDays.map(date => {
          const active=date===selectedDate;
          return <PressableScale scaleTo={0.94} accessibilityRole="button" accessibilityLabel={new Date(date+'T12:00:00').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'})} accessibilityState={{selected:active}} key={date} style={s.calendarDay} onPress={() => { if (!active) haptic.select(); setSelectedDate(date); }}>
            <Animated.Text style={[s.calendarWeekday,s.textTransition,active&&s.calendarSelectedText]}>{new Date(date+'T12:00:00').toLocaleDateString('en-US',{weekday:'short'})}</Animated.Text>
            <Animated.Text style={[s.calendarNumber,s.textTransition,active&&s.calendarSelectedText]}>{Number(date.slice(-2))}</Animated.Text>
            <Animated.View style={[s.calendarDot,s.colorTransition,{backgroundColor:datedTasks.some(t => t.plannedDate===date&&!prefs.done.includes(t.id)&&(filter==='all'||t.course===filter)) ? active?'white':C.green : 'transparent'}]} />
          </PressableScale>;
        })}</Animated.View>
      </View>
    </View>;
  }
  function todo() {
    const previews=nextClassPreviews(D.courses,classSchedules,clockNow);
    const previewKey=item=>`${item.course.id}:${item.startsAt}`;
    const previewIndex=Math.max(0,previews.findIndex(item=>previewKey(item)===previewSelection));
    const preview=previews[previewIndex];
    const selectPreview=direction=>{
      const next=previews[(previewIndex+direction+previews.length)%previews.length];
      if(next)setPreviewSelection(previewKey(next));
    };
    return <>
      <View style={[s.card, s.studyNext]}>
        <View style={s.rowBetween}>
          <Text accessibilityRole="header" style={s.sectionTitle}>Study next</Text>
          {previews.length>0&&<View style={{flexDirection:'row',alignItems:'center',gap:10}}>
            <Pressable accessibilityRole="button" accessibilityLabel="Previous preview course" disabled={previews.length<2}
              onPress={()=>selectPreview(-1)} style={[s.previewArrow,previews.length<2&&{opacity:.35}]}><Icon name="chevron-left" size={20}/></Pressable>
            <Text accessibilityLiveRegion="polite" style={s.studyNextDetails}>{previewIndex+1} / {previews.length}</Text>
            <Pressable accessibilityRole="button" accessibilityLabel="Next preview course" disabled={previews.length<2}
              onPress={()=>selectPreview(1)} style={[s.previewArrow,previews.length<2&&{opacity:.35}]}><Icon name="chevron-right" size={20}/></Pressable>
          </View>}
        </View>
        {preview ? <>
          <Text style={s.studyNextTitle}>{preview.course.name}</Text>
          <Text style={s.studyNextDetails}>{preview.course.code} · Next class: {classTimeLabel(preview)}</Text>
          <Text style={s.studyNextDetails}>Preview the courses on your next class day.</Text>
          <Button title="Start preview" icon="arrow-right" primary style={s.studyNextButton} onPress={() => {
            setCourseId(preview.course.id);
            setMode('preview');
            navigate('study');
          }} />
        </> : <Text style={s.studyNextDetails}>{scheduleLoading?'Checking class timetables…':scheduleError||'No upcoming class with a confirmed timetable. Choose a course in Study to preview.'}</Text>}
        {!!preview&&!!scheduleError&&<Text style={s.studyNextDetails}>{scheduleError}</Text>}
      </View>
      {calendar()}
      <View style={[s.rowBetween,{marginBottom:18}]}>
        <View><Text accessibilityRole="header" style={s.title}>{selectedDate===D.today?'Today':dateLabel(selectedDate)}</Text><Text style={s.caption}>{new Date(selectedDate+'T12:00:00').toLocaleDateString('en-US',{weekday:'long'})}</Text></View>
        <PressableScale accessibilityRole="button" accessibilityLabel="Filter to-do courses" style={s.courseFilter} onPress={() => setSheet({type:'todo-courses'})}><Icon name="sliders" size={15} /><Text style={s.buttonText}>{filter==='all'?'All courses':getCourse(filter).code}</Text></PressableScale>
      </View>
      {calendarLoading&&<Text style={s.empty}>Loading Canvas calendar…</Text>}
      {!!calendarError&&<View accessibilityRole="alert"><Text style={s.caption}>{calendarError}</Text><Button title="Retry calendar" onPress={reloadCalendar}/></View>}
      {!calendarLoading&&!calendarError&&<Animated.View key={`${selectedDate}:${filter}`} entering={enter.fade} style={{gap:12}}>{tasks.length ? tasks.map(t => <TaskCard key={t.id} color={taskColor(t.type)}>{press => <>
        {t.readOnly?<View style={s.checkTouch}><Icon name="calendar" size={18}/></View>:
        <PressableScale scaleTo={0.85} accessibilityRole="checkbox" accessibilityLabel={`Complete ${t.title}`} accessibilityState={{checked:prefs.done.includes(t.id),disabled:!loaded || pendingTask!==null}} disabled={!loaded || pendingTask!==null} onPress={() => toggle(t.id)} style={[s.checkTouch, pendingTask===t.id && {opacity:.5}]}>
          <CheckMark checked={prefs.done.includes(t.id)} />
        </PressableScale>}
        <Pressable accessibilityRole="button" accessibilityLabel={t.title} onPressIn={press.onPressIn} onPressOut={press.onPressOut} onPress={() => setSheet({type:'task',task:t})} style={s.taskText}>
          <View style={[s.rowBetween,{marginBottom:5}]}><Text style={[s.dayTaskType,{color:taskColor(t.type)}]}>{t.type==='Exam prep'?'Review':t.type}</Text><Tag course={getCourse(t.course)} /></View>
          <Text style={[s.dayTaskTitle,prefs.done.includes(t.id)&&s.strike]}>{t.title}</Text>
          <View style={s.meta}><Icon name="clock" size={12} color={C.muted} /><Text style={s.dayDue}>{t.type==='Assignment'?'Due ':''}{dateLabel(t.due)}{t.dueTime?` · ${t.dueTime}`:''}</Text></View>
        </Pressable>
      </>}</TaskCard>) : <Text style={s.empty}>No Canvas calendar items for this day.</Text>}</Animated.View>}
    </>;
  }
  function courses() {
    if(!D.courses.length)return <><Title text="Courses"/><View style={[s.card,s.padding]}><Text style={s.sectionTitle}>No courses yet</Text><Text style={s.caption}>You can set up your Canvas connection in Profile whenever you are ready.</Text></View></>;
    if (!courseOpen) return <><Title text="Courses" caption={`${D.semester} · ${D.courses.length} courses`} /><View style={s.courseList}>{D.courses.map(c =>
      <PressableScale scaleTo={0.98} accessibilityRole="button" accessibilityLabel={`Open ${c.short}`} onPress={() => openCourse(c.id)} key={c.id} style={({ pressed }) => [s.card, s.courseRow, pressed && s.coursePressed]}>
        <View style={[s.courseIcon, { backgroundColor: colors[c.color][0] }]}><Icon name="book-open" size={27} color={colors[c.color][1]} /></View>
        <View style={{ flex: 1 }}><Text style={s.courseCode}>{c.code}</Text><Text style={s.courseName}>{c.short}</Text></View>
        <Icon name="chevron-right" size={17} color={C.muted} />
      </PressableScale>)}</View></>;
    return <CourseDetail key={course.id} data={D} course={course} section={courseSection} transition={screen.current.kind}
      focusWeeks={materialWeeks} onFocusWeek={y => scroll.current?.scrollTo({ y, animated: false })}
      onSection={section => { setCourseSection(section); top(); }}
      onMaterial={material => setSheet({ type: 'material', material })} />;
  }
  function openStudyMaterials(ids) {
    const weeks = [...new Set(D.materials.filter(m => ids.includes(m.lesson)).map(m => m.week))];
    setTab('courses'); setMaterialWeeks(weeks); setStudyMaterialOrigin(true); setCourseSection('materials'); setCourseOpen(true); top();
  }
  function openReviewSchedule() {
    setTab('courses'); setMaterialWeeks(null); setStudyMaterialOrigin(true); setCourseSection('schedule'); setCourseOpen(true); top();
  }
  function study() {
    if(!D.courses.length)return <><Title text="Study"/><View style={[s.card,s.padding]}><Text style={s.sectionTitle}>Your study space is ready</Text><Text style={s.caption}>Course materials and learning content will appear here when courses are available. Canvas settings are in Profile.</Text></View></>;
    return <StudyWorkspace key={course?.id || 'empty'} course={course} mode={mode} onChooseCourse={()=>setCoursePickerOpen(true)}/>;
  }
  function quiz() {
    if (submitted) return <>
      <View style={s.result}><Text style={s.small}>RESULT</Text><Text style={s.score}>{gradeQuiz(qs, answers)} / {qs.length}</Text></View>
      <View style={s.card}>{qs.map((q, i) => <View key={q.q}>
        <Pressable accessibilityRole="button" accessibilityLabel={`Question ${i + 1} feedback`} style={s.listRow} onPress={() => setExpanded(expanded === i ? null : i)}>
          <Icon name={answers[i] === q.answer ? 'check-circle' : 'x-circle'} color={answers[i] === q.answer ? C.green : '#B78061'} />
          <View style={{ flex: 1 }}><Text style={s.rowTitle}>Question {i + 1}</Text><Text style={s.caption}>{answers[i] === q.answer ? 'Correct' : 'Review answer'}</Text></View>
          <Icon name={expanded === i ? 'chevron-up' : 'chevron-down'} size={16} />
        </Pressable>{expanded === i && <View style={s.feedback}><Text style={[s.pointText, { flex: 0 }]}>{q.q}</Text>
          <Text style={s.answer}>Answer: {q.options[q.answer]}</Text><Text style={s.feedbackText}>{q.why}</Text>
        </View>}
      </View>)}</View>
      <View style={[s.inline, { marginTop: 18 }]}><Button title="Review notes" onPress={() => { setQuizOpen(false); setMode('review'); top(); }} style={{ flex: 1 }} />
        <Button title="Try again" primary onPress={() => { resetQuiz(); top(); }} style={{ flex: 1 }} /></View>
    </>;
    const q = qs[question];
    return <View style={[s.card, s.padding]}>
      <View style={s.rowBetween}><Text style={s.small}>QUESTION {question + 1} / {qs.length}</Text><Text style={s.small}>{Object.keys(answers).length} answered</Text></View>
      <Text style={s.question}>{q.q}</Text>
      {q.options.map((option, i) => <Pressable accessibilityRole="radio" accessibilityLabel={option} accessibilityState={{ checked: answers[question] === i }}
        onPress={() => setAnswers(a => ({ ...a, [question]: i }))} key={option} style={[s.option, answers[question] === i && s.selectedOption]}>
        <View style={[s.radio, answers[question] === i && { borderColor: C.green }]}>{answers[question] === i && <View style={s.radioDot} />}</View>
        <Text style={s.optionText}>{option}</Text>
      </Pressable>)}
      <View style={[s.inline, { marginTop: 22 }]}>
        {question > 0 && <Button title="Back" onPress={() => setQuestion(q => q - 1)} style={{ flex: 1 }} />}
        <Button title={question === qs.length - 1 ? 'Submit' : 'Next'} primary icon="arrow-right" style={{ flex: 1 }}
          onPress={() => {
            if (answers[question] === undefined) { notify('Choose an answer first.'); return; }
            if (question < qs.length - 1) { setQuestion(q => q + 1); return; }
            if (Object.keys(answers).length !== qs.length) { notify('Answer every question.'); return; }
            setQuizResults(r => ({...r, [assessment.id]: {correct: gradeQuiz(qs, answers), total: qs.length}}));
            setSubmitted(true); setExpanded(qs.findIndex((q, i) => answers[i] !== q.answer)); top();
          }} />
      </View>
    </View>;
  }
  function profile() {
    const linked=accountAuthEnabled?canvasConnection?.status==='connected':loaded;
    const name = D.profile?.display_name?.trim();
    const initials = name?.split(/\s+/).slice(0, 2).map(part => Array.from(part)[0]).join('').toLocaleUpperCase();
    const sync = canvasSyncDisplay(syncState, { syncing, requesting: requestingSync, error: connectionError });
    const lastSync = friendlyDateTime(syncState?.last_success_at);
    const syncError = connectionError || (syncState?.status === 'failed' ? syncState.message : '');
    return <>
      <Title text="Profile" />
      <View style={[s.card, s.padding, s.accountCard]}>
        <View style={s.accountAvatar} accessible={false}>
          {initials ? <Text style={s.accountInitials}>{initials}</Text> : <Icon name="user" size={24} />}
        </View>
        <View style={{flex:1}}>
          <Text style={s.accountName}>{name || 'CourseFlow account'}</Text>
          <Text style={s.profileDetail}>{D.profile?.email || 'Signed in to CourseFlow'}</Text>
        </View>
      </View>
      <View style={[s.card, s.padding, s.accountSection]}>
        <View style={s.inline}>
          <Icon name="link" />
          <Text accessibilityRole="header" style={s.sectionTitle}>Canvas connection</Text>
        </View>
        <View style={s.syncDetails}>
          <Text accessibilityRole="status" style={s.profileStatus}>{linked?'Connected':canvasPending?'Checking connection…':'Not connected'}</Text>
          {!linked&&<Text style={s.profileDetail}>You can use CourseFlow now and manage your Canvas connection here later.</Text>}
          {linked&&<>
          <Text style={s.profileDetail}>{lastSync ? `Last synced ${lastSync}` : 'No successful sync yet.'}</Text>
          {sync.tone !== 'success' && <Text accessibilityRole="status" style={[s.profileStatus, sync.tone === 'error' && s.welcomeError, sync.tone === 'warning' && s.syncWarning]}>
            {sync.label}
          </Text>}
          </>}
        </View>
        {syncing && !!syncState?.message && <Text style={s.profileDetail}>{syncState.message}</Text>}
        {!!syncError && <Text accessibilityRole="alert" style={s.welcomeError}>{syncError}</Text>}
        {syncState?.warnings?.map((warning,index)=><Text key={index} style={s.profileDetail}>{warning}</Text>)}
        {linked&&<Button title={sync.action} icon="refresh-cw" spinning={syncing || requestingSync} primary disabled={syncing || requestingSync || refreshing || signingOut} onPress={syncCanvas} />}
        {!!canvasStatusError && <Text accessibilityRole="alert" style={s.welcomeError}>{canvasStatusError}</Text>}
        {onCheckCanvas&&<Button title={canvasPending?'Checking…':'Connect Canvas'} icon="link" disabled={!!canvasPending||signingOut} onPress={async()=>{const status=await onCheckCanvas();if(status)notify(status.status==='connected'?'Canvas connected.':'Canvas is not connected.');}}/>}
      </View>
      <View style={s.accountSection}>
        <Button title="About CourseFlow" icon="info" onPress={() => setSheet({ type: 'about' })} />
        {onSignOut && <Button title={signingOut ? 'Signing out…' : 'Sign out'} icon="log-out" disabled={signingOut} onPress={onSignOut} />}
        {!!signOutError && <Text accessibilityRole="alert" style={s.welcomeError}>{signOutError}</Text>}
      </View>
    </>;
  }
  function sheetContent() {
    if (!sheet) return null;
    if (sheet.type === 'task') {
      const t = sheet.task;
      return <><Tag course={getCourse(t.course)} /><Text style={s.sheetTitle}>{t.title}</Text><Text style={s.caption}>{t.type} · {dateLabel(t.due)} {t.dueTime || ''}{t.effort ? ` · ${t.effort*60} min` : ''}</Text>
        <Text style={s.sheetText}>{t.reason}</Text><Button primary title="View course schedule" icon="arrow-right" onPress={()=>{openCourse(t.course);setCourseSection('schedule');}}/>
        {t.url?.startsWith('https://')&&<Button title="Open in Canvas" icon="external-link" style={{marginTop:10}} onPress={()=>Linking.openURL(t.url).catch(()=>notify('Could not open Canvas.'))}/>}</>;
    }
    if (sheet.type === 'material') {
      const m = sheet.material;
      if(m.source==='canvas')return <>
        <Text style={s.small}>{m.kind}</Text><Text style={s.sheetTitle}>{m.title}</Text>
        {!!m.preview_image&&<Image source={{uri:m.preview_image}} accessibilityLabel={`${m.title}, page 1`} style={{width:'100%',aspectRatio:m.aspect_ratio || 0.77}} resizeMode="contain"/>}
        {!!m.page_count&&<Text style={s.caption}>Page 1 of {m.page_count}</Text>}
        {!!m.text&&<Text selectable style={s.sheetText}>{m.text}</Text>}
        {m.preview_unavailable&&<Text style={s.caption}>Preview unavailable. Open the file in Canvas.</Text>}
        {(m.links || []).map((link,index)=><Button key={index} title={link.title} icon="external-link" style={{marginTop:10}} onPress={()=>Linking.openURL(link.url).catch(()=>notify('Could not open resource.'))}/>)}
        {m.open_url&&<Button title="Open in Canvas" icon="external-link" primary style={{marginTop:18}} onPress={()=>Linking.openURL(m.open_url).catch(()=>notify('Could not open Canvas.'))}/>}
      </>;
      return <><Text style={s.small}>{dateLabel(m.date)} · {m.kind}</Text><Text style={s.sheetTitle}>{m.title}</Text>
        {m.points.map(p => <Text key={p} style={s.notePoint}>•  {p}</Text>)}
        {m.lesson && <Button primary title="Study this lesson" icon="arrow-right" style={{ marginTop: 20 }} onPress={() => openStudy(m.lesson)} />}
      </>;
    }
    if (sheet.type === 'todo-courses') return <><Text style={s.sheetTitle}>Choose course</Text>{[{id:'all',code:'All courses'},...D.courses].map(c => <Pressable key={c.id} accessibilityRole="button" accessibilityLabel={`Filter ${c.code}`} style={({ pressed }) => [s.lessonChoice, pressed && { opacity: .55 }]} onPress={() => { if (filter !== c.id) haptic.select(); setFilter(c.id); setSheet(null); }}><View style={{flex:1}}><Text style={s.rowTitle}>{c.code}</Text>{c.name&&<Text style={s.caption}>{c.name}</Text>}</View>{filter===c.id&&<Animated.View entering={enter.pop_in}><Icon name="check" /></Animated.View>}</Pressable>)}</>;
    if (sheet.type === 'assessments') return <><Text style={s.sheetTitle}>Choose exam or quiz</Text>{D.reviewAssessments.filter(a => a.course === courseId).map(a => <Pressable key={a.id} accessibilityRole="button" accessibilityLabel={a.title} style={s.lessonChoice} onPress={() => { setReviewId(a.id); resetQuiz(); setSheet(null); }}><View style={{flex:1}}><Text style={s.rowTitle}>{a.title}</Text><Text style={s.caption}>Due {dateLabel(a.due)}</Text></View>{assessment.id === a.id && <Icon name="check" />}</Pressable>)}</>;
    if (sheet.type === 'lessons') return <><Text style={s.sheetTitle}>Choose lesson</Text>{D.lessons.filter(l => l.course === courseId).map(l =>
      <Pressable accessibilityRole="button" accessibilityLabel={l.title} onPress={() => selectLesson(l.id)} key={l.id} style={s.lessonChoice}>
        <View style={{ flex: 1 }}><Text style={s.rowTitle}>{l.title}</Text><Text style={s.caption}>Lecture {l.number} · {lessonTiming(l)}</Text></View>
        {lessonId === l.id && <Icon name="check" size={17} />}
      </Pressable>)}</>;
    return <><Text style={s.sheetTitle}>CourseFlow</Text><Text style={s.sheetText}>Connected to your synced Canvas courses and assignments.</Text>
      <Text style={s.feedbackText}>Course materials, syllabus and visible grades are loaded from Canvas. Study generates previews, reviews and practice quizzes from your documents. Personal task completion does not submit assignments to Canvas.</Text></>;
  }

  return <SafeAreaView style={s.safe} edges={['top', 'left', 'right']}><StatusBar style="dark" />
    {courseOpen ? <View style={[s.topbar, s.courseHeader]}>
      <PressableScale scaleTo={0.88} accessibilityRole="button" accessibilityLabel={studyMaterialOrigin ? 'Back to study' : courseSection === 'overview' ? 'Back to courses' : 'Back to course overview'}
        onPress={courseBack} style={s.headerBack}><Icon name="arrow-left" size={23} /></PressableScale>
      <Animated.View key={course?.id} entering={enter.fade} style={s.courseHeaderTitle}><Text numberOfLines={2} adjustsFontSizeToFit minimumFontScale={0.7} accessibilityRole="header" style={s.headerCourseCode}>{course?.code}</Text>
        <Text numberOfLines={2} style={s.headerCourseName}>{course.name}</Text></Animated.View>
      <View style={s.headerBack} />
    </View> : tab === 'study' ? <View style={[s.topbar, s.studyHeader]} onLayout={onStudyRowLayout}>
      <SegmentIndicator index={mode === 'preview' ? 0 : 1} count={2} rowWidth={studyRowWidth} padding={12} gap={8} style={s.studyTabIndicator} />
      { [['preview', 'Preview'], ['review', 'Review']].map(([value, title]) =>
        <Pressable accessibilityRole="tab" accessibilityLabel={title} accessibilityState={{ selected: mode === value }} key={value}
          onPress={() => { if (mode !== value) haptic.select(); setMode(value); setQuizOpen(false); top(); }} style={({ pressed }) => [s.studyTab, pressed && { opacity: .6 }]}>
          <Animated.Text style={[s.studyTabText, s.textTransition, mode === value && s.studyTabTextActive]}>{title}</Animated.Text>
        </Pressable>)}
    </View> : tab === 'todo' || tab === 'profile' ? null : <View style={s.topbar}>
      <PressableScale scaleTo={0.9} accessibilityRole="button" accessibilityLabel="Open profile" onPress={() => navigate('profile')} style={s.profileTouch}>
        <View style={s.profileAvatar}><Icon name="user" size={19} /></View>
      </PressableScale>
      {canvasReady&&<PressableScale scaleTo={0.94} accessibilityRole="button" accessibilityLabel="Sync Canvas now" disabled={refreshing || syncing || requestingSync} onPress={syncCanvas} style={s.demoBadge}><SpinIcon spinning={refreshing || syncing || requestingSync} size={14} color={C.green}/><Text style={s.demoText}>{syncing?`${syncState?.progress || 0}%`:refreshing || requestingSync?'Loading':'Sync'}</Text></PressableScale>}
    </View>}
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView ref={scroll} keyboardShouldPersistTaps="handled" contentContainerStyle={[s.content, courseOpen && s.courseContent]} showsVerticalScrollIndicator={false}>
        {tab !== 'profile' && !!connectionError&&<View accessibilityRole="alert" style={{marginBottom:16}}><Text style={s.caption}>{connectionError}</Text>
          <Button title="Reconnect" onPress={reload}/></View>}
        <ScreenTransition screenKey={`${screenKey}:${loaded || tab === 'profile'}`} kind={screen.current.kind}>
          {tab === 'profile' ? profile() : !loaded ? <Text style={s.empty}>{refreshing?'Loading Canvas data…':'Canvas data unavailable.'}</Text> : tab === 'todo' ? todo() : tab === 'courses' ? courses() : study()}
        </ScreenTransition>
      </ScrollView>
    </KeyboardAvoidingView>
    <View style={[s.bottomBar, { paddingBottom: bottomSpacing }]}>
      <View style={s.navRow} onLayout={onTabRowLayout}>
        <SegmentIndicator index={TABS.findIndex(([id]) => id === tab)} count={TABS.length} rowWidth={tabRowWidth} style={s.navIndicator} />
        {TABS.map(([id, icon, title]) =>
        <PressableScale key={id} scaleTo={0.92} accessibilityRole="tab" accessibilityLabel={title} accessibilityState={{ selected: tab === id }}
          onPress={() => { if (tab !== id || courseOpen) haptic.select(); navigate(id); }} style={s.navItem}>
          <View style={s.navSelection}>
            <Icon name={icon} size={23} color={tab === id ? C.green : '#97A08E'} />
            <Animated.Text style={[s.navText, s.textTransition, tab === id && { color: C.green, fontWeight: '600' }]}>{title}</Animated.Text>
          </View>
        </PressableScale>)}
      </View>
    </View>
    {notice !== '' && <Animated.View key={notice} entering={enter.rise} exiting={leave.fade} accessibilityRole="alert" style={[s.toast, { bottom: 78 + bottomSpacing }]}><Text style={s.toastText}>{notice}</Text></Animated.View>}
    <CoursePicker visible={coursePickerOpen} courses={D.courses} semester={D.semester} selectedId={courseId}
      onClose={() => setCoursePickerOpen(false)} onSelect={id => {
        setCourseId(id);setCoursePickerOpen(false);
      }} />
    <BottomSheet visible={!!sheet} onClose={() => setSheet(null)} sheetStyle={s.sheet}>
      <SafeAreaView edges={['bottom']} style={s.sheetInner}>
        <View style={s.handle} /><View style={s.sheetHeader}><View /><PressableScale scaleTo={0.88} accessibilityRole="button" accessibilityLabel="Close details" onPress={() => setSheet(null)} style={s.close}><Icon name="x" /></PressableScale></View>
        <ScrollView contentContainerStyle={s.sheetBody}>{sheetContent()}</ScrollView>
      </SafeAreaView>
    </BottomSheet>
  </SafeAreaView>;
}
function CanvasAccess({ onSignOut, onSessionExpired, signingOut, signOutError }) {
  const [connection,setConnection]=useState(null);
  const [pending,setPending]=useState(false);
  const [error,setError]=useState('');
  const inFlight=useRef(false);
  const checkConnection=useCallback(async()=>{
    if(inFlight.current)return null;
    inFlight.current=true;setPending(true);setError('');
    try{
      const status=await api.canvasConnection();
      if(!['connected','disconnected','expired'].includes(status?.status))throw new Error('Canvas connection status is unavailable.');
      setConnection(status);return status;
    }catch(failure){
      if(failure.status===401)onSessionExpired();else setError(failure.message);
      return null;
    }finally{inFlight.current=false;setPending(false);}
  },[onSessionExpired]);
  useEffect(()=>{
    checkConnection();
    if(Platform.OS==='web'){
      window.addEventListener('focus',checkConnection);
      return()=>window.removeEventListener('focus',checkConnection);
    }
    const subscription=AppState.addEventListener('change',state=>{if(state==='active')checkConnection();});
    return()=>subscription.remove();
  },[checkConnection]);
  return <Workspace canvasConnection={connection} canvasPending={pending} onCheckCanvas={checkConnection}
    onSignOut={onSignOut} onSessionExpired={onSessionExpired} signingOut={signingOut} signOutError={signOutError} canvasStatusError={error}/>;
}

function AccountAccess() {
  const [creatingAccount,setCreatingAccount]=useState(false);
  const [displayName,setDisplayName]=useState('');
  const [confirmPassword,setConfirmPassword]=useState('');
  const [signedIn, setSignedIn] = useState(false);
  const [restoring, setRestoring] = useState(Platform.OS === 'web');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [signOutError, setSignOutError] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const submitting = useRef(false);

  useEffect(() => {
    if (Platform.OS !== 'web') return;
    let active = true;
    api.profile().then(() => {
      if (active) setSignedIn(true);
    }).catch(() => {
      // A missing or expired browser session leaves the sign-in screen available.
    }).finally(() => {
      if (active) setRestoring(false);
    });
    return () => { active = false; };
  }, []);

  async function signIn() {
    if (submitting.current) return;
    if (!email.trim() || !password) {
      setError('Enter your email and password.');
      return;
    }
    if(creatingAccount){
      if(!displayName.trim()){setError('Enter your display name.');return;}
      if(password.length<12||password.length>128){setError('Use a password with 12 to 128 characters.');return;}
      if(password!==confirmPassword){setError('Passwords do not match.');return;}
    }
    submitting.current = true;
    setPending(true);
    setError('');
    try {
      if(creatingAccount)await api.register(displayName.trim(),email.trim(),password,confirmPassword);
      else await api.signIn(email.trim(), password);
      setPassword('');
      setConfirmPassword('');setCreatingAccount(false);
      setSignedIn(true);
    } catch (failure) {
      setError(failure.message);
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }

  async function signOut() {
    if (submitting.current) return;
    submitting.current = true;
    setPending(true);
    setSignOutError('');
    try {
      await api.signOut();
      setEmail('');
      setPassword('');setConfirmPassword('');setCreatingAccount(false);
      setSignedIn(false);
    } catch (failure) {
      setSignOutError(failure.message);
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }

  const sessionExpired = useCallback(() => {
    api.clearSession();
    setSignedIn(false);
    setError('Your session has expired. Please sign in again.');
  }, []);

  useEffect(()=>signedIn?api.onSessionExpired(sessionExpired):undefined,[signedIn,sessionExpired]);

  return <>
    {restoring
      ? <SafeAreaView style={s.safe}><Text accessibilityRole="status" style={s.empty}>Checking your session…</Text></SafeAreaView>
      : signedIn
      ? <CanvasAccess onSignOut={signOut} onSessionExpired={sessionExpired} signingOut={pending} signOutError={signOutError} />
      : <SafeAreaView style={s.safe}>
        <StatusBar style="dark" />
        <KeyboardAvoidingView style={{flex:1}} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={s.welcomeLayout}>
            <View style={[s.card, s.welcomeCard]}>
              <View style={s.welcomeIcon}><Icon name="book-open" size={25} /></View>
              <View style={s.welcomeIntro}>
                <Text accessibilityRole="header" style={s.welcomeTitle}>{creatingAccount?'Create account':'CourseFlow'}</Text>
                <Text style={s.welcomeDescription}>{creatingAccount?'Create your CourseFlow account to start organizing your learning.':'Sign in to see your courses and study tasks.'}</Text>
              </View>
              <View style={s.welcomeIntro}>
                {creatingAccount&&<><Text style={s.rowTitle}>Display name</Text><TextInput accessibilityLabel="Display name" autoComplete="name" value={displayName} maxLength={100} onChangeText={setDisplayName} editable={!pending} style={s.loginInput}/></>}
                <Text style={s.rowTitle}>Email</Text>
                <TextInput accessibilityLabel="Email" autoCapitalize="none" autoCorrect={false} autoComplete="email"
                  keyboardType="email-address" value={email} onChangeText={setEmail} editable={!pending} style={s.loginInput} />
                <Text style={s.rowTitle}>Password</Text>
                <TextInput accessibilityLabel="Password" autoComplete={creatingAccount?'new-password':'current-password'} secureTextEntry
                  value={password} onChangeText={setPassword} editable={!pending} maxLength={128} onSubmitEditing={creatingAccount?undefined:signIn} style={s.loginInput} />
                {creatingAccount&&<><Text style={s.profileDetail}>Use 12 to 128 characters.</Text><Text style={s.rowTitle}>Confirm password</Text><TextInput accessibilityLabel="Confirm password" autoComplete="new-password" secureTextEntry value={confirmPassword} maxLength={128} onChangeText={setConfirmPassword} editable={!pending} onSubmitEditing={signIn} style={s.loginInput}/></>}
              </View>
              {!!error && <Text accessibilityRole="alert" style={s.welcomeError}>{error}</Text>}
              <Button title={pending ? (creatingAccount?'Creating account…':'Signing in…') : (creatingAccount?'Create account':'Sign in')} primary disabled={pending} onPress={signIn} />
              <Button title={creatingAccount?'Already have an account? Sign in':'Create an account'} disabled={pending} onPress={()=>{setCreatingAccount(value=>!value);setPassword('');setConfirmPassword('');setError('');}}/>
            </View>
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>}
  </>;
}

export default function App() {
  return <SafeAreaProvider>
    {accountAuthEnabled ? <AccountAccess /> : <Workspace />}
  </SafeAreaProvider>;
}

const s = StyleSheet.create({
  accountCard: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  accountAvatar: { width: 54, height: 54, borderRadius: 27, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' },
  accountInitials: { color: C.green, fontSize: 21, fontWeight: '600' },
  accountName: { color: C.ink, fontSize: 20, fontWeight: '600' },
  accountSection: { marginTop: 16, gap: 10 },
  profileDetail: { color: '#586B5F', fontSize: 13, lineHeight: 19 },
  profileStatus: { color: C.green, fontSize: 14, fontWeight: '600' },
  syncDetails: { gap: 4, borderTopWidth: 1, borderTopColor: C.line, paddingTop: 10 },
  canvasConnectAction: { gap: 6 },
  syncWarning: { color: '#80561C' },
  welcomeLayout: { flexGrow: 1, alignItems: 'center', justifyContent: 'center', padding: 22 },
  welcomeCard: { width: '100%', maxWidth: 430, gap: 20, paddingHorizontal: 22, paddingVertical: 28 },
  welcomeIcon: { width: 50, height: 50, borderRadius: 15, alignItems: 'center', justifyContent: 'center', backgroundColor: C.soft },
  welcomeIntro: { gap: 8 },
  welcomeTitle: { fontSize: 36, fontWeight: '700', letterSpacing: -1.1, color: C.ink },
  welcomeDescription: { fontSize: 15, lineHeight: 23, color: '#586B5F' },
  welcomeError: { fontSize: 14, lineHeight: 21, color: '#A8382A' },
  loginInput: { minHeight: 46, paddingHorizontal: 13, borderWidth: 1, borderColor: '#C7D4C5', borderRadius: 9, fontSize: 16, color: C.ink },
  calendar: { paddingBottom: 12, marginBottom: 18, borderBottomWidth: 1, borderBottomColor: C.line },
  calendarMonthRow: { flexDirection: 'row', alignItems: 'center', minHeight: 49, gap: 4 },
  calendarMonth: { flex: 1, fontSize: 19, fontWeight: '600', color: C.ink },
  todayButton: { minHeight: 44, paddingHorizontal: 10, justifyContent: 'center' },
  calendarArrow: { width: 36, height: 44, alignItems: 'center', justifyContent: 'center' },
  calendarDays: { flexDirection: 'row', gap: 4, zIndex: 1 },
  calendarDay: { flex: 1, alignItems: 'center', justifyContent: 'center', minHeight: 72, borderRadius: 13, gap: 5 },
  calendarSelection: { top: 0, height: 72, borderRadius: 13, backgroundColor: C.green },
  calendarWeekday: { fontSize: 11, color: C.muted }, calendarNumber: { fontSize: 20, fontWeight: '600', color: C.ink },
  calendarSelectedText: { color: 'white' }, calendarDot: { width: 4, height: 4, borderRadius: 2 },
  courseFilter: { flexDirection: 'row', alignItems: 'center', gap: 7, minHeight: 44, paddingHorizontal: 10, borderRadius: 10, backgroundColor: C.soft },
  previewArrow: {width:44,height:44,alignItems:'center',justifyContent:'center',borderRadius:22,backgroundColor:'#E3EBD9'},
  studyNext: { backgroundColor: '#EEF3E7', padding: 16, marginBottom: 22, gap: 6 },
  studyNextTitle: { fontSize: 20, lineHeight: 26, fontWeight: '600', color: C.ink },
  studyNextDetails: { fontSize: 13, lineHeight: 19, color: C.green },
  studyNextButton: { alignSelf: 'flex-start', marginTop: 6 },
  dayTask: { flexDirection: 'row', paddingVertical: 15, paddingRight: 14, backgroundColor: 'white', borderRadius: 13, borderWidth: 1, borderColor: C.line, borderLeftWidth: 4 },
  dayTaskTitle: { fontSize: 15, lineHeight: 22, fontWeight: '500', color: C.ink }, dayTaskType: { fontSize: 11, fontWeight: '600' }, dayDue: { fontSize: 11, color: C.muted },
  safe: { flex: 1, backgroundColor: C.bg, width: '100%', maxWidth: 600, alignSelf: 'center' },
  topbar: { height: 60, paddingHorizontal: 22, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', borderBottomWidth: 1, borderBottomColor: C.line },
  courseHeader: { height: 'auto', minHeight: 70, paddingVertical: 8, paddingHorizontal: 12 },
  headerBack: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  courseHeaderTitle: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 4 },
  headerCourseCode: { fontSize: 18, lineHeight: 24, fontWeight: '600', color: C.ink },
  headerCourseName: { fontSize: 12, lineHeight: 17, color: '#6F7F65', textAlign: 'center', marginTop: 1 },
  courseContent: { paddingHorizontal: 12, paddingTop: 16 },
  profileTouch: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center', marginLeft: -5 },
  profileAvatar: { width: 34, height: 34, borderRadius: 18, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' },
  demoBadge: { flexDirection: 'row', gap: 5, paddingHorizontal: 10, minHeight: 36, alignItems: 'center', borderRadius: 16, backgroundColor: '#EEF1E7' },
  demoDot: { width: 4, height: 4, borderRadius: 4, backgroundColor: '#8C9C6D' }, demoText: { fontSize: 10, color: '#7C8B65' },
  content: { padding: 22, paddingTop: 25, paddingBottom: 28 }, titleRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 23 },
  title: { fontSize: 28, fontWeight: '600', letterSpacing: -.8, color: C.ink }, caption: { fontSize: 11, lineHeight: 17, color: C.muted, marginTop: 5 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 }, inline: { flexDirection: 'row', gap: 7, alignItems: 'center' },
  button: { minHeight: 46, padding: 13, paddingHorizontal: 17, borderRadius: 10, borderWidth: 1, borderColor: '#DDE4D4', backgroundColor: 'white', flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 9 },
  primary: { backgroundColor: C.green, borderColor: C.green }, buttonText: { fontSize: 12, fontWeight: '600', color: C.green },
  chip: { minHeight: 40, paddingHorizontal: 11, justifyContent: 'center', borderRadius: 8, backgroundColor: '#EEF0E8' }, chipActive: { backgroundColor: '#E4ECD8' }, chipText: { fontSize: 11, color: '#8A9380' },
  filters: { flexDirection: 'row', gap: 7, paddingTop: 10, paddingBottom: 15 }, studyCourseRow: { flexDirection: 'row', gap: 10, alignItems: 'center', justifyContent: 'space-between', marginBottom: 2 },
  studyCoursePicker: { flexDirection: 'row', gap: 7, alignItems: 'center', minHeight: 44, paddingRight: 3, flexShrink: 1 },
  studyDateRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'flex-end', gap: 6, marginBottom: 18 },
  studyDateText: { fontSize: 11, lineHeight: 18, color: C.muted },
  studyCourseCode: { fontSize: 15, fontWeight: '600', color: C.ink, flexShrink: 1 },
  studyCourseName: { fontSize: 12, lineHeight: 18, flexShrink: 1, color: C.muted },
  sortButton: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 6, paddingLeft: 8 }, link: { fontSize: 11, fontWeight: '600', color: C.green },
  examBanner: { flexDirection: 'row', gap: 12, alignItems: 'center', backgroundColor: C.soft, padding: 16, borderRadius: 13, marginBottom: 21 },
  examIcon: { width: 32, alignItems: 'center' }, examSummary: { flexDirection: 'row', alignItems: 'center', gap: 10, flexWrap: 'wrap', padding: 18, backgroundColor: C.soft, borderRadius: 12 }, examDays: { fontSize: 11, color: C.green },
  card: { backgroundColor: 'white', borderWidth: 1, borderColor: C.line, borderRadius: 13, overflow: 'hidden' }, padding: { padding: 20 },
  task: { flexDirection: 'row', borderBottomWidth: 1, borderBottomColor: '#F0F2EA', paddingVertical: 15, paddingRight: 15, alignItems: 'flex-start' },
  checkTouch: { width: 43, minHeight: 44, paddingTop: 2, alignItems: 'center' }, checkbox: { width: 17, height: 17, borderRadius: 5, borderWidth: 1, borderColor: '#C9D2C0', alignItems: 'center', justifyContent: 'center' }, checked: { backgroundColor: C.green, borderColor: C.green },
  taskText: { flex: 1 }, taskEnd: { paddingLeft: 8, paddingTop: 2 }, rowTitle: { fontSize: 13, lineHeight: 20, fontWeight: '500', color: C.ink }, taskType: { fontSize: 10, color: '#919A87', marginTop: 3 },
  meta: { flexDirection: 'row', gap: 8, alignItems: 'center', marginTop: 8, flexWrap: 'wrap' }, tag: { alignSelf: 'flex-start', maxWidth:'72%', borderRadius: 4, paddingHorizontal: 6, paddingVertical: 3 }, tagText: { fontSize: 9, fontWeight: '500' },
  small: { fontSize: 10, lineHeight: 16, color: C.muted }, strike: { textDecorationLine: 'line-through', color: '#9BA38F' }, empty: { padding: 25, fontSize: 12, color: C.muted, textAlign: 'center' },
  listRow: { padding: 17, flexDirection: 'row', gap: 12, alignItems: 'center', borderBottomWidth: 1, borderBottomColor: '#EDF0E7', minHeight: 72 },
  courseList: { gap: 13 },
  coursePressed: { backgroundColor: '#ECEEE9', borderColor: '#D9DED3' },
  courseRow: { padding: 12, flexDirection: 'row', gap: 10, alignItems: 'center', minHeight: 84, borderRadius: 15 },
  courseCode: { fontSize: 20, lineHeight: 26, fontWeight: '600', color: C.ink },
  courseName: { fontSize: 16, lineHeight: 23, color: '#6F7F65', marginTop: 3 },
  courseIcon: { width: 52, height: 54, borderRadius: 12, justifyContent: 'center', alignItems: 'center' }, fileIcon: { width: 25, alignItems: 'center' },
  sectionLine: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 23, marginBottom: 13 }, sectionTitle: { fontSize: 14, fontWeight: '600', color: C.ink },
  back: { flexDirection: 'row', gap: 7, alignItems: 'center', marginTop: -8, marginBottom: 15, minHeight: 40 },
  inlineLesson: { minHeight: 44, paddingLeft: 6, flexDirection: 'row', gap: 5, alignItems: 'center', flexShrink: 0 },
  inlineLessonText: { fontSize: 12, fontWeight: '500', color: C.green },
  studyHeader: { paddingHorizontal: 12, gap: 8 },
  studyTab: { flex: 1, height: '100%', justifyContent: 'center', alignItems: 'center', zIndex: 1 },
  studyTabIndicator: { bottom: -1, height: 2, borderRadius: 1, backgroundColor: C.green },
  studyTabText: { fontSize: 15, color: '#8A9580' },
  studyTabTextActive: { color: C.green, fontWeight: '600' },

  point: { flexDirection: 'row', gap: 13, alignItems: 'flex-start', marginTop: 17 }, pointNumber: { fontSize: 11, lineHeight: 22, color: '#9CAC87' }, pointText: { flex: 1, fontSize: 13, lineHeight: 23, color: '#5E7157' },
  source: { fontSize: 10, color: '#98A08B', lineHeight: 17, marginTop: 19, marginBottom: 21 },
  resource: { flexDirection: 'row', gap: 13, alignItems: 'center', padding: 17, borderRadius: 12, backgroundColor: '#ECEFE3' },
  question: { fontSize: 18, lineHeight: 27, fontWeight: '500', color: C.ink, marginTop: 22, marginBottom: 15 },
  option: { flexDirection: 'row', gap: 11, padding: 14, borderWidth: 1, borderColor: C.line, borderRadius: 9, marginTop: 9, alignItems: 'flex-start' }, selectedOption: { backgroundColor: '#EEF3E7', borderColor: '#B1C19C' },
  optionText: { flex: 1, fontSize: 12, lineHeight: 20, color: '#62745A' }, radio: { width: 16, height: 16, marginTop: 2, borderWidth: 1, borderColor: '#C5CFBA', borderRadius: 10, justifyContent: 'center', alignItems: 'center' }, radioDot: { width: 8, height: 8, borderRadius: 5, backgroundColor: C.green },
  result: { padding: 22, alignItems: 'center', backgroundColor: C.soft, borderRadius: 13, marginBottom: 18 }, score: { fontSize: 36, fontWeight: '600', color: C.green, marginTop: 8, letterSpacing: -1 },
  feedback: { padding: 18, paddingTop: 8, backgroundColor: '#F7F9F2' }, answer: { fontSize: 12, fontWeight: '600', color: C.green, marginTop: 13, lineHeight: 21 }, feedbackText: { fontSize: 12, lineHeight: 21, color: C.muted, marginTop: 7 },
  stepNumber: { width: 26, height: 26, borderRadius: 8, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' },
  label: { fontSize: 12, fontWeight: '500', color: C.ink, marginBottom: 12 }, input: { padding: 13, fontSize: 14, borderWidth: 1, borderColor: C.line, borderRadius: 9, marginBottom: 17, color: C.ink, backgroundColor: '#FCFDF9' },
  bottomBar: { flexDirection: 'row', paddingHorizontal: 10, paddingTop: 4, borderTopWidth: 1, borderTopColor: C.line, backgroundColor: '#FCFDF9' },
  navRow: { flex: 1, flexDirection: 'row' },
  navItem: { flex: 1, alignItems: 'center', justifyContent: 'center', minHeight: 62, paddingHorizontal: 3, zIndex: 1 },
  navSelection: { width: '100%', minHeight: 60, borderRadius: 13, paddingVertical: 7, alignItems: 'center', justifyContent: 'center', gap: 4 },
  navIndicator: { top: 1, height: 60, borderRadius: 13, backgroundColor: C.soft },
  // Reanimated CSS transitions: colors crossfade instead of snapping when selection moves.
  textTransition: { transitionProperty: 'color', transitionDuration: 220, transitionTimingFunction: 'ease-out' },
  colorTransition: { transitionProperty: 'backgroundColor', transitionDuration: 180, transitionTimingFunction: 'ease-out' },
  navText: { fontSize: 11, color: '#939E86' },
  overlay: { flex: 1, backgroundColor: '#18372866', justifyContent: 'flex-end', alignItems: 'center' }, sheet: { width: '100%', maxWidth: 600, maxHeight: '85%', backgroundColor: C.bg, borderTopLeftRadius: 22, borderTopRightRadius: 22, paddingTop: 10 }, sheetInner: { flexShrink: 1 },
  handle: { width: 33, height: 4, borderRadius: 3, backgroundColor: '#D3DBC7', alignSelf: 'center' }, sheetHeader: { flexDirection: 'row', justifyContent: 'space-between', paddingHorizontal: 15 }, close: { width: 44, height: 40, justifyContent: 'center', alignItems: 'center' },
  sheetBody: { padding: 24, paddingTop: 0, paddingBottom: 30 }, sheetTitle: { fontSize: 23, fontWeight: '600', lineHeight: 31, color: C.ink, marginTop: 12, marginBottom: 10 }, sheetText: { fontSize: 13, lineHeight: 23, color: '#748168', marginTop: 15, marginBottom: 23 },
  notePoint: { fontSize: 13, lineHeight: 23, color: '#64765A', marginTop: 14 }, lessonChoice: { flexDirection: 'row', alignItems: 'center', paddingVertical: 17, gap: 12, borderBottomWidth: 1, borderBottomColor: C.line },
  toast: { position: 'absolute', bottom: 83, left: 20, right: 20, borderRadius: 10, padding: 13, backgroundColor: C.green }, toastText: { fontSize: 12, color: 'white', textAlign: 'center', lineHeight: 20 }
});
