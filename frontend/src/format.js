// Small helpers that turn values into text for the page

// 1234.5 -> "$1,234.50"
export function formatMoney(amount) {
  return amount.toLocaleString("en-US", { style: "currency", currency: "USD" });
}

// "2026-12-01" -> "Dec 1"
export function formatDate(text) {
  // Without a time, JavaScript reads the date as UTC, which is the day before in the US
  const date = new Date(`${text}T00:00`);
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}
