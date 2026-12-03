import React, { useRef, useState } from 'react';
import { Image, Modal, Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView, initialWindowMetrics } from 'react-native-safe-area-context';
import Feather from '@expo/vector-icons/Feather';
import { DATA as D } from './data';
import { courseGrades } from './model.mjs';
import { syllabusPages } from './courseAssets';

const green = '#315F48', ink = '#253C31', muted = '#7C8677', line = '#E5E9DF';
const fmt = n => n === null ? '—' : `${Number(n.toFixed(1))}%`;
const date = d => new Date(d + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
const Icon = ({ name, size = 17, color = green }) => <Feather name={name} size={size} color={color} />;
const done = e => ['graded', 'submitted'].includes(e.status);

export default function CourseDetail({ course, onMaterial, section, onSection, focusWeeks, onFocusWeek }) {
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
  const [scheduleFilter, setScheduleFilter] = useState('upcoming');
  const [pdfOpen, setPdfOpen] = useState(false);
  const [zoom, setZoom] = useState(1);
  const { width, height } = useWindowDimensions();
  const events = D.schedule.filter(e => e.course === course.id);
  const grades = courseGrades(course.grading, events);
  const weeks = D.weeks.filter(w => w.course === course.id).sort((a, b) => a.number - b.number);
  const schedule = events.filter(e => scheduleFilter === 'all' || (scheduleFilter === 'done' ? done(e) : !done(e)))
    .sort((a, b) => scheduleFilter === 'done' ? b.due.localeCompare(a.due) : a.due.localeCompare(b.due));
  const page = syllabusPages[course.id];
  const ratio = 612 / 792;
  const docWidth = Math.max(240, Math.min(width, 900) - 28) * zoom;
  const statusText = e => ({ graded: 'Graded', submitted: 'Submitted', upcoming: 'Not completed', missing: 'Missing' })[e.status];

  return <>
    {view === 'overview' && <>
    <View style={s.gradeCard}>
      <View style={s.gradeHeader}><View><Text style={s.label}>Current total</Text><Text style={s.hint}>Graded work only</Text></View><Text style={s.total}>{fmt(grades.total)}</Text></View>
      <View style={s.tableHeader}><Text style={[s.columnLabel, { flex: 1.6 }]}>Category</Text><Text style={[s.columnLabel, { flex: .7, textAlign: 'right' }]}>Weight</Text><Text style={[s.columnLabel, { flex: 1, textAlign: 'right' }]}>Score</Text></View>
      {grades.categories.map((g, index) => <View key={g.id} style={[s.gradeRow, index === grades.categories.length - 1 && { borderBottomWidth: 0 }]}>
        <Text style={[s.category, { flex: 1.6 }]}>{g.name}</Text><Text style={[s.value, { flex: .7, textAlign: 'right' }]}>{g.weight}%</Text>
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

    {view === 'syllabus' && (course.syllabus && page ? <View style={s.pdfCard}>
      <View style={s.pdfHeader}><Icon name="file-text" /><Text style={[s.filename, { flex: 1 }]}>{course.syllabus.name}</Text>
        <Pressable accessibilityRole="button" accessibilityLabel="Expand syllabus PDF" style={s.iconButton} onPress={() => { setZoom(1); setPdfOpen(true); }}><Icon name="maximize-2" /></Pressable>
      </View>
      <Pressable accessibilityRole="button" accessibilityLabel="View syllabus PDF full screen" onPress={() => { setZoom(1); setPdfOpen(true); }}>
        <Image source={page} accessibilityLabel={`${course.code} syllabus PDF, page 1`} style={{ width: '100%', aspectRatio: ratio }} resizeMode="contain" />
      </Pressable><Text style={s.pageLabel}>PDF · 1 page · Sample</Text>
    </View> : <View style={s.card}><Text style={s.empty}>No syllabus available.</Text></View>)}

    {view === 'materials' && <View style={s.weeks} onLayout={e => { if (focusWeeks?.length) locateWeek('list', e.nativeEvent.layout.y); }}>{weeks.map(week => {
      const open = expandedWeeks.includes(week.id);
      const files = D.materials.filter(m => m.week === week.id).sort((a, b) => a.date.localeCompare(b.date));
      return <View style={s.card} key={week.id} onLayout={e => { if (week.id === focusWeeks?.[0]) locateWeek('week', e.nativeEvent.layout.y); }}>
        <Pressable accessibilityRole="button" accessibilityLabel={`Week ${week.number}`} accessibilityState={{ expanded: open }}
          onPress={() => setExpandedWeeks(ws => open ? ws.filter(id => id !== week.id) : [...ws, week.id])}
          style={({ pressed }) => [s.weekHeader, pressed && s.pressed]}>
          <View style={{ flex: 1 }}><Text style={s.weekTitle}>Week {week.number}</Text><Text style={s.weekDates}>{date(week.start)} – {date(week.end)}</Text></View>
          <Icon name={open ? 'chevron-up' : 'chevron-down'} color={muted} />
        </Pressable>
        {open && (files.length ? files.map(file => <Pressable accessibilityRole="button" accessibilityLabel={`Open ${file.title}`} key={file.id}
          onPress={() => onMaterial(file)} style={({ pressed }) => [s.materialRow, pressed && s.pressed]}>
          <Icon name={file.kind === 'Slides' ? 'monitor' : 'file-text'} color="#8A997C" />
          <View style={{ flex: 1 }}><Text style={s.materialTitle}>{file.title}</Text><Text style={s.hint}>{file.kind} · {date(file.date)}</Text></View><Icon name="chevron-right" size={15} color={muted} />
        </Pressable>) : <Text style={s.empty}>No materials posted.</Text>)}
      </View>;
    })}</View>}

    {view === 'schedule' && <>
      <View style={s.filterRow}>{[['upcoming', 'To do'], ['done', 'Done'], ['all', 'All']].map(([id, title]) =>
        <Pressable accessibilityRole="button" accessibilityLabel={`Schedule ${title}`} accessibilityState={{ selected: scheduleFilter === id }} key={id}
          style={[s.filter, scheduleFilter === id && s.filterActive]} onPress={() => setScheduleFilter(id)}><Text style={s.filterText}>{title}</Text></Pressable>)}</View>
      <View style={s.card}>{schedule.length ? schedule.map(event => <View key={event.id} style={s.scheduleRow}>
        <Icon name={done(event) ? 'check-circle' : event.status === 'missing' ? 'alert-circle' : 'circle'} color={event.status === 'missing' ? '#B88265' : done(event) ? green : '#A5AE9A'} size={18} />
        <View style={{ flex: 1 }}><Text style={s.materialTitle}>{event.title}</Text><View style={s.eventMeta}>
          <Text style={s.eventType}>{course.grading.find(g => g.id === event.category)?.name}</Text><Text style={s.hint}>{date(event.due)}</Text>
        </View><Text style={[s.hint, event.status === 'missing' && { color: '#B88265' }]}>{statusText(event)}</Text></View>
        <View style={{ alignItems: 'flex-end' }}><Text style={s.score}>{event.score === null ? '—' : `${event.score}/${event.possible}`}</Text>
          {event.score === null && <Text style={s.hint}>{done(event) ? 'Not graded' : `${event.possible} pts`}</Text>}
        </View>
      </View>) : <Text style={s.empty}>No items here.</Text>}</View>
    </>}

    <Modal visible={pdfOpen} animationType="slide" presentationStyle="fullScreen" onRequestClose={() => setPdfOpen(false)}>
      {/* Native modals need their own provider to measure the status bar / Dynamic Island. */}
      <SafeAreaProvider initialMetrics={initialWindowMetrics}>
      <SafeAreaView style={s.pdfScreen} edges={['top', 'bottom', 'left', 'right']}>
        <View style={s.viewerHeader}><Pressable accessibilityRole="button" accessibilityLabel="Close syllabus PDF" hitSlop={8} onPress={() => setPdfOpen(false)} style={s.viewerClose}><Icon name="x" size={21} /></Pressable>
          <Text style={[s.filename, { flex: 1 }]}>{course.code} · Syllabus</Text>
          <Pressable accessibilityRole="button" accessibilityLabel="Zoom out PDF" disabled={zoom === 1} onPress={() => setZoom(z => Math.max(1, z - .5))} style={s.iconButton}><Icon name="minus" /></Pressable>
          <Pressable accessibilityRole="button" accessibilityLabel="Zoom in PDF" disabled={zoom === 3} onPress={() => setZoom(z => Math.min(3, z + .5))} style={s.iconButton}><Icon name="plus" /></Pressable>
        </View>
        <ScrollView horizontal contentContainerStyle={{ minWidth: width, justifyContent: 'center' }}>
          <ScrollView style={{ width: docWidth, height: Math.max(200, height - 150) }} contentContainerStyle={{ paddingVertical: 12 }}>
            {page && <Image source={page} accessibilityLabel={`${course.code} syllabus PDF page`} style={{ width: docWidth, height: docWidth / ratio }} resizeMode="contain" />}
          </ScrollView>
        </ScrollView>
        <Text style={s.viewerFooter}>1 / 1 · {Math.round(zoom * 100)}%</Text>
      </SafeAreaView>
      </SafeAreaProvider>
    </Modal>
  </>;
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
  filterRow: { flexDirection: 'row', gap: 8, marginBottom: 13 }, filter: { paddingHorizontal: 13, minHeight: 38, justifyContent: 'center', borderRadius: 8, backgroundColor: '#EEF0E8' }, filterActive: { backgroundColor: '#E4ECD8' }, filterText: { fontSize: 11, color: green },
  scheduleRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 12, padding: 17, borderBottomWidth: 1, borderBottomColor: '#EEF1E7' }, eventMeta: { flexDirection: 'row', alignItems: 'center', gap: 7, flexWrap: 'wrap', marginTop: 3 }, eventType: { fontSize: 9, color: '#7B8E68', backgroundColor: '#EEF2E6', paddingHorizontal: 5, paddingVertical: 3, borderRadius: 4 }, score: { fontSize: 12, color: green, fontWeight: '500', lineHeight: 20 },
  pdfCard: { borderWidth: 1, borderColor: line, borderRadius: 12, backgroundColor: 'white', overflow: 'hidden' }, pdfHeader: { flexDirection: 'row', alignItems: 'center', gap: 9, paddingLeft: 14, paddingRight: 5, borderBottomWidth: 1, borderBottomColor: line }, filename: { fontSize: 11, color: ink }, iconButton: { width: 42, height: 44, justifyContent: 'center', alignItems: 'center' }, pageLabel: { textAlign: 'center', fontSize: 10, color: muted, padding: 12 },
  pdfScreen: { flex: 1, backgroundColor: '#E9EDE3' }, viewerClose: { width: 48, height: 48, justifyContent: 'center', alignItems: 'center' }, viewerHeader: { minHeight: 54, paddingTop: 3, flexDirection: 'row', alignItems: 'center', borderBottomWidth: 1, borderBottomColor: line, backgroundColor: '#FAFCF6', paddingHorizontal: 6 }, viewerFooter: { textAlign: 'center', fontSize: 11, color: muted, paddingVertical: 12 }
});
