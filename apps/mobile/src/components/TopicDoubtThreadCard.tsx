import { CheckCircle2, ChevronDown, ChevronUp, Send } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import type { TopicDoubtItem, TopicDoubtMessageItem } from '../api/client';
import { useTheme } from '../context/ThemeContext';
import { CARD_SHADOW } from '../theme/tokens';
import { StatusPill, type PillTone } from './ui/StatusPill';

interface Props {
  doubt: TopicDoubtItem;
  viewerRole: 'student' | 'teacher';
  draftText: string;
  onChangeDraft: (text: string) => void;
  onSendMessage: () => void;
  submitting?: boolean;
  onMarkRead?: () => void;
  onResolve?: () => void;
}

export function TopicDoubtThreadCard({
  doubt,
  viewerRole,
  draftText,
  onChangeDraft,
  onSendMessage,
  submitting = false,
  onMarkRead,
  onResolve,
}: Props) {
  const { colors } = useTheme();
  const [expanded, setExpanded] = useState(true);

  const thread: TopicDoubtMessageItem[] =
    doubt.messages && doubt.messages.length > 0
      ? doubt.messages
      : [
          {
            id: doubt.id,
            doubt_id: doubt.id,
            sender_user_id: doubt.student_id,
            sender_name: doubt.student_name,
            sender_role: 'student',
            message_text: doubt.doubt_text,
            created_at: doubt.created_at,
            is_initial_doubt: true,
          },
          ...(doubt.teacher_answer
            ? [
                {
                  id: `${doubt.id}-legacy-ans`,
                  doubt_id: doubt.id,
                  sender_user_id: doubt.answered_by_teacher_id ?? doubt.id,
                  sender_name: doubt.answered_by_teacher_name ?? 'Teacher',
                  sender_role: 'teacher' as const,
                  message_text: doubt.teacher_answer,
                  created_at: doubt.answered_at ?? doubt.created_at,
                  is_initial_doubt: false,
                },
              ]
            : []),
        ];

  const statusTone: PillTone =
    doubt.status === 'resolved'
      ? 'brand'
      : doubt.status === 'answered'
      ? 'emerald'
      : 'amber';

  return (
    <View
      style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
      className="mb-3 rounded-2xl border p-4"
    >
      <Pressable
        onPress={() => setExpanded((prev) => !prev)}
        className="flex-row items-start justify-between gap-2"
      >
        <View className="flex-1">
          <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
            {doubt.concept_title}
            {viewerRole === 'teacher' ? ` • ${doubt.student_name}` : ''}
          </Text>
          <Text style={{ color: colors.textMuted }} className="mt-0.5 text-[11px] font-medium">
            {doubt.subject_name} • {doubt.chapter_title} • {thread.length} msg
            {thread.length === 1 ? '' : 's'}
          </Text>
        </View>
        <View className="flex-row items-center gap-1.5">
          <View className="items-end gap-1">
            <StatusPill label={doubt.status} tone={statusTone} />
            {doubt.origin_type === 'ai_escalation' ? (
              <StatusPill label="AI Escalated" tone="violet" uppercase={false} />
            ) : null}
          </View>
          {expanded ? (
            <ChevronUp color={colors.textMuted} size={16} />
          ) : (
            <ChevronDown color={colors.textMuted} size={16} />
          )}
        </View>
      </Pressable>

      {expanded ? (
        <View className="mt-3 gap-2">
          {thread.map((msg) => {
            const isTeacher = msg.sender_role === 'teacher';
            return (
              <View
                key={`${msg.id}-${msg.is_initial_doubt ? 'init' : 'msg'}`}
                style={{
                  backgroundColor: isTeacher ? colors.emeraldSoft : colors.cardElevated,
                  borderColor: isTeacher ? '#10b98155' : colors.border,
                }}
                className="rounded-2xl border p-3"
              >
                <View className="flex-row items-center justify-between gap-2">
                  <Text
                    style={{ color: isTeacher ? '#10b981' : colors.textHeading }}
                    className="text-[11px] font-bold"
                  >
                    {msg.sender_name} • {isTeacher ? 'Teacher' : 'Student'}
                  </Text>
                  <Text style={{ color: colors.textMuted }} className="text-[10px]">
                    {new Date(msg.created_at).toLocaleString()}
                  </Text>
                </View>
                <Text
                  style={{ color: colors.textPrimary }}
                  className="mt-1 text-xs leading-5"
                >
                  {msg.message_text}
                </Text>
              </View>
            );
          })}

          {viewerRole === 'student' && doubt.teacher_answer ? (
            <View className="mt-1 flex-row items-center justify-between gap-2">
              <Text className="flex-1 text-[10px] font-medium text-emerald-700">
                {doubt.student_read_at
                  ? 'Marked read • clears from queue after 3h'
                  : 'Clears from queue 3h after teacher reply'}
              </Text>
              {!doubt.student_read_at && onMarkRead ? (
                <Pressable
                  onPress={onMarkRead}
                  className="rounded-lg bg-emerald-700 px-3 py-1.5 active:opacity-85"
                >
                  <Text className="text-[10px] font-bold text-white">Mark Read</Text>
                </Pressable>
              ) : null}
            </View>
          ) : null}

          {doubt.status === 'resolved' ? (
            <View style={{ backgroundColor: colors.accentSoft }} className="mt-1 flex-row items-center gap-1.5 rounded-xl px-3 py-2">
              <CheckCircle2 color={colors.accent} size={14} />
              <Text style={{ color: colors.accent }} className="text-[11px] font-semibold">
                Marked resolved
                {doubt.resolved_at ? ` • ${new Date(doubt.resolved_at).toLocaleString()}` : ''}.
              </Text>
            </View>
          ) : (
            <View style={{ borderTopColor: colors.borderSubtle }} className="mt-2 border-t pt-3">
              <TextInput
                value={draftText}
                onChangeText={onChangeDraft}
                placeholder={
                  viewerRole === 'teacher'
                    ? 'Write a reply or clarification...'
                    : 'Send a follow-up question...'
                }
                placeholderTextColor="#94a3b8"
                multiline
                style={{
                  backgroundColor: colors.inputBg,
                  borderColor: colors.border,
                  color: colors.textPrimary,
                }}
                className="rounded-xl border px-3.5 py-2.5 text-xs"
              />
              <View className="mt-2.5 flex-row flex-wrap items-center gap-2">
                <Pressable
                  disabled={submitting}
                  onPress={onSendMessage}
                  className={`flex-row items-center gap-1.5 rounded-xl px-3.5 py-2 ${
                    submitting ? 'bg-brand-500/60' : 'bg-brand-600 active:opacity-85'
                  }`}
                >
                  <Send color="#ffffff" size={12} />
                  <Text className="text-xs font-bold text-white">
                    {submitting
                      ? 'Sending...'
                      : viewerRole === 'teacher'
                      ? 'Send Reply'
                      : 'Send Follow-up'}
                  </Text>
                </Pressable>
                {viewerRole === 'teacher' && onResolve ? (
                  <Pressable
                    disabled={submitting}
                    onPress={onResolve}
                    style={{ backgroundColor: colors.accentSoft, borderColor: colors.border }}
                    className="flex-row items-center gap-1 rounded-xl border px-3.5 py-2 active:opacity-85"
                  >
                    <CheckCircle2 color={colors.accent} size={13} />
                    <Text style={{ color: colors.accent }} className="text-xs font-bold">Mark Resolved</Text>
                  </Pressable>
                ) : null}
              </View>
            </View>
          )}
        </View>
      ) : null}
    </View>
  );
}
