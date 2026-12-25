import { useEffect } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withSequence,
  withSpring,
  withTiming,
} from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import Svg, { Circle, Defs, LinearGradient, RadialGradient, Stop } from 'react-native-svg';
import { ELEVATED_SHADOW, PERC_COLORS, TAB_BAR_HEIGHT } from '../theme/tokens';
import { useTheme } from '../context/ThemeContext';
import { haptics } from '../utils/haptics';

interface FloatingAIButtonProps {
  visible: boolean;
  onPress: () => void;
}

export function FloatingAIButton({ visible, onPress }: FloatingAIButtonProps) {
  const { isDark } = useTheme();
  const insets = useSafeAreaInsets();
  const scale = useSharedValue(1);
  const pulse = useSharedValue(1);
  const spin = useSharedValue(0);

  useEffect(() => {
    pulse.value = withRepeat(
      withSequence(
        withTiming(1.12, { duration: 1900, easing: Easing.inOut(Easing.ease) }),
        withTiming(1, { duration: 1900, easing: Easing.inOut(Easing.ease) }),
      ),
      -1,
      true,
    );
    spin.value = withRepeat(
      withTiming(360, { duration: 7500, easing: Easing.linear }),
      -1,
      false,
    );
  }, [pulse, spin]);

  const animatedStyle = useAnimatedStyle(() => ({
    transform: [{ scale: scale.value }],
  }));

  const haloStyle = useAnimatedStyle(() => ({
    transform: [{ scale: pulse.value }],
    opacity: 0.28,
  }));

  const ringStyle = useAnimatedStyle(() => ({
    transform: [{ rotate: `${spin.value}deg` }],
  }));

  if (!visible) return null;

  return (
    <View
      collapsable={false}
      pointerEvents="box-none"
      style={[
        styles.wrapper,
        {
          bottom: TAB_BAR_HEIGHT + Math.max(insets.bottom, 6) + 14,
          right: 16,
        },
      ]}
    >
      <Animated.View style={[styles.halo, haloStyle]} pointerEvents="none" />
      <Animated.View style={animatedStyle}>
        <Pressable
          onPress={() => {
            haptics.tapLight();
            onPress();
          }}
          onPressIn={() => {
            scale.value = withSpring(0.92, { damping: 14, stiffness: 320 });
          }}
          onPressOut={() => {
            scale.value = withSpring(1, { damping: 12, stiffness: 260 });
          }}
          accessibilityRole="button"
          accessibilityLabel="Open PERC AI Tutor"
          style={[styles.button, ELEVATED_SHADOW]}
        >
          {/* Crisp outer disc like Meta AI (adapts to dark theme) */}
          <View
            style={[
              styles.whiteDisc,
              isDark && { backgroundColor: '#131d36', borderColor: '#2c3d63' },
            ]}
            pointerEvents="none"
          />
          {/* Slowly rotating luminous cyan-blue-indigo-violet ring */}
          <Animated.View style={[styles.ringLayer, ringStyle]} pointerEvents="none">
            <Svg width={56} height={56} viewBox="0 0 56 56">
              <Defs>
                <LinearGradient id="perc-meta-ai-ring" x1="0%" y1="0%" x2="100%" y2="100%">
                  <Stop offset="0%" stopColor="#38bdf8" />
                  <Stop offset="32%" stopColor="#2563eb" />
                  <Stop offset="66%" stopColor="#7c3aed" />
                  <Stop offset="100%" stopColor="#c084fc" />
                </LinearGradient>
                <RadialGradient id="perc-meta-ai-glow" cx="50%" cy="50%" r="50%">
                  <Stop offset="60%" stopColor="#ffffff" stopOpacity="0" />
                  <Stop offset="100%" stopColor="#6366f1" stopOpacity="0.18" />
                </RadialGradient>
              </Defs>
              <Circle cx="28" cy="28" r="24" fill="url(#perc-meta-ai-glow)" />
              <Circle
                cx="28"
                cy="28"
                r="17"
                fill="none"
                stroke="url(#perc-meta-ai-ring)"
                strokeWidth="7.5"
                strokeLinecap="round"
              />
            </Svg>
          </Animated.View>
          {/* Bright inner orb core */}
          <View
            style={[styles.innerCore, isDark && { backgroundColor: '#0f172a' }]}
            pointerEvents="none"
          />
        </Pressable>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    position: 'absolute',
    width: 60,
    height: 60,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 999,
    elevation: 12,
  },
  halo: {
    position: 'absolute',
    width: 66,
    height: 66,
    borderRadius: 33,
    backgroundColor: PERC_COLORS.violet500,
  },
  button: {
    width: 58,
    height: 58,
    borderRadius: 29,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#ffffff',
    overflow: 'hidden',
    elevation: 12,
  },
  whiteDisc: {
    ...StyleSheet.absoluteFillObject,
    borderRadius: 29,
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: '#e2e8f0',
  },
  ringLayer: {
    position: 'absolute',
    width: 56,
    height: 56,
    alignItems: 'center',
    justifyContent: 'center',
  },
  innerCore: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: '#f8fafc',
  },
});
