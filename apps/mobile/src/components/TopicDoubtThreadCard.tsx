import { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import type { TopicDoubtItem, TopicDoubtMessageItem } from '../api/client';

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

  const statusTone =
    doubt.status === 'resolved'
      ? 'bg-indigo-100 text-indigo-800'
      : doubt.status === 'answered'
      ? 'bg-emerald-100 text-emerald-800'
      : 'bg-amber-100 text-amber-800';

  return (
    <View className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
      <Pressable
        onPress={() => setExpanded((prev) => !prev)}
        className="flex-row items-start justify-between gap-2"
      >
        <View className="flex-1">
          <Text className="text-xs font-bold text-slate-900">
            {doubt.concept_title}
            {viewerRole === 'teacher' ? ` • ${doubt.student_name}` : ''}
          </Text>
          <Text className="mt-0.5 text-[11px] text-slate-500">
            {doubt.subject_name} • {doubt.chapter_title} • {thread.length} msg
            {thread.length === 1 ? '' : 's'}
          </Text>
        </View>
        <View className="items-end gap-1">
          <Text className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${statusTone}`}>
            {doubt.status}
          </Text>
          {doubt.origin_type === 'ai_escalation' ? (
            <Text className="rounded-full bg-purple-100 px-2 py-0.5 text-[10px] font-semibold text-purple-800">
              AI Escalated
            </Text>
          ) : null}
        </View>
      </Pressable>

      {expanded ? (
        <View className="mt-3 space-y-2">
          {thread.map((msg) => {
            const isTeacher = msg.sender_role === 'teacher';
            return (
              <View
                key={`${msg.id}-${msg.is_initial_doubt ? 'init' : 'msg'}`}
                className={`rounded-xl border p-2.5 ${
                  isTeacher
                    ? 'border-emerald-200 bg-emerald-50'
                    : 'border-slate-200 bg-slate-50'
                }`}
              >
                <View className="flex-row items-center justify-between gap-2">
                  <Text
                    className={`text-[11px] font-bold ${
                      isTeacher ? 'text-emerald-900' : 'text-slate-900'
                    }`}
                  >
                    {msg.sender_name} ({isTeacher ? 'Teacher' : 'Student'})
                  </Text>
                  <Text className="text-[10px] text-slate-500">
                    {new Date(msg.created_at).toLocaleString()}
                  </Text>
                </View>
                <Text
                  className={`mt-1 text-xs leading-5 ${
                    isTeacher ? 'text-emerald-950' : 'text-slate-800'
                  }`}
                >
                  {msg.message_text}
                </Text>
              </View>
            );
          })}

          {viewerRole === 'student' && doubt.teacher_answer ? (
            <View className="mt-1 flex-row items-center justify-between">
              <Text className="text-[10px] text-emerald-700">
                {doubt.student_read_at
                  ? 'Marked read • clears from queue after 3h'
                  : 'Clears from queue 3h after teacher reply'}
              </Text>
              {!doubt.student_read_at && onMarkRead ? (
                <Pressable
                  onPress={onMarkRead}
                  className="rounded-lg bg-emerald-700 px-2.5 py-1 active:opacity-80"
                >
                  <Text className="text-[10px] font-semibold text-white">Mark Read</Text>
                </Pressable>
              ) : null}
            </View>
          ) : null}

          {doubt.status === 'resolved' ? (
            <Text className="text-[11px] font-medium text-indigo-700">
              Marked resolved
              {doubt.resolved_at ? ` • ${new Date(doubt.resolved_at).toLocaleString()}` : ''}.
            </Text>
          ) : (
            <View className="mt-2 border-t border-slate-100 pt-2.5">
              <TextInput
                value={draftText}
                onChangeText={onChangeDraft}
                placeholder={
                  viewerRole === 'teacher'
                    ? 'Write a reply or clarification...'
                    : 'Send a follow-up question...'
                }
                multiline
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs text-slate-900"
              />
              <View className="mt-2 flex-row flex-wrap items-center gap-2">
                <Pressable
                  disabled={submitting}
                  onPress={onSendMessage}
                  className={`rounded-lg px-3 py-1.5 ${
                    submitting ? 'bg-brand-500/60' : 'bg-brand-600 active:opacity-80'
                  }`}
                >
                  <Text className="text-xs font-semibold text-white">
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
                    className="rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-1.5 active:opacity-80"
                  >
                    <Text className="text-xs font-semibold text-indigo-800">Mark Resolved</Text>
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
