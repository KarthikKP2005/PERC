import { useNavigation } from '@react-navigation/native';
import { Bell } from 'lucide-react-native';
import { Pressable, Text, View } from 'react-native';
import { useNotifications } from '../context/NotificationContext';
import { useTheme } from '../context/ThemeContext';
import { CARD_SHADOW } from '../theme/tokens';

interface Props {
  variant?: 'light' | 'dark';
}

export function NotificationBellButton({ variant = 'light' }: Props) {
  const navigation = useNavigation<any>();
  const { unreadCount } = useNotifications();
  const { colors, isDark: appIsDark } = useTheme();

  const isDark = variant === 'dark';

  const handleOpen = () => {
    // Navigate up to the root stack containing NotificationCenter
    let nav: any = navigation;
    while (nav?.getParent?.()) {
      const state = nav.getState?.();
      if (state?.routeNames?.includes?.('NotificationCenter')) {
        nav.navigate('NotificationCenter');
        return;
      }
      nav = nav.getParent();
    }
    nav?.navigate?.('NotificationCenter');
  };

  return (
    <Pressable
      onPress={handleOpen}
      accessibilityRole="button"
      accessibilityLabel={
        unreadCount > 0 ? `Notifications, ${unreadCount} unread` : 'Notifications'
      }
      hitSlop={6}
      style={!isDark ? [CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }] : undefined}
      className={`relative h-10 w-10 items-center justify-center rounded-2xl active:opacity-80 ${
        isDark ? 'border border-white/25 bg-white/15' : 'border'
      }`}
    >
      <Bell
        color={isDark ? '#ffffff' : colors.textHeading}
        size={19}
        strokeWidth={2.2}
      />
      {unreadCount > 0 ? (
        <View
          style={{ borderColor: isDark ? '#172554' : appIsDark ? colors.card : '#ffffff' }}
          className="absolute -right-1 -top-1 min-w-[18px] items-center justify-center rounded-full border-2 bg-rose-600 px-1 py-0.5"
        >
          <Text className="text-[9px] font-extrabold leading-none text-white">
            {unreadCount > 9 ? '9+' : unreadCount}
          </Text>
        </View>
      ) : null}
    </Pressable>
  );
}
