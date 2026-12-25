import React, { useMemo, useRef } from 'react';
import { PanResponder, StyleSheet, Text, View } from 'react-native';
import Animated, {
  useAnimatedStyle,
  useSharedValue,
  withSpring,
} from 'react-native-reanimated';
import { haptics } from '../../utils/haptics';

const TRIGGER_THRESHOLD = 72;
const MAX_DRAG = 104;

interface SwipeableRowProps {
  children: React.ReactNode;
  onSwipeRight?: () => void;
  rightLabel?: string;
  rightColor?: string;
  rightIcon?: React.ReactNode;
  onSwipeLeft?: () => void;
  leftLabel?: string;
  leftColor?: string;
  leftIcon?: React.ReactNode;
  disabled?: boolean;
  className?: string;
}

/**
 * Zero-dependency swipe gesture wrapper using PanResponder + Reanimated.
 * Yields vertical scrolling cleanly so ScrollView feels natural.
 */
export function SwipeableRow({
  children,
  onSwipeRight,
  rightLabel = 'Read',
  rightColor = '#10b981',
  rightIcon,
  onSwipeLeft,
  leftLabel = 'Remove',
  leftColor = '#e11d48',
  leftIcon,
  disabled = false,
  className = '',
}: SwipeableRowProps) {
  const translateX = useSharedValue(0);
  const crossedRef = useRef(false);

  const canSwipeRight = Boolean(onSwipeRight) && !disabled;
  const canSwipeLeft = Boolean(onSwipeLeft) && !disabled;

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onMoveShouldSetPanResponder: (_, gs) => {
          if (!canSwipeRight && !canSwipeLeft) return false;
          const isHorizontal =
            Math.abs(gs.dx) > 12 && Math.abs(gs.dx) > Math.abs(gs.dy) * 1.5;
          if (!isHorizontal) return false;
          if (gs.dx > 0 && !canSwipeRight) return false;
          if (gs.dx < 0 && !canSwipeLeft) return false;
          return true;
        },
        onPanResponderMove: (_, gs) => {
          let next = gs.dx;
          if (next > 0 && !canSwipeRight) next = 0;
          if (next < 0 && !canSwipeLeft) next = 0;
          next = Math.max(-MAX_DRAG, Math.min(MAX_DRAG, next));
          translateX.value = next;

          const crossed = Math.abs(next) >= TRIGGER_THRESHOLD;
          if (crossed && !crossedRef.current) {
            crossedRef.current = true;
            haptics.selection();
          } else if (!crossed && crossedRef.current) {
            crossedRef.current = false;
          }
        },
        onPanResponderRelease: (_, gs) => {
          const dx = gs.dx;
          crossedRef.current = false;
          translateX.value = withSpring(0, { damping: 18, stiffness: 260 });

          if (dx >= TRIGGER_THRESHOLD && canSwipeRight && onSwipeRight) {
            haptics.success();
            onSwipeRight();
          } else if (dx <= -TRIGGER_THRESHOLD && canSwipeLeft && onSwipeLeft) {
            haptics.warning();
            onSwipeLeft();
          }
        },
        onPanResponderTerminate: () => {
          crossedRef.current = false;
          translateX.value = withSpring(0, { damping: 18, stiffness: 260 });
        },
      }),
    [canSwipeLeft, canSwipeRight, onSwipeLeft, onSwipeRight, translateX],
  );

  const rowStyle = useAnimatedStyle(() => ({
    transform: [{ translateX: translateX.value }],
  }));

  const rightBgStyle = useAnimatedStyle(() => ({
    opacity: translateX.value > 8 ? Math.min(1, translateX.value / TRIGGER_THRESHOLD) : 0,
  }));

  const leftBgStyle = useAnimatedStyle(() => ({
    opacity: translateX.value < -8 ? Math.min(1, Math.abs(translateX.value) / TRIGGER_THRESHOLD) : 0,
  }));

  if (!canSwipeRight && !canSwipeLeft) {
    return <View className={className}>{children}</View>;
  }

  return (
    <View className={`relative overflow-hidden rounded-2xl ${className}`}>
      {canSwipeRight ? (
        <Animated.View
          style={[styles.bg, styles.bgLeft, { backgroundColor: rightColor }, rightBgStyle]}
        >
          <View className="flex-row items-center gap-1.5 px-4">
            {rightIcon}
            <Text className="text-xs font-extrabold text-white">{rightLabel}</Text>
          </View>
        </Animated.View>
      ) : null}

      {canSwipeLeft ? (
        <Animated.View
          style={[styles.bg, styles.bgRight, { backgroundColor: leftColor }, leftBgStyle]}
        >
          <View className="flex-row items-center gap-1.5 px-4">
            <Text className="text-xs font-extrabold text-white">{leftLabel}</Text>
            {leftIcon}
          </View>
        </Animated.View>
      ) : null}

      <Animated.View style={rowStyle} {...panResponder.panHandlers}>
        {children}
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  bg: {
    ...StyleSheet.absoluteFillObject,
    justifyContent: 'center',
    borderRadius: 16,
  },
  bgLeft: {
    alignItems: 'flex-start',
  },
  bgRight: {
    alignItems: 'flex-end',
  },
});
