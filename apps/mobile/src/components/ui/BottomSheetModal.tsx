import React, { useEffect, useMemo } from 'react';
import {
  Modal,
  PanResponder,
  Pressable,
  StyleSheet,
  View,
} from 'react-native';
import Animated, {
  runOnJS,
  useAnimatedStyle,
  useSharedValue,
  withSpring,
  withTiming,
} from 'react-native-reanimated';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

const DISMISS_DISTANCE = 96;
const DISMISS_VELOCITY = 0.85;

/**
 * Spring slide-up bottom sheet with translucent dim backdrop and drag-down-to-dismiss.
 * Zero extra dependencies (uses built-in Modal + PanResponder + Reanimated).
 */
export function BottomSheetModal({
  visible,
  onClose,
  children,
}: {
  visible: boolean;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const { colors, isDark } = useTheme();
  const translateY = useSharedValue(420);
  const backdropOpacity = useSharedValue(0);

  useEffect(() => {
    if (visible) {
      translateY.value = 420;
      backdropOpacity.value = withTiming(1, { duration: 220 });
      translateY.value = withSpring(0, {
        damping: 22,
        stiffness: 240,
        mass: 0.85,
      });
    } else {
      backdropOpacity.value = withTiming(0, { duration: 180 });
      translateY.value = withTiming(420, { duration: 200 });
    }
  }, [visible, backdropOpacity, translateY]);

  const closeWithAnimation = () => {
    haptics.selection();
    backdropOpacity.value = withTiming(0, { duration: 180 });
    translateY.value = withTiming(420, { duration: 200 }, (finished) => {
      if (finished) runOnJS(onClose)();
    });
  };

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onMoveShouldSetPanResponder: (_, gs) =>
          gs.dy > 8 && Math.abs(gs.dy) > Math.abs(gs.dx) * 1.2,
        onPanResponderMove: (_, gs) => {
          translateY.value = Math.max(0, gs.dy);
          backdropOpacity.value = Math.max(0.15, 1 - gs.dy / 320);
        },
        onPanResponderRelease: (_, gs) => {
          if (gs.dy > DISMISS_DISTANCE || gs.vy > DISMISS_VELOCITY) {
            closeWithAnimation();
          } else {
            backdropOpacity.value = withTiming(1, { duration: 160 });
            translateY.value = withSpring(0, { damping: 20, stiffness: 280 });
          }
        },
        onPanResponderTerminate: () => {
          backdropOpacity.value = withTiming(1, { duration: 160 });
          translateY.value = withSpring(0, { damping: 20, stiffness: 280 });
        },
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [backdropOpacity, translateY],
  );

  const backdropStyle = useAnimatedStyle(() => ({
    opacity: backdropOpacity.value,
  }));

  const sheetStyle = useAnimatedStyle(() => ({
    transform: [{ translateY: translateY.value }],
  }));

  return (
    <Modal
      visible={visible}
      transparent
      animationType="none"
      statusBarTranslucent
      onRequestClose={closeWithAnimation}
    >
      <View style={styles.root}>
        <Animated.View style={[styles.backdrop, backdropStyle]}>
          <Pressable style={StyleSheet.absoluteFill} onPress={closeWithAnimation} />
        </Animated.View>

        <Animated.View
          style={[
            styles.sheet,
            CARD_SHADOW,
            { backgroundColor: colors.card, borderColor: colors.border, borderTopWidth: isDark ? 1 : 0 },
            sheetStyle,
          ]}
          {...panResponder.panHandlers}
        >
          <View style={styles.handleWrap}>
            <View style={[styles.handle, { backgroundColor: isDark ? '#3b4f78' : '#cbd5e1' }]} />
          </View>
          {children}
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    justifyContent: 'flex-end',
  },
  backdrop: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(15, 27, 61, 0.5)',
  },
  sheet: {
    backgroundColor: '#ffffff',
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: 28,
  },
  handleWrap: {
    alignItems: 'center',
    paddingVertical: 8,
    marginBottom: 4,
  },
  handle: {
    width: 42,
    height: 5,
    borderRadius: 999,
    backgroundColor: '#cbd5e1',
  },
});
