// Shared motion primitives. Everything here keeps animation on the UI thread
// (Reanimated) and degrades with the system Reduce Motion setting.
import React, { useEffect, useRef, useState } from 'react';
import { Modal, Platform, Pressable, StyleSheet, View } from 'react-native';
import Animated, {
  Easing, FadeIn, FadeInDown, FadeInLeft, FadeInRight, FadeOut, Keyframe, ReduceMotion, useAnimatedStyle, useReducedMotion,
  useSharedValue, withRepeat, withSpring, withTiming, cancelAnimation,
} from 'react-native-reanimated';
import { scheduleOnRN } from 'react-native-worklets';
import * as Haptics from 'expo-haptics';
import Feather from '@expo/vector-icons/Feather';

export { Animated };

// Curves: strong ease-out for UI, ease-in-out for on-screen movement, iOS sheet curve.
export const EASE_OUT = Easing.bezier(0.23, 1, 0.32, 1);
export const EASE_IN_OUT = Easing.bezier(0.77, 0, 0.175, 1);
export const EASE_SHEET = Easing.bezier(0.32, 0.72, 0, 1);
// Default settle with no overshoot, for indicators that follow a tap.
const SETTLE = { duration: 380, dampingRatio: 1, reduceMotion: ReduceMotion.System };

// Haptics are silent on web and on many Android devices; every call is paired
// with a visual change, never the only feedback.
const native = Platform.OS === 'ios' || Platform.OS === 'android';
const safe = run => { if (native) run().catch(() => {}); };
export const haptic = {
  select: () => safe(() => Haptics.selectionAsync()),
  light: () => safe(() => Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)),
  success: () => safe(() => Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success)),
  error: () => safe(() => Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error)),
};

const AnimatedPressable = Animated.createAnimatedComponent(Pressable);

/**
 * Press-scale driven by any Pressable's onPressIn/onPressOut, for when the
 * element that shrinks is not the one being touched (e.g. a card whose text
 * area is the button). Returns an animated style plus the two handlers.
 */
export function usePressScale(scaleTo = 0.97) {
  const scale = useSharedValue(1);
  const style = useAnimatedStyle(() => ({ transform: [{ scale: scale.get() }] }));
  return {
    style,
    onPressIn: () => scale.set(withTiming(scaleTo, { duration: 110, easing: EASE_OUT, reduceMotion: ReduceMotion.System })),
    onPressOut: () => scale.set(withTiming(1, { duration: 160, easing: EASE_OUT, reduceMotion: ReduceMotion.System })),
  };
}

/**
 * Pressable that shrinks slightly on press-in (feedback before the tap
 * completes) and settles back on release. Accepts the same props as Pressable,
 * including a style function receiving { pressed }.
 */
export function PressableScale({ style, scaleTo = 0.97, onPressIn, onPressOut, disabled, children, ...props }) {
  const scale = useSharedValue(1);
  const [pressed, setPressed] = useState(false);
  const animated = useAnimatedStyle(() => ({ transform: [{ scale: scale.get() }] }));
  const resolved = typeof style === 'function' ? style({ pressed }) : style;
  return <AnimatedPressable {...props} disabled={disabled}
    pressRetentionOffset={{ top: 12, bottom: 12, left: 12, right: 12 }}
    onPressIn={event => {
      scale.set(withTiming(scaleTo, { duration: 110, easing: EASE_OUT, reduceMotion: ReduceMotion.System }));
      if (typeof style === 'function') setPressed(true);
      onPressIn?.(event);
    }}
    onPressOut={event => {
      scale.set(withTiming(1, { duration: 160, easing: EASE_OUT, reduceMotion: ReduceMotion.System }));
      if (typeof style === 'function') setPressed(false);
      onPressOut?.(event);
    }}
    style={[resolved, animated]}>
    {typeof children === 'function' ? children({ pressed }) : children}
  </AnimatedPressable>;
}

/** Feather chevron that rotates between collapsed (down) and expanded (up). */
export function Chevron({ open, size = 17, color }) {
  const turn = useSharedValue(open ? 180 : 0);
  useEffect(() => {
    turn.set(withTiming(open ? 180 : 0, { duration: 200, easing: EASE_IN_OUT, reduceMotion: ReduceMotion.System }));
  }, [open, turn]);
  const animated = useAnimatedStyle(() => ({ transform: [{ rotate: `${turn.get()}deg` }] }));
  return <Animated.View style={animated}><Feather name="chevron-down" size={size} color={color} /></Animated.View>;
}

/** Icon that spins with constant (linear) motion while `spinning` is true. */
export function SpinIcon({ name = 'refresh-cw', spinning, size = 16, color }) {
  const turn = useSharedValue(0);
  useEffect(() => {
    if (spinning) {
      turn.set(0);
      turn.set(withRepeat(withTiming(360, { duration: 900, easing: Easing.linear, reduceMotion: ReduceMotion.System }), -1, false));
    } else {
      cancelAnimation(turn);
      turn.set(withTiming(0, { duration: 0 }));
    }
    return () => cancelAnimation(turn);
  }, [spinning, turn]);
  const animated = useAnimatedStyle(() => ({ transform: [{ rotate: `${turn.get()}deg` }] }));
  return <Animated.View style={animated}><Feather name={name} size={size} color={color} /></Animated.View>;
}

/** Measures a row so a SegmentIndicator can be positioned inside it. */
export function useRowWidth() {
  const [width, setWidth] = useState(0);
  return [width, event => {
    const next = event.nativeEvent.layout.width;
    setWidth(current => Math.abs(current - next) < 0.5 ? current : next);
  }];
}

/**
 * Absolutely positioned highlight that glides to the selected segment of an
 * evenly divided row (tab bar pill, calendar day, segmented underline).
 * It is out of flow and childless, so moving it never re-lays-out siblings.
 */
export function SegmentIndicator({ index, count, rowWidth, padding = 0, gap = 0, style }) {
  const segment = count > 0 ? (rowWidth - padding * 2 - gap * (count - 1)) / count : 0;
  const target = padding + Math.max(index, 0) * (segment + gap);
  const x = useSharedValue(target);
  const placed = useRef(false);
  useEffect(() => {
    if (!rowWidth) return;
    if (!placed.current) { x.set(target); placed.current = true; return; }
    x.set(withSpring(target, SETTLE));
  }, [target, rowWidth, x]);
  const animated = useAnimatedStyle(() => ({ transform: [{ translateX: x.get() }] }));
  if (!rowWidth || index < 0) return null;
  return <Animated.View pointerEvents="none" style={[{ position: 'absolute', left: 0, width: segment }, style, animated]} />;
}

// Entering presets. Keyframes are explicit so the motion is the same on every platform.
const rise = (distance, duration) => new Keyframe({
  0: { opacity: 0, transform: [{ translateY: distance }] },
  100: { opacity: 1, transform: [{ translateY: 0 }], easing: EASE_OUT },
}).duration(duration);
const slide = (distance, duration) => new Keyframe({
  0: { opacity: 0, transform: [{ translateX: distance }] },
  100: { opacity: 1, transform: [{ translateX: 0 }], easing: EASE_OUT },
}).duration(duration);

const nativeEnter = {
  /** Drilling into a deeper screen, like an iOS push. */
  push: slide(28, 280),
  /** Returning to a shallower screen. */
  pop: slide(-28, 280),
  /** New content appearing below its trigger (expanded rows, results). */
  reveal: rise(-6, 200),
  /** A result card or toast arriving. */
  rise: rise(10, 260),
  /** Week paging in the calendar. */
  next: slide(20, 220),
  previous: slide(-20, 220),
  /** Small marks that pop in (check marks, radio dots). */
  pop_in: new Keyframe({
    0: { opacity: 0, transform: [{ scale: 0.6 }] },
    100: { opacity: 1, transform: [{ scale: 1 }], easing: EASE_OUT },
  }).duration(150),
};
// Reanimated's web runtime pins elements that used a custom Keyframe to
// position: absolute once the animation is cleaned up, which collapses their
// parent. On web, use the built-in presets, which skip that path.
const webEnter = {
  push: FadeInRight.duration(280).easing(EASE_OUT),
  pop: FadeInLeft.duration(280).easing(EASE_OUT),
  reveal: FadeIn.duration(200).easing(EASE_OUT),
  rise: FadeInDown.duration(260).easing(EASE_OUT),
  next: FadeInRight.duration(220).easing(EASE_OUT),
  previous: FadeInLeft.duration(220).easing(EASE_OUT),
  pop_in: FadeIn.duration(150).easing(EASE_OUT),
};
export const enter = {
  /** Peer change (tab, segment): a quick crossfade, never a slide. */
  fade: FadeIn.duration(180).reduceMotion(ReduceMotion.Never),
  ...(Platform.OS === 'web' ? webEnter : nativeEnter),
};
export const leave = { fade: FadeOut.duration(140) };

/**
 * Wraps a screen so it animates in when its `screenKey` changes.
 * `kind` is 'fade' for peer changes, 'push' / 'pop' for hierarchy changes.
 * With Reduce Motion on, every change becomes a plain fade.
 */
export function ScreenTransition({ screenKey, kind = 'fade', skipInitial = false, children, style }) {
  const reduced = useReducedMotion();
  const first = useRef(true);
  const skip = skipInitial && first.current;
  useEffect(() => { first.current = false; }, []);
  const entering = skip ? undefined : reduced || kind === 'fade' ? enter.fade : enter[kind];
  return <Animated.View key={screenKey} entering={entering} style={style}>{children}</Animated.View>;
}

/**
 * Bottom sheet with an iOS-style presentation: the dim layer fades while the
 * sheet slides up on the sheet curve. Content stays rendered while it closes.
 */
export function BottomSheet({ visible, onClose, children, sheetStyle, overlayColor = '#18372866' }) {
  const [presented, setPresented] = useState(visible);
  const lastChildren = useRef(children);
  if (visible) lastChildren.current = children;
  const progress = useSharedValue(0);
  useEffect(() => {
    if (visible) setPresented(true);
    progress.set(withTiming(visible ? 1 : 0, { duration: visible ? 340 : 240, easing: EASE_SHEET, reduceMotion: ReduceMotion.System }, finished => {
      'worklet';
      if (finished && !visible) scheduleOnRN(setPresented, false);
    }));
  }, [visible, progress]);
  const dim = useAnimatedStyle(() => ({ opacity: progress.get() }));
  const sheet = useAnimatedStyle(() => ({ transform: [{ translateY: `${(1 - progress.get()) * 100}%` }] }));
  return <Modal visible={presented} transparent animationType="none" onRequestClose={onClose} statusBarTranslucent>
    <View style={motion.overlay}>
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFillObject, { backgroundColor: overlayColor }, dim]} />
      <Pressable accessibilityRole="button" accessibilityLabel="Dismiss" onPress={onClose} style={StyleSheet.absoluteFillObject} />
      <Animated.View style={[sheetStyle, sheet]}>{visible ? children : lastChildren.current}</Animated.View>
    </View>
  </Modal>;
}

const motion = StyleSheet.create({
  overlay: { flex: 1, justifyContent: 'flex-end', alignItems: 'center' },
});
