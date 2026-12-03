import { EmptyState } from '../components/StateViews';

export function PlaceholderSectionPage({
  title,
  scheduledDay,
  description,
}: {
  title: string;
  scheduledDay: string;
  description: string;
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-slate-900">{title}</h2>
        <span className="rounded-full bg-slate-200 px-3 py-1 text-xs font-semibold text-slate-700">
          Scheduled: {scheduledDay}
        </span>
      </div>
      <EmptyState title={`${title} module ready for ${scheduledDay}`} description={description} />
    </div>
  );
}
