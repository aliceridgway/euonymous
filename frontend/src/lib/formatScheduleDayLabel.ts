/** English ordinal day of month: 1st, 2nd, 3rd, 11th, 21st, … */
function englishOrdinalDay(day: number): string {
  const mod10 = day % 10
  const mod100 = day % 100
  if (mod100 >= 11 && mod100 <= 13) {
    return `${day}th`
  }
  if (mod10 === 1) {
    return `${day}st`
  }
  if (mod10 === 2) {
    return `${day}nd`
  }
  if (mod10 === 3) {
    return `${day}rd`
  }
  return `${day}th`
}

const weekdayFormatter = new Intl.DateTimeFormat('en-GB', { weekday: 'long' })
const monthFormatter = new Intl.DateTimeFormat('en-GB', { month: 'long' })

/**
 * Display label for an API schedule day (`YYYY-MM-DD`): e.g. "Monday 5th April".
 * Parses as a local calendar date (not UTC) to match `<input type="date">` semantics.
 */
export function formatScheduleDayLabel(isoDate: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate.trim())
  if (!match) {
    return isoDate
  }
  const y = Number(match[1])
  const m = Number(match[2])
  const d = Number(match[3])
  if (m < 1 || m > 12 || d < 1 || d > 31) {
    return isoDate
  }
  const date = new Date(y, m - 1, d)
  if (
    date.getFullYear() !== y ||
    date.getMonth() !== m - 1 ||
    date.getDate() !== d
  ) {
    return isoDate
  }
  const weekday = weekdayFormatter.format(date)
  const month = monthFormatter.format(date)
  return `${weekday} ${englishOrdinalDay(d)} ${month}`
}
