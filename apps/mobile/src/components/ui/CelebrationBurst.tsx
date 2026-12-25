import { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withDelay,
  withSequence,
  withTiming,
} from 'react-native-reanimated';

const PARTICLES = [
  { angle: 0, color: '#10b981', dist: 46 },
  { angle: 45, color: '#7c3aed', dist: 52 },
  { angle: 90, color: '#34d399', dist: 44 },
  { angle: 135, color: '#6366f1', dist: 50 },
  { angle: 180, color: '#10b981', dist: 46 },
  { angle: 225, color: '#a78bfa', dist: 54 },
  { angle: 270, color: '#38bdf8', dist: 44 },
  { angle: 315, color: '#34d399', dist: 50 },
];

function BurstDot({
  angle,
  color,
  dist,
  triggerKey,
}: {
  angle: number;
  color: string;
  dist: number;
  triggerKey: number | string;
}) {
  const progress = useSharedValue(0);
  const opacity = useSharedValue(0);

  useEffect(() => {
    progress.value = 0;
    opacity.value = 0;
    progress.value = withTiming(1, {
      duration: 620,
      easing: Easing.out(Easing.cubic),
    });
    opacity.value = withSequence(
      withTiming(1, { duration: 100 }),
      withDelay(180, withTiming(0, { duration: 340 })),
    );
  }, [triggerKey, opacity, progress]);

  const rad = (angle * Math.PI) / 180;
  const style = useAnimatedStyle(() => {
    const r = progress.value * dist;
    return {
      opacity: opacity.value,
      transform: [
        { translateX: Math.cos(rad) * r },
        { translateY: Math.sin(rad) * r },
        { scale: 1.15 - progress.value * 0.55 },
      ],
    };
  });

  return <Animated.View style={[styles.dot, { backgroundColor: color }, style]} />;
}

/**
 * Minimalist celebratory dot-burst + ring pulse for correct answers & passed milestones.
 */
export function CelebrationBurst({
  active,
  triggerKey = 1,
}: {
  active: boolean;
  triggerKey?: number | string;
}) {
  const ringScale = useSharedValue(0.4);
  const ringOpacity = useSharedValue(0);

  useEffect(() => {
    if (!active) return;
    ringScale.value = 0.4;
    ringOpacity.value = 0.65;
    ringScale.value = withTiming(2.1, {
      duration: 650,
      easing: Easing.out(Easing.cubic),
    });
    ringOpacity.value = withTiming(0, { duration: 650 });
  }, [active, triggerKey, ringOpacity, ringScale]);

  const ringStyle = useAnimatedStyle(() => ({
    opacity: ringOpacity.value,
    transform: [{ scale: ringScale.value }],
  }));

  if (!active) return null;

  return (
    <View pointerEvents="none" style={styles.container}>
      <Animated.View style={[styles.ring, ringStyle]} />
      {PARTICLES.map((p) => (
        <BurstDot
          key={`${triggerKey}-${p.angle}`}
          angle={p.angle}
          color={p.color}
          dist={p.dist}
          triggerKey={triggerKey}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    top: '50%',
    left: '50%',
    width: 0,
    height: 0,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 40,
  },
  ring: {
    position: 'absolute',
    width: 44,
    height: 44,
    borderRadius: 22,
    borderWidth: 2.5,
    borderColor: '#10b981',
  },
  dot: {
    position: 'absolute',
    width: 8,
    height: 8,
    borderRadius: 4,
  },
});
