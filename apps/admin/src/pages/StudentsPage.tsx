import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  createStudent,
  listClasses,
  listStudents,
  listSubjects,
  mapStudentSubject,
  updateStudentStatus,
  type EducationBoard,
  type SchoolClass,
  type StudentRecord,
  type Subject,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function StudentsPage() {
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [classId, setClassId] = useState('');
  const [educationBoard, setEducationBoard] = useState<EducationBoard>('CBSE');
  const [otherBoardName, setOtherBoardName] = useState('');
  const [batchName, setBatchName] = useState('');
  const [parentName, setParentName] = useState('');
  const [parentEmail, setParentEmail] = useState('');
  const [selectedSubjects, setSelectedSubjects] = useState<string[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sList, cList, subjList] = await Promise.all([
        listStudents(),
        listClasses(),
        listSubjects(),
      ]);
      setStudents(sList);
      setClasses(cList);
      setSubjects(subjList);
      if (!classId && cList[0]) {
        setClassId(cList[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load students.');
    } finally {
      setLoading(false);
    }
  }, [classId]);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleSubject = (id: string) => {
    setSelectedSubjects((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.includes('@') || !classId) {
      setError('Student name, valid email, and class are required.');
      return;
    }
    if (educationBoard === 'OTHER' && otherBoardName.trim().length < 2) {
      setError('Please enter the custom education board name (at least 2 characters).');
      return;
    }
    const targetClass = classes.find((c) => c.id === classId);
    try {
      setError(null);
      await createStudent({
        full_name: fullName.trim(),
        email: email.trim(),
        phone: phone.trim() || undefined,
        class_id: classId,
        academic_year: targetClass?.academic_year ?? '2026-2027',
        education_board: educationBoard,
        other_board_name: educationBoard === 'OTHER' ? otherBoardName.trim() : undefined,
        batch_name: batchName.trim() || undefined,
        subject_ids: selectedSubjects,
        parent:
          parentName.trim() && parentEmail.includes('@')
            ? {
                full_name: parentName.trim(),
                email: parentEmail.trim(),
                relationship: 'guardian',
              }
            : undefined,
      });
      setFullName('');
      setEmail('');
      setPhone('');
      setEducationBoard('CBSE');
      setOtherBoardName('');
      setBatchName('');
      setParentName('');
      setParentEmail('');
      setSelectedSubjects([]);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to register student.');
    }
  };

  if (loading && students.length === 0) return <LoadingState message="Loading students..." />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Student Management</h2>
        <p className="text-sm text-slate-500">
          Register students, link parents, assign subjects, and toggle account status.
        </p>
      </div>

      {error && <ErrorState message={error} onRetry={() => void load()} />}

      <form
        onSubmit={(e) => void handleRegister(e)}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
      >
        <h3 className="text-sm font-semibold text-slate-900">Register New Student</h3>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Student Full Name"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            required
          />
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="student@perc.edu"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            required
          />
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="Phone (optional)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={classId}
            onChange={(e) => {
              setClassId(e.target.value);
              setSelectedSubjects([]);
            }}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            required
          >
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.academic_year})
              </option>
            ))}
          </select>
          <select
            value={educationBoard}
            onChange={(e) => {
              const next = e.target.value as EducationBoard;
              setEducationBoard(next);
              if (next !== 'OTHER') setOtherBoardName('');
            }}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            required
          >
            <option value="CBSE">Board: CBSE</option>
            <option value="ICSE">Board: ICSE</option>
            <option value="STATE_BOARD">Board: State Board</option>
            <option value="OTHER">Board: Other</option>
          </select>
          {educationBoard === 'OTHER' && (
            <input
              value={otherBoardName}
              onChange={(e) => setOtherBoardName(e.target.value)}
              placeholder="Enter custom board name"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              required
            />
          )}
          <input
            value={batchName}
            onChange={(e) => setBatchName(e.target.value)}
            placeholder="Batch (e.g., Morning)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            value={parentName}
            onChange={(e) => setParentName(e.target.value)}
            placeholder="Parent Name (optional)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="email"
            value={parentEmail}
            onChange={(e) => setParentEmail(e.target.value)}
            placeholder="Parent Email (optional)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <span className="text-xs font-semibold text-slate-600">Assign Subjects:</span>
          {subjects.filter((s) => !classId || s.class_id === classId).length === 0 ? (
            <span className="text-xs text-slate-400">No subjects created for this class yet.</span>
          ) : (
            subjects
              .filter((s) => !classId || s.class_id === classId)
              .map((s) => (
                <label key={s.id} className="flex items-center gap-1.5 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={selectedSubjects.includes(s.id)}
                    onChange={() => toggleSubject(s.id)}
                  />
                  <span>{s.name}</span>
                </label>
              ))
          )}
        </div>

        <button
          type="submit"
          className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
        >
          Register Student
        </button>
      </form>

      {students.length === 0 ? (
        <EmptyState title="No students registered" description="Use the form above to enroll students." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Student</th>
                <th className="px-4 py-3">Class & Board</th>
                <th className="px-4 py-3">Parent</th>
                <th className="px-4 py-3">Subjects</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.map((st) => (
                <tr key={st.student_id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-800">{st.full_name}</p>
                    <p className="text-xs text-slate-500">{st.email}</p>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    <div>
                      {st.class_name ?? 'Unassigned'} {st.batch_name ? `• ${st.batch_name}` : ''}
                    </div>
                    <span className="mt-1 inline-block rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                      {st.board_display ?? st.education_board}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {st.parent_names.length > 0 ? st.parent_names.join(', ') : 'Not linked'}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1">
                      {subjects
                        .filter((sub) => !st.class_id || sub.class_id === st.class_id)
                        .map((sub) => {
                          const assigned = st.subject_ids.includes(sub.id);
                          return (
                            <button
                              key={sub.id}
                              type="button"
                              disabled={assigned}
                              onClick={() =>
                                void mapStudentSubject({
                                  student_id: st.student_id,
                                  subject_id: sub.id,
                                  academic_year: st.academic_year,
                                }).then(load)
                              }
                              className={`rounded px-2 py-0.5 text-xs ${
                                assigned
                                  ? 'bg-brand-50 font-medium text-brand-700'
                                  : 'border border-dashed border-slate-300 text-slate-400 hover:text-slate-700'
                              }`}
                            >
                              {assigned ? sub.code : `+ ${sub.code}`}
                            </button>
                          );
                        })}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() =>
                        void updateStudentStatus(st.student_id, { is_active: !st.is_active }).then(load)
                      }
                      className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                        st.is_active
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-rose-100 text-rose-700'
                      }`}
                    >
                      {st.is_active ? 'Active' : 'Inactive'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
