import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  createTeacher,
  createTeacherAllocation,
  deactivateTeacherAllocation,
  listStudents,
  listSubjects,
  listTeacherAllocations,
  listTeachers,
  type StudentRecord,
  type Subject,
  type TeacherAllocation,
  type TeacherRecord,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function TeachersPage() {
  const [teachers, setTeachers] = useState<TeacherRecord[]>([]);
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [allocations, setAllocations] = useState<TeacherAllocation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [employeeCode, setEmployeeCode] = useState('');
  const [expertise, setExpertise] = useState('');

  const [allocTeacherId, setAllocTeacherId] = useState('');
  const [allocStudentId, setAllocStudentId] = useState('');
  const [allocSubjectId, setAllocSubjectId] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [tList, sList, subjList, aList] = await Promise.all([
        listTeachers(),
        listStudents(),
        listSubjects(),
        listTeacherAllocations(),
      ]);
      setTeachers(tList);
      setStudents(sList);
      setSubjects(subjList);
      setAllocations(aList);
      const nextTeacherId = allocTeacherId || tList[0]?.teacher_id || '';
      const nextStudentId = allocStudentId || sList[0]?.student_id || '';
      const selectedStudent = sList.find((s) => s.student_id === nextStudentId);
      const eligibleSubjs = selectedStudent?.class_id
        ? subjList.filter((sub) => sub.class_id === selectedStudent.class_id)
        : subjList;
      if (!allocTeacherId && nextTeacherId) setAllocTeacherId(nextTeacherId);
      if (!allocStudentId && nextStudentId) setAllocStudentId(nextStudentId);
      if (!allocSubjectId || !eligibleSubjs.some((sub) => sub.id === allocSubjectId)) {
        setAllocSubjectId(eligibleSubjs[0]?.id ?? '');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load teachers.');
    } finally {
      setLoading(false);
    }
  }, [allocTeacherId, allocStudentId, allocSubjectId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRegisterTeacher = async (e: FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.includes('@')) {
      setError('Teacher name and valid email are required.');
      return;
    }
    try {
      setError(null);
      await createTeacher({
        full_name: fullName.trim(),
        email: email.trim(),
        employee_code: employeeCode.trim() || undefined,
        subject_expertise: expertise
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
      });
      setFullName('');
      setEmail('');
      setEmployeeCode('');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to register teacher.');
    }
  };

  const handleAllocate = async (e: FormEvent) => {
    e.preventDefault();
    if (!allocTeacherId || !allocStudentId || !allocSubjectId) {
      setError('Select teacher, student, and subject to allocate.');
      return;
    }
    const stu = students.find((s) => s.student_id === allocStudentId);
    try {
      setError(null);
      await createTeacherAllocation({
        teacher_id: allocTeacherId,
        student_id: allocStudentId,
        subject_id: allocSubjectId,
        academic_year: stu?.academic_year ?? '2026-2027',
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create allocation.');
    }
  };

  if (loading && teachers.length === 0) return <LoadingState message="Loading teachers..." />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Teacher Management & Allocations</h2>
        <p className="text-sm text-slate-500">
          Onboard teachers and scope their student-subject responsibilities.
        </p>
      </div>

      {error && <ErrorState message={error} onRetry={() => void load()} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={(e) => void handleRegisterTeacher(e)}
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
        >
          <h3 className="text-sm font-semibold text-slate-900">Register Teacher</h3>
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full Name"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            required
          />
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="teacher@perc.edu"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            required
          />
          <div className="flex gap-2">
            <input
              value={employeeCode}
              onChange={(e) => setEmployeeCode(e.target.value)}
              placeholder="Emp Code (T101)"
              className="w-36 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              value={expertise}
              onChange={(e) => setExpertise(e.target.value)}
              placeholder="Expertise (e.g., Mathematics, Science, English)"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            Register Teacher
          </button>
        </form>

        <form
          onSubmit={(e) => void handleAllocate(e)}
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
        >
          <h3 className="text-sm font-semibold text-slate-900">Allocate Teacher to Student</h3>
          <select
            value={allocTeacherId}
            onChange={(e) => setAllocTeacherId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {teachers.map((t) => (
              <option key={t.teacher_id} value={t.teacher_id}>
                {t.full_name} ({t.subject_expertise.join(', ') || 'General'})
              </option>
            ))}
          </select>
          <select
            value={allocStudentId}
            onChange={(e) => {
              const nextStuId = e.target.value;
              setAllocStudentId(nextStuId);
              const stu = students.find((s) => s.student_id === nextStuId);
              const eligible = stu?.class_id
                ? subjects.filter((sub) => sub.class_id === stu.class_id)
                : subjects;
              if (!eligible.some((sub) => sub.id === allocSubjectId)) {
                setAllocSubjectId(eligible[0]?.id ?? '');
              }
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {students.map((s) => (
              <option key={s.student_id} value={s.student_id}>
                {s.full_name} ({s.class_name ?? 'No class'})
              </option>
            ))}
          </select>
          <select
            value={allocSubjectId}
            onChange={(e) => setAllocSubjectId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {(() => {
              const stu = students.find((s) => s.student_id === allocStudentId);
              const eligible = stu?.class_id
                ? subjects.filter((sub) => sub.class_id === stu.class_id)
                : subjects;
              if (eligible.length === 0) {
                return <option value="">No subjects in selected student's class</option>;
              }
              return eligible.map((sub) => (
                <option key={sub.id} value={sub.id}>
                  {sub.name} ({sub.code})
                </option>
              ));
            })()}
          </select>
          <button
            type="submit"
            className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Assign Teacher
          </button>
        </form>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">Active Teacher Allocations</h3>
        {allocations.length === 0 ? (
          <EmptyState
            title="No teacher allocations yet"
            description="Assign teachers to students and subjects above."
          />
        ) : (
          <ul className="divide-y divide-slate-100">
            {allocations.map((a) => (
              <li key={a.id} className="flex items-center justify-between py-3 text-sm">
                <div>
                  <p className="font-medium text-slate-800">
                    {a.teacher_name} → {a.student_name}
                  </p>
                  <p className="text-xs text-slate-500">
                    {a.subject_name} • {a.academic_year}
                  </p>
                </div>
                {a.is_active ? (
                  <button
                    type="button"
                    onClick={() => void deactivateTeacherAllocation(a.id).then(load)}
                    className="rounded-md border border-rose-200 px-3 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                  >
                    Deactivate
                  </button>
                ) : (
                  <span className="text-xs text-slate-400">Inactive</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
