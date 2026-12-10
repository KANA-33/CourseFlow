import React, { useEffect, useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import Animated, { ReduceMotion, useAnimatedStyle, useSharedValue, withTiming } from 'react-native-reanimated';
import { scheduleOnRN } from 'react-native-worklets';
import { EASE_SHEET, PressableScale, enter, haptic } from './motion';
import { SafeAreaProvider, SafeAreaView, initialWindowMetrics } from 'react-native-safe-area-context';
import Feather from '@expo/vector-icons/Feather';

export default function CoursePicker({ visible, courses, semester, selectedId, onSelect, onClose }) {
  const [presented, setPresented] = useState(visible);
  const progress = useSharedValue(0);
  const { width } = useWindowDimensions();
  const drawerWidth = Math.min(320, width * .84);
  useEffect(() => {
    if (visible) setPresented(true);
    progress.set(withTiming(visible ? 1 : 0, { duration: visible ? 320 : 220, easing: EASE_SHEET, reduceMotion: ReduceMotion.System }, finished => {
      'worklet';
      if (finished && !visible) scheduleOnRN(setPresented, false);
    }));
  }, [visible, progress]);
  const dim = useAnimatedStyle(() => ({ opacity: progress.get() * .28 }));
  const slide = useAnimatedStyle(() => ({ transform: [{ translateX: (progress.get() - 1) * drawerWidth }] }));

  return <Modal visible={presented} transparent animationType="none" onRequestClose={onClose} statusBarTranslucent>
    <SafeAreaProvider initialMetrics={initialWindowMetrics}>
      <View style={s.overlay}>
        <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFillObject, { backgroundColor: '#152B20' }, dim]} />
        <Pressable accessibilityRole="button" accessibilityLabel="Dismiss course menu" onPress={onClose} style={StyleSheet.absoluteFillObject} />
        <Animated.View style={[s.drawer, { width: drawerWidth }, slide]}>
          <SafeAreaView style={s.safe} edges={['top', 'bottom', 'left']}>
            <View style={s.header}><View style={{ flex: 1 }}><Text accessibilityRole="header" style={s.title}>Courses</Text><Text style={s.semester}>{semester}</Text></View>
              <PressableScale scaleTo={0.88} accessibilityRole="button" accessibilityLabel="Close course menu" onPress={onClose} hitSlop={6} style={s.close}><Feather name="x" size={22} color="#315F48" /></PressableScale>
            </View>
            <ScrollView contentContainerStyle={s.list}>
              {courses.map(course => <PressableScale scaleTo={0.98} accessibilityRole="button" accessibilityLabel={`Select ${course.code} ${course.short}`}
                accessibilityState={{ selected: selectedId === course.id }} key={course.id} onPress={() => { if (selectedId !== course.id) haptic.select(); onSelect(course.id); }}
                style={({ pressed }) => [s.course, selectedId === course.id && s.selected, pressed && s.pressed]}>
                <Feather name="book-open" size={23} color={selectedId === course.id ? '#315F48' : '#96A18A'} />
                <View style={{ flex: 1 }}><Text style={s.code}>{course.code}</Text><Text style={s.name}>{course.short}</Text></View>
                {selectedId === course.id && <Animated.View entering={enter.pop_in}><Feather name="check" size={18} color="#315F48" /></Animated.View>}
              </PressableScale>)}
            </ScrollView>
          </SafeAreaView>
        </Animated.View>
      </View>
    </SafeAreaProvider>
  </Modal>;
}
const s = StyleSheet.create({
  overlay: { flex: 1 }, drawer: { height: '100%', backgroundColor: '#F6F7F2', borderTopRightRadius: 20, borderBottomRightRadius: 20, overflow: 'hidden' }, safe: { flex: 1 },
  header: { flexDirection: 'row', alignItems: 'center', padding: 22, paddingRight: 12, paddingTop: 18, borderBottomWidth: 1, borderBottomColor: '#E5E9DF' },
  title: { fontSize: 23, fontWeight: '600', letterSpacing: -.5, color: '#253C31' }, semester: { fontSize: 11, lineHeight: 18, marginTop: 4, color: '#7C8677' },
  close: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' }, list: { padding: 14, gap: 9 },
  course: { minHeight: 78, flexDirection: 'row', alignItems: 'center', gap: 13, padding: 14, borderRadius: 12 }, selected: { backgroundColor: '#E9EFDF' }, pressed: { backgroundColor: '#E3E7DC' },
  code: { fontSize: 18, lineHeight: 25, fontWeight: '600', color: '#253C31' }, name: { fontSize: 13, lineHeight: 20, marginTop: 2, color: '#7C8677' },
});
