import { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withDelay,
  withRepeat,
  withSequence,
  withTiming,
} from 'react-native-reanimated';
import { PERC_COLORS } from '../../theme/tokens';

function WaveDot({ delay, color }: { delay: number; color: string }) {
  const translateY = useSharedValue(0);
  const opacity = useSharedValue(0.45);

  useEffect(() => {
    translateY.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(-5, { duration: 300, easing: Easing.out(Easing.ease) }),
          withTiming(0, { duration: 300, easing: Easing.in(Easing.ease) }),
          withTiming(0, { duration: 240 }),
        ),
        -1,
        false,
      ),
    );
    opacity.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(1, { duration: 300 }),
          withTiming(0.45, { duration: 300 }),
          withTiming(0.45, { duration: 240 }),
        ),
        -1,
        false,
      ),
    );
  }, [delay, opacity, translateY]);

  const animStyle = useAnimatedStyle(() => ({
    opacity: opacity.value,
    transform: [{ translateY: translateY.value }],
  }));

  return <Animated.View style={[styles.dot, { backgroundColor: color }, animStyle]} />;
}

/**
 * Sleek 3-dot breathing wave typing indicator for PERC AI Tutor.
 */
export function TypingWave({ color = PERC_COLORS.violet600 }: { color?: string }) {
  return (
    <View className="flex-row items-center gap-1.5 py-0.5">
      <WaveDot delay={0} color={color} />
      <WaveDot delay={140} color={color} />
      <WaveDot delay={280} color={color} />
    </View>
  );
}

const styles = StyleSheet.create({
  dot: {
    width: 7,
    height: 7,
    borderRadius: 3.5,
  },
});
