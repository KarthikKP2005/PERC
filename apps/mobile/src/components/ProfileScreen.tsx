import { useFocusEffect, useNavigation } from '@react-navigation/native';
import {
  Bell,
  ChevronRight,
  Clock,
  LogOut,
  Mail,
  MessageCircleQuestion,
  Moon,
  Phone,
  ShieldCheck,
  Sun,
} from 'lucide-react-native';
import { useCallback, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import Animated, { FadeIn, FadeOut, LinearTransition } from 'react-native-reanimated';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';
import { useTheme, type ThemeMode } from '../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../theme/tokens';
import { haptics } from '../utils/haptics';
import {
  formatRetentionLabel,
  getRetentionDays,
  RETENTION_OPTIONS,
  setRetentionDays,
  type RetentionDays,
} from '../utils/offlineDoubtsStore';
import { NotificationBellButton } from './NotificationBellButton';
import { ScreenContainer } from './StateViews';
import { AppHeader } from './ui/AppHeader';
import { GradientCard } from './ui/GradientCard';
import { AnimatedEntry, PressableScale } from './ui/Motion';
import { SlidingSegmentTabs } from './ui/SlidingSegmentTabs';
import { StatusPill } from './ui/StatusPill';

function getInitials(name?: string | null): string {
  if (!name) return 'P';
  const parts = name.trim().split(/\s+/);
  return (parts[0]?.[0] ?? '') + (parts[1]?.[0] ?? parts[0]?.[1] ?? '');
}

export function ProfileScreen() {
  const navigation = useNavigation<any>();
  const { user, signOut } = useAuth();
  const { unreadCount } = useNotifications();
  const { mode, isDark, colors, setMode } = useTheme();
  const canUseMessaging = user?.role === 'student' || user?.role === 'teacher';
  const [retention, setRetention] = useState<RetentionDays>(7);
  const [showRetentionPicker, setShowRetentionPicker] = useState(false);

  useFocusEffect(
    useCallback(() => {
      if (!user?.id || !canUseMessaging) return;
      void getRetentionDays(user.id).then(setRetention);
    }, [canUseMessaging, user?.id]),
  );

  const navigateRoot = (routeName: string) => {
    let nav: any = navigation;
    while (nav?.getParent?.()) {
      const state = nav.getState?.();
      if (state?.routeNames?.includes?.(routeName)) {
        nav.navigate(routeName);
        return;
      }
      nav = nav.getParent();
    }
    nav?.navigate?.(routeName);
  };

  const handleSetRetention = async (days: RetentionDays) => {
    if (!user?.id) return;
    haptics.selection();
    setRetention(days);
    await setRetentionDays(user.id, days);
    setShowRetentionPicker(false);
  };

  return (
    <ScreenContainer>
      <AppHeader
        eyebrow="Account"
        title="Profile"
        subtitle="Manage your session and preferences"
        rightSlot={canUseMessaging ? <NotificationBellButton /> : undefined}
      />

      <AnimatedEntry index={0}>
        <GradientCard idSuffix="profile" borderRadius={24} className="mb-4 p-5">
          <View className="flex-row items-center gap-4">
            <View className="h-14 w-14 items-center justify-center rounded-2xl border border-white/25 bg-white/15">
              <Text className="text-lg font-extrabold uppercase text-white">
                {getInitials(user?.full_name)}
              </Text>
            </View>
            <View className="flex-1">
              <View className="mb-1 self-start">
                <StatusPill label={user?.role ?? 'member'} tone="violet" />
              </View>
              <Text className="text-lg font-extrabold text-white">{user?.full_name}</Text>
              <Text className="text-xs text-white/75">Authenticated via Supabase Auth</Text>
            </View>
          </View>
        </GradientCard>
      </AnimatedEntry>

      <AnimatedEntry index={1}>
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="mb-4 rounded-2xl border p-4"
        >
          <View className="mb-3 flex-row items-center gap-3">
            <View
              style={{ backgroundColor: colors.violetSoft }}
              className="h-9 w-9 items-center justify-center rounded-xl"
            >
              {isDark ? (
                <Moon color={colors.violet} size={17} />
              ) : (
                <Sun color={PERC_COLORS.amber600} size={17} />
              )}
            </View>
            <View className="flex-1">
              <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
                Appearance
              </Text>
              <Text style={{ color: colors.textMuted }} className="text-xs">
                Switch between light & late-night navy dark theme
              </Text>
            </View>
          </View>
          <SlidingSegmentTabs<ThemeMode>
            activeKey={mode}
            onChange={setMode}
            pillColor={isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900}
            options={[
              { key: 'light', label: 'Light' },
              { key: 'dark', label: 'Dark' },
              { key: 'system', label: 'Auto' },
            ]}
          />
        </View>
      </AnimatedEntry>

      <AnimatedEntry index={2}>
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="mb-4 rounded-2xl border p-4"
        >
          <Text style={{ color: colors.textMuted }} className="mb-3 text-xs font-bold uppercase tracking-wider">
            Account Details
          </Text>
          <View className="mb-3 flex-row items-center gap-3">
            <View style={{ backgroundColor: colors.accentSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
              <Mail color={colors.accent} size={17} />
            </View>
            <View className="flex-1">
              <Text style={{ color: colors.textMuted }} className="text-[10px] font-semibold uppercase">Email</Text>
              <Text style={{ color: colors.textPrimary }} className="text-sm font-semibold">{user?.email}</Text>
            </View>
          </View>
          {user?.phone ? (
            <View className="mb-3 flex-row items-center gap-3">
              <View style={{ backgroundColor: colors.accentSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
                <Phone color={colors.accent} size={17} />
              </View>
              <View className="flex-1">
                <Text style={{ color: colors.textMuted }} className="text-[10px] font-semibold uppercase">Phone</Text>
                <Text style={{ color: colors.textPrimary }} className="text-sm font-semibold">{user.phone}</Text>
              </View>
            </View>
          ) : null}
          <View className="flex-row items-center gap-3">
            <View style={{ backgroundColor: colors.emeraldSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
              <ShieldCheck color={PERC_COLORS.emerald600} size={17} />
            </View>
            <View className="flex-1">
              <Text style={{ color: colors.textMuted }} className="text-[10px] font-semibold uppercase">Status</Text>
              <Text className="text-sm font-semibold text-emerald-500">
                {user?.is_active ? 'Active Account' : 'Inactive'}
              </Text>
            </View>
          </View>
        </View>
      </AnimatedEntry>

      {canUseMessaging ? (
        <AnimatedEntry index={3}>
          <PressableScale
            onPress={() => navigateRoot('MyDoubts')}
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-3 flex-row items-center justify-between rounded-2xl border p-4"
          >
            <View className="flex-row items-center gap-3">
              <View style={{ backgroundColor: colors.accentSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
                <MessageCircleQuestion color={colors.accent} size={17} />
              </View>
              <View>
                <Text style={{ color: colors.textHeading }} className="text-sm font-bold">My Doubts</Text>
                <Text style={{ color: colors.textMuted }} className="text-xs">
                  Teacher replies & offline saved threads
                </Text>
              </View>
            </View>
            <ChevronRight color={colors.accent} size={17} />
          </PressableScale>

          <PressableScale
            onPress={() => navigateRoot('NotificationCenter')}
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-3 flex-row items-center justify-between rounded-2xl border p-4"
          >
            <View className="flex-row items-center gap-3">
              <View style={{ backgroundColor: colors.violetSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
                <Bell color={colors.violet} size={17} />
              </View>
              <View>
                <Text style={{ color: colors.textHeading }} className="text-sm font-bold">Notification Centre</Text>
                <Text style={{ color: colors.textMuted }} className="text-xs">
                  Doubts, reminders, feedback & alerts
                </Text>
              </View>
            </View>
            <StatusPill
              label={unreadCount > 0 ? `${unreadCount} unread` : 'Open'}
              tone={unreadCount > 0 ? 'rose' : 'slate'}
              uppercase={false}
            />
          </PressableScale>

          {/* WhatsApp-style offline message auto-delete setting */}
          <Animated.View
            layout={LinearTransition.springify().damping(18)}
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-4 rounded-2xl border p-4"
          >
            <Pressable
              onPress={() => {
                haptics.selection();
                setShowRetentionPicker((v) => !v);
              }}
              className="flex-row items-center justify-between gap-2"
            >
              <View className="flex-1 flex-row items-center gap-3">
                <View style={{ backgroundColor: colors.amberSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
                  <Clock color={PERC_COLORS.amber600} size={17} />
                </View>
                <View className="flex-1">
                  <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
                    Offline Message Auto-Delete
                  </Text>
                  <Text style={{ color: colors.textMuted }} className="text-xs">
                    Server deletes read messages for admin after 24h
                  </Text>
                </View>
              </View>
              <StatusPill
                label={formatRetentionLabel(retention)}
                tone="brand"
                uppercase={false}
              />
            </Pressable>

            {showRetentionPicker ? (
              <Animated.View
                entering={FadeIn.duration(180)}
                exiting={FadeOut.duration(140)}
                style={{ borderTopColor: colors.borderSubtle }}
                className="mt-3 flex-row flex-wrap gap-2 border-t pt-3"
              >
                {RETENTION_OPTIONS.map((opt) => {
                  const active = retention === opt.days;
                  return (
                    <Pressable
                      key={opt.days}
                      onPress={() => void handleSetRetention(opt.days)}
                      style={
                        active
                          ? { backgroundColor: colors.accent }
                          : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                      }
                      className={`rounded-full px-3.5 py-1.5 ${active ? '' : 'border'}`}
                    >
                      <Text
                        style={{ color: active ? '#ffffff' : colors.textSecondary }}
                        className="text-xs font-bold"
                      >
                        {opt.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </Animated.View>
            ) : null}
          </Animated.View>
        </AnimatedEntry>
      ) : null}

      <AnimatedEntry index={4}>
        <PressableScale
          onPress={() => void signOut()}
          style={{ backgroundColor: isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900 }}
          className="mt-2 flex-row items-center justify-center gap-2 rounded-2xl py-3.5"
        >
          <LogOut color="#ffffff" size={16} />
          <Text className="text-sm font-bold text-white">Sign Out</Text>
        </PressableScale>
      </AnimatedEntry>
    </ScreenContainer>
  );
}
