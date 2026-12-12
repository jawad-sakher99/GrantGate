const MONEY = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const DAY = 24 * 60 * 60 * 1000;

export function money(value) {
  return `JOD ${MONEY.format(Number(value ?? 0))}`;
}

// "2026-12-12" is read as a local date so the day never shifts with the time zone.
function parse(isoDate) {
  const [year, month, day] = String(isoDate).slice(0, 10).split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function daysLeft(isoDate, now = new Date()) {
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((parse(isoDate) - today) / DAY);
}

export function plainDate(isoDate) {
  return parse(isoDate).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function relativeDays(days) {
  if (days === 0) return "due today";
  const n = Math.abs(days);
  const unit = n === 1 ? "day" : "days";
  return days > 0 ? `${n} ${unit} left` : `${n} ${unit} overdue`;
}

// "12 Dec 2026, 3 days left"
export function friendlyDate(isoDate, now) {
  return `${plainDate(isoDate)}, ${relativeDays(daysLeft(isoDate, now))}`;
}

export const STATES = {
  submitted: { label: "Submitted", tone: "info" },
  returned: { label: "Returned", tone: "danger" },
  under_review: { label: "Under review", tone: "warn" },
  reviewed: { label: "Reviewed", tone: "navy" },
  awarded: { label: "Awarded", tone: "success" },
  declined: { label: "Declined", tone: "danger" },
  withdrawn: { label: "Withdrawn", tone: "neutral" },
};
