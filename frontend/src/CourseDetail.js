import React, { useEffect, useRef, useState } from 'react';
import { Linking, Pressable, StyleSheet, Text, View } from 'react-native';
import Feather from '@expo/vector-icons/Feather';
import { gradeView, submissionLabel } from './grades.mjs';
import { api } from './api';
import { Animated, Chevron, PressableScale, ScreenTransition, enter, haptic, leave } from './motion';
import { LinearTransition } from 'react-native-reanimated';

const cardLayout = LinearTransition.duration(220);


const green = '#315F48', ink = '#253C31', muted = '#7C8677', line = '#E5E9DF';
const fmt = n => !Number.isFinite(n) ? '—' : `${Number(n.toFixed(2))}%`;
const date = d => new Date(d + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
const Icon = ({ name, size = 17, color = green }) => <Feather name={name} size={size} color={color} />;
const done = e => ['graded', 'submitted'].includes(e.status);

export default function CourseDetail({ data: D, course, onMaterial, section, onSection, focusWeeks, onFocusWeek, transition = 'fade' }) {
  const view = section;
  const focusLayout = useRef({});
  function locateWeek(key, y) {
    focusLayout.current[key] = y;
    const { list, week } = focusLayout.current;
    if (list !== undefined && week !== undefined && !focusLayout.current.scrolled) {
      focusLayout.current.scrolled = true; onFocusWeek?.(Math.max(0, list + week - 12));
    }
  }
  const [expandedWeeks, setExpandedWeeks] = useState(focusWeeks || []);
  const [scheduleFilter, setScheduleFilter] = useState('all');
  const [gradeData,setGradeData]=useState(null),[gradeError,setGradeError]=useState(''),[gradeLoading,setGradeLoading]=useState(false),[gradeRefresh,setGradeRefresh]=useState(0);
  useEffect(()=>{
    if(view!=='overview'&&view!=='schedule')return;
    let active=true;
    setGradeData(null);
    const load=async()=>{
      if(active){setGradeLoading(true);setGradeError('');}
      try{const value=await api.grades(course.id);if(active)setGradeData(value);}
      catch(error){if(active){setGradeError(error.message);setGradeData(null);}}
      finally{if(active)setGradeLoading(false);}
    };
    load();const timer=setInterval(load,10*60*1000);
    return()=>{active=false;clearInterval(timer);};
  },[course.id,view,gradeRefresh]);
  const [syllabus,setSyllabus]=useState(null),[syllabusError,setSyllabusError]=useState('');
  const [fileList,setFileList]=useState(null),[fileError,setFileError]=useState('');
  const [moduleItems,setModuleItems]=useState({}),[contentError,setContentError]=useState(''),[opening,setOpening]=useState(null);
  const alive=useRef(true);
  useEffect(()=>{alive.current=true;return()=>{alive.current=false;};},[]);
  useEffect(()=>{
    let active=true;
    if(view==='syllabus'){
      setSyllabus(null);setSyllabusError('');api.syllabus(course.id).then(value=>{if(active)setSyllabus(value);}).catch(error=>{if(active)setSyllabusError(error.message);});
    }
    if(view==='materials'){
      setFileError('');api.files(course.id).then(value=>{if(active)setFileList(value);}).catch(error=>{if(active)setFileError(error.message);});
    }
    return()=>{active=false;};
  },[view,course.id]);
  async function toggleModule(module){
    const open=expandedWeeks.includes(module.id);
    setExpandedWeeks(current=>open?current.filter(id=>id!==module.id):[...current,module.id]);
    if(open || moduleItems[module.id]?.loading || moduleItems[module.id]?.items)return;
    setModuleItems(current=>({...current,[module.id]:{loading:true}}));
    try{const items=await api.moduleItems(course.id,module.id);if(alive.current)setModuleItems(current=>({...current,[module.id]:{items}}));}
    catch(error){if(alive.current)setModuleItems(current=>({...current,[module.id]:{error:error.message}}));}
  }
  async function openContent(module,item){
    if(opening!==null || item.locked)return;
    setOpening(`${module?.id || 'file'}:${item.id}`);setContentError('');
    try{
      const content=module?await api.moduleContent(course.id,module.id,item.id):await api.fileContent(course.id,item.id);
      if(alive.current)onMaterial({...content,source:'canvas'});
    }catch(error){if(alive.current)setContentError(error.message);}
    finally{if(alive.current)setOpening(null);}
  }
  const grades = gradeView(gradeData,D.schedule.filter(e => e.course === course.id));
  const events = grades.schedule;
  const weeks = D.weeks.filter(w => w.course === course.id).sort((a, b) => a.number - b.number);
  const schedule = events.filter(e => scheduleFilter === 'all' || (e.dueAt && (scheduleFilter === 'done' ? Date.parse(e.dueAt) < Date.now() : Date.parse(e.dueAt) >= Date.now())))
    .sort((a,b)=>(a.dueAt?Date.parse(a.dueAt):Infinity)-(b.dueAt?Date.parse(b.dueAt):Infinity));
  const statusText = submissionLabel;

  return <ScreenTransition screenKey={view} kind={transition} skipInitial>
    {view === 'overview' && <>
    <View style={s.gradeCard}>
      <View style={s.gradeHeader}><View><Text style={s.label}>Current total</Text><Text style={s.hint}>{gradeLoading?'Loading Canvas grades…':gradeError?'Grades unavailable':gradeData?.hidden?'Total hidden in Canvas':grades.total===null?'No current total posted':'Current score from Canvas'}{gradeData?.current_grade?` · ${gradeData.current_grade}`:''}</Text></View><Text style={s.total}>{fmt(grades.total)}</Text></View>
      <Pressable accessibilityRole="button" accessibilityLabel="Refresh Canvas grades" disabled={gradeLoading} style={{padding:12}} onPress={()=>setGradeRefresh(n=>n+1)}><Text style={s.value}>{gradeLoading?'Loading…':'Refresh grades'}</Text></Pressable>
      {!!gradeError&&<Text accessibilityRole="alert" style={s.empty}>{gradeError}</Text>}
      {gradeData&&<Text style={[s.hint,{paddingHorizontal:17}]}>Updated {new Date(gradeData.fetched_at).toLocaleTimeString()}. Category points summarize visible graded work; Canvas total includes its grading rules.</Text>}
      <View style={s.tableHeader}><Text style={[s.columnLabel, { flex: 1.6 }]}>Category</Text><Text style={[s.columnLabel, { flex: .7, textAlign: 'right' }]}>{gradeData?.weighted?'Weight':'Weighting'}</Text><Text style={[s.columnLabel, { flex: 1, textAlign: 'right' }]}>Graded points</Text></View>
      {grades.categories.map((g, index) => <View key={g.id} style={[s.gradeRow, index === grades.categories.length - 1 && { borderBottomWidth: 0 }]}>
        <Text style={[s.category, { flex: 1.6 }]}>{g.name}</Text><Text style={[s.value, { flex: .7, textAlign: 'right' }]}>{gradeData?.weighted&&g.weight!==null?`${g.weight}%`:'Points'}</Text>
        <View style={{ flex: 1, alignItems: 'flex-end' }}><Text style={s.value}>{fmt(g.percent)}</Text><Text style={s.hint}>{g.possible ? `${g.earned}/${g.possible} pts` : 'Not graded'}</Text></View>
      </View>)}
    </View>
      <View style={s.menu}>
        {[['syllabus', 'Syllabus', 'file-text'], ['materials', 'Materials', 'folder'], ['schedule', 'Schedule', 'calendar']].map(([id, title, icon], index) =>
          <Pressable accessibilityRole="button" accessibilityLabel={`Open ${title}`} key={id} onPress={() => onSection(id)}
            style={({ pressed }) => [s.menuRow, index > 0 && s.menuSeparator, pressed && s.pressed]}>
            <Icon name={icon} size={20} /><Text style={s.menuTitle}>{title}</Text><Icon name="chevron-right" size={18} color={muted} />
          </Pressable>)}
      </View>
    </>}
    {view !== 'overview' && <Text accessibilityRole="header" style={s.pageTitle}>{{syllabus: 'Syllabus', materials: 'Materials', schedule: 'Schedule'}[view]}</Text>}

    {view === 'syllabus' && <>
      {syllabusError?<Text accessibilityRole="alert" style={s.empty}>{syllabusError}</Text>:!syllabus?<Text style={s.empty}>Loading syllabus…</Text>:<View style={s.card}>
        {syllabus.warnings?.map((warning,index)=><Text key={index} style={[s.empty,{padding:18}]}>{warning}</Text>)}
        {[
          ['course_name', 'Course name'], ['professor', 'Professor'], ['email', 'Email'],
          ['class_time', 'Class time'], ['office_hours', 'Office hours'],
        ].map(([key,label]) => <View key={key} style={{padding:18,borderBottomWidth:key==='office_hours'?0:1,borderBottomColor:line}}>
          <Text style={{color:muted,fontSize:13,marginBottom:6}}>{label}</Text>
          <Text selectable style={[s.materialTitle,{lineHeight:24}]}>{syllabus.summary?.[key] || (key==='course_name'?course.name:(syllabus.warnings?.length?'Unavailable — linked syllabus could not be read':'Not listed in syllabus'))}</Text>
        </View>)}
        {syllabus.sources?.map((source,index)=><Pressable key={source.url+index} accessibilityRole="link" accessibilityLabel={source.title} style={s.materialRow}
          onPress={()=>Linking.openURL(source.url).catch(()=>setSyllabusError('Could not open this syllabus.'))}>
          <Icon name="file-text"/><Text style={[s.materialTitle,{flex:1}]}>{source.title}</Text><Icon name="external-link"/>
        </Pressable>)}
        {syllabus.open_url&&<Pressable accessibilityRole="link" style={s.materialRow} onPress={()=>Linking.openURL(syllabus.open_url).catch(()=>setSyllabusError('Could not open Canvas syllabus.'))}>
          <Icon name="external-link"/><Text style={s.materialTitle}>View syllabus in Canvas</Text>
        </Pressable>}
      </View>}
    </>}

    {view === 'materials' && <View style={s.weeks}>{D.modules.filter(m=>m.course===course.id).map(module => {
      const open = expandedWeeks.includes(module.id);
      return <Animated.View layout={cardLayout} style={s.card} key={module.id}>
        <Pressable accessibilityRole="button" accessibilityLabel={module.name} accessibilityState={{ expanded: open }}
          onPress={() => toggleModule(module)}
          style={({ pressed }) => [s.weekHeader, pressed && s.pressed]}>
          <View style={{ flex: 1 }}><Text style={s.weekTitle}>{module.name}</Text><Text style={s.weekDates}>Canvas module</Text></View>
          <Chevron open={open} color={muted} />
        </Pressable>
        {open && <Animated.View entering={enter.reveal} exiting={leave.fade}>{(moduleItems[module.id]?.error?<Text accessibilityRole="alert" style={s.empty}>{moduleItems[module.id].error}</Text>:
          !moduleItems[module.id]?.items?<Text style={s.empty}>Loading module items…</Text>:
          moduleItems[module.id].items.length?moduleItems[module.id].items.map(item=>item.kind==='SubHeader'?<Text key={item.id} style={[s.weekTitle,{padding:16}]}>{item.title}</Text>:
          <Pressable key={item.id} accessibilityRole="button" accessibilityLabel={`Open ${item.title}`} disabled={item.locked || opening!==null} style={({pressed})=>[s.materialRow,pressed&&s.pressed,opening===`${module.id}:${item.id}`&&{opacity:.5}]} onPress={()=>openContent(module,item)}>
            <Icon name={item.locked?'lock':item.kind==='File'?'file-text':item.kind==='Page'?'book-open':'external-link'}/>
            <View style={{flex:1}}><Text style={s.materialTitle}>{item.title}</Text><Text style={s.hint}>{item.locked?'Locked in Canvas':item.kind}</Text></View><Icon name="chevron-right" size={15}/>
          </Pressable>):<Text style={s.empty}>No published items in this module.</Text>)}</Animated.View>}
      </Animated.View>;
    })}
      {!!contentError&&<Text accessibilityRole="alert" style={s.empty}>{contentError}</Text>}
      {opening!==null&&<Animated.Text entering={enter.fade} style={s.empty}>Opening course content…</Animated.Text>}
      {fileError?<Text accessibilityRole="alert" style={s.empty}>{fileError}</Text>:!fileList?<Text style={s.empty}>Loading course files…</Text>:
        fileList.available?fileList.files.map(file=><PressableScale scaleTo={0.98} key={`file-${file.id}`} accessibilityRole="button" accessibilityLabel={`Open ${file.title}`} disabled={opening!==null} style={({pressed})=>[s.card,s.materialRow,pressed&&s.pressed,opening===`file:${file.id}`&&{opacity:.5}]} onPress={()=>openContent(null,file)}>
          <Icon name="file-text"/><Text style={[s.materialTitle,{flex:1}]}>{file.title}</Text><Icon name="chevron-right" size={15}/>
        </PressableScale>):<Text style={s.empty}>Canvas restricts the file list. Accessible module items remain available above.</Text>}
      {fileList?.available&&!fileList.files.length&&!D.modules.some(m=>m.course===course.id)&&<Text style={s.empty}>No published materials available.</Text>}
    </View>}

    {view === 'schedule' && <>
      {gradeLoading&&<Text style={s.empty}>Loading Canvas scores…</Text>}
      {!!gradeError&&<Text accessibilityRole="alert" style={s.empty}>{gradeError}</Text>}
      <View style={s.filterRow}>{[['upcoming', 'Upcoming'], ['done', 'Past'], ['all', 'All']].map(([id, title]) =>
        <PressableScale accessibilityRole="button" accessibilityLabel={`Schedule ${title}`} accessibilityState={{ selected: scheduleFilter === id }} key={id}
          style={[s.filter, s.colorTransition, scheduleFilter === id && s.filterActive]} onPress={() => { if (scheduleFilter !== id) haptic.select(); setScheduleFilter(id); }}><Text style={[s.filterText, scheduleFilter === id && { fontWeight: '600' }]}>{title}</Text></PressableScale>)}</View>
      <Animated.View key={scheduleFilter} entering={enter.fade} style={s.card}>{course.assignments_available===false?<Text style={s.empty}>Assignment access unavailable in Canvas.</Text>:schedule.length ? schedule.map(event => <View key={event.id} style={s.scheduleRow}>
        <Icon name={done(event) ? 'check-circle' : event.status === 'missing' ? 'alert-circle' : 'circle'} color={event.status === 'missing' ? '#B88265' : done(event) ? green : '#A5AE9A'} size={18} />
        <View style={{ flex: 1 }}><Text style={s.materialTitle}>{event.title}</Text><View style={s.eventMeta}>
          <Text style={s.eventType}>Assignment</Text><Text style={s.hint}>{event.due?`${date(event.due)} ${event.dueTime || ''}`:'No due date'}</Text>
        </View><Text style={[s.hint, event.status === 'missing' && { color: '#B88265' }]}>{statusText(event)}</Text></View>
        <View style={{ alignItems: 'flex-end' }}><Text style={s.score}>{event.score === null ? '—' : `${event.score}/${event.possible}`}</Text>
          {event.score === null && <Text style={s.hint}>{event.possible==null?'Points not provided':`${event.possible} pts`}</Text>}
        </View>
      </View>) : <Text style={s.empty}>No items here.</Text>}</Animated.View>
    </>}

  </ScreenTransition>;
}

const s = StyleSheet.create({
  gradeCard: { backgroundColor: 'white', borderWidth: 1, borderColor: line, borderRadius: 15, overflow: 'hidden' },
  gradeHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: 18, backgroundColor: '#EDF2E5' },
  label: { fontSize: 13, fontWeight: '500', color: ink }, hint: { fontSize: 10, lineHeight: 17, color: muted, marginTop: 3 }, total: { fontSize: 30, fontWeight: '600', letterSpacing: -1, color: green },
  tableHeader: { flexDirection: 'row', paddingHorizontal: 17, paddingTop: 13, paddingBottom: 6 }, columnLabel: { fontSize: 10, color: '#96A087' },
  gradeRow: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 17, paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: '#F0F2EA' }, category: { fontSize: 12, color: ink }, value: { fontSize: 12, color: green, fontWeight: '500' },
  menu: { backgroundColor: 'transparent', marginTop: 10 },
  menuRow: { minHeight: 59, paddingHorizontal: 18, flexDirection: 'row', gap: 13, alignItems: 'center' },
  menuSeparator: { borderTopWidth: 1, borderTopColor: line },
  menuTitle: { flex: 1, fontSize: 15, color: ink },
  pageTitle: { fontSize: 23, fontWeight: '600', lineHeight: 30, color: ink, marginTop: 2, marginBottom: 18 },
  card: { backgroundColor: 'white', borderWidth: 1, borderColor: line, borderRadius: 12, overflow: 'hidden' }, weeks: { gap: 10 }, weekHeader: { padding: 16, flexDirection: 'row', gap: 10, alignItems: 'center' }, weekTitle: { fontSize: 15, color: ink, fontWeight: '500' }, weekDates: { fontSize: 11, color: muted, marginTop: 4 },
  materialRow: { padding: 15, flexDirection: 'row', gap: 11, alignItems: 'center', borderTopWidth: 1, borderTopColor: '#EEF1E7', backgroundColor: '#FBFCF8' }, materialTitle: { fontSize: 12, lineHeight: 20, color: ink }, pressed: { backgroundColor: '#ECEEE9' },
  empty: { padding: 22, fontSize: 12, color: muted, textAlign: 'center' },
  colorTransition: { transitionProperty: 'backgroundColor', transitionDuration: 180, transitionTimingFunction: 'ease-out' },
  filterRow: { flexDirection: 'row', gap: 8, marginBottom: 13 }, filter: { paddingHorizontal: 13, minHeight: 38, justifyContent: 'center', borderRadius: 8, backgroundColor: '#EEF0E8' }, filterActive: { backgroundColor: '#E4ECD8' }, filterText: { fontSize: 11, color: green },
  scheduleRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 12, padding: 17, borderBottomWidth: 1, borderBottomColor: '#EEF1E7' }, eventMeta: { flexDirection: 'row', alignItems: 'center', gap: 7, flexWrap: 'wrap', marginTop: 3 }, eventType: { fontSize: 9, color: '#7B8E68', backgroundColor: '#EEF2E6', paddingHorizontal: 5, paddingVertical: 3, borderRadius: 4 }, score: { fontSize: 12, color: green, fontWeight: '500', lineHeight: 20 },
  pdfCard: { borderWidth: 1, borderColor: line, borderRadius: 12, backgroundColor: 'white', overflow: 'hidden' }, pdfHeader: { flexDirection: 'row', alignItems: 'center', gap: 9, paddingLeft: 14, paddingRight: 5, borderBottomWidth: 1, borderBottomColor: line }, filename: { fontSize: 11, color: ink }, iconButton: { width: 42, height: 44, justifyContent: 'center', alignItems: 'center' }, pageLabel: { textAlign: 'center', fontSize: 10, color: muted, padding: 12 },
  pdfScreen: { flex: 1, backgroundColor: '#E9EDE3' }, viewerClose: { width: 48, height: 48, justifyContent: 'center', alignItems: 'center' }, viewerHeader: { minHeight: 54, paddingTop: 3, flexDirection: 'row', alignItems: 'center', borderBottomWidth: 1, borderBottomColor: line, backgroundColor: '#FAFCF6', paddingHorizontal: 6 }, viewerFooter: { textAlign: 'center', fontSize: 11, color: muted, paddingVertical: 12 }
});
