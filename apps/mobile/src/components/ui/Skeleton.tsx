import { useEffect } from 'react';
import { type DimensionValue, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withSequence,
  withTiming,
} from 'react-native-reanimated';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW } from '../../theme/tokens';
import { ScreenContainer } from '../StateViews';

export function SkeletonBox({
  width = '100%',
  height = 16,
  radius = 12,
  className = '',
}: {
  width?: DimensionValue;
  height?: number;
  radius?: number;
  className?: string;
}) {
  const { colors } = useTheme();
  const opacity = useSharedValue(0.45);

  useEffect(() => {
    opacity.value = withRepeat(
      withSequence(
        withTiming(0.95, { duration: 750, easing: Easing.inOut(Easing.ease) }),
        withTiming(0.45, { duration: 750, easing: Easing.inOut(Easing.ease) }),
      ),
      -1,
      false,
    );
  }, [opacity]);

  const animStyle = useAnimatedStyle(() => ({
    opacity: opacity.value,
  }));

  return (
    <Animated.View
      style={[{ width, height, borderRadius: radius, backgroundColor: colors.skeleton }, animStyle]}
      className={className}
    />
  );
}

export function HomeSkeleton() {
  const { colors } = useTheme();
  return (
    <ScreenContainer>
      {/* Hero card placeholder */}
      <View
        style={{ backgroundColor: colors.accentSoft }}
        className="mb-4 rounded-[26px] p-5"
      >
        <View className="flex-row items-start justify-between">
          <View className="flex-1 gap-2">
            <SkeletonBox width="36%" height={11} radius={6} />
            <SkeletonBox width="70%" height={26} radius={10} />
            <SkeletonBox width="58%" height={12} radius={6} />
          </View>
          <SkeletonBox width={38} height={38} radius={19} />
        </View>
        <View className="mt-4 flex-row gap-2">
          <SkeletonBox width={104} height={26} radius={13} />
          <SkeletonBox width={128} height={26} radius={13} />
        </View>
        <View className="mt-4 flex-row gap-2.5">
          <SkeletonBox width="31%" height={58} radius={16} />
          <SkeletonBox width="31%" height={58} radius={16} />
          <SkeletonBox width="31%" height={58} radius={16} />
        </View>
      </View>

      {/* 2x2 metrics */}
      <View className="mb-3 flex-row gap-3">
        <View
          style={CARD_SHADOW}
          className="flex-1 gap-2 rounded-2xl border border-slate-200/70 bg-white p-4"
        >
          <SkeletonBox width={32} height={32} radius={10} />
          <SkeletonBox width="40%" height={26} radius={8} />
          <SkeletonBox width="75%" height={12} radius={6} />
        </View>
        <View
          style={CARD_SHADOW}
          className="flex-1 gap-2 rounded-2xl border border-slate-200/70 bg-white p-4"
        >
          <SkeletonBox width={32} height={32} radius={10} />
          <SkeletonBox width="40%" height={26} radius={8} />
          <SkeletonBox width="75%" height={12} radius={6} />
        </View>
      </View>
      <View className="mb-4 flex-row gap-3">
        <View
          style={CARD_SHADOW}
          className="flex-1 gap-2 rounded-2xl border border-slate-200/70 bg-white p-4"
        >
          <SkeletonBox width={32} height={32} radius={10} />
          <SkeletonBox width="40%" height={26} radius={8} />
          <SkeletonBox width="75%" height={12} radius={6} />
        </View>
        <View
          style={CARD_SHADOW}
          className="flex-1 gap-2 rounded-2xl border border-slate-200/70 bg-white p-4"
        >
          <SkeletonBox width={32} height={32} radius={10} />
          <SkeletonBox width="65%" height={20} radius={8} />
          <SkeletonBox width="75%" height={12} radius={6} />
        </View>
      </View>

      {/* Shortcut buttons */}
      <View className="flex-row gap-2">
        <SkeletonBox width="49%" height={44} radius={12} />
        <SkeletonBox width="49%" height={44} radius={12} />
      </View>
    </ScreenContainer>
  );
}

export function CardListSkeleton({ count = 3 }: { count?: number }) {
  return (
    <ScreenContainer>
      <View className="mb-5 gap-2">
        <SkeletonBox width="28%" height={11} radius={6} />
        <SkeletonBox width="56%" height={26} radius={10} />
        <SkeletonBox width="82%" height={12} radius={6} />
      </View>
      {Array.from({ length: count }).map((_, idx) => (
        <View
          key={idx}
          style={CARD_SHADOW}
          className="mb-4 rounded-2xl border border-slate-200/70 bg-white p-5"
        >
          <View className="flex-row items-center gap-3.5">
            <SkeletonBox width={48} height={48} radius={16} />
            <View className="flex-1 gap-2">
              <SkeletonBox width="30%" height={10} radius={5} />
              <SkeletonBox width="68%" height={18} radius={8} />
            </View>
            <SkeletonBox width={68} height={24} radius={12} />
          </View>
          <View className="mt-4 gap-2">
            <SkeletonBox width="100%" height={8} radius={4} />
            <View className="items-end">
              <SkeletonBox width="28%" height={12} radius={6} />
            </View>
          </View>
        </View>
      ))}
    </ScreenContainer>
  );
}

export function DoubtListSkeleton({ count = 3 }: { count?: number }) {
  return (
    <View>
      {Array.from({ length: count }).map((_, idx) => (
        <View
          key={idx}
          style={CARD_SHADOW}
          className="mb-3 rounded-2xl border border-slate-200/70 bg-white p-4"
        >
          <View className="flex-row items-center justify-between gap-2">
            <SkeletonBox width="52%" height={14} radius={6} />
            <SkeletonBox width={68} height={22} radius={11} />
          </View>
          <View className="mt-3 gap-2">
            <SkeletonBox width="100%" height={12} radius={6} />
            <SkeletonBox width="78%" height={12} radius={6} />
          </View>
          <View className="mt-3 flex-row justify-between">
            <SkeletonBox width="36%" height={10} radius={5} />
            <SkeletonBox width="24%" height={10} radius={5} />
          </View>
        </View>
      ))}
    </View>
  );
}
