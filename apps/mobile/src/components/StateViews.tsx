import React, { useRef, useState } from 'react';
import {
  ActivityIndicator,
  type NativeScrollEvent,
  type NativeSyntheticEvent,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { AlertCircle, ArrowUp, Inbox } from 'lucide-react-native';
import Animated, { FadeIn, FadeOut } from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useTheme } from '../context/ThemeContext';
import { CARD_SHADOW, ELEVATED_SHADOW, PERC_COLORS } from '../theme/tokens';
import { haptics } from '../utils/haptics';

export function ScreenContainer({
  children,
  bottomPadding = 96,
  refreshing,
  onRefresh,
  showScrollToTop = false,
}: {
  children: React.ReactNode;
  bottomPadding?: number;
  refreshing?: boolean;
  onRefresh?: () => void;
  showScrollToTop?: boolean;
}) {
  const { colors } = useTheme();
  const scrollRef = useRef<ScrollView>(null);
  const [showTopPill, setShowTopPill] = useState(false);

  const handleScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    if (!showScrollToTop) return;
    const y = e.nativeEvent.contentOffset.y;
    setShowTopPill((prev) => (prev ? y > 260 : y > 380));
  };

  const scrollToTop = () => {
    haptics.tapLight();
    scrollRef.current?.scrollTo({ y: 0, animated: true });
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.surface }} edges={['top']}>
      <ScrollView
        ref={scrollRef}
        className="flex-1 px-4 pt-3"
        contentContainerStyle={{ paddingBottom: bottomPadding }}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
        onScroll={showScrollToTop ? handleScroll : undefined}
        scrollEventThrottle={showScrollToTop ? 32 : undefined}
        refreshControl={
          onRefresh ? (
            <RefreshControl
              refreshing={Boolean(refreshing)}
              onRefresh={onRefresh}
              tintColor={colors.accent}
              colors={[colors.accent, colors.violet]}
              progressBackgroundColor={colors.card}
            />
          ) : undefined
        }
      >
        {children}
      </ScrollView>

      {showScrollToTop && showTopPill ? (
        <Animated.View
          entering={FadeIn.duration(180)}
          exiting={FadeOut.duration(150)}
          style={[
            scrollTopStyles.pillWrap,
            { bottom: bottomPadding >= 80 ? 84 : 22 },
          ]}
        >
          <Pressable
            onPress={scrollToTop}
            style={[scrollTopStyles.pill, ELEVATED_SHADOW, { backgroundColor: colors.accent }]}
            accessibilityRole="button"
            accessibilityLabel="Scroll back to top"
            className="flex-row items-center gap-1 rounded-full px-3.5 py-2 active:opacity-85"
          >
            <ArrowUp color="#ffffff" size={14} strokeWidth={2.5} />
            <Text className="text-xs font-bold text-white">Top</Text>
          </Pressable>
        </Animated.View>
      ) : null}
    </SafeAreaView>
  );
}

const scrollTopStyles = StyleSheet.create({
  pillWrap: {
    position: 'absolute',
    left: 16,
    zIndex: 60,
  },
  pill: {
    elevation: 8,
  },
});

export function MetricCard({
  label,
  value,
  hint,
  icon,
  accentColor,
}: {
  label: string;
  value: string;
  hint?: string;
  icon?: React.ReactNode;
  accentColor?: string;
}) {
  return (
    <View
      style={CARD_SHADOW}
      className="mb-3 rounded-2xl border border-slate-200/80 bg-white p-4"
    >
      <View className="flex-row items-center justify-between gap-2">
        <Text className="flex-1 text-xs font-semibold text-slate-500">{label}</Text>
        {icon ? (
          <View
            style={accentColor ? { backgroundColor: `${accentColor}16` } : undefined}
            className="h-8 w-8 items-center justify-center rounded-xl bg-brand-50"
          >
            {icon}
          </View>
        ) : null}
      </View>
      <Text className="mt-1.5 text-2xl font-extrabold tracking-tight text-navy-900">{value}</Text>
      {hint ? <Text className="mt-1 text-xs leading-4 text-slate-400">{hint}</Text> : null}
    </View>
  );
}

export function LoadingState({ message = 'Loading...' }: { message?: string }) {
  const { colors } = useTheme();
  return (
    <View style={{ backgroundColor: colors.surface }} className="flex-1 items-center justify-center p-6">
      <View
        style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
        className="items-center rounded-3xl border px-8 py-6"
      >
        <ActivityIndicator size="large" color={colors.accent} />
        <Text style={{ color: colors.textSecondary }} className="mt-3 text-sm font-semibold">
          {message}
        </Text>
      </View>
    </View>
  );
}

export function EmptyState({
  title,
  description,
  icon,
}: {
  title: string;
  description: string;
  icon?: React.ReactNode;
}) {
  const { colors } = useTheme();
  return (
    <View
      style={{ backgroundColor: colors.card, borderColor: colors.border }}
      className="items-center rounded-2xl border border-dashed px-6 py-7"
    >
      <View
        style={{ backgroundColor: colors.accentSoft }}
        className="mb-2.5 h-11 w-11 items-center justify-center rounded-2xl"
      >
        {icon ?? <Inbox color={colors.accent} size={20} />}
      </View>
      <Text style={{ color: colors.textHeading }} className="text-center text-sm font-bold">
        {title}
      </Text>
      <Text style={{ color: colors.textMuted }} className="mt-1 text-center text-xs leading-4">
        {description}
      </Text>
    </View>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <View className="items-center rounded-2xl border border-rose-200 bg-rose-50 p-5">
      <View className="mb-2 h-10 w-10 items-center justify-center rounded-full bg-rose-100">
        <AlertCircle color={PERC_COLORS.rose600} size={20} />
      </View>
      <Text className="text-center text-sm font-semibold text-rose-900">{message}</Text>
      {onRetry ? (
        <Pressable
          onPress={onRetry}
          className="mt-3 rounded-xl bg-rose-600 px-5 py-2.5 active:opacity-85"
        >
          <Text className="text-xs font-bold text-white">Try Again</Text>
        </Pressable>
      ) : null}
    </View>
  );
}
