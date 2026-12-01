export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(" ");
}

export function formatRating(rating: number | null): string {
  if (rating === null) {
    return "New";
  }
  return rating.toFixed(1);
}

export function formatDate(isoDate: string): string {
  const parsed = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) {
    return isoDate;
  }
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(parsed);
}

export function buildEffectiveQuery(rawQuery: string, activeFilterFragments: string[]): string {
  const base = rawQuery.trim();
  const normalizedBase = base.toLowerCase();
  const extras = activeFilterFragments.filter(
    (fragment) => !normalizedBase.includes(fragment.toLowerCase()),
  );
  if (!base) {
    return extras.join(", ");
  }
  if (extras.length === 0) {
    return base;
  }
  return `${base}, ${extras.join(", ")}`;
}
