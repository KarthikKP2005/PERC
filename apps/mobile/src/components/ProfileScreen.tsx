import { Pressable, Text, View } from 'react-native';
import { useAuth } from '../context/AuthContext';
import { ScreenContainer } from './StateViews';

export function ProfileScreen() {
  const { user, signOut } = useAuth();

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">Account Profile</Text>
      <Text className="mt-1 text-xs text-slate-500">Authenticated via Supabase Auth</Text>

      <View className="mt-5 rounded-2xl border border-slate-200 bg-white p-5">
        <View className="self-start rounded-full bg-brand-50 px-3 py-1">
          <Text className="text-xs font-semibold uppercase text-brand-700">
            {user?.role ?? 'member'}
          </Text>
        </View>

        <Text className="mt-3 text-lg font-bold text-slate-900">{user?.full_name}</Text>
        <Text className="mt-0.5 text-sm text-slate-600">{user?.email}</Text>
        {user?.phone ? <Text className="mt-1 text-xs text-slate-500">{user.phone}</Text> : null}
      </View>

      <Pressable
        onPress={() => void signOut()}
        className="mt-6 items-center rounded-xl bg-slate-900 py-3.5 active:opacity-85"
      >
        <Text className="text-sm font-semibold text-white">Sign Out</Text>
      </Pressable>
    </ScreenContainer>
  );
}
