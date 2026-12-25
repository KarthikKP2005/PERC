import React, { useEffect, useState } from 'react';
import { type LayoutChangeEvent, Pressable, StyleSheet, Text, View } from 'react-native';
import Animated, {
  useAnimatedStyle,
  useSharedValue,
  withSpring,
} from 'react-native-reanimated';
import { useTheme } from '../../context/ThemeContext';
import { PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

export interface SegmentTabOption<T extends string> {
  key: T;
  label: string;
  icon?: (active: boolean) => React.ReactNode;
}

/**
 * Spring-animated sliding segmented-pill tab bar (zero external deps).
 */
export function SlidingSegmentTabs<T extends string>({
  options,
  activeKey,
  onChange,
  pillColor = PERC_COLORS.navy900,
  className = '',
}: {
  options: SegmentTabOption<T>[];
  activeKey: T;
  onChange: (key: T) => void;
  pillColor?: string;
  className?: string;
}) {
  const { colors } = useTheme();
  const [innerWidth, setInnerWidth] = useState(0);
  const activeIdx = Math.max(
    0,
    options.findIndex((o) => o.key === activeKey),
  );
  const tabWidth = options.length > 0 ? innerWidth / options.length : 0;
  const translateX = useSharedValue(0);

  useEffect(() => {
    if (tabWidth > 0) {
      translateX.value = withSpring(activeIdx * tabWidth, {
        damping: 20,
        stiffness: 260,
        mass: 0.7,
      });
    }
  }, [activeIdx, tabWidth, translateX]);

  const indicatorStyle = useAnimatedStyle(() => ({
    transform: [{ translateX: translateX.value }],
  }));

  const handleLayout = (e: LayoutChangeEvent) => {
    setInnerWidth(e.nativeEvent.layout.width - 8); // subtract p-1 (4px * 2)
  };

  return (
    <View
      onLayout={handleLayout}
      style={{ backgroundColor: colors.card, borderColor: colors.border }}
      className={`flex-row items-center rounded-2xl border p-1 ${className}`}
    >
      {tabWidth > 0 ? (
        <Animated.View
          pointerEvents="none"
          style={[
            styles.indicator,
            indicatorStyle,
            {
              width: tabWidth,
              backgroundColor: pillColor,
            },
          ]}
        />
      ) : null}
      {options.map((opt) => {
        const active = opt.key === activeKey;
        return (
          <Pressable
            key={opt.key}
            onPress={() => {
              if (!active) haptics.selection();
              onChange(opt.key);
            }}
            className="flex-1 flex-row items-center justify-center gap-1.5 rounded-xl py-2.5"
          >
            {opt.icon ? opt.icon(active) : null}
            <Text
              numberOfLines={1}
              style={{ color: active ? '#ffffff' : colors.textMuted }}
              className="text-xs font-bold"
            >
              {opt.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  indicator: {
    position: 'absolute',
    left: 4,
    top: 4,
    bottom: 4,
    borderRadius: 12,
  },
});
