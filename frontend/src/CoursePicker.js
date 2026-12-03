import React, { useEffect, useRef, useState } from 'react';
import { Animated, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView, initialWindowMetrics } from 'react-native-safe-area-context';
import Feather from '@expo/vector-icons/Feather';

export default function CoursePicker({ visible, courses, semester, selectedId, onSelect, onClose }) {
  const [presented, setPresented] = useState(visible);
  const progress = useRef(new Animated.Value(0)).current;
  const { width } = useWindowDimensions();
  const drawerWidth = Math.min(320, width * .84);
  useEffect(() => {
    if (visible) setPresented(true);
    const animation = Animated.timing(progress, {
      toValue: visible ? 1 : 0,
      duration: visible ? 220 : 170,
      useNativeDriver: Platform.OS !== 'web',
    });
    animation.start(({ finished }) => { if (finished && !visible) setPresented(false); });
    return () => animation.stop();
  }, [visible, progress]);

  return <Modal visible={presented} transparent animationType="none" onRequestClose={onClose} statusBarTranslucent>
    <SafeAreaProvider initialMetrics={initialWindowMetrics}>
      <View style={s.overlay}>
        <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFillObject, { backgroundColor: '#152B20', opacity: progress.interpolate({ inputRange: [0, 1], outputRange: [0, .28] }) }]} />
        <Pressable accessibilityRole="button" accessibilityLabel="Dismiss course menu" onPress={onClose} style={StyleSheet.absoluteFillObject} />
        <Animated.View style={[s.drawer, { width: drawerWidth, transform: [{ translateX: progress.interpolate({ inputRange: [0, 1], outputRange: [-drawerWidth, 0] }) }] }]}>
          <SafeAreaView style={s.safe} edges={['top', 'bottom', 'left']}>
            <View style={s.header}><View style={{ flex: 1 }}><Text accessibilityRole="header" style={s.title}>Courses</Text><Text style={s.semester}>{semester}</Text></View>
              <Pressable accessibilityRole="button" accessibilityLabel="Close course menu" onPress={onClose} hitSlop={6} style={s.close}><Feather name="x" size={22} color="#315F48" /></Pressable>
            </View>
            <ScrollView contentContainerStyle={s.list}>
              {courses.map(course => <Pressable accessibilityRole="button" accessibilityLabel={`Select ${course.code} ${course.short}`}
                accessibilityState={{ selected: selectedId === course.id }} key={course.id} onPress={() => onSelect(course.id)}
                style={({ pressed }) => [s.course, selectedId === course.id && s.selected, pressed && s.pressed]}>
                <Feather name="book-open" size={23} color={selectedId === course.id ? '#315F48' : '#96A18A'} />
                <View style={{ flex: 1 }}><Text style={s.code}>{course.code}</Text><Text style={s.name}>{course.short}</Text></View>
                {selectedId === course.id && <Feather name="check" size={18} color="#315F48" />}
              </Pressable>)}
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
