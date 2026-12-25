import React from 'react';
import { Text, View } from 'react-native';
import { useTheme } from '../../context/ThemeContext';

interface AppHeaderProps {
  eyebrow?: string;
  title: string;
  subtitle?: string;
  rightSlot?: React.ReactNode;
}

export function AppHeader({ eyebrow, title, subtitle, rightSlot }: AppHeaderProps) {
  const { colors } = useTheme();
  return (
    <View className="mb-4 flex-row items-center justify-between gap-3">
      <View className="flex-1">
        {eyebrow ? (
          <Text
            style={{ color: colors.accent }}
            className="text-[11px] font-bold uppercase tracking-widest"
          >
            {eyebrow}
          </Text>
        ) : null}
        <Text
          style={{ color: colors.textHeading }}
          className="mt-0.5 text-2xl font-extrabold tracking-tight"
        >
          {title}
        </Text>
        {subtitle ? (
          <Text
            style={{ color: colors.textMuted }}
            className="mt-0.5 text-xs leading-4"
          >
            {subtitle}
          </Text>
        ) : null}
      </View>
      {rightSlot ? <View className="items-end">{rightSlot}</View> : null}
    </View>
  );
}
