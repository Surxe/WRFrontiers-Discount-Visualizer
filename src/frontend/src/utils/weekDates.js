const MONTHS_LONG = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

const MONTHS_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const WEEK_FIELDS = ['start_year', 'start_month', 'start_day', 'end_year', 'end_month', 'end_day'];

const MS_PER_DAY = 24 * 60 * 60 * 1000;

/**
 * The numeric date fields of a week, or of an entry with a `week` field. Null if
 * any is missing: the backend writes full dates (week_dates.py resolves the
 * years), so nothing is guessed here.
 */
export function normalizeWeek(value) {
  const week = value?.week || value;
  if (!week || WEEK_FIELDS.some((key) => week[key] == null)) return null;
  return Object.fromEntries(WEEK_FIELDS.map((key) => [key, Number(week[key])]));
}

export function weekStartDate(week) {
  const normalized = normalizeWeek(week);
  if (!normalized) return null;
  return new Date(normalized.start_year, normalized.start_month - 1, normalized.start_day);
}

export function weekEndDate(week) {
  const normalized = normalizeWeek(week);
  if (!normalized) return null;
  return new Date(normalized.end_year, normalized.end_month - 1, normalized.end_day, 23, 59, 59);
}

/** Length of the week's window in days (7 for a regular one). */
export function weekLengthDays(week) {
  const normalized = normalizeWeek(week);
  if (!normalized) return null;
  // UTC, so a daylight-saving change inside the window doesn't shift the count.
  const start = Date.UTC(normalized.start_year, normalized.start_month - 1, normalized.start_day);
  const end = Date.UTC(normalized.end_year, normalized.end_month - 1, normalized.end_day);
  return Math.round((end - start) / MS_PER_DAY);
}

/**
 * Format a week's dates:
 *   long      "January 12 - 19 (2027)"
 *   sentence  "January 12 - 19, 2027"
 *   short     "Jan 12 - 19"; no year, so only where the surroundings show it
 */
export function formatWeek(week, style = 'long') {
  const normalized = normalizeWeek(week);
  if (!normalized) return '';

  const monthNames = style === 'short' ? MONTHS_SHORT : MONTHS_LONG;
  const startMonth = monthNames[normalized.start_month - 1];
  const endMonth = monthNames[normalized.end_month - 1];

  const start = `${startMonth} ${normalized.start_day}`;
  const end = normalized.start_month === normalized.end_month
    ? String(normalized.end_day)
    : `${endMonth} ${normalized.end_day}`;

  if (style === 'short') return `${start} - ${end}`;

  if (normalized.start_year === normalized.end_year) {
    return style === 'sentence'
      ? `${start} - ${end}, ${normalized.start_year}`
      : `${start} - ${end} (${normalized.start_year})`;
  }

  if (style === 'sentence') {
    return `${start}, ${normalized.start_year} - ${end}, ${normalized.end_year}`;
  }

  return `${start} ${normalized.start_year} - ${endMonth} ${normalized.end_day} ${normalized.end_year}`;
}

export function weekYear(week) {
  const normalized = normalizeWeek(week);
  return normalized ? String(normalized.start_year) : '';
}
