import { useState } from "react";
import TransactionList from "./TransactionList.jsx";
import { formatDate, formatMoney } from "./format.js";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

// One box per day with what was spent. Click a day to see its purchases.
export default function Calendar({ date, month }) {
  const [selected, setSelected] = useState(null); // the clicked day, like "2026-12-01"

  const year = date.getFullYear();
  const monthIndex = date.getMonth();
  const firstWeekday = new Date(year, monthIndex, 1).getDay(); // 0 is Sunday
  const dayCount = new Date(year, monthIndex + 1, 0).getDate(); // day 0 = last day of the month before

  // Write each day the way the API does: "2026-12-01", "2026-12-02", ...
  const days = [];
  for (let day = 1; day <= dayCount; day++) {
    const monthText = String(monthIndex + 1).padStart(2, "0");
    days.push(`${year}-${monthText}-${String(day).padStart(2, "0")}`);
  }

  const biggest = Math.max(...Object.values(month.days));

  // Bigger days get a stronger color: from 25% up to 100% for the biggest
  function dayStyle(day, index) {
    return {
      // Start day 1 under its weekday. The other days follow it.
      gridColumnStart: index === 0 ? firstWeekday + 1 : undefined,
      "--strength": `${25 + (75 * (month.days[day] ?? 0)) / biggest}%`,
    };
  }

  const purchases = month.transactions.filter(
    (t) => t.kind === "purchase" && t.date === selected,
  );

  return (
    <section>
      <h3>By day</h3>
      <div className="calendar">
        {WEEKDAYS.map((name) => (
          <span key={name} className="muted">
            {name}
          </span>
        ))}
        {days.map((day, index) => (
          <button
            key={day}
            className={month.days[day] ? "day spent" : "day"}
            aria-pressed={day === selected}
            aria-label={`${formatDate(day)}, ${formatMoney(month.days[day] ?? 0)} spent`}
            onClick={() => setSelected(day)}
            style={dayStyle(day, index)}
          >
            <span>{index + 1}</span>
            {month.days[day] && <strong>${Math.round(month.days[day])}</strong>}
          </button>
        ))}
      </div>

      {/* aria-live makes screen readers say the new day after a click */}
      <div className="day-details" aria-live="polite">
        {!selected && <p className="muted">Click a day to see its purchases.</p>}
        {selected && (
          <>
            <h4>
              <span>{formatDate(selected)}</span>
              <span>{formatMoney(month.days[selected] ?? 0)}</span>
            </h4>
            <TransactionList transactions={purchases} />
          </>
        )}
      </div>
    </section>
  );
}
