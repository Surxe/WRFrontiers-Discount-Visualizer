import { weekEndDate, weekStartDate } from './weekDates.js';

function weekRange(week) {
  const start = weekStartDate(week);
  return start && { start, end: weekEndDate(week) };
}

export function getCurrentOrLatestWeek(weeks) {
  if (!weeks || weeks.length === 0) return null;

  const now = new Date();
  for (const week of weeks) {
    const range = weekRange(week);
    if (range && now >= range.start && now <= range.end) {
      return week;
    }
  }

  return weeks[0];
}

function sortedWeeks(weeks) {
  return (weeks || [])
    .map((week) => ({ week, range: weekRange(week) }))
    .filter((entry) => entry.range)
    .sort((a, b) => a.range.start.getTime() - b.range.start.getTime());
}

/** Chronologically later week after the one being viewed (by slug or current week). */
export function getNextWeek(weeks, viewedSlug) {
  const sorted = sortedWeeks(weeks);
  if (sorted.length < 2) return null;

  let viewedIndex = -1;
  if (viewedSlug) {
    viewedIndex = sorted.findIndex((entry) => entry.week.slug === viewedSlug);
  } else {
    const active = getCurrentOrLatestWeek(weeks);
    if (active) viewedIndex = sorted.findIndex((entry) => entry.week.slug === active.slug);
  }

  if (viewedIndex === -1) return null;
  return sorted[viewedIndex + 1]?.week || null;
}

/** Chronologically earlier week before the one being viewed (by slug or current week). */
export function getPreviousWeek(weeks, viewedSlug) {
  const sorted = sortedWeeks(weeks);
  if (sorted.length < 2) return null;

  let viewedIndex = -1;
  if (viewedSlug) {
    viewedIndex = sorted.findIndex((entry) => entry.week.slug === viewedSlug);
  } else {
    const active = getCurrentOrLatestWeek(weeks);
    if (active) viewedIndex = sorted.findIndex((entry) => entry.week.slug === active.slug);
  }

  if (viewedIndex === -1) return null;
  return sorted[viewedIndex - 1]?.week || null;
}
