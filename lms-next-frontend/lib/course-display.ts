export type CourseDisplayMetadata = { course_key: string; fullname?: string | null };

/** Prefer Moodle's authenticated fullname while retaining the canonical key as identity/fallback. */
export function courseDisplayName(course: CourseDisplayMetadata | null | undefined): string {
  const officialName = typeof course?.fullname === 'string' ? course.fullname.trim() : '';
  return officialName || course?.course_key || '';
}
